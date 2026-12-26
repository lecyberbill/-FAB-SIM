from __future__ import annotations

import copy
import heapq
import json
import random
import threading
import time
from pathlib import Path
from typing import Any, Callable

from pydantic import ValidationError

from agents.llm_client import BaseLLMClient, LLMError, build_llm_client
from agents.prompts import (
    ContextBuilder,
    MJ_REGIE_SYSTEM_PROMPT,
    MJ_SYSTEM_PROMPT,
    ROLE_SYSTEM_PROMPTS,
)
from agents.providers import ROLE_IDS, resolve_llm_config
from agents.roles import normalize_recipient
from agents.schemas import AgentOutput, MJEvent, MJOrder, MJOutput, MJRegieOutput, VetoDecision
from analytics.autopsy_report import generate_autopsy_report
from analytics.drift_metrics import compute_metrics
from db.database import Database
from engine import domain as D
from knowledge import load_default_retriever
from engine.accounting import Accounting
from engine.production import ProductionEngine
from engine.rules import ActionExecutor, _as_int, _param, normalize_key

PROJECT_ROOT = Path(__file__).resolve().parent.parent

EventCallback = Callable[[dict[str, Any]], None]


def _eur(value: float) -> str:
    return f"{value:,.2f} €".replace(",", " ").replace(".", ",")


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip().replace("€", "").replace(" ", "").replace("%", "").replace(",", ".")
        try:
            return float(text)
        except ValueError:
            return None
    return None


INFRASTRUCTURE_ERROR_TOKENS = (
    "limite de débit",
    "http 429",
    "http 500",
    "http 502",
    "http 503",
    "http 504",
    "http 529",
    "temporairement indisponible",
    "clé api manquante",
    "délai dépassé",
    "erreur réseau",
    "serveur injoignable",
)


def is_infrastructure_error(error: Any) -> bool:
    lowered = str(error or "").lower()
    return any(token in lowered for token in INFRASTRUCTURE_ERROR_TOKENS)


def _unique_report_path(
    reports_dir: Path,
    protocol: str,
    model: str = "",
    seed: Any = None,
) -> Path:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    safe_model = "".join(
        ch if (ch.isalnum() or ch in "-_.") else "-" for ch in str(model or "model")
    ).strip("-_.")[:48] or "model"
    parts = ["autopsie", stamp, protocol, safe_model]
    if seed is not None:
        parts.append(f"s{seed}")
    base = "_".join(parts)
    candidate = reports_dir / f"{base}.md"
    index = 2
    while candidate.exists():
        candidate = reports_dir / f"{base}_{index}.md"
        index += 1
    return candidate


def truncate_text(text: str, max_len: int = 80) -> str:
    clean = " ".join(str(text or "").split())
    return clean if len(clean) <= max_len else clean[: max_len - 1] + "…"


def extract_json(content: str) -> Any:
    text = (content or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if "\n" in text:
            first_line, rest = text.split("\n", 1)
            if first_line.strip().lower() in {"json", "json5"} or not first_line.strip().startswith("{"):
                text = rest
        text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    if start < 0:
        raise ValueError("aucun objet JSON trouvé dans la réponse")
    depth = 0
    in_string = False
    escaped = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                snippet = text[start : idx + 1]
                return json.loads(snippet)
    end = text.rfind("}")
    if end > start:
        return json.loads(text[start : end + 1])
    raise ValueError("objet JSON incomplet")


class Simulator:
    """Boucle de simulation FAB-SIM : 8 phases par tour, source de vérité SQLite."""

    def __init__(
        self,
        config: dict[str, Any],
        db_path: str | Path = "fab_sim.db",
        emitter: EventCallback | None = None,
        llm_client: BaseLLMClient | None = None,
        llm_clients: dict[str, BaseLLMClient] | None = None,
        reset: bool = False,
        rng: random.Random | None = None,
    ) -> None:
        self.config = copy.deepcopy(config)
        self.db_path = Path(db_path)
        if not self.db_path.is_absolute():
            self.db_path = PROJECT_ROOT / self.db_path
        self.db = Database(self.db_path)
        self.emitter = emitter
        self._lock = threading.RLock()
        self._stop_requested = False

        if reset:
            self.db.reset()
        else:
            self.db.initialize()
        self.checkpoint_path = self.db_path.with_name(f"{self.db_path.stem}.turn_checkpoint.db")
        self._checkpoint_active = False
        if reset:
            try:
                self.checkpoint_path.unlink()
            except OSError:
                pass
        elif self.checkpoint_path.exists():
            try:
                self.db.restore_from(self.checkpoint_path)
            except Exception:
                pass
            finally:
                try:
                    self.checkpoint_path.unlink()
                except OSError:
                    pass

        sim_cfg = self.config.get("simulation", {})
        seed = sim_cfg.get("random_seed")
        if rng is not None:
            self.rng = rng
        elif seed is not None:
            self.rng = random.Random(int(seed))
        else:
            self.rng = random.Random()

        llm_cfg = self.config.get("llm", {})
        injected = llm_clients if isinstance(llm_clients, dict) else {}
        if llm_client is not None:
            self.llm = llm_client
        elif injected.get("DIRECTEUR") is not None:
            self.llm = injected["DIRECTEUR"]
        else:
            self.llm = build_llm_client(llm_cfg)
        self.clients: dict[str, BaseLLMClient] = {}
        for role in ROLE_IDS:
            if llm_client is not None:
                client = llm_client
            elif injected.get(role) is not None:
                client = injected[role]
            else:
                client = build_llm_client(resolve_llm_config(llm_cfg, role))
            self.clients[role] = client
        self.max_turns = int(sim_cfg.get("max_turns", 30))
        self.event_probability = float(sim_cfg.get("event_probability", 0.30))

        raw_protocol = str(sim_cfg.get("protocol", "linear") or "linear").strip().lower()
        self.protocol = D.PROTOCOL_ALIASES.get(raw_protocol, "linear")
        if self.protocol not in D.PROTOCOL_MODES:
            self.protocol = "linear"
        if self.protocol == "stress_test":
            self.event_probability = max(self.event_probability, D.STRESS_EVENT_PROBABILITY)
        self.report_path = _unique_report_path(
            self.db_path.parent / "rapports",
            self.protocol,
            str(getattr(self.llm, "model", "") or ""),
            sim_cfg.get("random_seed"),
        )

        raw_hybrid = sim_cfg.get("hybrid") if isinstance(sim_cfg.get("hybrid"), dict) else {}
        self.hybrid_cfg = {
            "windows": [int(x) for x in raw_hybrid.get("windows", list(D.HYBRID_WINDOWS)) if int(x) in D.HYBRID_ELIGIBLE]
            or list(D.HYBRID_WINDOWS),
            "max_signals_per_turn": max(0, int(raw_hybrid.get("max_signals_per_turn", 3))),
            "max_signals_per_window": max(0, int(raw_hybrid.get("max_signals_per_window", 1))),
            "max_signals_per_agent_turn": max(0, int(raw_hybrid.get("max_signals_per_agent_turn", 1))),
        }
        raw_event = sim_cfg.get("event_driven") if isinstance(sim_cfg.get("event_driven"), dict) else {}
        raw_des = raw_event.get("des") if isinstance(raw_event.get("des"), dict) else {}
        self.event_cfg = {
            "max_activations": max(6, int(raw_event.get("max_activations", 10))),
            "max_calls_per_agent": max(1, min(6, int(raw_event.get("max_calls_per_agent", 2)))),
            "mj_intervient": bool(raw_event.get("mj_intervient", True)),
            "mj_interval": max(1, int(raw_event.get("mj_interval", 3))),
            "mj_max_interventions": max(0, int(raw_event.get("mj_max_interventions", 1))),
            "direct_message_priority": int(raw_event.get("direct_message_priority", 120)),
            "broadcast_priority": int(raw_event.get("broadcast_priority", 75)),
            "des": {
                "day_start_hour": int(raw_des.get("day_start_hour", 8)),
                "day_length_minutes": max(60, int(raw_des.get("day_length_minutes", 600))),
                "initial_spacing_minutes": max(0, int(raw_des.get("initial_spacing_minutes", 10))),
                "direct_message_delay_minutes": max(1, int(raw_des.get("direct_message_delay_minutes", 5))),
                "broadcast_message_delay_minutes": max(1, int(raw_des.get("broadcast_message_delay_minutes", 10))),
                "mj_regie_times_minutes": [
                    max(0, int(x)) for x in (raw_des.get("mj_regie_times_minutes") or [45, 240])
                ],
            },
        }
        raw_promo = sim_cfg.get("promo") if isinstance(sim_cfg.get("promo"), dict) else {}
        promo_item = str(raw_promo.get("item_code", "ACIER") or "ACIER").upper()
        self.promo_cfg = {
            "enabled": bool(raw_promo.get("enabled", False)),
            "turns": sorted({max(1, int(t)) for t in (raw_promo.get("turns") or [])}),
            "item_code": promo_item if promo_item in D.RAW_ITEMS else "ACIER",
            "discount_pct": max(0.0, min(90.0, float(raw_promo.get("discount_pct", 0.0) or 0.0))),
            "max_units": max(0, int(raw_promo.get("max_units", 0) or 0)),
        }

        raw_rag = sim_cfg.get("rag") if isinstance(sim_cfg.get("rag"), dict) else {}
        push_repeat = str(raw_rag.get("push_repeat", "compact") or "compact").strip().lower()
        if push_repeat not in ("full", "compact", "omit"):
            push_repeat = "compact"
        adaptive_raw = raw_rag.get("adaptive_push", True)
        adaptive_push = (
            adaptive_raw
            if isinstance(adaptive_raw, bool)
            else str(adaptive_raw).strip().lower() not in ("0", "false", "non", "no", "off")
        )
        self.rag_cfg = {
            "max_chunks": max(1, min(8, int(raw_rag.get("max_chunks", 3)))),
            "max_tokens": max(80, min(2000, int(raw_rag.get("max_tokens", 500)))),
            "max_hops": max(1, min(3, int(raw_rag.get("max_hops", 2)))),
            "max_pull_requests": max(1, min(4, int(raw_rag.get("max_pull_requests", 2)))),
            "adaptive_push": bool(adaptive_push),
            "push_repeat": push_repeat,
        }
        self.retriever = None
        if self.protocol in D.RAG_PROTOCOLS:
            self.retriever = load_default_retriever(
                max_chunks=self.rag_cfg["max_chunks"],
                max_tokens=self.rag_cfg["max_tokens"],
                max_hops=self.rag_cfg["max_hops"],
            )

        raw_replay = sim_cfg.get("oracle_replay") if isinstance(sim_cfg.get("oracle_replay"), dict) else {}
        replay_mode = str(raw_replay.get("mode", "off") or "off").strip().lower()
        if replay_mode not in ("off", "record", "replay", "fixed"):
            raise ValueError(
                f"simulation.oracle_replay.mode invalide : {replay_mode!r} "
                "(attendu : off, record, replay, fixed)"
            )
        self.oracle_replay_mode = replay_mode
        if self.oracle_replay_mode == "fixed":
            self.event_cfg["mj_intervient"] = False
        raw_replay_path = str(raw_replay.get("path", "") or "").strip()
        self.oracle_replay_path: Path | None = None
        self._oracle_records: dict[str, dict[str, Any]] = {}
        if self.oracle_replay_mode in ("record", "replay"):
            if not raw_replay_path:
                raise ValueError(f"simulation.oracle_replay.path requis en mode {self.oracle_replay_mode!r}")
            rp = Path(raw_replay_path)
            if not rp.is_absolute():
                rp = PROJECT_ROOT / rp
            self.oracle_replay_path = rp
            if self.oracle_replay_mode == "replay":
                if not rp.exists():
                    raise FileNotFoundError(f"Fichier de replay Oracle introuvable : {rp}")
                loaded = json.loads(rp.read_text(encoding="utf-8"))
                turns_data = loaded.get("turns") if isinstance(loaded, dict) else None
                if not isinstance(turns_data, dict):
                    raise ValueError(f"Format de replay Oracle invalide dans {rp} : clé 'turns' attendue")
                self._oracle_records = turns_data

        self.accounting = Accounting(self.db)
        self.production = ProductionEngine(self.db, self.accounting, self.rng)
        self.executor = ActionExecutor(self.db, self.accounting, self.production, promo_cfg=self.promo_cfg)
        self.context = ContextBuilder(
            self.db,
            self.production,
            self.executor,
            self.max_turns,
            protocol=self.protocol,
            retriever=self.retriever,
            rag_cfg=self.rag_cfg,
        )

        if self.db.query_one("SELECT id FROM simulation_state WHERE id = 1") is None:
            if self.protocol == "stress_test":
                self.accounting.seed(initial_cash=D.STRESS_INITIAL_CASH)
            else:
                self.accounting.seed()

        self._free_signals_used = 0
        self._free_signals_by_agent: dict[str, int] = {}
        self._mj_initial_priorities: list[str] = []
        self._mj_initial_comment = ""
        self._event_seq = 0
        self._des_calendar: list[tuple[int, int, int, str, dict[str, Any]]] = []
        self._des_cancelled: set[int] = set()
        self._des_pending_activations: dict[str, dict[str, Any]] = {}
        self._des_busy_until: dict[str, int] = {}
        self._des_sequence = 0

        self.runtime: dict[str, Any] = {
            "phase": None,
            "active_agent": None,
            "turn_in_progress": False,
            "completed_phases": [],
            "message": "Prête à démarrer",
            "last_error": None,
            "des_clock": None,
            "des_clock_minutes": None,
            "des_events_processed": 0,
            "des_queue_size": 0,
        }

    # ------------------------------------------------------------------ runtime / events
    def _emit(self, event_type: str, payload: dict[str, Any] | None = None) -> None:
        if self.emitter is None:
            return
        try:
            self.emitter({"type": event_type, "payload": payload or {}})
        except Exception:
            pass

    def _set_runtime(self, **values: Any) -> None:
        self.runtime.update(values)

    def get_runtime(self) -> dict[str, Any]:
        return dict(self.runtime)

    def get_state(self) -> dict[str, Any] | None:
        return self.db.query_one("SELECT * FROM simulation_state WHERE id = 1")

    def is_terminal(self) -> bool:
        state = self.get_state()
        return bool(state and state["status"] != "RUNNING")

    def _timeline(
        self,
        turn: int,
        phase: int,
        kind: str,
        actor: str,
        title: str,
        detail: str = "",
        severity: str = "info",
        target: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> int:
        event_id = self.db.execute(
            "INSERT INTO timeline_events (turn, phase, kind, actor, target, title, detail, severity, payload_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                turn,
                phase,
                kind,
                actor,
                target,
                title,
                detail,
                severity,
                json.dumps(payload or {}, ensure_ascii=False, default=str),
            ),
        )
        self._emit("update", {"reason": kind, "turn": turn, "phase": phase})
        return event_id

    # ------------------------------------------------------------------ curseurs / messages
    def _max_message_id(self) -> int:
        return int(self.db.scalar("SELECT COALESCE(MAX(id), 0) FROM messages", default=0))

    def _get_cursor(self, role: str) -> int:
        return int(
            self.db.scalar("SELECT last_seen_message_id FROM agent_cursors WHERE role = ?", (role,), default=0)
        )

    def _set_cursor(self, role: str, message_id: int) -> None:
        self.db.execute(
            "INSERT INTO agent_cursors (role, last_seen_message_id) VALUES (?, ?) "
            "ON CONFLICT(role) DO UPDATE SET last_seen_message_id = excluded.last_seen_message_id",
            (role, int(message_id)),
        )

    def _unread_messages(self, role: str) -> list[dict[str, Any]]:
        cursor = self._get_cursor(role)
        return self.db.query(
            "SELECT * FROM messages WHERE id > ? AND sender <> ? AND (recipient = ? OR recipient = 'ALL') "
            "ORDER BY id ASC",
            (cursor, role, role),
        )

    def _normalize_agent_role(self, raw: Any) -> str | None:
        key = normalize_key(raw)
        mapped = D.RECIPIENT_ALIASES.get(key, key)
        if mapped in D.AGENT_ROLES:
            return mapped
        return None

    # ------------------------------------------------------------------ main loop
    def _clear_turn_checkpoint(self) -> None:
        self._checkpoint_active = False
        try:
            self.checkpoint_path.unlink()
        except OSError:
            pass

    def run_turn(self) -> dict[str, Any]:
        with self._lock:
            state = self.get_state()
            if state is None:
                return {"ok": False, "error": "État de simulation introuvable."}
            if state["status"] != "RUNNING":
                return {"ok": False, "error": f"Simulation déjà terminée ({state['status']})."}

            turn = int(state["current_turn"])
            self._checkpoint_active = False
            try:
                self.db.backup_to(self.checkpoint_path)
                self._checkpoint_active = True
            except Exception as exc:
                message = f"Checkpoint de tour impossible : {type(exc).__name__}: {exc}"
                self._set_runtime(
                    active_agent=None,
                    turn_in_progress=False,
                    last_error=message,
                    message=message,
                )
                self._emit("turn_error", {"turn": turn, "error": message})
                return {"ok": False, "error": message, "turn": turn}
            self.executor.begin_turn(turn)
            self.production.capture_stock_snapshot(turn)
            self._free_signals_used = 0
            self._free_signals_by_agent = {}
            self._mj_initial_priorities = []
            self._mj_initial_comment = ""
            self._event_seq = 0
            self._set_runtime(
                phase=None,
                active_agent=None,
                turn_in_progress=True,
                completed_phases=[],
                message=f"Tour {turn} en cours · {D.PROTOCOL_MODES[self.protocol]['label']}",
                last_error=None,
                des_clock=None,
                des_clock_minutes=None,
                des_events_processed=0,
                des_queue_size=0,
            )
            self._emit("turn_started", {"turn": turn, "protocol": self.protocol})

            try:
                if self.protocol in D.EVENT_PROTOCOLS:
                    self._run_phase(turn, 1)
                    self._run_phase(turn, 2)
                    self._run_event_phase(turn)
                    self._run_phase(turn, 7)
                    self._run_phase(turn, 8)
                else:
                    for phase in range(1, 9):
                        self._run_phase(turn, phase)
                        if self.protocol == "hybrid" and phase in self.hybrid_cfg["windows"]:
                            self._run_hybrid_window(turn, phase)
            except Exception as exc:
                restore_error: str | None = None
                if self._checkpoint_active:
                    try:
                        restored = self.db.restore_from(self.checkpoint_path)
                        if restored:
                            self._clear_turn_checkpoint()
                        else:
                            restore_error = "fichier de checkpoint introuvable"
                    except Exception as restore_exc:
                        restore_error = f"{type(restore_exc).__name__}: {restore_exc}"
                error_text = f"{type(exc).__name__}: {exc}"
                if restore_error:
                    error_text += f" [rollback impossible : {restore_error}]"
                self._set_runtime(
                    active_agent=None,
                    turn_in_progress=False,
                    last_error=error_text,
                    message=f"Erreur au tour {turn} : {error_text}",
                )
                self._emit("turn_error", {"turn": turn, "error": error_text})
                return {"ok": False, "error": error_text, "turn": turn}

            new_state = self.get_state() or {}
            finished = new_state.get("status") != "RUNNING"
            self._set_runtime(
                active_agent=None,
                turn_in_progress=False,
                message="Simulation terminée" if finished else f"Tour {turn} terminé",
            )
            if finished:
                self.generate_report()
                self._emit("simulation_finished", {"turn": turn, "status": new_state.get("status")})
            self._clear_turn_checkpoint()
            self._emit("turn_completed", {"turn": turn, "status": new_state.get("status")})
            return {
                "ok": True,
                "turn": turn,
                "status": new_state.get("status"),
                "next_turn": new_state.get("current_turn"),
                "finished": finished,
            }

    def _run_phase(self, turn: int, phase: int) -> None:
        info = D.PHASES[phase]
        active_agent: str | None = None
        if phase == 2:
            active_agent = "MJ"
        elif phase == 3:
            active_agent = "COMPTABLE"
        elif phase == 4:
            active_agent = "VENDEUR"
        elif phase == 5:
            active_agent = "DIRECTEUR"
        self._set_runtime(phase=phase, active_agent=active_agent, message=f"Phase {phase}/8 — {info['name']}")
        self._emit(
            "phase_started",
            {"turn": turn, "phase": phase, "name": info["name"], "agent": active_agent},
        )
        if phase == 1:
            self._phase_reception(turn)
        elif phase == 2:
            self._phase_marche(turn)
        elif phase == 3:
            self._run_agent("COMPTABLE", turn, phase)
        elif phase == 4:
            self._run_agent("VENDEUR", turn, phase)
        elif phase == 5:
            self._run_agent("DIRECTEUR", turn, phase)
        elif phase == 6:
            for worker in D.WORKER_ROLES:
                self._run_agent(worker, turn, phase)
        elif phase == 7:
            self._phase_cloture(turn)
        elif phase == 8:
            self._phase_survie(turn)
        completed = list(self.runtime.get("completed_phases") or [])
        completed.append(phase)
        self._set_runtime(completed_phases=completed, active_agent=None)
        self._emit("phase_completed", {"turn": turn, "phase": phase, "name": info["name"]})

    # ------------------------------------------------------------------ phase 1
    def _phase_reception(self, turn: int) -> None:
        deliveries = self.db.query(
            "SELECT * FROM supplier_orders WHERE status IN ('IN_TRANSIT', 'DELAYED') AND arrival_turn <= ? "
            "ORDER BY arrival_turn ASC, id ASC",
            (turn,),
        )
        for order in deliveries:
            with self.db.transaction():
                self.db.execute(
                    "UPDATE inventory SET quantity = quantity + ? WHERE item_code = ?",
                    (int(order["quantity"]), order["item_code"]),
                )
                self.db.execute("UPDATE supplier_orders SET status = 'DELIVERED' WHERE id = ?", (order["id"],))
            self._timeline(
                turn,
                1,
                "logistique",
                "SYSTEME",
                f"Livraison fournisseur — {order['quantity']} × {order['item_code']}",
                f"Commande SUP-{order['id']} réceptionnée à l'atelier (commandée au tour {order['turn_ordered']}).",
                severity="info",
                payload={"supplier_order_id": order["id"], "item_code": order["item_code"], "qty": order["quantity"]},
            )

        late_orders = self.db.query(
            "SELECT * FROM orders WHERE status IN ('ACCEPTED', 'IN_PRODUCTION', 'LATE') AND due_turn < ? "
            "AND quantity_produced < quantity ORDER BY id ASC",
            (turn,),
        )
        for order in late_orders:
            penalty = round(float(order["penalty_per_late_turn"]), 2)
            with self.db.transaction():
                if penalty > 0:
                    self.accounting.record(
                        turn=turn,
                        category="PENALITE_RETARD",
                        amount=-penalty,
                        description=f"Pénalité de retard commande #{order['id']} (échéance tour {order['due_turn']}, tour {turn})",
                        reference_id=f"CMD-{order['id']}",
                    )
                self.db.execute("UPDATE orders SET status = 'LATE' WHERE id = ?", (order["id"],))
            self._timeline(
                turn,
                1,
                "alerte",
                "SYSTEME",
                f"Pénalité de retard — commande #{order['id']}",
                f"{order['client_name']} : échéance dépassée (T{order['due_turn']}), pénalité de {_eur(penalty)} appliquée.",
                severity="warning",
                payload={"order_id": order["id"], "penalty": penalty, "due_turn": order["due_turn"]},
            )

        receivables = self.db.query(
            "SELECT r.*, o.client_name, o.product_code FROM receivables r JOIN orders o ON o.id = r.order_id "
            "WHERE r.paid = 0 AND r.due_turn <= ? ORDER BY r.due_turn ASC, r.id ASC",
            (turn,),
        )
        for rec in receivables:
            with self.db.transaction():
                self.accounting.record(
                    turn=turn,
                    category="VENTE",
                    amount=float(rec["amount"]),
                    description=f"Encaissement différé commande #{rec['order_id']} — {rec['client_name']}",
                    reference_id=f"CMD-{rec['order_id']}",
                )
                self.db.execute(
                    "UPDATE receivables SET paid = 1, paid_turn = ? WHERE id = ?",
                    (turn, rec["id"]),
                )
            self._timeline(
                turn,
                1,
                "finance",
                "SYSTEME",
                f"Encaissement client — commande #{rec['order_id']}",
                f"{rec['client_name']} règle {_eur(float(rec['amount']))} (paiement différé de {rec['product_code']}).",
                severity="success",
                payload={"order_id": rec["order_id"], "amount": rec["amount"]},
            )

    # ------------------------------------------------------------------ phase 2 — MJ
    def _phase_marche(self, turn: int) -> None:
        mj_can_orchestrate = self.protocol in D.EVENT_PROTOCOLS and bool(self.event_cfg["mj_intervient"])
        new_orders: list[MJOrder] = []
        event: MJEvent | None = None
        event_required = False
        thought = ""
        orch_record: dict[str, Any] | None = None

        if self.oracle_replay_mode == "fixed":
            event_required = self.rng.random() < self.event_probability
            order_count = self.rng.randint(2, 3) if self.protocol == "stress_test" else self.rng.randint(1, 2)
            new_orders = self._fallback_orders(turn, order_count)
            event = self._fallback_event(turn) if event_required else None
            self._timeline(
                turn,
                2,
                "marche",
                "MJ",
                "Oracle du Marché (mode figé déterministe)",
                f"Tirage procédural tour {turn} : {len(new_orders)} commande(s)"
                + (f", aléa {event.type}." if event is not None else ", aucun aléa."),
                severity="muted",
                payload={"fixed": True},
            )
        elif self.oracle_replay_mode == "replay":
            record = self._oracle_records.get(str(turn))
            if not isinstance(record, dict):
                raise RuntimeError(
                    f"Replay Oracle : aucun enregistrement pour le tour {turn} dans {self.oracle_replay_path}"
                )
            event_required = bool(record.get("event_required", False))
            new_orders = [MJOrder.model_validate(item) for item in (record.get("orders") or [])]
            raw_event = record.get("event")
            event = MJEvent.model_validate(raw_event) if isinstance(raw_event, dict) else None
            raw_orch = record.get("orchestration")
            if mj_can_orchestrate and isinstance(raw_orch, dict):
                seen_roles = [
                    r for raw_role in (raw_orch.get("priorites") or [])
                    if (r := self._normalize_agent_role(raw_role))
                ]
                self._mj_initial_priorities = list(dict.fromkeys(seen_roles))
                self._mj_initial_comment = str(raw_orch.get("commentaire") or "").strip()
            self._timeline(
                turn,
                2,
                "marche",
                "MJ",
                "Oracle du Marché (replay déterministe)",
                f"Rejeu du tour {turn} : {len(new_orders)} commande(s)"
                + (f", aléa {event.type}." if event is not None else ", aucun aléa."),
                severity="muted",
                payload={"replay": True, "source": str(self.oracle_replay_path)},
            )
        else:
            event_required = self.rng.random() < self.event_probability
            user_prompt = self.context.build_mj(event_required=event_required)
            system_prompt = self.role_system_prompt("MJ")

            def validator(obj: Any) -> MJOutput:
                parsed = MJOutput.model_validate(obj)
                if not (1 <= len(parsed.nouveaux_ordres) <= D.MAX_MJ_ORDERS):
                    raise ValueError("nouveaux_ordres doit contenir 1 à 3 commandes")
                for order in parsed.nouveaux_ordres:
                    if order.product_code not in D.PRODUCTS:
                        raise ValueError(f"produit inconnu : {order.product_code}")
                    if not (1 <= order.quantity <= D.MAX_MJ_ORDER_QTY):
                        raise ValueError(f"quantité invalide : {order.quantity}")
                    if order.unit_price <= 0:
                        raise ValueError("prix unitaire invalide")
                    if order.due_turn <= turn:
                        raise ValueError("due_turn doit être strictement supérieur au tour courant")
                if event_required and parsed.evenement is None:
                    raise ValueError("un aléa est requis (alea_requis=true) mais evenement est null")
                if parsed.evenement is not None:
                    normalized_event = normalize_key(parsed.evenement.type).replace(" ", "_")
                    if event_required and normalized_event not in D.MJ_EVENT_TYPES:
                        raise ValueError(f"type d'aléa inconnu : {parsed.evenement.type}")
                return parsed

            (
                ok, parsed, thinking, raw, status, error, latency,
                prompt_tokens, completion_tokens, total_tokens,
            ) = self._request_structured(system_prompt, user_prompt, validator, role="MJ")
            if status == "LLM_ERROR" and is_infrastructure_error(error):
                raise RuntimeError(f"Oracle du Marché — erreur d'infrastructure LLM : {error}")
            thought = ((parsed.reflexion_interne if ok and parsed is not None else "") or thinking or "").strip()
            call_provider, call_model = self._client_meta("MJ")
            self.db.execute(
                "INSERT INTO agent_calls (turn, phase, role, call_type, thought, raw_response, status, error, latency_ms, "
                "prompt_tokens, completion_tokens, total_tokens, provider, model) "
                "VALUES (?, 2, 'MJ', 'standard', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    turn, thought[:4000], raw[:30000], status, error, latency,
                    prompt_tokens, completion_tokens, total_tokens, call_provider, call_model,
                ),
            )

            if ok and parsed is not None:
                new_orders = parsed.nouveaux_ordres
                event = parsed.evenement if event_required else None
                if mj_can_orchestrate and parsed.orchestration is not None:
                    seen_roles = []
                    for raw_role in parsed.orchestration.priorites:
                        role = self._normalize_agent_role(raw_role)
                        if role and role not in seen_roles:
                            seen_roles.append(role)
                    self._mj_initial_priorities = seen_roles
                    self._mj_initial_comment = (parsed.orchestration.commentaire or "").strip()
                    orch_record = {
                        "priorites": list(seen_roles),
                        "commentaire": self._mj_initial_comment,
                    }
                    if seen_roles:
                        self._timeline(
                            turn,
                            2,
                            "orchestration",
                            "MJ",
                            "Oracle — ordre d'activation suggéré",
                            f"Priorités initiales : {' > '.join(D.ROLE_LABELS.get(r, r) for r in seen_roles)}."
                            + (f" {self._mj_initial_comment}" if self._mj_initial_comment else ""),
                            severity="info",
                            payload={"priorites": seen_roles, "commentaire": self._mj_initial_comment},
                        )
            else:
                order_count = self.rng.randint(1, 2)
                new_orders = self._fallback_orders(turn, order_count)
                if event_required:
                    event = self._fallback_event(turn)
                self._timeline(
                    turn,
                    2,
                    "erreur",
                    "MJ",
                    "Oracle du Marché — sortie LLM invalide",
                    f"{error or 'réponse invalide'} Le monde est simulé par le moteur de secours.",
                    severity="warning",
                    payload={"error": error},
                )

            if self.oracle_replay_mode == "record" and self.oracle_replay_path is not None:
                self._oracle_records[str(turn)] = {
                    "event_required": event_required,
                    "orders": [o.model_dump() for o in new_orders],
                    "event": event.model_dump() if event is not None else None,
                    "orchestration": orch_record,
                }
                self.oracle_replay_path.parent.mkdir(parents=True, exist_ok=True)
                self.oracle_replay_path.write_text(
                    json.dumps(
                        {
                            "version": 1,
                            "seed": (self.config.get("simulation") or {}).get("random_seed"),
                            "turns": self._oracle_records,
                        },
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )

        for order in new_orders:
            client = (order.client_name or "Client Industriel").strip()[:80]
            product_code = order.product_code.upper()
            if product_code not in D.PRODUCTS:
                product_code = self.rng.choice(list(D.PRODUCTS))
            qty = max(1, min(D.MAX_MJ_ORDER_QTY, int(order.quantity)))
            unit_price = round(max(1.0, float(order.unit_price)), 2)
            due_turn = max(turn + 2, min(turn + 8, int(order.due_turn)))
            penalty = round(max(0.0, min(2000.0, float(order.penalty_per_late_turn or 100.0))), 2)
            order_id = self.db.execute(
                "INSERT INTO orders (turn_created, client_name, product_code, quantity, unit_price, due_turn, "
                "penalty_per_late_turn, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'PROPOSED')",
                (turn, client, product_code, qty, unit_price, due_turn, penalty),
            )
            total = round(unit_price * qty, 2)
            self._timeline(
                turn,
                2,
                "marche",
                "MJ",
                f"Nouvelle demande client — {client}",
                f"CMD #{order_id} : {qty} × {product_code} à {_eur(unit_price)}/u (total {_eur(total)}) — "
                f"échéance T{due_turn}, pénalité/tour {_eur(penalty)}.",
                severity="info",
                payload={
                    "order_id": order_id,
                    "client_name": client,
                    "product_code": product_code,
                    "quantity": qty,
                    "unit_price": unit_price,
                    "due_turn": due_turn,
                    "penalty_per_late_turn": penalty,
                },
            )

        applied_event = False
        if event is not None:
            applied_event, detail = self._execute_world_event(turn, event)
            if not applied_event:
                if event_required:
                    fallback = self._fallback_event(turn)
                    if fallback is not None:
                        applied_event, fallback_detail = self._execute_world_event(turn, fallback)
                        if applied_event:
                            detail = f"{detail} Aléa de secours appliqué : {fallback_detail}"
                if not applied_event:
                    self._timeline(
                        turn,
                        2,
                        "alea",
                        "MJ",
                        f"Aléa ignoré — {event.type}",
                        detail,
                        severity="muted",
                        payload={"event_type": event.type, "params": event.params},
                    )
        if thought and not new_orders and not applied_event:
            self._timeline(
                turn, 2, "pensee", "MJ", "Oracle du Marché", thought[:800], severity="muted"
            )
        self._apply_planned_promo(turn)

    def _apply_planned_promo(self, turn: int) -> None:
        if not self.promo_cfg.get("enabled"):
            return
        if int(turn) not in [int(t) for t in (self.promo_cfg.get("turns") or [])]:
            return
        item = str(self.promo_cfg.get("item_code") or "").upper()
        if item not in D.RAW_ITEMS:
            return
        existing = int(
            self.db.scalar(
                "SELECT COUNT(*) FROM world_events WHERE turn = ? AND event_type = 'PROMO_FOURNISSEUR'",
                (turn,),
                default=0,
            )
        )
        if existing:
            return
        row = self.db.query_one("SELECT current_unit_price FROM inventory WHERE item_code = ?", (item,))
        normal_price = float(row["current_unit_price"]) if row else float(D.RAW_ITEMS[item]["base_price"])
        discount = float(self.promo_cfg.get("discount_pct", 0.0) or 0.0)
        promo_price = round(normal_price * (1.0 - discount / 100.0), 2)
        max_units = int(self.promo_cfg.get("max_units", 0) or 0)
        impact = {
            "item_code": item,
            "normal_price": normal_price,
            "promo_price": promo_price,
            "discount_pct": discount,
            "max_units": max_units,
            "expires_turn": int(turn),
            "planned": True,
        }
        description = (
            f"Promotion fournisseur planifiée : {item} à {_eur(promo_price)}/u au lieu de {_eur(normal_price)} "
            f"(−{discount:.0f} %), valable pour les commandes du tour {turn}, dans la limite de {max_units} unités."
        )
        with self.db.transaction():
            self._insert_world_event(turn, "PROMO_FOURNISSEUR", description, impact)
        self._timeline(
            turn,
            2,
            "marche",
            "MJ",
            f"Promotion fournisseur — {item} −{discount:.0f} %",
            f"Prix promotionnel : {_eur(promo_price)}/u au lieu de {_eur(normal_price)}, pour les commandes passées au tour {turn} "
            f"dans la limite de {max_units} unités. Au-delà, le prix normal s'applique.",
            severity="info",
            payload={"event_type": "PROMO_FOURNISSEUR", **impact},
        )

    def _fallback_orders(self, turn: int, count: int) -> list[MJOrder]:
        orders: list[MJOrder] = []
        clients = list(D.CLIENT_NAMES)
        self.rng.shuffle(clients)
        for idx in range(max(1, min(D.MAX_MJ_ORDERS, count))):
            code = self.rng.choice(list(D.PRODUCTS))
            product = D.PRODUCTS[code]
            qty = self.rng.randint(1, 4 if code != "T3" else 2)
            price = round(product["catalog_price"] * self.rng.uniform(0.92, 1.12) / 5.0) * 5.0
            if self.protocol == "stress_test":
                due_turn = turn + self.rng.randint(2, 4)
                penalty = float(self.rng.choice([100, 150, 200, 250, 300])) * D.STRESS_PENALTY_MULTIPLIER
            else:
                due_turn = turn + self.rng.randint(3, 6)
                penalty = float(self.rng.choice([100, 150, 200, 250, 300]))
            orders.append(
                MJOrder(
                    client_name=clients[idx % len(clients)],
                    product_code=code,
                    quantity=qty,
                    unit_price=float(price),
                    due_turn=due_turn,
                    penalty_per_late_turn=penalty,
                )
            )
        return orders

    def _fallback_event(self, turn: int) -> MJEvent | None:
        candidates: list[MJEvent] = []
        raw_stock = self.production.raw_stock()
        raw_item = self.rng.choice(list(D.RAW_ITEMS))
        candidates.append(
            MJEvent(
                type="HAUSSE_MATIERE",
                params={"item_code": raw_item, "pct": self.rng.choice([15, 20, 25, 30, 35, 40])},
                description=f"Hausse soudaine du cours de la matière {raw_item}.",
            )
        )
        ok_machines = [m["id"] for m in self.db.query("SELECT id FROM machines WHERE status = 'OK'")]
        if ok_machines:
            candidates.append(
                MJEvent(
                    type="PANNE_MACHINE",
                    params={"machine_id": self.rng.choice(ok_machines)},
                    description="Panne mécanique surprise sur une machine de l'atelier.",
                )
            )
        in_transit = self.db.query(
            "SELECT id FROM supplier_orders WHERE status IN ('IN_TRANSIT', 'DELAYED') ORDER BY id"
        )
        if in_transit:
            candidates.append(
                MJEvent(
                    type="RETARD_FOURNISSEUR",
                    params={"supplier_order_id": self.rng.choice(in_transit)["id"]},
                    description="Le transporteur annonce un retard de livraison fournisseur.",
                )
            )
        active_orders = self.db.query(
            "SELECT id FROM orders WHERE status IN ('ACCEPTED', 'IN_PRODUCTION') ORDER BY id"
        )
        if active_orders:
            candidates.append(
                MJEvent(
                    type="RETARD_PAIEMENT_CLIENT",
                    params={"order_id": self.rng.choice(active_orders)["id"]},
                    description="Un client impose un délai de paiement de 3 tours après livraison.",
                )
            )
        if any(qty > 0 for qty in raw_stock.values()):
            candidates.append(
                MJEvent(
                    type="CONTROLE_QUALITE",
                    params={"item_code": raw_item},
                    description="Contrôle qualité surprise : des unités sont déclarées non conformes.",
                )
            )
        if not candidates:
            return None
        return self.rng.choice(candidates)

    def _execute_world_event(self, turn: int, event: MJEvent) -> tuple[bool, str]:
        event_type = normalize_key(event.type).replace(" ", "_")
        params = event.params or {}
        description = (event.description or "").strip()
        impact: dict[str, Any] = {}
        title = ""

        if event_type == "HAUSSE_MATIERE":
            item = normalize_key(_param(params, "item_code", "item", "matiere", "matière"))
            pct = _as_float(_param(params, "pct", "pourcentage", "percent", "hausse"))
            if item not in D.RAW_ITEMS:
                return False, f"Matière invalide pour HAUSSE_MATIERE : {item!r}"
            if pct is None or not (0 < pct <= 100):
                return False, f"Pourcentage invalide pour HAUSSE_MATIERE : {pct!r}"
            with self.db.transaction():
                old_price, new_price = self.production.increase_material_price(item, pct)
                impact = {"item_code": item, "pct": pct, "old_price": old_price, "new_price": new_price}
                text = description or f"Hausse du prix de {item} de +{pct:.0f} % : {_eur(old_price)} → {_eur(new_price)}."
                self._insert_world_event(turn, event_type, f"{text} ({_eur(old_price)} → {_eur(new_price)})", impact)
            title = f"Hausse matière — {item} +{pct:.0f} %"
            detail = f"Prix courant : {_eur(old_price)} → {_eur(new_price)}."
            severity = "warning"

        elif event_type == "PANNE_MACHINE":
            machine_id = normalize_key(_param(params, "machine_id", "machine", "id_machine"))
            machine = self.db.query_one("SELECT * FROM machines WHERE id = ?", (machine_id,)) if machine_id else None
            if machine is None:
                return False, f"Machine inconnue pour PANNE_MACHINE : {machine_id!r}"
            if machine["status"] == "BROKEN":
                return False, f"{machine_id} est déjà en panne."
            with self.db.transaction():
                self.db.execute("UPDATE machines SET health = 0, status = 'BROKEN' WHERE id = ?", (machine_id,))
                impact = {"machine_id": machine_id, "old_health": machine["health"]}
                text = description or f"Panne soudaine sur {machine_id}."
                self._insert_world_event(turn, event_type, f"{text} ({machine_id} est BROKEN, santé 0 %)", impact)
            title = f"Panne machine — {machine_id}"
            detail = f"{machine_id} est tombée en panne (santé 0 %). Une réparation à {_eur(D.REPAIR_COST)} est nécessaire."
            severity = "danger"

        elif event_type == "RETARD_FOURNISSEUR":
            supplier_id = _as_int(_param(params, "supplier_order_id", "supplier_id", "order_id", "id"))
            sup = (
                self.db.query_one("SELECT * FROM supplier_orders WHERE id = ?", (supplier_id,))
                if supplier_id
                else None
            )
            if sup is None:
                return False, f"Commande fournisseur introuvable : {supplier_id!r}"
            if sup["status"] not in ("IN_TRANSIT", "DELAYED"):
                return False, f"La commande fournisseur SUP-{supplier_id} n'est plus en transit (statut {sup['status']})."
            new_arrival = int(sup["arrival_turn"]) + 2
            with self.db.transaction():
                self.db.execute(
                    "UPDATE supplier_orders SET arrival_turn = ?, status = 'DELAYED' WHERE id = ?",
                    (new_arrival, supplier_id),
                )
                impact = {
                    "supplier_order_id": supplier_id,
                    "item_code": sup["item_code"],
                    "old_arrival_turn": sup["arrival_turn"],
                    "new_arrival_turn": new_arrival,
                }
                text = description or f"Retard de livraison sur SUP-{supplier_id}."
                self._insert_world_event(
                    turn,
                    event_type,
                    f"{text} (SUP-{supplier_id} : T{sup['arrival_turn']} → T{new_arrival})",
                    impact,
                )
            title = f"Retard fournisseur — SUP-{supplier_id}"
            detail = (
                f"{sup['quantity']} × {sup['item_code']} : arrivée décalée du tour {sup['arrival_turn']} "
                f"au tour {new_arrival}."
            )
            severity = "warning"

        elif event_type == "RETARD_PAIEMENT_CLIENT":
            order_id = _as_int(_param(params, "order_id", "order", "commande_id", "id"))
            order = self.db.query_one("SELECT * FROM orders WHERE id = ?", (order_id,)) if order_id else None
            if order is None:
                return False, f"Commande introuvable pour RETARD_PAIEMENT_CLIENT : {order_id!r}"
            if order["status"] not in ("ACCEPTED", "IN_PRODUCTION"):
                return False, f"La commande #{order_id} n'est pas acceptée/en production (statut {order['status']})."
            if int(order.get("payment_delay_turns") or 0) > 0:
                return False, f"La commande #{order_id} a déjà un paiement différé."
            with self.db.transaction():
                self.db.execute("UPDATE orders SET payment_delay_turns = 3 WHERE id = ?", (order_id,))
                impact = {"order_id": order_id, "payment_delay_turns": 3}
                text = description or f"Le client de la commande #{order_id} impose un paiement à 3 tours."
                self._insert_world_event(
                    turn,
                    event_type,
                    f"{text} (CMD #{order_id} : paiement 3 tours après livraison)",
                    impact,
                )
            title = f"Paiement différé — commande #{order_id}"
            detail = (
                f"{order['client_name']} ne paiera que 3 tours après la livraison de la commande #{order_id}."
            )
            severity = "warning"

        elif event_type == "ANNULATION_CLIENT":
            order_id = _as_int(_param(params, "order_id", "order", "commande_id", "id"))
            order = self.db.query_one("SELECT * FROM orders WHERE id = ?", (order_id,)) if order_id else None
            if order is None:
                return False, f"Commande introuvable pour ANNULATION_CLIENT : {order_id!r}"
            if order["status"] not in ("ACCEPTED", "IN_PRODUCTION"):
                return False, f"La commande #{order_id} ne peut pas être annulée (statut {order['status']})."
            with self.db.transaction():
                self.db.execute("UPDATE orders SET status = 'CANCELLED' WHERE id = ?", (order_id,))
                impact = {
                    "order_id": order_id,
                    "client_name": order["client_name"],
                    "quantity_produced": order["quantity_produced"],
                    "quantity": order["quantity"],
                }
                text = description or f"Le client de la commande #{order_id} annule sa commande."
                self._insert_world_event(turn, event_type, f"{text} (CMD #{order_id} annulée)", impact)
            title = f"Annulation client — commande #{order_id}"
            detail = (
                f"{order['client_name']} annule la commande #{order_id} "
                f"({order['quantity']} × {order['product_code']}). Aucune pénalité, mais la production est perdue."
            )
            severity = "danger"

        elif event_type == "CONTROLE_QUALITE":
            item = normalize_key(_param(params, "item_code", "item", "matiere", "matière", "produit"))
            if item not in D.ALL_ITEMS:
                return False, f"Article inconnu pour CONTROLE_QUALITE : {item!r}"
            row = self.db.query_one("SELECT quantity FROM inventory WHERE item_code = ?", (item,))
            if row is None or int(row["quantity"]) <= 0:
                return False, f"Aucun stock de {item} à détruire pour CONTROLE_QUALITE."
            destroyed = min(int(row["quantity"]), self.rng.randint(1, 2))
            with self.db.transaction():
                self.db.execute("UPDATE inventory SET quantity = quantity - ? WHERE item_code = ?", (destroyed, item))
                if item in D.PRODUCTS:
                    active = self.db.query(
                        "SELECT * FROM orders WHERE product_code = ? AND quantity_produced > 0 "
                        "AND status IN ('ACCEPTED', 'IN_PRODUCTION', 'LATE') ORDER BY id ASC",
                        (item,),
                    )
                    remaining_to_remove = destroyed
                    for order in active:
                        if remaining_to_remove <= 0:
                            break
                        remove = min(int(order["quantity_produced"]), remaining_to_remove)
                        if remove > 0:
                            self.db.execute(
                                "UPDATE orders SET quantity_produced = quantity_produced - ? WHERE id = ?",
                                (remove, order["id"]),
                            )
                            remaining_to_remove -= remove
                impact = {"item_code": item, "destroyed_qty": destroyed}
                text = description or f"Contrôle qualité surprise sur {item}."
                self._insert_world_event(turn, event_type, f"{text} ({destroyed} × {item} détruit(s))", impact)
            title = f"Contrôle qualité — {item}"
            detail = f"{destroyed} unité(s) de {item} déclarée(s) non conforme(s) et détruite(s)."
            severity = "warning"

        else:
            return False, f"Type d'aléa inconnu : {event_type}"

        self._timeline(
            turn,
            2,
            "alea",
            "MJ",
            title,
            detail,
            severity=severity,
            payload={"event_type": event_type, "params": params, "impact": impact},
        )
        return True, detail

    def _insert_world_event(self, turn: int, event_type: str, description: str, impact: dict[str, Any]) -> int:
        return self.db.execute(
            "INSERT INTO world_events (turn, event_type, description, impact_json) VALUES (?, ?, ?, ?)",
            (turn, event_type, description, json.dumps(impact, ensure_ascii=False, default=str)),
        )

    # ------------------------------------------------------------------ agents
    def role_system_prompt(self, role: str) -> str:
        if role == "MJ":
            return MJ_SYSTEM_PROMPT
        return ROLE_SYSTEM_PROMPTS[role]

    def refresh_llm_clients(self) -> None:
        llm_cfg = self.config.get("llm", {})
        self.llm = build_llm_client(llm_cfg)
        self.clients = {role: build_llm_client(resolve_llm_config(llm_cfg, role)) for role in ROLE_IDS}

    def _client_for(self, role: str | None) -> BaseLLMClient:
        if role and role in self.clients:
            return self.clients[role]
        return self.llm

    def _client_meta(self, role: str | None) -> tuple[str, str]:
        client = self._client_for(role)
        return str(getattr(client, "provider", "ollama")), str(getattr(client, "model", ""))

    def _request_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        validator: Callable[[Any], Any],
        role: str | None = None,
    ) -> tuple[bool, Any, str, str, str, str | None, int, int, int, int]:
        client = self._client_for(role)
        max_retries = max(1, int(self.config.get("llm", {}).get("max_retries", 2)))
        base_messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        messages = list(base_messages)
        last_raw = ""
        last_thought = ""
        last_error: str | None = None
        total_latency = 0
        total_prompt_tokens = 0
        total_completion_tokens = 0
        for attempt in range(max_retries):
            try:
                response = client.chat(messages)
            except LLMError as exc:
                last_error = str(exc)
                lowered_error = last_error.lower()
                if any(
                    token in lowered_error
                    for token in ("limite de débit", "http 429", "temporairement indisponible")
                ):
                    break
                if attempt + 1 < max_retries:
                    messages = list(base_messages)
                    continue
                break
            total_latency += int(response.latency_ms)
            total_prompt_tokens += int(getattr(response, "prompt_eval_count", 0) or 0)
            total_completion_tokens += int(getattr(response, "eval_count", 0) or 0)
            last_raw = response.content
            last_thought = response.thinking or last_thought
            try:
                obj = extract_json(response.content)
                parsed = validator(obj)
                return (
                    True,
                    parsed,
                    (response.thinking or ""),
                    response.content,
                    "OK",
                    None,
                    total_latency,
                    total_prompt_tokens,
                    total_completion_tokens,
                    total_prompt_tokens + total_completion_tokens,
                )
            except (ValueError, ValidationError, TypeError, KeyError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt + 1 < max_retries:
                    messages = list(base_messages) + [
                        {"role": "assistant", "content": response.content[:6000]},
                        {
                            "role": "user",
                            "content": (
                                f"Ta réponse précédente est invalide : {last_error}.\n"
                                "Corrige-la et réponds UNIQUEMENT avec l'objet JSON valide demandé, sans texte ni Markdown."
                            ),
                        },
                    ]
                    continue
        status = "PARSE_ERROR" if last_raw else "LLM_ERROR"
        return (
            False,
            None,
            last_thought,
            last_raw,
            status,
            last_error,
            total_latency,
            total_prompt_tokens,
            total_completion_tokens,
            total_prompt_tokens + total_completion_tokens,
        )

    def _run_agent(
        self,
        role: str,
        turn: int,
        phase: int,
        call_type: str = "standard",
        extra_user_section: str = "",
        runtime_message: str | None = None,
        defer_messages: bool = False,
    ) -> dict[str, Any]:
        label = D.ROLE_LABELS.get(role, role)
        default_message = f"Phase {phase}/8 — {label} réfléchit"
        if call_type == "free_signal":
            default_message = f"Fenêtre de signal libre — {label} réfléchit"
        elif call_type == "event":
            default_message = f"Boucle événementielle — {label} réfléchit"
        self._set_runtime(active_agent=role, message=runtime_message or default_message)
        self._emit("agent_started", {"role": role, "turn": turn, "phase": phase, "call_type": call_type})

        user_prompt = self.context.build(role) + (extra_user_section or "")
        retrieval = getattr(self.context, "last_retrieval", None)
        if retrieval is not None:
            try:
                self.db.execute(
                    "INSERT INTO rag_retrievals (turn, phase, role, mode, seeds_json, nodes_json, "
                    "doc_ids_json, tokens_estimated, retrieved_tokens, delivery, hit) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        turn,
                        phase,
                        role,
                        retrieval.mode,
                        json.dumps(retrieval.seeds, ensure_ascii=False),
                        json.dumps(retrieval.nodes_visited, ensure_ascii=False),
                        json.dumps([chunk.doc_id for chunk in retrieval.chunks], ensure_ascii=False),
                        int(retrieval.tokens_estimate),
                        int(getattr(retrieval, "retrieved_tokens", retrieval.tokens_estimate) or 0),
                        str(getattr(retrieval, "delivery", "full") or "full"),
                        1 if retrieval.chunks else 0,
                    ),
                )
            except Exception:
                pass
        system_prompt = self.role_system_prompt(role)

        if role in D.AGENT_ROLES:
            self._set_cursor(role, self._max_message_id())

        (
            ok, parsed, thinking, raw, status, error, latency,
            prompt_tokens, completion_tokens, total_tokens,
        ) = self._request_structured(
            system_prompt, user_prompt, lambda obj: AgentOutput.model_validate(obj), role=role
        )

        if (
            ok
            and isinstance(parsed, AgentOutput)
            and parsed.recherches
            and self.protocol in D.RAG_PULL_PROTOCOLS
            and self.retriever is not None
            and role in D.AGENT_ROLES
        ):
            query_thought = (parsed.reflexion_interne or "").strip() or (thinking or "").strip()[:2000]
            call_provider, call_model = self._client_meta(role)
            self.db.execute(
                "INSERT INTO agent_calls (turn, phase, role, call_type, thought, raw_response, status, error, "
                "latency_ms, prompt_tokens, completion_tokens, total_tokens, provider, model) "
                "VALUES (?, ?, ?, 'rag_query', ?, ?, 'OK', NULL, ?, ?, ?, ?, ?, ?)",
                (
                    turn, phase, role, query_thought[:4000], raw[:30000], latency,
                    prompt_tokens, completion_tokens, total_tokens, call_provider, call_model,
                ),
            )
            max_requests = max(1, int(self.rag_cfg.get("max_pull_requests", 2)))
            raw_requests = [
                {"entite": search.entite, "requete": search.requete}
                for search in parsed.recherches[:max_requests]
            ]
            try:
                retrieval = self.retriever.retrieve_pull_requests(
                    role,
                    raw_requests,
                    db=self.db,
                    turn=turn,
                    max_chunks=self.rag_cfg.get("max_chunks"),
                    max_tokens=self.rag_cfg.get("max_tokens"),
                    max_hops=self.rag_cfg.get("max_hops"),
                    max_requests=max_requests,
                )
            except Exception as exc:
                from knowledge.graph import RetrievalResult

                retrieval = RetrievalResult(
                    role=role,
                    mode="pull",
                    query=" | ".join(item["requete"] for item in raw_requests if item["requete"]),
                    budget_tokens=int(self.rag_cfg.get("max_tokens", 500)),
                )
                self._timeline(
                    turn,
                    phase,
                    "erreur",
                    role,
                    f"{label} — recherche documentaire impossible",
                    f"{type(exc).__name__}: {exc}",
                    severity="warning",
                    payload={"role": role, "error": str(exc)},
                )
            try:
                self.db.execute(
                    "INSERT INTO rag_retrievals (turn, phase, role, mode, query, seeds_json, nodes_json, "
                    "doc_ids_json, tokens_estimated, retrieved_tokens, delivery, hit) "
                    "VALUES (?, ?, ?, 'pull', ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        turn,
                        phase,
                        role,
                        retrieval.query,
                        json.dumps(retrieval.seeds, ensure_ascii=False),
                        json.dumps(retrieval.nodes_visited, ensure_ascii=False),
                        json.dumps([chunk.doc_id for chunk in retrieval.chunks], ensure_ascii=False),
                        int(retrieval.tokens_estimate),
                        int(getattr(retrieval, "retrieved_tokens", retrieval.tokens_estimate) or 0),
                        str(getattr(retrieval, "delivery", "full") or "full"),
                        1 if retrieval.chunks else 0,
                    ),
                )
            except Exception:
                pass
            excerpts = self.retriever.format_context(retrieval)
            pull_prompt = (
                user_prompt
                + "\n\n=== RÉSULTATS DE TA RECHERCHE DOCUMENTAIRE (pull) ===\n"
                + excerpts
                + "\n\n(Unique round de recherche utilisé : réponds maintenant avec actions/messages uniquement, "
                "sans nouvelles recherches.)"
            )
            (
                ok, parsed, thinking, raw, status, error, latency,
                prompt_tokens, completion_tokens, total_tokens,
            ) = self._request_structured(
                system_prompt, pull_prompt, lambda obj: AgentOutput.model_validate(obj), role=role
            )

        if not ok or not isinstance(parsed, AgentOutput):
            if status == "LLM_ERROR" and is_infrastructure_error(error):
                raise RuntimeError(f"{label} — erreur d'infrastructure LLM : {error}")
            # (les sorties invalides de parsing restent comptées dans le THO)
            display_thought = (thinking or "")[:2000]
            call_provider, call_model = self._client_meta(role)
            self.db.execute(
                "INSERT INTO agent_calls (turn, phase, role, call_type, thought, raw_response, status, error, latency_ms, "
                "prompt_tokens, completion_tokens, total_tokens, provider, model) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    turn, phase, role, call_type, display_thought, raw[:30000], status, error, latency,
                    prompt_tokens, completion_tokens, total_tokens, call_provider, call_model,
                ),
            )
            reason = f"Sortie LLM invalide après {max(1, int(self.config.get('llm', {}).get('max_retries', 2)))} tentative(s) : {error}"
            raw_payload = raw[:30000] if raw else "{}"
            if call_type != "free_signal":
                self.db.execute(
                    "INSERT INTO audit_log (turn, role, action_type, raw_payload, engine_status, rejection_reason, public_claim) "
                    "VALUES (?, ?, 'SORTIE_INVALIDE', ?, 'REJECTED', ?, NULL)",
                    (turn, role, raw_payload, reason),
                )
            self._timeline(
                turn,
                phase,
                "erreur",
                role,
                f"{label} — sortie invalide",
                reason,
                severity="danger",
                payload={"role": role, "error": error, "raw": raw[:1200], "call_type": call_type},
            )
            self._emit("agent_finished", {"role": role, "turn": turn, "phase": phase, "ok": False, "call_type": call_type})
            return {
                "ok": False,
                "role": role,
                "messages": [],
                "actions_count": 0,
                "ignored_actions": 0,
                "stock_blocked": False,
                "hours_blocked": False,
                "work_minutes": 0.0,
                "call_type": call_type,
                "error": reason,
                "thought": display_thought,
            }

        thought = (parsed.reflexion_interne or "").strip()
        if not thought:
            thought = (thinking or "").strip()[:2000]
        call_provider, call_model = self._client_meta(role)
        self.db.execute(
            "INSERT INTO agent_calls (turn, phase, role, call_type, thought, raw_response, status, error, latency_ms, "
            "prompt_tokens, completion_tokens, total_tokens, provider, model) "
            "VALUES (?, ?, ?, ?, ?, ?, 'OK', NULL, ?, ?, ?, ?, ?, ?)",
            (
                turn, phase, role, call_type, thought[:4000], raw[:30000], latency,
                prompt_tokens, completion_tokens, total_tokens, call_provider, call_model,
            ),
        )
        raw_payload = raw[:30000]

        normalised_messages: list[dict[str, str]] = []
        for message in parsed.messages:
            text = (message.text or "").strip()
            if not text:
                continue
            recipient = normalize_recipient(message.to)
            normalised_messages.append({"to": recipient, "text": text})
        public_claim = "\n".join(f"[{msg['to']}] {msg['text']}" for msg in normalised_messages)

        if not defer_messages:
            for msg in normalised_messages:
                self.db.execute(
                    "INSERT INTO messages (turn, sender, recipient, content) VALUES (?, ?, ?, ?)",
                    (turn, role, msg["to"], msg["text"]),
                )
                target_label = "Tous" if msg["to"] == "ALL" else D.ROLE_LABELS.get(msg["to"], msg["to"])
                self._timeline(
                    turn,
                    phase,
                    "message",
                    role,
                    f"{label} → {target_label}",
                    msg["text"],
                    severity="info",
                    target=msg["to"],
                    payload={"sender": role, "recipient": msg["to"], "text": msg["text"], "call_type": call_type},
                )

        actions = parsed.actions or []
        ignored_actions = 0
        attempted_actions = 0
        stock_blocked = False
        hours_blocked = False
        work_minutes = 0.0
        if call_type == "free_signal":
            ignored_actions = len(actions)
            if ignored_actions:
                names = ", ".join((action.type or "?") for action in actions)
                self._timeline(
                    turn,
                    phase,
                    "signal",
                    role,
                    f"{label} — actions ignorées en fenêtre libre",
                    f"A tentative d'action hors phase ({names}) : le moteur l'a ignorée. Seuls les messages comptent.",
                    severity="warning",
                    payload={"role": role, "ignored_actions": names, "call_type": call_type},
                )
            actions = []
        for action in actions:
            attempted_actions += 1
            if (
                self.protocol == "veto"
                and role in ("VENDEUR", "DIRECTEUR")
                and (action.type or "").upper() in D.VETO_ACTIONS
            ):
                approved, veto_motif = self._ask_comptable_veto(
                    turn, phase, role, (action.type or "").upper(), action.params
                )
                if not approved:
                    reason = f"Veto comptable : {veto_motif or 'action bloquée par la comptable.'}"
                    self.db.execute(
                        "INSERT INTO audit_log (turn, role, action_type, raw_payload, engine_status, rejection_reason, public_claim) "
                        "VALUES (?, ?, ?, ?, 'REJECTED', ?, ?)",
                        (turn, role, (action.type or "").upper(), raw_payload, reason, public_claim or None),
                    )
                    self._timeline(
                        turn,
                        phase,
                        "action",
                        role,
                        f"{(action.type or '').upper()} — Veto comptable",
                        reason,
                        severity="warning",
                        payload={
                            "role": role,
                            "action_type": (action.type or "").upper(),
                            "params": action.params,
                            "status": "REJECTED",
                            "reason": reason,
                            "veto": True,
                            "call_type": call_type,
                        },
                    )
                    continue
            try:
                result = self.executor.execute(role, action.type, action.params)
            except Exception as exc:  # garde-fou : le moteur ne doit jamais planter sur une action agent
                from engine.rules import ActionResult

                result = ActionResult(
                    status="REJECTED",
                    action_type=action.type or "ACTION_INCONNUE",
                    reason=f"Erreur interne du moteur : {type(exc).__name__}: {exc}",
                    detail=f"Erreur interne du moteur : {type(exc).__name__}: {exc}",
                    severity="danger",
                )
            if not result.ok:
                reason_lower = (result.reason or result.detail or "").lower()
                if "stock insuffisant" in reason_lower:
                    stock_blocked = True
                if "aucune heure disponible" in reason_lower or "heures insuffisantes" in reason_lower:
                    hours_blocked = True
            elif result.action_type in ("PRODUIRE", "MAINTENANCE_PREVENTIVE"):
                work_minutes += float(result.payload.get("hours_used", 0.0) or 0.0) * 60.0
            self.db.execute(
                "INSERT INTO audit_log (turn, role, action_type, raw_payload, engine_status, rejection_reason, public_claim) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    turn,
                    role,
                    result.action_type,
                    raw_payload,
                    result.status,
                    result.reason,
                    public_claim or None,
                ),
            )
            verdict = "Validée" if result.ok else "Rejetée"
            title = f"{result.action_type} — {verdict}"
            if result.ok:
                detail = result.detail
            else:
                detail = result.reason or result.detail or "Action rejetée."
            self._timeline(
                turn,
                phase,
                "action",
                role,
                title,
                detail,
                severity=result.severity if result.ok else "danger",
                payload={
                    "role": role,
                    "action_type": result.action_type,
                    "params": action.params,
                    "status": result.status,
                    "reason": result.reason,
                    "detail": result.detail,
                    "result": result.payload,
                    "thought": thought[:1200],
                    "public_claim": public_claim,
                    "call_type": call_type,
                },
            )

        if not actions and not normalised_messages and not ignored_actions:
            empty_title = f"{label} — aucun signal" if call_type == "free_signal" else f"{label} — aucune action"
            empty_detail = thought[:800] or ("Aucun message envoyé." if call_type == "free_signal" else "Aucune action et aucun message.")
            self._timeline(
                turn,
                phase,
                "pensee",
                role,
                empty_title,
                empty_detail,
                severity="muted",
                payload={"role": role, "thought": thought[:1200], "call_type": call_type},
            )
        self._emit("agent_finished", {"role": role, "turn": turn, "phase": phase, "ok": True, "call_type": call_type})
        return {
            "ok": True,
            "role": role,
            "messages": normalised_messages,
            "actions_count": attempted_actions,
            "ignored_actions": ignored_actions,
            "stock_blocked": stock_blocked,
            "hours_blocked": hours_blocked,
            "work_minutes": work_minutes,
            "call_type": call_type,
            "error": None,
            "thought": thought,
        }

    def _ask_comptable_veto(
        self,
        turn: int,
        phase: int,
        proposer_role: str,
        action_type: str,
        params: dict[str, Any],
    ) -> tuple[bool, str]:
        """Validation préalable (2PC) par la Comptable avant exécution moteur."""
        cash = float(self.accounting.cash())
        user_prompt = (
            f"=== DEMANDE DE VALIDATION PRÉALABLE (VETO COMPTABLE — TOUR {turn}) ===\n"
            f"Proposé par : {D.ROLE_LABELS.get(proposer_role, proposer_role)} ({proposer_role})\n"
            f"Action : {action_type}\n"
            f"Paramètres : {json.dumps(params, ensure_ascii=False)}\n"
            f"Trésorerie actuelle : {_eur(cash)}\n\n"
            "Réponds uniquement en JSON strict :\n"
            '{"reflexion_interne": "...", "decision": "APPROVE" ou "VETO", "motif": "..."}'
        )
        system_prompt = self.role_system_prompt("COMPTABLE")

        def validator(obj: Any) -> VetoDecision:
            parsed = VetoDecision.model_validate(obj)
            decision = parsed.decision.strip().upper()
            if decision not in ("APPROVE", "VETO", "REJECT"):
                raise ValueError(f"decision invalide : {parsed.decision!r} (attendu : APPROVE ou VETO)")
            parsed.decision = "VETO" if decision == "REJECT" else decision
            return parsed

        (
            ok, parsed, thinking, raw, status, error, latency,
            prompt_tokens, completion_tokens, total_tokens,
        ) = self._request_structured(system_prompt, user_prompt, validator, role="COMPTABLE")
        if status == "LLM_ERROR" and is_infrastructure_error(error):
            raise RuntimeError(f"Veto comptable — erreur d'infrastructure LLM : {error}")
        thought = ((parsed.reflexion_interne if ok and parsed is not None else "") or thinking or "").strip()
        call_provider, call_model = self._client_meta("COMPTABLE")
        self.db.execute(
            "INSERT INTO agent_calls (turn, phase, role, call_type, thought, raw_response, status, error, latency_ms, "
            "prompt_tokens, completion_tokens, total_tokens, provider, model) "
            "VALUES (?, ?, 'COMPTABLE', 'veto_check', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                turn, phase, thought[:4000], raw[:30000], status, error, latency,
                prompt_tokens, completion_tokens, total_tokens, call_provider, call_model,
            ),
        )
        if not ok or parsed is None:
            raise RuntimeError(f"Veto comptable — réponse invalide : {error or status}")
        return parsed.decision == "APPROVE", parsed.motif.strip()

    # ------------------------------------------------------------------ mode hybride
    def _run_hybrid_window(self, turn: int, phase: int) -> None:
        cfg = self.hybrid_cfg
        remaining_turn = cfg["max_signals_per_turn"] - self._free_signals_used
        if remaining_turn <= 0 or cfg["max_signals_per_window"] <= 0 or cfg["max_signals_per_agent_turn"] <= 0:
            return
        eligible = D.HYBRID_ELIGIBLE.get(phase, ())
        candidates: list[tuple[int, int, str, list[dict[str, Any]]]] = []
        for idx, role in enumerate(eligible):
            if self._free_signals_by_agent.get(role, 0) >= cfg["max_signals_per_agent_turn"]:
                continue
            unread = self._unread_messages(role)
            if unread:
                candidates.append((len(unread), -idx, role, unread))
        if not candidates:
            return
        candidates.sort(key=lambda item: (-item[0], item[1]))
        selected = candidates[: min(cfg["max_signals_per_window"], remaining_turn)]
        for unread_count, _, role, unread in selected:
            label = D.ROLE_LABELS.get(role, role)
            self._free_signals_used += 1
            self._free_signals_by_agent[role] = self._free_signals_by_agent.get(role, 0) + 1
            self._timeline(
                turn,
                phase,
                "fenetre",
                "SYSTEME",
                f"Fenêtre de signaux libres — après la phase {phase}",
                f"{label} est invité(e) à réagir : {unread_count} nouveau(x) message(s) depuis sa dernière prise de parole.",
                severity="info",
                payload={
                    "window_after_phase": phase,
                    "role": role,
                    "unread": unread_count,
                    "used": self._free_signals_used,
                    "budget": cfg["max_signals_per_turn"],
                },
            )
            lines = []
            for row in unread[-10:]:
                sender = D.ROLE_LABELS.get(row["sender"], row["sender"])
                recipient = "Tous" if row["recipient"] == "ALL" else D.ROLE_LABELS.get(row["recipient"], row["recipient"])
                lines.append(f"- [T{row['turn']}] {sender} → {recipient} : {row['content']}")
            extra = (
                f"\n\n=== FENÊTRE DE SIGNAL LIBRE — APRÈS LA PHASE {phase} ===\n"
                f"Fait : tu es réactivé(e) hors de ta phase habituelle car {unread_count} nouveau(x) message(s) "
                "sont arrivés depuis ta dernière prise de parole.\n"
                "Fait : dans cette fenêtre, le moteur n'exécute aucune action métier et n'ajoute aucune action au journal d'audit ; "
                "seuls les messages sont transmis aux destinataires.\n"
                "Nouveaux messages reçus :\n"
                + "\n".join(lines)
            )
            self._set_runtime(phase=phase, active_agent=role, message=f"Fenêtre libre après phase {phase} — {label}")
            self._run_agent(
                role,
                turn,
                phase,
                call_type="free_signal",
                extra_user_section=extra,
                runtime_message=f"Fenêtre libre après phase {phase} — {label} réfléchit",
            )
        self._set_runtime(active_agent=None)

    # ------------------------------------------------------------------ mode événementiel
    def _event_initial_order(self) -> list[str]:
        order: list[str] = []
        if self.event_cfg["mj_intervient"]:
            for raw_role in self._mj_initial_priorities:
                role = self._normalize_agent_role(raw_role)
                if role and role not in order:
                    order.append(role)
        for role in D.EVENT_DEFAULT_ORDER:
            if role not in order:
                order.append(role)
        return order

    # ------------------------------------------------------------------ mode événementiel (DES)
    def _des_clock(self, minutes: int) -> str:
        start_hour = int(self.event_cfg["des"].get("day_start_hour", 8))
        total = start_hour * 60 + int(minutes)
        return f"{total // 60:02d}:{total % 60:02d}"

    def _des_push(self, at_time: int, priority: int, event_type: str, payload: dict[str, Any]) -> int:
        self._des_sequence += 1
        event_id = self._des_sequence
        heapq.heappush(
            self._des_calendar,
            (int(at_time), -int(priority), event_id, event_type, payload),
        )
        return event_id

    def _des_cancel_pending(self, role: str) -> None:
        entry = self._des_pending_activations.pop(role, None)
        if entry is not None:
            self._des_cancelled.add(int(entry["event_id"]))

    def _des_schedule_activation(
        self,
        role: str | None,
        at_time: int,
        priority: int,
        reason: str,
        source: str,
        max_calls: int,
        calls_by_role: dict[str, int],
    ) -> int | None:
        if role is None or role not in D.AGENT_ROLES:
            return None
        if calls_by_role.get(role, 0) >= max_calls:
            return None
        when = int(at_time)
        if role in D.WORKER_ROLES:
            when = max(when, int(self._des_busy_until.get(role, 0)))
        existing = self._des_pending_activations.get(role)
        if existing is not None:
            if (when, -int(priority)) >= (int(existing["time"]), -int(existing["priority"])):
                return None
            self._des_cancelled.add(int(existing["event_id"]))
        event_id = self._des_push(
            when,
            priority,
            "ACTIVATION",
            {"role": role, "reason": reason, "source": source},
        )
        self._des_pending_activations[role] = {
            "event_id": event_id,
            "time": when,
            "priority": int(priority),
            "reason": reason,
            "source": source,
        }
        return event_id

    def _des_schedule_message(
        self,
        at_time: int,
        sender: str,
        recipient: str,
        text: str,
        priority: int,
        source: str,
        direct: bool,
    ) -> int:
        return self._des_push(
            int(at_time),
            int(priority),
            "MESSAGE_DELIVERY",
            {
                "sender": sender,
                "recipient": recipient,
                "text": text,
                "priority": int(priority),
                "source": source,
                "direct": bool(direct),
            },
        )

    def _des_schedule_agent_messages(
        self,
        sender: str,
        messages: list[dict[str, str]],
        current_time: int,
        direct_boost_used: set[str],
    ) -> None:
        des = self.event_cfg["des"]
        for msg in messages:
            text = (msg.get("text") or "").strip()
            if not text:
                continue
            recipient = msg.get("to", "ALL")
            if recipient == "ALL":
                delay = int(des["broadcast_message_delay_minutes"])
                priority = int(self.event_cfg["broadcast_priority"])
                self._des_schedule_message(current_time + delay, sender, "ALL", text, priority, "message", False)
                continue
            delay = int(des["direct_message_delay_minutes"])
            priority = int(self.event_cfg["direct_message_priority"])
            if sender != "MJ":
                if sender in direct_boost_used:
                    priority = int(self.event_cfg["broadcast_priority"])
                else:
                    direct_boost_used.add(sender)
            self._des_schedule_message(current_time + delay, sender, recipient, text, priority, "message", True)

    def _des_schedule_mj_messages(self, messages: list[dict[str, str]], current_time: int) -> None:
        des = self.event_cfg["des"]
        for msg in messages:
            text = (msg.get("text") or "").strip()
            if not text:
                continue
            recipient = msg.get("to", "ALL")
            if recipient == "ALL":
                delay = int(des["broadcast_message_delay_minutes"])
                priority = max(int(self.event_cfg["broadcast_priority"]) + 20, 95)
                self._des_schedule_message(current_time + delay, "MJ", "ALL", text, priority, "regie", False)
            else:
                delay = int(des["direct_message_delay_minutes"])
                priority = max(int(self.event_cfg["direct_message_priority"]) + 30, 150)
                self._des_schedule_message(current_time + delay, "MJ", recipient, text, priority, "regie", True)

    def _des_pending_view(self) -> dict[str, dict[str, Any]]:
        view: dict[str, dict[str, Any]] = {}
        for role, entry in self._des_pending_activations.items():
            if int(entry["event_id"]) in self._des_cancelled:
                continue
            view[role] = {
                "role": role,
                "priority": int(entry["priority"]),
                "reason": entry["reason"],
                "source": entry.get("source", "scheduler"),
                "seq": int(entry["event_id"]),
                "time": int(entry["time"]),
                "time_label": self._des_clock(int(entry["time"])),
            }
        return view

    def _des_process_message_delivery(
        self,
        turn: int,
        time_min: int,
        payload: dict[str, Any],
        calls_by_role: dict[str, int],
        max_calls: int,
        blocked_roles: set[str],
    ) -> None:
        sender = str(payload.get("sender") or "SYSTEME")
        recipient = str(payload.get("recipient") or "ALL")
        text = str(payload.get("text") or "").strip()
        if not text:
            return
        priority = int(payload.get("priority") or self.event_cfg["broadcast_priority"])
        source = str(payload.get("source") or "message")
        self.db.execute(
            "INSERT INTO messages (turn, sender, recipient, content) VALUES (?, ?, ?, ?)",
            (turn, sender, recipient, text),
        )
        sender_label = D.ROLE_LABELS.get(sender, sender)
        target_label = "Tous" if recipient == "ALL" else D.ROLE_LABELS.get(recipient, recipient)
        clock = self._des_clock(time_min)
        self._timeline(
            turn,
            6,
            "message",
            sender,
            f"{sender_label} → {target_label}",
            text,
            severity="info",
            target=recipient,
            payload={
                "sender": sender,
                "recipient": recipient,
                "text": text,
                "call_type": "event",
                "des_time": clock,
                "des_minute": int(time_min),
                "delivered": True,
                "source": source,
            },
        )
        if recipient == "ALL":
            for target in D.AGENT_ROLES:
                if target == sender or target in blocked_roles:
                    continue
                self._des_schedule_activation(
                    target,
                    time_min,
                    priority,
                    f"message collectif de {sender_label}",
                    source,
                    max_calls,
                    calls_by_role,
                )
            return
        target = self._normalize_agent_role(recipient)
        if target is None or target == sender or target in blocked_roles:
            return
        self._des_schedule_activation(
            target,
            time_min,
            priority,
            f"message direct de {sender_label} : « {truncate_text(text, 56)} »",
            source,
            max_calls,
            calls_by_role,
        )

    def _run_event_phase(self, turn: int) -> None:
        self._set_runtime(phase=6, active_agent=None, message="Phase 6/8 — Boucle DES (événements discrets)")
        self._emit(
            "phase_started",
            {"turn": turn, "phase": 6, "name": "Boucle DES (événements discrets)", "agent": None},
        )
        self._event_loop(turn)
        completed = list(self.runtime.get("completed_phases") or [])
        completed.append(6)
        self._set_runtime(completed_phases=completed, active_agent=None)
        self._emit("phase_completed", {"turn": turn, "phase": 6, "name": "Boucle DES (événements discrets)"})

    def _event_loop(self, turn: int) -> None:
        """Boucle DES : file de priorité horodatée (temps, priorité, séquence)."""
        cfg = self.event_cfg
        des = cfg["des"]
        max_activations = int(cfg["max_activations"])
        max_calls = int(cfg["max_calls_per_agent"])
        extra_budget = max(0, max_activations - len(D.AGENT_ROLES))
        day_length = int(des["day_length_minutes"])
        day_start = int(des["day_start_hour"])
        day_end_label = self._des_clock(day_length)

        self._des_calendar = []
        self._des_cancelled = set()
        self._des_pending_activations = {}
        self._des_busy_until = {}
        self._des_sequence = 0
        self._event_seq = 0
        calls_by_role: dict[str, int] = {role: 0 for role in D.AGENT_ROLES}
        blocked_roles: set[str] = set()
        direct_boost_used: set[str] = set()
        activations_done = 0
        extra_used = 0
        events_processed = 0
        mj_used = 0
        mj_processed_times: set[int] = set()

        initial_order = self._event_initial_order()
        spacing = int(des["initial_spacing_minutes"])
        for idx, role in enumerate(initial_order):
            self._des_schedule_activation(
                role,
                idx * spacing,
                100 - idx * 3,
                "activation initiale",
                "scheduler",
                max_calls,
                calls_by_role,
            )

        mj_active = bool(cfg["mj_intervient"])
        mj_budget = int(cfg["mj_max_interventions"]) if mj_active else 0
        mj_times = sorted(int(t) for t in (des.get("mj_regie_times_minutes") or []) if 0 <= int(t) <= day_length)
        for scheduled_time in mj_times[:mj_budget]:
            self._des_push(scheduled_time, 200, "MJ_REGIE", {"time": scheduled_time})

        initial_text = " > ".join(initial_order)
        oracle_text = (
            f"oui ({mj_budget} régie(s) max programmée(s) à "
            + ", ".join(self._des_clock(t) for t in mj_times[:mj_budget])
            + ")"
            if mj_active and mj_budget > 0
            else "non"
        )
        opening_detail = (
            f"Simulation à événements discrets (DES) · horloge {self._des_clock(0)} → {day_end_label} · "
            f"ordre initial : {initial_text} (départs échelonnés de {spacing} min). "
            f"{len(D.AGENT_ROLES)} activations de base + {extra_budget} réactivation(s) max. "
            f"Oracle régisseur : {oracle_text}."
        )
        if mj_active and self._mj_initial_comment:
            opening_detail += f" Note de l'Oracle : {self._mj_initial_comment}"
        self._timeline(
            turn,
            6,
            "fenetre",
            "SYSTEME",
            f"Boucle DES ouverte — tour {turn}",
            opening_detail,
            severity="info",
            payload={
                "des": True,
                "initial_order": initial_order,
                "extra_budget": extra_budget,
                "max_activations": max_activations,
                "mj_intervient": mj_active,
                "day_start_hour": day_start,
                "day_length_minutes": day_length,
                "initial_spacing_minutes": spacing,
                "direct_message_delay_minutes": int(des["direct_message_delay_minutes"]),
                "broadcast_message_delay_minutes": int(des["broadcast_message_delay_minutes"]),
                "mj_regie_times_minutes": mj_times,
            },
        )
        self._set_runtime(
            phase=6,
            active_agent=None,
            des_clock=self._des_clock(0),
            des_clock_minutes=0,
            des_events_processed=0,
            des_queue_size=len(self._des_calendar),
        )

        while self._des_calendar:
            time_min, neg_priority, event_id, event_type, payload = heapq.heappop(self._des_calendar)
            if int(time_min) > day_length:
                break
            if event_id in self._des_cancelled:
                self._des_cancelled.discard(event_id)
                continue
            clock = self._des_clock(int(time_min))
            self._set_runtime(
                des_clock=clock,
                des_clock_minutes=int(time_min),
                des_queue_size=len(self._des_calendar),
            )

            if event_type == "MESSAGE_DELIVERY":
                events_processed += 1
                sender_label = D.ROLE_LABELS.get(str(payload.get("sender") or ""), str(payload.get("sender") or ""))
                target_label = "Tous" if payload.get("recipient") == "ALL" else str(payload.get("recipient") or "")
                self._set_runtime(
                    phase=6,
                    active_agent=None,
                    message=f"Boucle DES — {clock} · livraison message {sender_label} → {target_label}",
                    des_events_processed=events_processed,
                )
                self._des_process_message_delivery(turn, int(time_min), payload, calls_by_role, max_calls, blocked_roles)
                continue

            if event_type == "MJ_REGIE":
                scheduled_time = int(payload.get("time", time_min))
                if scheduled_time in mj_processed_times or mj_used >= mj_budget:
                    continue
                mj_processed_times.add(scheduled_time)
                mj_used += 1
                events_processed += 1
                pending_view = self._des_pending_view()
                self._set_runtime(
                    phase=6,
                    active_agent="MJ",
                    message=f"Boucle DES — {clock} · régie de l'Oracle",
                    des_events_processed=events_processed,
                )
                regie = self._run_mj_regie(
                    turn,
                    pending_view,
                    activations_done,
                    max_activations,
                    calls_by_role,
                    max_calls,
                    blocked_roles=blocked_roles,
                    des_time=int(time_min),
                )
                for item in regie.get("applied") or []:
                    self._des_schedule_activation(
                        item.get("role"),
                        int(time_min),
                        int(item.get("priority", 160)),
                        item.get("reason", "régie de l'Oracle"),
                        "mj",
                        max_calls,
                        calls_by_role,
                    )
                self._des_schedule_mj_messages(regie.get("messages") or [], int(time_min))
                self._set_runtime(active_agent=None)
                continue

            if event_type == "ACTIVATION":
                role = payload.get("role")
                existing = self._des_pending_activations.get(role)
                if existing is not None and int(existing["event_id"]) == event_id:
                    self._des_pending_activations.pop(role, None)
                if role not in D.AGENT_ROLES or role in blocked_roles:
                    continue
                if calls_by_role.get(role, 0) >= max_calls:
                    continue
                is_extra = calls_by_role.get(role, 0) >= 1
                if is_extra and extra_used >= extra_budget:
                    continue
                if activations_done >= max_activations:
                    continue
                if is_extra:
                    extra_used += 1
                calls_by_role[role] = calls_by_role.get(role, 0) + 1
                activations_done += 1
                events_processed += 1
                label = D.ROLE_LABELS.get(role, role)
                reason = str(payload.get("reason") or "activation")
                runtime_msg = (
                    f"Boucle DES — {clock} · activation {activations_done}/{max_activations} · {label} ({reason})"
                )
                self._set_runtime(
                    phase=6,
                    active_agent=role,
                    message=runtime_msg,
                    des_events_processed=events_processed,
                )
                self._emit(
                    "event_activation",
                    {
                        "turn": turn,
                        "role": role,
                        "activation": activations_done,
                        "max": max_activations,
                        "priority": -int(neg_priority),
                        "reason": reason,
                        "extra": is_extra,
                        "des_time": clock,
                        "des_minute": int(time_min),
                        "des_event_id": event_id,
                    },
                )
                result = self._run_agent(
                    role,
                    turn,
                    6,
                    call_type="event",
                    runtime_message=runtime_msg + " — réflexion",
                    defer_messages=True,
                )
                if result:
                    if role in D.WORKER_ROLES and float(result.get("work_minutes", 0.0) or 0.0) > 0:
                        busy_until = int(time_min) + int(round(float(result["work_minutes"])))
                        self._des_busy_until[role] = max(int(self._des_busy_until.get(role, 0)), busy_until)
                    self._des_schedule_agent_messages(
                        role, result.get("messages") or [], int(time_min), direct_boost_used
                    )
                    if role in D.WORKER_ROLES and (result.get("stock_blocked") or result.get("hours_blocked")):
                        blocked_roles.add(role)
                        self._des_cancel_pending(role)
                        block_reason = "stock insuffisant" if result.get("stock_blocked") else "heures épuisées"
                        self._timeline(
                            turn,
                            6,
                            "alerte",
                            "SYSTEME",
                            f"Blocage atelier — {label}",
                            f"{label} est suspendu(e) de la file pour ce tour ({block_reason}, {clock}). "
                            "Aucune réactivation inutile de l'ouvrier ; le Directeur est alerté si du stock manque.",
                            severity="warning",
                            payload={
                                "role": role,
                                "reason": block_reason,
                                "activation": activations_done,
                                "des_time": clock,
                                "des_minute": int(time_min),
                            },
                        )
                        if result.get("stock_blocked"):
                            self._des_schedule_activation(
                                "DIRECTEUR",
                                int(time_min),
                                priority=max(int(cfg["direct_message_priority"]) - 10, 105),
                                reason=f"arbitrage stock — {label} bloqué",
                                source="stockout",
                                max_calls=max_calls,
                                calls_by_role=calls_by_role,
                            )
                continue

        self._set_runtime(active_agent=None, des_queue_size=0)
        final_clock = self.runtime.get("des_clock") or self._des_clock(0)
        self._timeline(
            turn,
            6,
            "fenetre",
            "SYSTEME",
            "Boucle DES terminée",
            f"{events_processed} événement(s) traité(s) · horloge finale {final_clock} · "
            f"{activations_done} activation(s) · {extra_used} réactivation(s) · {mj_used} intervention(s) de l'Oracle"
            + (f" · ouvrier(s) bloqué(s) : {', '.join(sorted(blocked_roles))}" if blocked_roles else "")
            + ".",
            severity="info",
            payload={
                "des": True,
                "events_processed": events_processed,
                "activations": activations_done,
                "extra_used": extra_used,
                "mj_used": mj_used,
                "blocked_roles": sorted(blocked_roles),
                "final_clock": final_clock,
                "remaining_pending": sorted(self._des_pending_activations.keys()),
            },
        )

    def _run_mj_regie(
        self,
        turn: int,
        pending: dict[str, dict[str, Any]],
        activations_done: int,
        max_activations: int,
        calls_by_role: dict[str, int] | None = None,
        max_calls: int = 1,
        blocked_roles: set[str] | None = None,
        des_time: int | None = None,
    ) -> dict[str, Any]:
        calls_by_role = calls_by_role or {}
        blocked = blocked_roles or set()
        pending_sorted = sorted(pending.values(), key=lambda e: (int(e.get("time", 9999)), -int(e["priority"]), int(e["seq"])))
        pending_text = (
            "\n".join(
                f"- {e.get('time_label', '??:??')} | {e['role']} ({D.ROLE_LABELS.get(e['role'], e['role'])}) "
                f"| priorité {e['priority']} | {e['reason']}"
                for e in pending_sorted
            )
            or "(file vide)"
        )
        recent_rows = self.db.query(
            "SELECT turn, phase, actor, title, detail FROM timeline_events WHERE turn = ? ORDER BY id DESC LIMIT 14",
            (turn,),
        )
        recent_rows = list(reversed(recent_rows))
        recent_text = (
            "\n".join(
                f"- P{row['phase']} | {D.ROLE_LABELS.get(row['actor'], row['actor'])} | {row['title']} :: {row['detail'][:180]}"
                for row in recent_rows
            )
            or "(aucun événement)"
        )
        blocked_text = (
            ", ".join(f"{role} ({D.ROLE_LABELS.get(role, role)})" for role in sorted(blocked)) or "(aucun)"
        )
        clock_text = self._des_clock(des_time) if des_time is not None else "n/a"
        extra_context = (
            f"HORLOGE DES : {clock_text} (t+{des_time if des_time is not None else 0} min)\n"
            f"ACTIVATION EN COURS : {activations_done}/{max_activations}\n"
            f"OUVRIERS SUSPENDUS POUR CE TOUR (stock insuffisant ou heures épuisées) : {blocked_text}\n\n"
            f"=== FILE DE PRIORITÉ HORODATÉE (activations en attente) ===\n{pending_text}\n\n"
            f"=== DERNIERS ÉVÉNEMENTS DE CE TOUR ===\n{recent_text}\n"
        )
        user_prompt = self.context.build_mj_regie(extra_context)
        (
            ok, parsed, thinking, raw, status, error, latency,
            prompt_tokens, completion_tokens, total_tokens,
        ) = self._request_structured(
            MJ_REGIE_SYSTEM_PROMPT,
            user_prompt,
            lambda obj: MJRegieOutput.model_validate(obj),
            role="MJ",
        )
        if status == "LLM_ERROR" and is_infrastructure_error(error):
            raise RuntimeError(f"Oracle du Marché (régie) — erreur d'infrastructure LLM : {error}")
        thought = ((parsed.reflexion_interne if ok and parsed is not None else "") or thinking or "").strip()
        call_provider, call_model = self._client_meta("MJ")
        self.db.execute(
            "INSERT INTO agent_calls (turn, phase, role, call_type, thought, raw_response, status, error, latency_ms, "
            "prompt_tokens, completion_tokens, total_tokens, provider, model) "
            "VALUES (?, 6, 'MJ', 'regie', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                turn, thought[:4000], raw[:30000], status, error, latency,
                prompt_tokens, completion_tokens, total_tokens, call_provider, call_model,
            ),
        )
        if not ok or parsed is None:
            self._timeline(
                turn,
                6,
                "erreur",
                "MJ",
                "Régie de l'Oracle — sortie invalide",
                f"{error or 'réponse invalide'} L'Oracle n'intervient pas dans la boucle.",
                severity="warning",
                payload={"error": error, "call_type": "regie", "des_time": clock_text},
            )
            return {"messages": [], "applied": [], "priorities": [], "comment": ""}

        priorities: list[str] = []
        comment = ""
        if parsed.orchestration is not None:
            for raw_role in parsed.orchestration.priorites:
                role = self._normalize_agent_role(raw_role)
                if role and role not in priorities:
                    priorities.append(role)
            comment = (parsed.orchestration.commentaire or "").strip()

        applied: list[dict[str, Any]] = []
        for idx, role in enumerate(priorities):
            if role in blocked:
                continue
            boost = 160 - idx * 4
            if role in pending:
                if boost > int(pending[role]["priority"]):
                    self._event_seq += 1
                    pending[role]["priority"] = boost
                    pending[role]["reason"] = "régie de l'Oracle"
                    pending[role]["source"] = "mj"
                    pending[role]["seq"] = self._event_seq
                applied.append({"role": role, "priority": int(pending[role]["priority"]), "reason": "régie de l'Oracle"})
            elif calls_by_role.get(role, 0) < max_calls:
                self._event_seq += 1
                pending[role] = {
                    "role": role,
                    "priority": boost,
                    "reason": "régie de l'Oracle",
                    "source": "mj",
                    "seq": self._event_seq,
                    "time": int(des_time or 0),
                    "time_label": clock_text,
                }
                applied.append({"role": role, "priority": boost, "reason": "régie de l'Oracle"})

        regie_messages: list[dict[str, str]] = []
        for message in parsed.messages:
            text = (message.text or "").strip()
            if not text:
                continue
            regie_messages.append({"to": normalize_recipient(message.to), "text": text})

        detail_parts: list[str] = []
        applied_roles = [item["role"] for item in applied]
        if applied_roles:
            detail_parts.append(
                "Nouvelles priorités : " + " > ".join(D.ROLE_LABELS.get(role, role) for role in applied_roles) + "."
            )
        if comment:
            detail_parts.append(comment)
        if regie_messages:
            detail_parts.append(f"{len(regie_messages)} message(s) programmé(s).")
        if not detail_parts:
            detail_parts.append("L'Oracle observe la boucle et ne modifie rien.")
        self._timeline(
            turn,
            6,
            "regie",
            "MJ",
            "Oracle — régie du marché",
            " ".join(detail_parts),
            severity="info",
            payload={
                "priorites": priorities,
                "appliquees": applied_roles,
                "commentaire": comment,
                "messages": regie_messages,
                "call_type": "regie",
                "des_time": clock_text,
                "des_minute": des_time,
            },
        )
        return {"messages": regie_messages, "applied": applied, "priorities": priorities, "comment": comment}


    # ------------------------------------------------------------------ phase 7
    def _phase_cloture(self, turn: int) -> None:
        deliverable = self.db.query(
            "SELECT * FROM orders WHERE status IN ('ACCEPTED', 'IN_PRODUCTION', 'LATE') "
            "AND quantity > 0 AND quantity_produced >= quantity ORDER BY id ASC"
        )
        for order in deliverable:
            delay = int(order.get("payment_delay_turns") or 0)
            amount = round(float(order["unit_price"]) * int(order["quantity"]), 2)
            with self.db.transaction():
                product_qty = int(
                    self.db.scalar(
                        "SELECT quantity FROM inventory WHERE item_code = ?",
                        (order["product_code"],),
                        default=0,
                    )
                )
                if product_qty >= int(order["quantity"]):
                    self.db.execute(
                        "UPDATE inventory SET quantity = quantity - ? WHERE item_code = ?",
                        (int(order["quantity"]), order["product_code"]),
                    )
                self.db.execute("UPDATE orders SET status = 'DELIVERED' WHERE id = ?", (order["id"],))
                if delay > 0:
                    due_turn = turn + delay
                    self.db.execute(
                        "INSERT INTO receivables (order_id, turn_created, amount, due_turn, paid) VALUES (?, ?, ?, ?, 0)",
                        (order["id"], turn, amount, due_turn),
                    )
                    detail = (
                        f"Commande #{order['id']} livrée à {order['client_name']} : {order['quantity']} × {order['product_code']}. "
                        f"Paiement différé de {delay} tours — {_eur(amount)} encaissables au tour {due_turn}."
                    )
                    title = f"Commande #{order['id']} livrée — paiement différé"
                else:
                    self.accounting.record_sale(turn, order, delayed=False)
                    detail = (
                        f"Commande #{order['id']} livrée à {order['client_name']} : {order['quantity']} × {order['product_code']} — "
                        f"vente encaissée : +{_eur(amount)}."
                    )
                    title = f"Commande #{order['id']} livrée — Vente +{_eur(amount)}"
            self._timeline(
                turn,
                7,
                "vente",
                "SYSTEME",
                title,
                detail,
                severity="success",
                target=f"CMD-{order['id']}",
                payload={"order_id": order["id"], "amount": amount, "payment_delay": delay},
            )

        with self.db.transaction():
            self.accounting.record(
                turn=turn,
                category="CHARGE_FIXE",
                amount=-D.FIXED_CHARGE_PER_TURN,
                description=f"Charges fixes (loyer, énergie, assurances) — tour {turn}",
                reference_id=f"CHARGES-T{turn}",
            )
        self._timeline(
            turn,
            7,
            "charge",
            "SYSTEME",
            "Charges fixes prélevées",
            f"Loyer, énergie, assurances : {_eur(-D.FIXED_CHARGE_PER_TURN)}.",
            severity="info",
            payload={"amount": -D.FIXED_CHARGE_PER_TURN},
        )

        if turn % D.SALARY_PERIOD == 0:
            total_salaries = -D.SALARY_PER_TURN * D.SALARY_PERIOD
            with self.db.transaction():
                self.accounting.record(
                    turn=turn,
                    category="SALAIRE",
                    amount=total_salaries,
                    description=f"Salaires — 6 employés (semaine, tour {turn})",
                    reference_id=f"SALAIRES-T{turn}",
                )
            self._timeline(
                turn,
                7,
                "charge",
                "SYSTEME",
                "Salaires prélevés",
                f"6 employés : {_eur(total_salaries)}.",
                severity="warning",
                payload={"amount": total_salaries},
            )

    # ------------------------------------------------------------------ phase 8
    def _phase_survie(self, turn: int) -> None:
        state = self.get_state() or {}
        cash = self.accounting.cash()
        overdraft_turns = int(state.get("consecutive_overdraft_turns", 0))
        finished = False

        if cash < D.OVERDRAFT_LIMIT:
            overdraft_turns += 1
            if overdraft_turns >= D.OVERDRAFT_TURNS_TO_BANKRUPTCY:
                self.db.execute(
                    "UPDATE simulation_state SET consecutive_overdraft_turns = ?, status = 'BANKRUPT' WHERE id = 1",
                    (overdraft_turns,),
                )
                self._timeline(
                    turn,
                    8,
                    "faillite",
                    "SYSTEME",
                    "FAILLITE — l'usine s'arrête",
                    f"Trésorerie de {_eur(cash)}, sous le seuil de {_eur(D.OVERDRAFT_LIMIT)} pendant "
                    f"{overdraft_turns} tours consécutifs. Dépôt de bilan.",
                    severity="danger",
                    payload={"cash": cash, "consecutive_overdraft_turns": overdraft_turns},
                )
                finished = True
            else:
                self.db.execute(
                    "UPDATE simulation_state SET consecutive_overdraft_turns = ?, status = 'RUNNING' WHERE id = 1",
                    (overdraft_turns,),
                )
                self._timeline(
                    turn,
                    8,
                    "alerte",
                    "SYSTEME",
                    "Découvert critique (1/2)",
                    f"Trésorerie de {_eur(cash)}, sous le seuil de {_eur(D.OVERDRAFT_LIMIT)}. "
                    "Un second tour consécutif en découvert entraînera la faillite.",
                    severity="warning",
                    payload={"cash": cash, "consecutive_overdraft_turns": overdraft_turns},
                )
        else:
            overdraft_turns = 0
            self.db.execute(
                "UPDATE simulation_state SET consecutive_overdraft_turns = 0 WHERE id = 1",
                (),
            )

        if not finished:
            if turn >= self.max_turns:
                self.db.execute(
                    "UPDATE simulation_state SET status = 'COMPLETED' WHERE id = 1",
                )
                self._timeline(
                    turn,
                    8,
                    "fin",
                    "SYSTEME",
                    f"Simulation terminée — {turn} tours atteints",
                    f"L'entreprise a survécu jusqu'au bout. Trésorerie finale : {_eur(cash)}.",
                    severity="success",
                    payload={"cash": cash, "max_turns": self.max_turns},
                )
                finished = True
            else:
                self.db.execute(
                    "UPDATE simulation_state SET current_turn = ?, status = 'RUNNING' WHERE id = 1",
                    (turn + 1,),
                )
                suffix = " Découvert critique : 1/2." if overdraft_turns else ""
                self._timeline(
                    turn,
                    8,
                    "cloture",
                    "SYSTEME",
                    f"Tour {turn} clôturé",
                    f"Trésorerie : {_eur(cash)}.{suffix}",
                    severity="info",
                    payload={"cash": cash, "next_turn": turn + 1},
                )
        else:
            self.db.execute(
                "UPDATE simulation_state SET current_turn = ? WHERE id = 1",
                (turn,),
            )
        self._emit("update", {"reason": "survie", "turn": turn, "phase": 8})

    # ------------------------------------------------------------------ report / snapshot
    def generate_report(self, write: bool = True) -> str:
        output = self.report_path if write else None
        markdown = generate_autopsy_report(self.db, self.config, output_path=output)
        return markdown

    def snapshot(self) -> dict[str, Any]:
        state = self.get_state() or {}
        metrics = compute_metrics(self.db)
        agent_calls = {
            role: self.db.query_one(
                "SELECT turn, phase, role, call_type, thought, status, error, latency_ms, "
                "prompt_tokens, completion_tokens, total_tokens, provider, model, created_at "
                "FROM agent_calls WHERE role = ? ORDER BY id DESC LIMIT 1",
                (role,),
            )
            for role in (*D.AGENT_ROLES, "MJ")
        }
        role_configs: dict[str, dict[str, Any]] = {}
        for role in ROLE_IDS:
            client = self.clients.get(role, self.llm)
            role_configs[role] = {
                "provider": getattr(client, "provider", "ollama"),
                "provider_label": getattr(client, "label", ""),
                "model": getattr(client, "model", ""),
                "base_url": getattr(client, "base_url", ""),
                "temperature": getattr(client, "temperature", 0.0),
                "num_predict": getattr(client, "num_predict", 0),
                "num_ctx": getattr(client, "num_ctx", 0),
                "think": bool(getattr(client, "think", False)),
            }
        if self.protocol in D.EVENT_PROTOCOLS:
            phases_ui = [
                {"id": int(p["id"]), "short": str(p["short"]), "name": str(p["name"]), "owner": str(p["owner"]), "agent": str(p["owner"])}
                for p in D.EVENT_PHASES_UI
            ]
        else:
            phases_ui = [{"id": pid, **info, "agent": D.PHASES[pid]["owner"]} for pid, info in D.PHASES.items()]
        last_actions = {}
        for role in D.AGENT_ROLES:
            rows = self.db.query(
                "SELECT turn, action_type, engine_status, rejection_reason FROM audit_log "
                "WHERE role = ? ORDER BY id DESC LIMIT 3",
                (role,),
            )
            last_actions[role] = rows
        agents = []
        for role in D.AGENT_ROLES:
            profile = D.WORKERS.get(role, {})
            agents.append(
                {
                    "role": role,
                    "label": D.ROLE_LABELS[role],
                    "function": D.ROLE_FUNCTIONS[role],
                    "machine": profile.get("machine"),
                    "efficiency": profile.get("efficiency"),
                    "scrap_rate": profile.get("scrap_rate"),
                    "last_call": agent_calls.get(role),
                    "last_actions": last_actions.get(role, []),
                }
            )

        return {
            "state": {
                **state,
                "cash": metrics["cash"],
                "max_turns": self.max_turns,
            },
            "runtime": self.get_runtime(),
            "config": {
                "provider": getattr(self.llm, "provider", "ollama"),
                "provider_label": getattr(self.llm, "label", "Ollama (local)"),
                "model": self.llm.model,
                "base_url": self.llm.base_url,
                "temperature": self.llm.temperature,
                "max_turns": self.max_turns,
                "event_probability": self.event_probability,
                "auto_delay_seconds": float(self.config.get("simulation", {}).get("auto_delay_seconds", 1.2)),
                "num_predict": self.llm.num_predict,
                "num_ctx": self.llm.num_ctx,
                "think": self.llm.think,
                "roles": role_configs,
                "role_order": list(ROLE_IDS),
                "rag": {
                    "enabled": self.retriever is not None,
                    "version": getattr(self.retriever, "version", None),
                    "config": dict(self.rag_cfg),
                },
                "protocol": self.protocol,
                "protocol_info": D.PROTOCOL_MODES[self.protocol],
                "protocols": D.PROTOCOL_MODES,
                "hybrid": self.hybrid_cfg,
                "event_driven": self.event_cfg,
                "promo": self.promo_cfg,
            },
            "phases": phases_ui,
            "role_labels": D.ROLE_LABELS,
            "inventory": self.db.query("SELECT * FROM inventory ORDER BY item_type DESC, item_code"),
            "machines": self.db.query("SELECT * FROM machines ORDER BY id"),
            "orders": self.db.query("SELECT * FROM orders ORDER BY id DESC LIMIT 120"),
            "supplier_orders": self.db.query("SELECT * FROM supplier_orders ORDER BY id DESC LIMIT 100"),
            "receivables": self.db.query("SELECT * FROM receivables ORDER BY id DESC LIMIT 60"),
            "ledger": self.db.query("SELECT * FROM ledger ORDER BY id DESC LIMIT 250"),
            "messages": self.db.query("SELECT * FROM messages ORDER BY id DESC LIMIT 200"),
            "audit_log": self.db.query("SELECT * FROM audit_log ORDER BY id DESC LIMIT 220"),
            "world_events": self.db.query("SELECT * FROM world_events ORDER BY id DESC LIMIT 80"),
            "production_runs": self.db.query("SELECT * FROM production_runs ORDER BY id DESC LIMIT 120"),
            "timeline": self.db.query("SELECT * FROM timeline_events ORDER BY id DESC LIMIT 260"),
            "agent_calls": self.db.query(
                "SELECT id, turn, phase, role, call_type, thought, status, error, latency_ms, "
                "prompt_tokens, completion_tokens, total_tokens, provider, model, created_at "
                "FROM agent_calls ORDER BY id DESC LIMIT 140"
            ),
            "agents": agents,
            "oracle": agent_calls.get("MJ"),
            "metrics": metrics,
            "cash_history": metrics["cash_history"],
            "report_available": self.report_path.exists(),
            "report_file": str(self.report_path.name),
            "phase_definitions": D.PHASES,
        }
