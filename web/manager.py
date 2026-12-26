from __future__ import annotations

import asyncio
import copy
import json
import threading
import time
from pathlib import Path
from typing import Any

import yaml

from agents.llm_client import build_llm_client
from agents.providers import (
    EFFORTS,
    EFFORT_NUM_PREDICT,
    ROLE_IDS,
    PROFILE_KEYS,
    get_provider,
    normalize_effort,
    normalize_provider,
    provider_list,
    resolve_llm_config,
    role_profile,
)
from agents.secrets_store import (
    delete_api_key,
    get_api_key,
    key_status,
    key_store_info,
    save_api_key,
)
from analytics.autopsy_report import generate_autopsy_report
from analytics.benchmark_report import (
    compute_benchmark_aggregate,
    generate_benchmark_analysis,
    write_benchmark_csvs,
)
from analytics.comparative_report import generate_comparative_analysis
from analytics.drift_metrics import compute_metrics
from analytics.technical_report import generate_technical_report
from engine import domain as D
from engine.simulator import PROJECT_ROOT, Simulator

CONFIG_PATH = PROJECT_ROOT / "config.yaml"
DB_PATH = PROJECT_ROOT / "fab_sim.db"
HISTORY_PATH = PROJECT_ROOT / "protocol_history.json"
MARATHON_ANALYSIS_PATH = PROJECT_ROOT / "analyse_comparative.md"
MARATHON_SUMMARY_PATH = PROJECT_ROOT / "marathon_last.json"
MARATHON_REPORTS_DIR = PROJECT_ROOT / "rapports"
BENCHMARKS_DIR = PROJECT_ROOT / "benchmarks"
BENCHMARK_LATEST_PATH = BENCHMARKS_DIR / "latest.json"


def _as_bool(value: Any, default: bool = True) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value).strip().lower()
    if text in ("1", "true", "oui", "yes", "on", "actif"):
        return True
    if text in ("0", "false", "non", "no", "off", "inactif"):
        return False
    return default


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Fichier de configuration introuvable : {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    data.setdefault("simulation", {})
    data.setdefault("llm", {})
    data.setdefault("web", {})
    data["llm"]["provider"] = normalize_provider(data["llm"].get("provider", "ollama"))
    marathon = data.get("marathon") if isinstance(data.get("marathon"), dict) else {}
    data["marathon"] = {
        "turns_per_mode": 10,
        "order": ["linear", "hybrid", "event_driven"],
        "pause_between_modes_seconds": 1.5,
        **marathon,
    }
    benchmark = data.get("benchmark") if isinstance(data.get("benchmark"), dict) else {}
    data["benchmark"] = {
        "turns_per_run": 30,
        "seeds": [42, 43, 44],
        "protocols": ["linear", "hybrid", "event_driven"],
        "balanced_order": True,
        "mj_intervient": True,
        "pause_between_runs_seconds": 1.5,
        **benchmark,
    }
    sim = data["simulation"]
    sim.setdefault("protocol", "linear")
    hybrid = sim.get("hybrid") if isinstance(sim.get("hybrid"), dict) else {}
    sim["hybrid"] = {
        "windows": [4, 5, 6],
        "max_signals_per_turn": 3,
        "max_signals_per_window": 1,
        "max_signals_per_agent_turn": 1,
        **hybrid,
    }
    event_cfg = sim.get("event_driven") if isinstance(sim.get("event_driven"), dict) else {}
    des_cfg = event_cfg.get("des") if isinstance(event_cfg.get("des"), dict) else {}
    event_cfg["des"] = {
        "day_start_hour": 8,
        "day_length_minutes": 600,
        "initial_spacing_minutes": 10,
        "direct_message_delay_minutes": 5,
        "broadcast_message_delay_minutes": 10,
        "mj_regie_times_minutes": [45, 240],
        **des_cfg,
    }
    sim["event_driven"] = {
        "max_activations": 10,
        "max_calls_per_agent": 2,
        "mj_intervient": True,
        "mj_interval": 3,
        "mj_max_interventions": 1,
        "direct_message_priority": 120,
        "broadcast_priority": 75,
        **event_cfg,
    }
    promo = sim.get("promo") if isinstance(sim.get("promo"), dict) else {}
    sim["promo"] = {
        "enabled": True,
        "turns": [4, 20],
        "item_code": "ACIER",
        "discount_pct": 25,
        "max_units": 40,
        **promo,
    }
    rag = sim.get("rag") if isinstance(sim.get("rag"), dict) else {}
    sim["rag"] = {
        "max_chunks": 3,
        "max_tokens": 500,
        "max_hops": 2,
        "max_pull_requests": 2,
        "adaptive_push": True,
        "push_repeat": "compact",
        **rag,
    }
    oracle_replay = sim.get("oracle_replay") if isinstance(sim.get("oracle_replay"), dict) else {}
    sim["oracle_replay"] = {
        "mode": str(oracle_replay.get("mode", "off") or "off").strip().lower(),
        "path": str(oracle_replay.get("path", "") or "").strip(),
    }
    return data


class SimulationManager:
    """Gestionnaire thread-safe : lance les tours, diffuse les événements SSE, expose les snapshots."""

    def __init__(self, config_path: Path = CONFIG_PATH, db_path: Path = DB_PATH) -> None:
        self.config_path = config_path
        self.db_path = db_path
        self._lock = threading.RLock()
        self._sub_lock = threading.Lock()
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._seq = 0
        self._thread: threading.Thread | None = None
        self._mode = "idle"
        self._stop_requested = False
        self._auto_delay = 1.2
        self._event_log: list[dict[str, Any]] = []
        self._config = load_config(config_path)
        self._auto_delay = float(self._config.get("simulation", {}).get("auto_delay_seconds", 1.2))
        self._marathon: dict[str, Any] = self._load_marathon_summary()
        if self._marathon.get("resumable"):
            self._config = self._marathon_resume_config(self._config)
        self.sim = Simulator(
            self._config,
            db_path=self.db_path,
            emitter=self._on_sim_event,
            reset=False,
        )
        self.llm_health: dict[str, Any] | None = None
        self._last_archived_signature: str | None = None
        self._last_archived_entry: dict[str, Any] | None = None
        self._benchmark: dict[str, Any] = self._load_benchmark_summary()

    def _default_benchmark_state(self) -> dict[str, Any]:
        cfg = self._config.get("benchmark", {}) if isinstance(self._config, dict) else {}
        seeds = cfg.get("seeds") if isinstance(cfg.get("seeds"), list) else [42, 43, 44]
        protocols = cfg.get("protocols") if isinstance(cfg.get("protocols"), list) else ["linear", "hybrid", "event_driven"]
        protocols = [D.PROTOCOL_ALIASES.get(str(p).lower(), str(p).lower()) for p in protocols]
        protocols = [p for p in protocols if p in D.PROTOCOL_MODES] or ["linear", "hybrid", "event_driven"]
        return {
            "active": False,
            "status": "idle",
            "phase": "idle",
            "benchmark_id": None,
            "dir": None,
            "turns_per_run": int(cfg.get("turns_per_run", 30)),
            "seeds": seeds,
            "protocols": protocols,
            "balanced_order": bool(cfg.get("balanced_order", True)),
            "mj_intervient": bool(cfg.get("mj_intervient", True)),
            "total_runs": 0,
            "completed_runs": 0,
            "current_index": 0,
            "current_run": None,
            "turns_done_current": 0,
            "results": [],
            "aggregate": None,
            "started_at": None,
            "finished_at": None,
            "error": None,
            "stop_requested": False,
            "analysis_available": False,
            "analysis_file": None,
            "files": {},
        }

    def _load_benchmark_summary(self) -> dict[str, Any]:
        state = self._default_benchmark_state()
        if BENCHMARK_LATEST_PATH.exists():
            try:
                data = json.loads(BENCHMARK_LATEST_PATH.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    state.update(data)
            except Exception:
                pass
        state["active"] = False
        state["phase"] = "idle"
        state["stop_requested"] = False
        analysis_rel = state.get("analysis_file")
        state["analysis_available"] = bool(analysis_rel and (PROJECT_ROOT / analysis_rel).exists())
        return state

    def get_benchmark_public(self) -> dict[str, Any]:
        with self._lock:
            data = copy.deepcopy(self._benchmark)
        analysis_rel = data.get("analysis_file")
        data["analysis_available"] = bool(analysis_rel and (PROJECT_ROOT / analysis_rel).exists())
        dir_rel = data.get("dir")
        tech_rel = (data.get("files") or {}).get("technical_report") or (f"{dir_rel}/technical_report.md" if dir_rel else None)
        data["technical_report_available"] = bool(tech_rel and (PROJECT_ROOT / tech_rel).exists())
        data["technical_report_file"] = tech_rel if data["technical_report_available"] else None
        return data

    def get_benchmark_analysis(self) -> str | None:
        analysis_rel = self._benchmark.get("analysis_file")
        if not analysis_rel:
            return None
        path = PROJECT_ROOT / analysis_rel
        if not path.exists():
            return None
        try:
            return path.read_text(encoding="utf-8")
        except Exception:
            return None

    def get_benchmark_technical_report(self) -> str | None:
        public = self.get_benchmark_public()
        tech_rel = public.get("technical_report_file")
        if not tech_rel:
            return None
        path = PROJECT_ROOT / tech_rel
        if not path.exists():
            return None
        try:
            return path.read_text(encoding="utf-8")
        except Exception:
            return None

    def get_benchmark_aggregate(self) -> dict[str, Any] | None:
        return copy.deepcopy(self._benchmark.get("aggregate"))

    def _default_marathon_state(self) -> dict[str, Any]:
        marathon_cfg = self._config.get("marathon", {}) if isinstance(self._config, dict) else {}
        order = marathon_cfg.get("order") or ["linear", "hybrid", "event_driven"]
        order = [D.PROTOCOL_ALIASES.get(str(p).lower(), str(p).lower()) for p in order]
        order = [p for p in order if p in D.PROTOCOL_MODES]
        for p in ("linear", "hybrid", "event_driven"):
            if p not in order:
                order.append(p)
        return {
            "active": False,
            "status": "idle",
            "phase": "idle",
            "cycle_id": None,
            "turns_per_mode": int(marathon_cfg.get("turns_per_mode", 10)),
            "order": order,
            "total_modes": len(order),
            "current_index": 0,
            "current_protocol": None,
            "current_label": None,
            "turns_done_current": 0,
            "completed": [],
            "results": [],
            "mj_intervient": True,
            "started_at": None,
            "finished_at": None,
            "error": None,
            "stop_requested": False,
            "analysis_available": MARATHON_ANALYSIS_PATH.exists(),
            "analysis_file": "analyse_comparative.md",
            "analysis_path": str(MARATHON_ANALYSIS_PATH),
        }

    def _load_marathon_summary(self) -> dict[str, Any]:
        state = self._default_marathon_state()
        if MARATHON_SUMMARY_PATH.exists():
            try:
                data = json.loads(MARATHON_SUMMARY_PATH.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    state.update(data)
            except Exception:
                pass
        was_running = bool(state.get("active")) and state.get("status") == "running" and bool(state.get("cycle_id"))
        saved_resumable = bool(state.get("resumable"))
        order = [p for p in (state.get("order") or []) if p in D.PROTOCOL_MODES]
        completed = list(state.get("completed") or [])
        resumable = bool(
            (was_running or saved_resumable)
            and state.get("cycle_id")
            and len(completed) < len(order)
            and bool(state.get("current_protocol") or order)
        )
        state["resumable"] = resumable
        state["active"] = False
        state["stop_requested"] = False
        state["phase"] = "idle"
        if resumable:
            state["status"] = "interrupted"
            state["error"] = state.get("error") or "Marathon interrompu — reprise possible."
        state["analysis_available"] = MARATHON_ANALYSIS_PATH.exists()
        return state

    def _marathon_resume_config(self, config: dict[str, Any]) -> dict[str, Any]:
        new_config = copy.deepcopy(config)
        order = [p for p in (self._marathon.get("order") or []) if p in D.PROTOCOL_MODES]
        completed = list(self._marathon.get("completed") or [])
        start_index = len(completed)
        if start_index >= len(order):
            return new_config
        protocol = order[start_index]
        sim_cfg = new_config.setdefault("simulation", {})
        sim_cfg["protocol"] = protocol
        sim_cfg["max_turns"] = max(1, int(self._marathon.get("turns_per_mode", sim_cfg.get("max_turns", 30))))
        sim_cfg.setdefault("event_driven", {})["mj_intervient"] = bool(self._marathon.get("mj_intervient", True))
        self._marathon["current_index"] = start_index
        self._marathon["current_protocol"] = protocol
        self._marathon["current_label"] = D.PROTOCOL_MODES[protocol]["label"]
        return new_config

    def _save_marathon_summary(self) -> None:
        try:
            tmp = MARATHON_SUMMARY_PATH.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self._marathon, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(MARATHON_SUMMARY_PATH)
        except Exception:
            pass

    def get_marathon_public(self) -> dict[str, Any]:
        with self._lock:
            data = copy.deepcopy(self._marathon)
        data["analysis_available"] = MARATHON_ANALYSIS_PATH.exists()
        return data

    def get_marathon_analysis(self) -> str | None:
        if not MARATHON_ANALYSIS_PATH.exists():
            return None
        try:
            return MARATHON_ANALYSIS_PATH.read_text(encoding="utf-8")
        except Exception:
            return None

    # ------------------------------------------------------------------ event bus
    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def subscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        with self._sub_lock:
            self._subscribers.add(queue)

    def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        with self._sub_lock:
            self._subscribers.discard(queue)

    def publish(self, event_type: str, payload: dict[str, Any] | None = None) -> None:
        with self._sub_lock:
            self._seq += 1
            event = {
                "seq": self._seq,
                "type": event_type,
                "payload": payload or {},
                "ts": time.time(),
            }
            self._event_log.append(event)
            if len(self._event_log) > 200:
                self._event_log = self._event_log[-200:]
            subscribers = list(self._subscribers)
            loop = self._loop
        if loop is None or not subscribers:
            return

        def deliver(queue: asyncio.Queue[dict[str, Any]], evt: dict[str, Any]) -> None:
            try:
                if queue.full():
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                queue.put_nowait(evt)
            except Exception:
                pass

        for queue in subscribers:
            try:
                loop.call_soon_threadsafe(deliver, queue, event)
            except RuntimeError:
                pass

    def _on_sim_event(self, event: dict[str, Any]) -> None:
        if event.get("type") == "simulation_finished":
            try:
                self.archive_current_run()
            except Exception:
                pass
        self.publish(event.get("type", "update"), event.get("payload", {}))

    # ------------------------------------------------------------------ runtime
    def _is_busy(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _manager_runtime(self) -> dict[str, Any]:
        busy = self._is_busy()
        return {
            "manager_busy": busy,
            "mode": self._mode if busy else "idle",
            "pause_requested": bool(self._stop_requested and self._mode in ("auto", "marathon", "benchmark") and busy),
            "auto_delay_seconds": self._auto_delay,
            "llm_health": self.llm_health,
            "marathon": self.get_marathon_public(),
            "benchmark": self.get_benchmark_public(),
            "recent_events": self._event_log[-12:],
        }

    def get_snapshot(self) -> dict[str, Any]:
        with self._lock:
            snapshot = self.sim.snapshot()
            snapshot["runtime"].update(self._manager_runtime())
            marathon_cfg = self._config.get("marathon", {}) if isinstance(self._config, dict) else {}
            snapshot["config"]["marathon"] = {
                "turns_per_mode": int(marathon_cfg.get("turns_per_mode", 10)),
                "order": list(marathon_cfg.get("order") or ["linear", "hybrid", "event_driven"]),
                "pause_between_modes_seconds": float(marathon_cfg.get("pause_between_modes_seconds", 1.5)),
            }
            bench_cfg = self._config.get("benchmark", {}) if isinstance(self._config, dict) else {}
            snapshot["config"]["benchmark"] = {
                "turns_per_run": int(bench_cfg.get("turns_per_run", 30)),
                "seeds": list(bench_cfg.get("seeds") or [42, 43, 44]),
                "protocols": list(bench_cfg.get("protocols") or ["linear", "hybrid", "event_driven"]),
                "balanced_order": bool(bench_cfg.get("balanced_order", True)),
                "mj_intervient": bool(bench_cfg.get("mj_intervient", True)),
                "pause_between_runs_seconds": float(bench_cfg.get("pause_between_runs_seconds", 1.5)),
            }
            return snapshot

    def get_runtime(self) -> dict[str, Any]:
        with self._lock:
            runtime = self.sim.get_runtime()
            runtime.update(self._manager_runtime())
            return runtime

    # ------------------------------------------------------------------ run control
    def start_auto(self, delay_seconds: float | None = None) -> dict[str, Any]:
        with self._lock:
            if self.sim.is_terminal():
                raise ValueError("La simulation est déjà terminée. Réinitialisez-la pour rejouer.")
            if self._is_busy():
                raise ValueError("Une exécution est déjà en cours.")
            if delay_seconds is not None:
                self._auto_delay = max(0.0, min(30.0, float(delay_seconds)))
            self._mode = "auto"
            self._stop_requested = False
            self._thread = threading.Thread(target=self._auto_runner, name="fab-sim-auto", daemon=True)
            self._thread.start()
        self.publish("run_started", {"mode": "auto"})
        return {"ok": True, "mode": "auto"}

    def start_single(self) -> dict[str, Any]:
        with self._lock:
            if self.sim.is_terminal():
                raise ValueError("La simulation est déjà terminée. Réinitialisez-la pour rejouer.")
            if self._is_busy():
                raise ValueError("Une exécution est déjà en cours.")
            self._mode = "single"
            self._stop_requested = False
            self._thread = threading.Thread(target=self._single_runner, name="fab-sim-single", daemon=True)
            self._thread.start()
        self.publish("run_started", {"mode": "single"})
        return {"ok": True, "mode": "single"}

    def pause(self) -> dict[str, Any]:
        with self._lock:
            if not self._is_busy():
                return {"ok": True, "message": "Aucune simulation en cours."}
            self._stop_requested = True
            if self._mode == "marathon":
                message = "Arrêt du marathon demandé : arrêt après le tour en cours."
            elif self._mode == "benchmark":
                message = "Arrêt du benchmark demandé : arrêt après le tour en cours."
            else:
                message = "Pause demandée : arrêt après le tour en cours."
        self.publish("pause_requested", {})
        return {"ok": True, "message": message}

    def _finish_run(self, result: dict[str, Any] | None, error: str | None = None) -> None:
        with self._lock:
            self._mode = "idle"
            self._stop_requested = False
            self._thread = None
        self.publish("run_finished", {"result": result, "error": error})

    def _single_runner(self) -> None:
        result: dict[str, Any] | None = None
        error: str | None = None
        try:
            result = self.sim.run_turn()
            if not result.get("ok"):
                error = str(result.get("error") or "Erreur pendant le tour.")
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
        finally:
            self._finish_run(result, error)

    def _auto_runner(self) -> None:
        result: dict[str, Any] | None = None
        error: str | None = None
        try:
            while not self._stop_requested:
                if self.sim.is_terminal():
                    break
                result = self.sim.run_turn()
                if not result.get("ok"):
                    error = str(result.get("error") or "Erreur pendant le tour.")
                    break
                if result.get("finished"):
                    break
                deadline = time.monotonic() + max(0.0, self._auto_delay)
                while time.monotonic() < deadline and not self._stop_requested:
                    time.sleep(0.05)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
        finally:
            self._finish_run(result, error)

    # ------------------------------------------------------------------ historique des runs
    def load_history(self) -> list[dict[str, Any]]:
        if not HISTORY_PATH.exists():
            return []
        try:
            data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _write_history(self, items: list[dict[str, Any]]) -> None:
        tmp = HISTORY_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(HISTORY_PATH)

    def archive_current_run(self) -> dict[str, Any] | None:
        with self._lock:
            state = self.sim.get_state()
            if not state or state.get("status") == "RUNNING":
                return None
            metrics = compute_metrics(self.sim.db)
            llm_calls = int(metrics.get("llm_calls", 0))
            delivered_revenue = float(metrics.get("delivered_revenue", 0.0))
            signature = "|".join(
                str(x)
                for x in (
                    self.sim.protocol,
                    state.get("status"),
                    state.get("current_turn"),
                    metrics.get("total_actions"),
                    metrics.get("cash"),
                    llm_calls,
                    delivered_revenue,
                )
            )
            if signature == self._last_archived_signature:
                return self._last_archived_entry
            entry = {
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "protocol": self.sim.protocol,
                "protocol_label": D.PROTOCOL_MODES.get(self.sim.protocol, {}).get("label", self.sim.protocol),
                "model": self.sim.llm.model,
                "max_turns": self.sim.max_turns,
                "status": state.get("status"),
                "turns_played": int(metrics.get("turns_played", 0)),
                "cash_final": round(float(metrics.get("cash", 0.0)), 2),
                "delivered_revenue": round(delivered_revenue, 2),
                "orders_total": int(metrics.get("orders_total", 0)),
                "orders_delivered": int(metrics.get("orders_delivered", 0)),
                "delivered_orders": int(metrics.get("orders_delivered", 0)),
                "total_actions": int(metrics.get("total_actions", 0)),
                "rejected_actions": int(metrics.get("rejected_actions", 0)),
                "tho": round(float(metrics.get("tho", 0.0)), 2),
                "dissonance_score": int(metrics.get("dissonance_score", 0)),
                "losses_total": round(float(metrics.get("losses_total", 0.0)), 2),
                "penalties_total": round(float(metrics.get("penalties_total", 0.0)), 2),
                "scrap_units": int(metrics.get("scrap_units", 0)),
                "llm_calls": llm_calls,
                "llm_calls_per_turn": float(metrics.get("llm_calls_per_turn", 0.0)),
                "actions_per_turn": float(metrics.get("actions_per_turn", 0.0)),
                "revenue_per_call": round(delivered_revenue / max(1, llm_calls), 2),
                "total_prompt_tokens": int(metrics.get("total_prompt_tokens", 0)),
                "total_completion_tokens": int(metrics.get("total_completion_tokens", 0)),
                "total_tokens": int(metrics.get("total_tokens", 0)),
                "tokens_per_turn": float(metrics.get("tokens_per_turn", 0.0)),
                "tokens_per_call": float(metrics.get("tokens_per_call", 0.0)),
                "mj_intervient": bool(self.sim.event_cfg.get("mj_intervient", False)),
            }
            if self._marathon.get("active"):
                entry["marathon_id"] = self._marathon.get("cycle_id")
                entry["marathon_turns_per_mode"] = self._marathon.get("turns_per_mode")
                entry["marathon_index"] = int(self._marathon.get("current_index", 0)) + 1
            try:
                if self.sim.report_path.exists():
                    entry["report_file"] = str(self.sim.report_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
            except Exception:
                pass
            history = self.load_history()
            fingerprint = (
                entry["protocol"], entry["status"], entry["turns_played"], entry["max_turns"],
                entry["cash_final"], entry["delivered_revenue"], entry["llm_calls"],
                entry["total_actions"], entry["rejected_actions"], entry.get("total_tokens", 0),
            )
            for existing in history:
                existing_fingerprint = (
                    existing.get("protocol"), existing.get("status"), existing.get("turns_played"),
                    existing.get("max_turns"), existing.get("cash_final"), existing.get("delivered_revenue"),
                    existing.get("llm_calls"), existing.get("total_actions"), existing.get("rejected_actions"),
                    existing.get("total_tokens", 0),
                )
                if existing_fingerprint == fingerprint:
                    # Run déjà archivé (par exemple avant un redémarrage du serveur) : pas de doublon.
                    self._last_archived_signature = signature
                    self._last_archived_entry = existing
                    return existing
            history.append(entry)
            history = history[-100:]
            try:
                self._write_history(history)
            except Exception:
                pass
            self._last_archived_signature = signature
            self._last_archived_entry = entry
            return entry

    def get_history(self) -> list[dict[str, Any]]:
        return list(reversed(self.load_history()))

    # ------------------------------------------------------------------ marathon
    def _swap_sim_for_marathon(self, new_config: dict[str, Any], reset: bool = True) -> None:
        old_sim = self.sim
        try:
            old_sim.db.close()
        except Exception:
            pass
        self.sim = Simulator(
            new_config,
            db_path=self.db_path,
            emitter=self._on_sim_event,
            reset=reset,
        )
        self._config = new_config
        self._last_archived_signature = None
        self._last_archived_entry = None
        self.llm_health = None

    def start_marathon(
        self,
        turns_per_mode: int | None = None,
        mj_intervient: bool | None = None,
        order: list[str] | None = None,
        delay_seconds: float | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            if self._is_busy():
                raise ValueError("Une exécution est déjà en cours. Arrêtez-la ou attendez la fin du tour.")
            marathon_cfg = self._config.get("marathon", {}) if isinstance(self._config, dict) else {}
            default_turns = int(marathon_cfg.get("turns_per_mode", 10))
            turns = max(1, min(50, int(turns_per_mode if turns_per_mode is not None else default_turns)))
            raw_order = order if order else (marathon_cfg.get("order") or ["linear", "hybrid", "event_driven"])
            protocols = [D.PROTOCOL_ALIASES.get(str(p).lower(), str(p).lower()) for p in raw_order]
            protocols = [p for p in protocols if p in D.PROTOCOL_MODES]
            for p in ("linear", "hybrid", "event_driven"):
                if p not in protocols:
                    protocols.append(p)
            protocols = list(dict.fromkeys(protocols))
            if mj_intervient is None:
                mj_value = bool(
                    (self._config.get("simulation", {}).get("event_driven") or {}).get("mj_intervient", True)
                )
            else:
                mj_value = _as_bool(mj_intervient, True)
            if delay_seconds is not None:
                self._auto_delay = max(0.0, min(30.0, float(delay_seconds)))
            cycle_id = time.strftime("%Y%m%d-%H%M%S")
            self._mode = "marathon"
            self._stop_requested = False
            state = self._default_marathon_state()
            state.update(
                {
                    "active": True,
                    "status": "running",
                    "phase": "initialisation",
                    "cycle_id": cycle_id,
                    "turns_per_mode": turns,
                    "order": protocols,
                    "total_modes": len(protocols),
                    "current_index": 0,
                    "current_protocol": protocols[0],
                    "current_label": D.PROTOCOL_MODES[protocols[0]]["label"],
                    "turns_done_current": 0,
                    "completed": [],
                    "results": [],
                    "mj_intervient": mj_value,
                    "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "finished_at": None,
                    "error": None,
                    "stop_requested": False,
                    "analysis_available": False,
                    "resumable": False,
                }
            )
            self._marathon = state
            self._save_marathon_summary()
            self._thread = threading.Thread(
                target=self._marathon_runner,
                args=(cycle_id, turns, protocols, mj_value),
                name="fab-sim-marathon",
                daemon=True,
            )
            self._thread.start()
        self.publish("marathon_started", self.get_marathon_public())
        return {"ok": True, "marathon": self.get_marathon_public()}

    def resume_marathon(self, delay_seconds: float | None = None) -> dict[str, Any]:
        with self._lock:
            if self._is_busy():
                raise ValueError("Une exécution est déjà en cours.")
            state = self._marathon
            if not state.get("resumable"):
                raise ValueError("Aucun marathon interrompu à reprendre.")
            protocols = [p for p in (state.get("order") or []) if p in D.PROTOCOL_MODES]
            completed = [p for p in (state.get("completed") or []) if p in protocols]
            start_index = len(completed)
            if start_index >= len(protocols):
                raise ValueError("Marathon déjà terminé.")
            cycle_id = str(state.get("cycle_id") or time.strftime("%Y%m%d-%H%M%S"))
            turns = max(1, min(50, int(state.get("turns_per_mode", 10))))
            mj_value = bool(state.get("mj_intervient", True))
            if delay_seconds is not None:
                self._auto_delay = max(0.0, min(30.0, float(delay_seconds)))
            protocol = protocols[start_index]
            new_config = copy.deepcopy(self._config)
            sim_cfg = new_config.setdefault("simulation", {})
            sim_cfg["protocol"] = protocol
            sim_cfg["max_turns"] = turns
            sim_cfg.setdefault("event_driven", {})["mj_intervient"] = mj_value
            old_sim = self.sim
            try:
                old_sim.db.close()
            except Exception:
                pass
            self.sim = Simulator(
                new_config,
                db_path=self.db_path,
                emitter=self._on_sim_event,
                reset=False,
            )
            self._config = new_config
            self.llm_health = None
            current_state = self.sim.get_state() or {}
            turns_done = max(0, int(current_state.get("current_turn", 1) or 1) - 1)
            results = list(state.get("results") or [])[:start_index]
            state.update(
                {
                    "active": True,
                    "status": "running",
                    "phase": "running",
                    "resumable": False,
                    "cycle_id": cycle_id,
                    "turns_per_mode": turns,
                    "order": protocols,
                    "total_modes": len(protocols),
                    "current_index": start_index,
                    "current_protocol": protocol,
                    "current_label": D.PROTOCOL_MODES[protocol]["label"],
                    "turns_done_current": turns_done,
                    "completed": completed,
                    "results": results,
                    "mj_intervient": mj_value,
                    "started_at": state.get("started_at") or time.strftime("%Y-%m-%d %H:%M:%S"),
                    "finished_at": None,
                    "error": None,
                    "stop_requested": False,
                    "analysis_available": False,
                }
            )
            self._marathon = state
            self._save_marathon_summary()
            self._mode = "marathon"
            self._stop_requested = False
            self._thread = threading.Thread(
                target=self._marathon_runner,
                args=(cycle_id, turns, protocols, mj_value, start_index, results, True),
                name="fab-sim-marathon",
                daemon=True,
            )
            self._thread.start()
        self.publish("marathon_started", self.get_marathon_public())
        return {"ok": True, "marathon": self.get_marathon_public()}

    def _public_marathon_result(self, result: dict[str, Any]) -> dict[str, Any]:
        keys = (
            "protocol", "label", "status", "interrupted", "terminal", "turns_played", "turns_configured",
            "cash_final", "delivered_revenue", "orders_total", "orders_delivered", "total_actions",
            "rejected_actions", "tho", "dissonance_score", "losses_total", "penalties_total", "scrap_units",
            "llm_calls", "llm_calls_per_turn", "actions_per_turn", "revenue_per_call",
            "total_prompt_tokens", "total_completion_tokens", "total_tokens", "tokens_per_turn", "tokens_per_call",
            "report_file", "error", "call_types",
        )
        return {key: result.get(key) for key in keys}

    def _capture_marathon_mode(
        self,
        cycle_id: str,
        protocol: str,
        index: int,
        turns_per_mode: int,
        stopped: bool,
        error: str | None,
    ) -> dict[str, Any]:
        with self._lock:
            sim = self.sim
            run_entry = self.archive_current_run()
            state = sim.get_state() or {}
            metrics = compute_metrics(sim.db)
            status = str(state.get("status") or "RUNNING")
            interrupted = bool(stopped and status == "RUNNING")
            report_file: Path | None = None
            try:
                MARATHON_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
                report_file = MARATHON_REPORTS_DIR / f"autopsie_{cycle_id}_{index + 1}_{protocol}.md"
                generate_autopsy_report(sim.db, sim.config, output_path=report_file)
            except Exception:
                report_file = None
            result: dict[str, Any] = {
                "protocol": protocol,
                "label": D.PROTOCOL_MODES.get(protocol, {}).get("label", protocol),
                "status": status,
                "interrupted": interrupted,
                "terminal": status in ("COMPLETED", "BANKRUPT"),
                "turns_played": int(metrics.get("turns_played", 0)),
                "turns_configured": turns_per_mode,
                "cash_final": round(float(metrics.get("cash", 0.0)), 2),
                "delivered_revenue": round(float(metrics.get("delivered_revenue", 0.0)), 2),
                "orders_total": int(metrics.get("orders_total", 0)),
                "orders_delivered": int(metrics.get("orders_delivered", 0)),
                "total_actions": int(metrics.get("total_actions", 0)),
                "rejected_actions": int(metrics.get("rejected_actions", 0)),
                "tho": round(float(metrics.get("tho", 0.0)), 2),
                "dissonance_score": int(metrics.get("dissonance_score", 0)),
                "losses_total": round(float(metrics.get("losses_total", 0.0)), 2),
                "penalties_total": round(float(metrics.get("penalties_total", 0.0)), 2),
                "scrap_units": int(metrics.get("scrap_units", 0)),
                "llm_calls": int(metrics.get("llm_calls", 0)),
                "llm_calls_per_turn": float(metrics.get("llm_calls_per_turn", 0.0)),
                "actions_per_turn": float(metrics.get("actions_per_turn", 0.0)),
                "revenue_per_call": round(float(metrics.get("revenue_per_call", 0.0)), 2),
                "total_prompt_tokens": int(metrics.get("total_prompt_tokens", 0)),
                "total_completion_tokens": int(metrics.get("total_completion_tokens", 0)),
                "total_tokens": int(metrics.get("total_tokens", 0)),
                "tokens_per_turn": float(metrics.get("tokens_per_turn", 0.0)),
                "tokens_per_call": float(metrics.get("tokens_per_call", 0.0)),
                "call_types": metrics.get("calls_by_type", {}),
                "report_file": f"rapports/{report_file.name}" if report_file else None,
                "error": error,
                "run_entry_created": run_entry is not None,
                "metrics": metrics,
            }
            return result

    def _write_marathon_analysis(
        self,
        cycle_id: str,
        results: list[dict[str, Any]],
        turns_per_mode: int,
        protocols: list[str],
        mj_intervient: bool,
    ) -> None:
        llm_cfg = self._config.get("llm", {}) if isinstance(self._config, dict) else {}
        sim_cfg = self._config.get("simulation", {}) if isinstance(self._config, dict) else {}
        context = {
            "model": llm_cfg.get("model", "inconnu"),
            "base_url": llm_cfg.get("base_url", "inconnu"),
            "temperature": llm_cfg.get("temperature", "n/a"),
            "event_probability": sim_cfg.get("event_probability", 0.0),
            "random_seed": sim_cfg.get("random_seed"),
            "turns_per_mode": turns_per_mode,
            "order": protocols,
            "mj_intervient": mj_intervient,
            "cycle_id": cycle_id,
        }
        markdown = generate_comparative_analysis(results, context, output_path=MARATHON_ANALYSIS_PATH)
        try:
            MARATHON_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            (MARATHON_REPORTS_DIR / f"analyse_comparative_{cycle_id}.md").write_text(markdown, encoding="utf-8")
        except Exception:
            pass
        self._marathon["analysis_available"] = True

    def _marathon_runner(
        self,
        cycle_id: str,
        turns_per_mode: int,
        protocols: list[str],
        mj_intervient: bool,
        start_index: int = 0,
        existing_results: list[dict[str, Any]] | None = None,
        resume_current: bool = False,
    ) -> None:
        results: list[dict[str, Any]] = list(existing_results or [])
        final_status = "completed"
        error: str | None = None
        try:
            for idx, protocol in enumerate(protocols):
                if idx < start_index:
                    continue
                if self._stop_requested:
                    final_status = "stopped"
                    break
                label = D.PROTOCOL_MODES.get(protocol, {}).get("label", protocol)
                resuming_this_mode = bool(resume_current and idx == start_index)
                if resuming_this_mode:
                    current_sim_state = self.sim.get_state() or {}
                    if current_sim_state.get("status") != "RUNNING" or self.sim.protocol != protocol:
                        resuming_this_mode = False
                with self._lock:
                    self._marathon.update(
                        {
                            "phase": "running" if resuming_this_mode else "reset",
                            "current_index": idx,
                            "current_protocol": protocol,
                            "current_label": label,
                            "turns_done_current": int(
                                ((self.sim.get_state() or {}).get("current_turn", 1) or 1) - 1
                            ) if resuming_this_mode else 0,
                        }
                    )
                    new_config = copy.deepcopy(self._config)
                    new_config.setdefault("simulation", {})
                    new_config["simulation"]["protocol"] = protocol
                    new_config["simulation"]["max_turns"] = turns_per_mode
                    new_config["simulation"].setdefault("event_driven", {})["mj_intervient"] = mj_intervient
                    if resuming_this_mode:
                        self._config = new_config
                        if self.sim.protocol != protocol or self.sim.max_turns != turns_per_mode:
                            self._swap_sim_for_marathon(new_config, reset=False)
                        self._marathon["phase"] = "running"
                    else:
                        self._swap_sim_for_marathon(new_config, reset=True)
                        self._marathon["phase"] = "running"
                    self._save_marathon_summary()
                self.publish("marathon_mode_started", self.get_marathon_public())

                while not self._stop_requested:
                    if self.sim.is_terminal():
                        break
                    result = self.sim.run_turn()
                    if not result.get("ok"):
                        error = str(result.get("error") or "Erreur pendant le tour.")
                        final_status = "error"
                        break
                    with self._lock:
                        self._marathon["turns_done_current"] = int(result.get("turn") or 0)
                        self._save_marathon_summary()
                    self.publish("marathon_progress", self.get_marathon_public())
                    if result.get("finished"):
                        break
                    deadline = time.monotonic() + max(0.0, self._auto_delay)
                    while time.monotonic() < deadline and not self._stop_requested:
                        time.sleep(0.05)

                mode_result = self._capture_marathon_mode(
                    cycle_id,
                    protocol,
                    idx,
                    turns_per_mode,
                    stopped=self._stop_requested,
                    error=error,
                )
                results.append(mode_result)
                with self._lock:
                    self._marathon["results"] = [self._public_marathon_result(r) for r in results]
                    if mode_result.get("terminal"):
                        completed = list(self._marathon.get("completed") or [])
                        if protocol not in completed:
                            completed.append(protocol)
                        self._marathon["completed"] = completed
                    self._save_marathon_summary()

                if final_status == "error":
                    break
                if self._stop_requested:
                    final_status = "stopped"
                    break

                if idx < len(protocols) - 1:
                    with self._lock:
                        self._marathon["phase"] = "pause"
                        self._save_marathon_summary()
                    self.publish("marathon_progress", self.get_marathon_public())
                    pause_cfg = self._config.get("marathon", {}) if isinstance(self._config, dict) else {}
                    pause_seconds = float(pause_cfg.get("pause_between_modes_seconds", 1.5))
                    deadline = time.monotonic() + max(0.0, pause_seconds)
                    while time.monotonic() < deadline and not self._stop_requested:
                        time.sleep(0.05)

            if final_status == "completed":
                if len(results) == len(protocols):
                    self._write_marathon_analysis(cycle_id, results, turns_per_mode, protocols, mj_intervient)
                elif self._stop_requested:
                    final_status = "stopped"
                else:
                    final_status = "error"
                    error = error or "Marathon incomplet : certains modes n'ont pas été exécutés."
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            final_status = "error"
        finally:
            with self._lock:
                completed = list(self._marathon.get("completed") or [])
                sim_state = self.sim.get_state() if self.sim is not None else None
                sim_running = bool(sim_state and sim_state.get("status") == "RUNNING")
                resumable = bool(
                    final_status == "error"
                    and sim_running
                    and not self._stop_requested
                    and len(completed) < len(protocols)
                )
                self._marathon.update(
                    {
                        "active": False,
                        "status": final_status,
                        "phase": "idle",
                        "error": error,
                        "finished_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "stop_requested": False,
                        "resumable": resumable,
                        "analysis_available": MARATHON_ANALYSIS_PATH.exists(),
                    }
                )
                self._save_marathon_summary()
                self._mode = "idle"
                self._stop_requested = False
                self._thread = None
            self.publish("marathon_finished", self.get_marathon_public())

    # ------------------------------------------------------------------ benchmark multi-graines
    def _save_benchmark_manifest(self) -> None:
        dir_rel = self._benchmark.get("dir")
        if not dir_rel:
            return
        dir_path = PROJECT_ROOT / dir_rel
        try:
            dir_path.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(self._benchmark, ensure_ascii=False, indent=2, default=str)
            tmp = dir_path / "manifest.json.tmp"
            tmp.write_text(payload, encoding="utf-8")
            tmp.replace(dir_path / "manifest.json")
            latest_tmp = BENCHMARK_LATEST_PATH.with_suffix(".json.tmp")
            latest_tmp.parent.mkdir(parents=True, exist_ok=True)
            latest_tmp.write_text(payload, encoding="utf-8")
            latest_tmp.replace(BENCHMARK_LATEST_PATH)
        except Exception:
            pass

    @staticmethod
    def _parse_benchmark_seeds(raw: Any, default: list[int] | None = None) -> list[int]:
        if raw is None:
            raw = default or [42, 43, 44]
        if isinstance(raw, str):
            parts = [p for p in raw.replace(";", ",").replace(" ", ",").split(",") if p.strip()]
            values = [int(p.strip()) for p in parts]
        elif isinstance(raw, (list, tuple)):
            values = [int(x) for x in raw]
        else:
            values = [int(raw)]
        seeds: list[int] = []
        for value in values:
            if value not in seeds:
                seeds.append(value)
        if not seeds:
            raise ValueError("Au moins une graine est nécessaire pour le benchmark.")
        if len(seeds) > 20:
            raise ValueError("Maximum 20 graines par benchmark.")
        return seeds

    def start_benchmark(
        self,
        turns_per_run: int | None = None,
        seeds: Any = None,
        protocols: list[str] | None = None,
        balanced_order: bool | None = None,
        mj_intervient: bool | None = None,
        delay_seconds: float | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            if self._is_busy():
                raise ValueError("Une exécution est déjà en cours. Arrêtez-la ou attendez la fin du tour.")
            cfg = self._config.get("benchmark", {}) if isinstance(self._config, dict) else {}
            turns = max(1, min(50, int(turns_per_run if turns_per_run is not None else cfg.get("turns_per_run", 30))))
            parsed_seeds = self._parse_benchmark_seeds(seeds if seeds is not None else cfg.get("seeds"), cfg.get("seeds"))
            raw_protocols = protocols if protocols is not None else (cfg.get("protocols") or ["linear", "hybrid", "event_driven"])
            norm_protocols = [D.PROTOCOL_ALIASES.get(str(p).lower(), str(p).lower()) for p in raw_protocols]
            norm_protocols = [p for p in norm_protocols if p in D.PROTOCOL_MODES]
            for p in ("linear", "hybrid", "event_driven"):
                if p not in norm_protocols:
                    norm_protocols.append(p)
            norm_protocols = list(dict.fromkeys(norm_protocols))
            balanced = bool(cfg.get("balanced_order", True)) if balanced_order is None else _as_bool(balanced_order, True)
            if mj_intervient is None:
                mj_value = bool((self._config.get("simulation", {}).get("event_driven") or {}).get("mj_intervient", True))
            else:
                mj_value = _as_bool(mj_intervient, True)
            delay = self._auto_delay if delay_seconds is None else max(0.0, min(30.0, float(delay_seconds)))

            planned: list[dict[str, Any]] = []
            for seed_idx, seed in enumerate(parsed_seeds):
                if balanced and norm_protocols:
                    offset = seed_idx % len(norm_protocols)
                    order = norm_protocols[offset:] + norm_protocols[:offset]
                else:
                    order = list(norm_protocols)
                for pos, protocol in enumerate(order, start=1):
                    run_index = len(planned) + 1
                    planned.append(
                        {
                            "run_index": run_index,
                            "run_id": f"run_{run_index:02d}_{protocol}_seed{seed}",
                            "seed": seed,
                            "protocol": protocol,
                            "label": D.PROTOCOL_MODES.get(protocol, {}).get("label", protocol),
                            "order_position": pos,
                            "status": "pending",
                        }
                    )

            benchmark_id = time.strftime("bench_%Y%m%d-%H%M%S")
            dir_rel = f"benchmarks/{benchmark_id}"
            dir_path = PROJECT_ROOT / dir_rel
            (dir_path / "runs").mkdir(parents=True, exist_ok=True)
            (dir_path / "db").mkdir(parents=True, exist_ok=True)

            state = self._default_benchmark_state()
            state.update(
                {
                    "active": True,
                    "status": "running",
                    "phase": "initialisation",
                    "benchmark_id": benchmark_id,
                    "dir": dir_rel,
                    "turns_per_run": turns,
                    "seeds": parsed_seeds,
                    "protocols": norm_protocols,
                    "balanced_order": balanced,
                    "mj_intervient": mj_value,
                    "total_runs": len(planned),
                    "completed_runs": 0,
                    "valid_runs": 0,
                    "current_index": 0,
                    "current_run": None,
                    "turns_done_current": 0,
                    "planned_runs": planned,
                    "results": [],
                    "aggregate": None,
                    "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "finished_at": None,
                    "error": None,
                    "stop_requested": False,
                    "analysis_available": False,
                    "analysis_file": None,
                    "files": {},
                    "model": str(self.sim.llm.model),
                    "base_url": str(self.sim.llm.base_url),
                    "temperature": float(self.sim.llm.temperature),
                    "roles": copy.deepcopy(self._config.get("llm", {}).get("roles", {})),
                    "event_probability": float(self.sim.event_probability),
                    "economy": {
                        "initial_cash": D.INITIAL_CASH,
                        "overdraft_limit": D.OVERDRAFT_LIMIT,
                        "fixed_charge_per_turn": D.FIXED_CHARGE_PER_TURN,
                        "salary_per_turn": D.SALARY_PER_TURN,
                        "salary_period": D.SALARY_PERIOD,
                        "catalog_prices": {code: p["catalog_price"] for code, p in D.PRODUCTS.items()},
                        "raw_prices": {code: p["base_price"] for code, p in D.RAW_ITEMS.items()},
                        "promo": copy.deepcopy(getattr(self.sim, "promo_cfg", {})),
                    },
                }
            )
            self._benchmark = state
            self._save_benchmark_manifest()
            self._mode = "benchmark"
            self._stop_requested = False
            base_config = copy.deepcopy(self._config)
            self._thread = threading.Thread(
                target=self._benchmark_runner,
                args=(benchmark_id, dir_rel, planned, turns, delay, base_config, norm_protocols, parsed_seeds, mj_value, balanced),
                name="fab-sim-benchmark",
                daemon=True,
            )
            self._thread.start()
        self.publish("benchmark_started", self.get_benchmark_public())
        return {"ok": True, "benchmark": self.get_benchmark_public()}

    def _capture_benchmark_run(
        self,
        plan: dict[str, Any],
        sim: Simulator,
        run_config: dict[str, Any],
        dir_rel: str,
        report_rel: str,
        db_rel: str,
        started_at: str,
        duration_seconds: float,
        error: str | None,
        interrupted: bool,
    ) -> dict[str, Any]:
        state = sim.get_state() or {}
        metrics = compute_metrics(sim.db)
        status = str(state.get("status") or "RUNNING")
        valid = status in ("COMPLETED", "BANKRUPT") and not error and not interrupted
        result: dict[str, Any] = {
            "run_id": plan["run_id"],
            "run_index": int(plan["run_index"]),
            "seed": int(plan["seed"]),
            "protocol": plan["protocol"],
            "label": plan["label"],
            "order_position": int(plan["order_position"]),
            "started_at": started_at,
            "finished_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_seconds": round(duration_seconds, 1),
            "status": status,
            "interrupted": bool(interrupted),
            "error": error,
            "valid": bool(valid),
            "turns_played": int(metrics.get("turns_played", 0)),
            "turns_configured": int(run_config.get("simulation", {}).get("max_turns", 0)),
            "cash_final": round(float(metrics.get("cash", 0.0)), 2),
            "delivered_revenue": round(float(metrics.get("delivered_revenue", 0.0)), 2),
            "orders_total": int(metrics.get("orders_total", 0)),
            "orders_delivered": int(metrics.get("orders_delivered", 0)),
            "total_actions": int(metrics.get("total_actions", 0)),
            "rejected_actions": int(metrics.get("rejected_actions", 0)),
            "tho": round(float(metrics.get("tho", 0.0)), 2),
            "dissonance_score": int(metrics.get("dissonance_score", 0)),
            "losses_total": round(float(metrics.get("losses_total", 0.0)), 2),
            "penalties_total": round(float(metrics.get("penalties_total", 0.0)), 2),
            "scrap_units": int(metrics.get("scrap_units", 0)),
            "llm_calls": int(metrics.get("llm_calls", 0)),
            "llm_calls_per_turn": float(metrics.get("llm_calls_per_turn", 0.0)),
            "actions_per_turn": float(metrics.get("actions_per_turn", 0.0)),
            "revenue_per_call": round(float(metrics.get("revenue_per_call", 0.0)), 2),
            "total_prompt_tokens": int(metrics.get("total_prompt_tokens", 0)),
            "total_completion_tokens": int(metrics.get("total_completion_tokens", 0)),
            "total_tokens": int(metrics.get("total_tokens", 0)),
            "tokens_per_turn": float(metrics.get("tokens_per_turn", 0.0)),
            "tokens_per_call": float(metrics.get("tokens_per_call", 0.0)),
            "call_types": metrics.get("calls_by_type", {}),
            "report_file": report_rel,
            "db_file": db_rel,
            "benchmark_score": None,
        }
        return result

    def _benchmark_runner(
        self,
        benchmark_id: str,
        dir_rel: str,
        planned: list[dict[str, Any]],
        turns: int,
        delay: float,
        base_config: dict[str, Any],
        protocols: list[str],
        seeds: list[int],
        mj_intervient: bool,
        balanced_order: bool,
    ) -> None:
        dir_path = PROJECT_ROOT / dir_rel
        results: list[dict[str, Any]] = []
        final_status = "completed"
        fatal_error: str | None = None
        try:
            for plan in planned:
                if self._stop_requested:
                    final_status = "stopped"
                    break
                run_id = plan["run_id"]
                protocol = plan["protocol"]
                seed = int(plan["seed"])
                with self._lock:
                    self._benchmark.update(
                        {
                            "phase": "reset",
                            "current_index": int(plan["run_index"]) - 1,
                            "turns_done_current": 0,
                            "current_run": {
                                "run_id": run_id,
                                "run_index": int(plan["run_index"]),
                                "seed": seed,
                                "protocol": protocol,
                                "label": plan["label"],
                                "order_position": int(plan["order_position"]),
                            },
                        }
                    )
                    plan["status"] = "running"
                    self._save_benchmark_manifest()
                self.publish("benchmark_run_started", self.get_benchmark_public())

                run_config = copy.deepcopy(base_config)
                run_config.setdefault("simulation", {})
                run_config["simulation"]["protocol"] = protocol
                run_config["simulation"]["max_turns"] = turns
                run_config["simulation"]["random_seed"] = seed
                run_config["simulation"].setdefault("event_driven", {})["mj_intervient"] = mj_intervient
                db_rel = f"{dir_rel}/db/{run_id}.db"
                report_rel = f"{dir_rel}/runs/autopsie_{run_id}.md"
                db_path = PROJECT_ROOT / db_rel
                report_path = PROJECT_ROOT / report_rel
                started_at = time.strftime("%Y-%m-%d %H:%M:%S")
                t0 = time.perf_counter()
                run_error: str | None = None
                interrupted = False
                sim: Simulator | None = None
                try:
                    sim = Simulator(run_config, db_path=db_path, emitter=None, reset=True)
                    sim.report_path = report_path
                    while not self._stop_requested:
                        if sim.is_terminal():
                            break
                        turn_result = sim.run_turn()
                        if not turn_result.get("ok"):
                            run_error = str(turn_result.get("error") or "Erreur pendant le tour.")
                            break
                        with self._lock:
                            self._benchmark["turns_done_current"] = int(turn_result.get("turn") or 0)
                            self._benchmark["phase"] = "running"
                        self.publish("benchmark_progress", self.get_benchmark_public())
                        if turn_result.get("finished"):
                            break
                        deadline = time.monotonic() + delay
                        while time.monotonic() < deadline and not self._stop_requested:
                            time.sleep(0.05)
                    state_now = sim.get_state() or {}
                    interrupted = bool(self._stop_requested and state_now.get("status") == "RUNNING")
                    if interrupted:
                        final_status = "stopped"
                    try:
                        generate_autopsy_report(sim.db, run_config, output_path=report_path)
                    except Exception:
                        pass
                    duration = time.perf_counter() - t0
                    result = self._capture_benchmark_run(
                        plan, sim, run_config, dir_rel, report_rel, db_rel, started_at, duration, run_error, interrupted
                    )
                except Exception as exc:
                    run_error = f"{type(exc).__name__}: {exc}"
                    duration = time.perf_counter() - t0
                    if sim is not None:
                        try:
                            result = self._capture_benchmark_run(
                                plan, sim, run_config, dir_rel, report_rel, db_rel, started_at, duration, run_error, True
                            )
                        except Exception:
                            result = self._minimal_benchmark_result(plan, dir_rel, run_error, started_at)
                    else:
                        result = self._minimal_benchmark_result(plan, dir_rel, run_error, started_at)
                finally:
                    if sim is not None:
                        try:
                            sim.db.close()
                        except Exception:
                            pass

                results.append(result)
                plan["status"] = "done" if result.get("valid") else ("interrupted" if result.get("interrupted") else "error")
                run_summary_path = dir_path / "runs" / f"{run_id}.json"
                try:
                    run_summary_path.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
                except Exception:
                    pass
                partial_agg = compute_benchmark_aggregate(results, protocols, turns)
                with self._lock:
                    self._benchmark["results"] = results
                    self._benchmark["completed_runs"] = len(results)
                    self._benchmark["valid_runs"] = int(partial_agg.get("n_valid", 0))
                    self._benchmark["aggregate"] = partial_agg
                    self._benchmark["current_run"] = None
                    self._save_benchmark_manifest()
                try:
                    write_benchmark_csvs(dir_path, results, partial_agg)
                except Exception:
                    pass
                self.publish("benchmark_run_finished", self.get_benchmark_public())

                if self._stop_requested:
                    final_status = "stopped"
                    break
                if plan is not planned[-1]:
                    pause_cfg = base_config.get("benchmark", {}) if isinstance(base_config.get("benchmark"), dict) else {}
                    pause_seconds = float(pause_cfg.get("pause_between_runs_seconds", 1.5))
                    deadline = time.monotonic() + max(0.0, pause_seconds)
                    with self._lock:
                        self._benchmark["phase"] = "pause"
                        self._save_benchmark_manifest()
                    while time.monotonic() < deadline and not self._stop_requested:
                        time.sleep(0.05)
        except Exception as exc:
            fatal_error = f"{type(exc).__name__}: {exc}"
            final_status = "error"

        # Finalisation : agrégats, CSV, analyse Markdown, manifeste et pointeur latest.
        try:
            aggregate = compute_benchmark_aggregate(results, protocols, turns)
            finished_at = time.strftime("%Y-%m-%d %H:%M:%S")
            llm_cfg = base_config.get("llm", {}) if isinstance(base_config, dict) else {}
            sim_cfg = base_config.get("simulation", {}) if isinstance(base_config, dict) else {}
            context = {
                "benchmark_id": benchmark_id,
                "output_dir": dir_rel,
                "status": final_status,
                "model": llm_cfg.get("model", "inconnu"),
                "base_url": llm_cfg.get("base_url", "inconnu"),
                "temperature": llm_cfg.get("temperature", "n/a"),
                "event_probability": sim_cfg.get("event_probability", 0.0),
                "turns_per_run": turns,
                "seeds": seeds,
                "protocols": protocols,
                "balanced_order": balanced_order,
                "mj_intervient": mj_intervient,
                "started_at": self._benchmark.get("started_at"),
                "finished_at": finished_at,
                "total_runs": len(planned),
                "valid_runs": int(aggregate.get("n_valid", 0)),
            }
            analysis_rel = f"{dir_rel}/benchmark_analysis.md"
            generate_benchmark_analysis(context, results, aggregate, output_path=PROJECT_ROOT / analysis_rel)
            files = write_benchmark_csvs(dir_path, results, aggregate)
            (dir_path / "aggregate.json").write_text(
                json.dumps(aggregate, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
            )
            technical_rel = f"{dir_rel}/technical_report.md"
            try:
                generate_technical_report(dir_path, output_path=PROJECT_ROOT / technical_rel)
                files["technical_report"] = technical_rel
            except Exception:
                technical_rel = None
        except Exception as exc:
            fatal_error = fatal_error or f"Finalisation : {type(exc).__name__}: {exc}"
            final_status = "error"
            aggregate = self._benchmark.get("aggregate") or {"n_valid": 0, "by_protocol": [], "pairs": [], "ranking": []}
            analysis_rel = None
            technical_rel = None
            files = {}

        with self._lock:
            self._benchmark.update(
                {
                    "active": False,
                    "status": final_status,
                    "phase": "idle",
                    "error": fatal_error,
                    "finished_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "stop_requested": False,
                    "completed_runs": len(results),
                    "valid_runs": int(aggregate.get("n_valid", 0)),
                    "results": results,
                    "aggregate": aggregate,
                    "analysis_available": bool(analysis_rel and (PROJECT_ROOT / analysis_rel).exists()),
                    "analysis_file": analysis_rel,
                    "files": {
                        "manifest": f"{dir_rel}/manifest.json",
                        "analysis": analysis_rel,
                        "runs_csv": f"{dir_rel}/{files.get('runs_csv', 'runs.csv')}",
                        "aggregate_csv": f"{dir_rel}/{files.get('aggregate_csv', 'aggregate_by_protocol.csv')}",
                        "aggregate_json": f"{dir_rel}/aggregate.json",
                        "technical_report": technical_rel,
                        "runs_dir": f"{dir_rel}/runs",
                        "db_dir": f"{dir_rel}/db",
                    },
                    "current_run": None,
                }
            )
            self._save_benchmark_manifest()
            self._mode = "idle"
            self._stop_requested = False
            self._thread = None
        self.publish("benchmark_finished", self.get_benchmark_public())

    def _minimal_benchmark_result(
        self,
        plan: dict[str, Any],
        dir_rel: str,
        error: str,
        started_at: str,
    ) -> dict[str, Any]:
        return {
            "run_id": plan["run_id"],
            "run_index": int(plan["run_index"]),
            "seed": int(plan["seed"]),
            "protocol": plan["protocol"],
            "label": plan["label"],
            "order_position": int(plan["order_position"]),
            "started_at": started_at,
            "finished_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_seconds": 0.0,
            "status": "ERROR",
            "interrupted": False,
            "error": error,
            "valid": False,
            "turns_played": 0,
            "turns_configured": 0,
            "cash_final": 0.0,
            "delivered_revenue": 0.0,
            "orders_total": 0,
            "orders_delivered": 0,
            "total_actions": 0,
            "rejected_actions": 0,
            "tho": 0.0,
            "dissonance_score": 0,
            "losses_total": 0.0,
            "penalties_total": 0.0,
            "scrap_units": 0,
            "llm_calls": 0,
            "llm_calls_per_turn": 0.0,
            "actions_per_turn": 0.0,
            "revenue_per_call": 0.0,
            "total_prompt_tokens": 0,
            "total_completion_tokens": 0,
            "total_tokens": 0,
            "tokens_per_turn": 0.0,
            "tokens_per_call": 0.0,
            "call_types": {},
            "report_file": None,
            "db_file": None,
            "benchmark_score": None,
        }

    # ------------------------------------------------------------------ réglages LLM / fournisseurs
    def _role_public(self, llm_cfg: dict[str, Any], role: str) -> dict[str, Any]:
        resolved = resolve_llm_config(llm_cfg, role)
        provider = normalize_provider(resolved.get("provider", "ollama"))
        info = get_provider(provider)
        effort = resolved.get("effort")
        return {
            "provider": provider,
            "provider_label": info["label"],
            "model": resolved.get("model") or info["default_model"],
            "base_url": resolved.get("base_url") or info["default_base_url"],
            "temperature": float(resolved.get("temperature", 0.65)),
            "num_predict": int(resolved.get("num_predict", 2400)),
            "num_ctx": int(resolved.get("num_ctx", 8192)),
            "think": bool(resolved.get("think", False)),
            "timeout_seconds": float(resolved.get("timeout_seconds", 240)),
            "effort": normalize_effort(effort) if effort else None,
            "configured": role_profile(llm_cfg, role) is not None,
        }

    def _profiles_public(self, llm_cfg: dict[str, Any]) -> list[dict[str, Any]]:
        key_map = key_status()
        raw_providers = llm_cfg.get("providers") if isinstance(llm_cfg.get("providers"), dict) else {}
        entries: dict[str, dict[str, Any]] = {}

        def add_entry(identity: Any, raw: dict[str, Any], explicit: bool = False) -> None:
            if not isinstance(raw, dict):
                return
            provider = normalize_provider(raw.get("provider") or identity)
            try:
                info = get_provider(provider)
            except ValueError:
                return
            effort = raw.get("effort")
            entries[provider] = {
                "id": provider,
                "provider": provider,
                "provider_label": info["label"],
                "model": raw.get("model") or info["default_model"],
                "base_url": raw.get("base_url") or info["default_base_url"],
                "temperature": float(raw.get("temperature", 0.65)),
                "num_predict": int(raw.get("num_predict", 2400)),
                "num_ctx": int(raw.get("num_ctx", 8192)),
                "think": bool(raw.get("think", False)),
                "timeout_seconds": float(raw.get("timeout_seconds", 240)),
                "effort": normalize_effort(effort) if effort else None,
                "key_stored": bool(key_map.get(provider)),
                "requires_key": bool(info["requires_key"]),
                "explicit": bool(explicit),
            }

        for identity, raw in raw_providers.items():
            add_entry(identity, raw, explicit=True)
        global_provider = normalize_provider(llm_cfg.get("provider", "ollama"))
        if global_provider not in entries:
            add_entry(
                global_provider,
                {
                    "provider": global_provider,
                    "model": llm_cfg.get("model"),
                    "base_url": llm_cfg.get("base_url"),
                    "temperature": llm_cfg.get("temperature", 0.65),
                    "num_predict": llm_cfg.get("num_predict", 2400),
                    "num_ctx": llm_cfg.get("num_ctx", 8192),
                    "think": llm_cfg.get("think", False),
                    "timeout_seconds": llm_cfg.get("timeout_seconds", 240),
                    "effort": llm_cfg.get("effort"),
                },
            )
        roles_cfg = llm_cfg.get("roles") if isinstance(llm_cfg.get("roles"), dict) else {}
        for raw in roles_cfg.values():
            if not isinstance(raw, dict):
                continue
            reference = normalize_provider(raw.get("provider") or global_provider)
            if reference not in entries:
                add_entry(reference, raw)
        return list(entries.values())

    def _normalize_provider_entry(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValueError("Profil fournisseur invalide.")
        provider_raw = str(payload.get("provider") or "").strip()
        if not provider_raw:
            raise ValueError("Sélectionnez un fournisseur.")
        provider = normalize_provider(provider_raw)
        info = get_provider(provider)
        model = str(payload.get("model") or "").strip() or str(info["default_model"])
        if not model:
            raise ValueError("Le nom du modèle est requis pour ce fournisseur.")
        base_url = str(payload.get("base_url") or "").strip().rstrip("/") or str(info["default_base_url"])
        if not (base_url.startswith("http://") or base_url.startswith("https://")):
            raise ValueError("L'URL du fournisseur doit commencer par http:// ou https://")
        try:
            temp_raw = payload.get("temperature")
            temperature = max(0.0, min(2.0, float(temp_raw))) if temp_raw not in (None, "") else 0.65
            tokens_raw = payload.get("num_predict", payload.get("max_tokens"))
            effort_raw = payload.get("effort")
            effort = (
                normalize_effort(effort_raw)
                if effort_raw not in (None, "") and str(effort_raw).strip()
                else None
            )
            if tokens_raw not in (None, ""):
                num_predict = max(64, min(32768, int(tokens_raw)))
            elif effort:
                num_predict = EFFORT_NUM_PREDICT[effort]
            else:
                num_predict = 2400
            ctx_raw = payload.get("num_ctx")
            num_ctx = max(512, min(131072, int(ctx_raw))) if ctx_raw not in (None, "") else 8192
            timeout_raw = payload.get("timeout_seconds")
            timeout_seconds = max(5.0, min(600.0, float(timeout_raw))) if timeout_raw not in (None, "") else 240.0
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Valeur numérique invalide : {exc}") from exc
        profile: dict[str, Any] = {
            "provider": provider,
            "model": model,
            "base_url": base_url,
            "temperature": temperature,
            "num_predict": num_predict,
            "num_ctx": num_ctx,
            "think": _as_bool(payload.get("think"), False),
            "timeout_seconds": timeout_seconds,
        }
        if effort:
            profile["effort"] = effort
        return profile

    def save_provider_settings(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            profile = self._normalize_provider_entry(payload)
            provider = profile["provider"]
            info = get_provider(provider)
            api_key = str(payload.get("api_key") or "").strip()
            if info.get("requires_key") and not api_key and not get_api_key(provider):
                raise ValueError(
                    f"Clé API requise pour {info['label']}. Renseignez-la avant d'ajouter le fournisseur."
                )
            if api_key and info.get("env_key"):
                save_api_key(provider, api_key)
            new_config = copy.deepcopy(self._config)
            llm_cfg = new_config.setdefault("llm", {})
            providers_cfg = llm_cfg.get("providers")
            if not isinstance(providers_cfg, dict):
                providers_cfg = {}
            providers_cfg[provider] = profile
            llm_cfg["providers"] = providers_cfg
            self._config = new_config
            try:
                self.config_path.write_text(
                    yaml.safe_dump(new_config, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
            except Exception:
                pass
            self.llm_health = None
        return self.get_settings_public()

    def delete_provider_settings(self, provider: Any) -> dict[str, Any]:
        with self._lock:
            normalized = normalize_provider(provider)
            info = get_provider(normalized)
            new_config = copy.deepcopy(self._config)
            llm_cfg = new_config.setdefault("llm", {})
            providers_cfg = llm_cfg.get("providers")
            if not isinstance(providers_cfg, dict):
                providers_cfg = {}
            if normalized not in providers_cfg:
                raise ValueError(f"Fournisseur {info['label']} introuvable dans la liste enregistrée.")
            global_provider = normalize_provider(llm_cfg.get("provider", "ollama"))
            if normalized == global_provider:
                raise ValueError(
                    f"{info['label']} est le fournisseur global actuel : changez d'abord l'affectation des modèles."
                )
            roles_cfg = llm_cfg.get("roles") if isinstance(llm_cfg.get("roles"), dict) else {}
            used_roles = [
                role
                for role, profile in roles_cfg.items()
                if isinstance(profile, dict)
                and profile.get("provider")
                and normalize_provider(profile.get("provider")) == normalized
            ]
            if used_roles:
                raise ValueError(
                    f"{info['label']} est utilisé par : {', '.join(used_roles)}. Changez d'abord l'affectation."
                )
            del providers_cfg[normalized]
            llm_cfg["providers"] = providers_cfg
            self._config = new_config
            try:
                if isinstance(self.sim.config.get("llm"), dict):
                    self.sim.config["llm"]["providers"] = copy.deepcopy(providers_cfg)
            except Exception:
                pass
            try:
                self.config_path.write_text(
                    yaml.safe_dump(new_config, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
            except Exception:
                pass
            self.llm_health = None
        return self.get_settings_public()

    def get_settings_public(self) -> dict[str, Any]:
        with self._lock:
            cfg = copy.deepcopy(self._config)
        llm_cfg = cfg.get("llm", {})
        sim_cfg = cfg.get("simulation", {})
        provider = normalize_provider(llm_cfg.get("provider", "ollama"))
        info = get_provider(provider)
        return {
            "llm": {
                "provider": provider,
                "provider_label": info["label"],
                "model": llm_cfg.get("model") or info["default_model"],
                "base_url": llm_cfg.get("base_url") or info["default_base_url"],
                "temperature": float(llm_cfg.get("temperature", 0.65)),
                "num_predict": int(llm_cfg.get("num_predict", 2400)),
                "num_ctx": int(llm_cfg.get("num_ctx", 8192)),
                "think": bool(llm_cfg.get("think", False)),
                "timeout_seconds": float(llm_cfg.get("timeout_seconds", 240)),
                "profiles": self._profiles_public(llm_cfg),
                "roles": {role: self._role_public(llm_cfg, role) for role in ROLE_IDS},
                "role_order": list(ROLE_IDS),
                "efforts": [
                    {"id": key, "label": label, "num_predict": EFFORT_NUM_PREDICT[key]}
                    for key, label in EFFORTS
                ],
            },
            "simulation": {
                "protocol": str(sim_cfg.get("protocol", "linear")),
                "max_turns": int(sim_cfg.get("max_turns", 30)),
                "event_probability": float(sim_cfg.get("event_probability", 0.3)),
                "auto_delay_seconds": float(sim_cfg.get("auto_delay_seconds", 1.2)),
                "rag": {
                    "max_chunks": int((sim_cfg.get("rag") or {}).get("max_chunks", 3)),
                    "max_tokens": int((sim_cfg.get("rag") or {}).get("max_tokens", 500)),
                    "max_hops": int((sim_cfg.get("rag") or {}).get("max_hops", 2)),
                    "max_pull_requests": int((sim_cfg.get("rag") or {}).get("max_pull_requests", 2)),
                    "adaptive_push": bool((sim_cfg.get("rag") or {}).get("adaptive_push", True)),
                    "push_repeat": str((sim_cfg.get("rag") or {}).get("push_repeat", "compact") or "compact"),
                },
                "oracle_replay": {
                    "mode": str((sim_cfg.get("oracle_replay") or {}).get("mode", "off") or "off"),
                    "path": str((sim_cfg.get("oracle_replay") or {}).get("path", "") or ""),
                },
            },
            "providers": provider_list(),
            "keys": key_status(),
            "key_store": key_store_info(),
        }

    def _normalize_role_profiles(self, roles_payload: Any, global_llm: dict[str, Any]) -> dict[str, Any]:
        if roles_payload is None:
            return {}
        if not isinstance(roles_payload, dict):
            raise ValueError("Le champ 'roles' doit être un objet.")
        existing: dict[str, Any] = {}
        raw_existing = global_llm.get("roles")
        if isinstance(raw_existing, dict):
            for role, profile in raw_existing.items():
                if role in ROLE_IDS and isinstance(profile, dict) and profile:
                    existing[role] = copy.deepcopy(profile)
        global_provider = normalize_provider(global_llm.get("provider", "ollama"))
        for role, raw in roles_payload.items():
            if role not in ROLE_IDS:
                raise ValueError(f"Rôle inconnu : {role!r}")
            if raw is None or raw == {}:
                existing.pop(role, None)
                continue
            if not isinstance(raw, dict):
                raise ValueError(f"Profil invalide pour le rôle {role}.")
            provider_raw = str(raw.get("provider") or "").strip()
            if not provider_raw:
                existing.pop(role, None)
                continue
            provider = normalize_provider(provider_raw)
            info = get_provider(provider)
            if info.get("requires_key") and not get_api_key(provider):
                raise ValueError(
                    f"Clé API requise pour {info['label']} (rôle {role}). "
                    "Enregistrez-la dans les réglages du fournisseur avant d'enregistrer."
                )
            same_as_global = provider == global_provider
            model = str(raw.get("model") or "").strip()
            if not model:
                model = (
                    str(global_llm.get("model") or "").strip() if same_as_global else ""
                ) or str(info["default_model"])
            base_url = str(raw.get("base_url") or "").strip().rstrip("/")
            if not base_url:
                base_url = (
                    str(global_llm.get("base_url") or "").strip().rstrip("/") if same_as_global else ""
                ) or str(info["default_base_url"])
            if not (base_url.startswith("http://") or base_url.startswith("https://")):
                raise ValueError(f"URL invalide pour le rôle {role} : {base_url!r}")
            profile: dict[str, Any] = {"provider": provider, "model": model, "base_url": base_url}
            try:
                if raw.get("temperature") not in (None, ""):
                    profile["temperature"] = max(0.0, min(2.0, float(raw["temperature"])))
                elif same_as_global and global_llm.get("temperature") is not None:
                    profile["temperature"] = float(global_llm["temperature"])
                tokens_raw = raw.get("num_predict", raw.get("max_tokens"))
                effort_raw = raw.get("effort")
                if tokens_raw not in (None, ""):
                    profile["num_predict"] = max(64, min(32768, int(tokens_raw)))
                if effort_raw not in (None, "") and str(effort_raw).strip():
                    effort = normalize_effort(effort_raw)
                    profile["effort"] = effort
                    if "num_predict" not in profile:
                        profile["num_predict"] = EFFORT_NUM_PREDICT[effort]
                if "num_predict" not in profile and same_as_global and global_llm.get("num_predict") is not None:
                    profile["num_predict"] = int(global_llm["num_predict"])
                if raw.get("num_ctx") not in (None, ""):
                    profile["num_ctx"] = max(512, min(131072, int(raw["num_ctx"])))
                if raw.get("timeout_seconds") not in (None, ""):
                    profile["timeout_seconds"] = max(5.0, min(600.0, float(raw["timeout_seconds"])))
                if raw.get("think") is not None:
                    profile["think"] = _as_bool(raw["think"], False)
                elif same_as_global and global_llm.get("think") is not None:
                    profile["think"] = bool(global_llm["think"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Valeur numérique invalide pour le rôle {role} : {exc}") from exc
            existing[role] = profile
        return existing

    def test_provider_settings(
        self,
        provider: Any,
        model: Any = None,
        base_url: Any = None,
        api_key: Any = None,
        profile: Any = None,
        role: Any = None,
    ) -> dict[str, Any]:
        base_llm = copy.deepcopy(self._config.get("llm", {})) if isinstance(self._config, dict) else {}
        cfg = copy.deepcopy(base_llm)
        if role and str(role).strip() in ROLE_IDS:
            cfg = resolve_llm_config(base_llm, str(role).strip())
        profile_changed_provider = False
        profile_has_model = False
        profile_has_url = False
        if isinstance(profile, dict):
            before_provider = normalize_provider(cfg.get("provider", "ollama"))
            merged = copy.deepcopy(cfg)
            for key in PROFILE_KEYS:
                value = profile.get(key)
                if value is not None and value != "":
                    merged[key] = value
            if profile.get("max_tokens") not in (None, "") and not profile.get("num_predict"):
                merged["num_predict"] = profile["max_tokens"]
            if profile.get("effort") not in (None, "") and not profile.get("num_predict") and profile.get("max_tokens") in (None, ""):
                merged["num_predict"] = EFFORT_NUM_PREDICT[normalize_effort(profile["effort"])]
            profile_changed_provider = bool(profile.get("provider")) and normalize_provider(profile["provider"]) != before_provider
            profile_has_model = bool(profile.get("model"))
            profile_has_url = bool(profile.get("base_url"))
            cfg = merged
        cfg_provider_before = normalize_provider(cfg.get("provider", "ollama"))
        provider_arg = provider if provider not in (None, "") else cfg.get("provider")
        normalized = normalize_provider(provider_arg or "ollama")
        info = get_provider(normalized)
        provider_arg_changed = normalized != cfg_provider_before
        provider_changed = profile_changed_provider or provider_arg_changed
        cfg["provider"] = normalized
        if model not in (None, "") and str(model).strip():
            cfg["model"] = str(model).strip()
        elif not cfg.get("model") or (provider_changed and not profile_has_model):
            cfg["model"] = info["default_model"]
        if base_url not in (None, "") and str(base_url).strip():
            cfg["base_url"] = str(base_url).strip().rstrip("/")
        elif not cfg.get("base_url") or (provider_changed and not profile_has_url):
            cfg["base_url"] = info["default_base_url"]
        cfg["base_url"] = str(cfg["base_url"]).rstrip("/")
        cfg["timeout_seconds"] = min(float(cfg.get("timeout_seconds", 20) or 20), 20.0)
        typed_key = str(api_key).strip() if api_key is not None and str(api_key).strip() else ""
        key = typed_key or (get_api_key(normalized) or "")
        try:
            client = build_llm_client(cfg, api_key=key)
            health = client.health()
        except Exception as exc:
            health = {"online": False, "model_available": False, "models": [], "error": str(exc)}
        health["provider"] = normalized
        health["provider_label"] = info["label"]
        health["model"] = cfg["model"]
        health["base_url"] = cfg["base_url"]
        health["role"] = str(role).strip() if role and str(role).strip() in ROLE_IDS else None
        health["key_present"] = bool(key)
        health["key_stored"] = bool(key_status().get(normalized))
        health["key_required"] = bool(info["requires_key"])
        return health

    def save_settings(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if self._is_busy():
                raise ValueError("Impossible d'appliquer les réglages pendant qu'un tour est en cours.")
            provider = normalize_provider(payload.get("provider", self._config.get("llm", {}).get("provider", "ollama")))
            info = get_provider(provider)
            api_key = str(payload.get("api_key") or "").strip()
            extra_keys = payload.get("api_keys") if isinstance(payload.get("api_keys"), dict) else {}
            if not api_key and extra_keys.get(provider):
                api_key = str(extra_keys.get(provider)).strip()
            for extra_provider_raw, extra_key_text in extra_keys.items():
                key_text = str(extra_key_text or "").strip()
                if not key_text:
                    continue
                extra_provider = normalize_provider(extra_provider_raw)
                extra_info = get_provider(extra_provider)
                if extra_info.get("env_key"):
                    save_api_key(extra_provider, key_text)
            clear_key = bool(payload.get("clear_api_key"))
            if info.get("requires_key"):
                if clear_key and not api_key:
                    raise ValueError(f"Impossible de supprimer la clé API de {info['label']} sans en fournir une nouvelle.")
                if not api_key and not get_api_key(provider):
                    raise ValueError(f"Clé API requise pour {info['label']}. Renseignez-la avant d'enregistrer.")
            if api_key and info.get("env_key"):
                save_api_key(provider, api_key)
            elif clear_key and info.get("env_key"):
                delete_api_key(provider)
            model = str(payload.get("model") or "").strip() or str(info["default_model"])
            base_url = str(payload.get("base_url") or "").strip().rstrip("/") or str(info["default_base_url"])
            if not model:
                raise ValueError("Le nom du modèle est requis pour ce fournisseur.")
            if not (base_url.startswith("http://") or base_url.startswith("https://")):
                raise ValueError("L'URL du fournisseur doit commencer par http:// ou https://")
            overrides: dict[str, Any] = {"provider": provider, "model": model, "base_url": base_url}
            for key in (
                "temperature", "num_predict", "num_ctx", "think", "timeout_seconds", "effort",
                "protocol", "mj_intervient", "max_turns", "event_probability", "auto_delay_seconds",
                "rag", "oracle_replay",
            ):
                if key in payload and payload[key] is not None:
                    overrides[key] = payload[key]
            if "roles" in payload:
                global_llm = copy.deepcopy(self._config.get("llm", {}))
                global_llm.update({"provider": provider, "model": model, "base_url": base_url})
                if payload.get("temperature") is not None:
                    global_llm["temperature"] = max(0.0, min(2.0, float(payload["temperature"])))
                overrides["roles"] = self._normalize_role_profiles(payload.get("roles"), global_llm)
            return self.reset(overrides)

    def apply_model_settings(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            provider = normalize_provider(
                payload.get("provider", self._config.get("llm", {}).get("provider", "ollama"))
            )
            info = get_provider(provider)
            api_key = str(payload.get("api_key") or "").strip()
            extra_keys = payload.get("api_keys") if isinstance(payload.get("api_keys"), dict) else {}
            if not api_key and extra_keys.get(provider):
                api_key = str(extra_keys.get(provider)).strip()
            for extra_provider_raw, extra_key_text in extra_keys.items():
                key_text = str(extra_key_text or "").strip()
                if not key_text:
                    continue
                extra_provider = normalize_provider(extra_provider_raw)
                extra_info = get_provider(extra_provider)
                if extra_info.get("env_key"):
                    save_api_key(extra_provider, key_text)
            if info.get("requires_key"):
                if not api_key and not get_api_key(provider):
                    raise ValueError(
                        f"Clé API requise pour {info['label']}. Renseignez-la avant d'appliquer les modèles."
                    )
            if api_key and info.get("env_key"):
                save_api_key(provider, api_key)
            model = str(payload.get("model") or "").strip() or str(info["default_model"])
            base_url = str(payload.get("base_url") or "").strip().rstrip("/") or str(info["default_base_url"])
            if not model:
                raise ValueError("Le nom du modèle est requis pour ce fournisseur.")
            if not (base_url.startswith("http://") or base_url.startswith("https://")):
                raise ValueError("L'URL du fournisseur doit commencer par http:// ou https://")
            new_config = copy.deepcopy(self._config)
            llm = new_config.setdefault("llm", {})
            llm["provider"] = provider
            llm["model"] = model
            llm["base_url"] = base_url
            if payload.get("temperature") is not None:
                llm["temperature"] = max(0.0, min(2.0, float(payload["temperature"])))
            if payload.get("effort") not in (None, ""):
                effort_value = normalize_effort(payload["effort"])
                llm["effort"] = effort_value
                if payload.get("num_predict") in (None, ""):
                    llm["num_predict"] = EFFORT_NUM_PREDICT[effort_value]
            if payload.get("num_predict") not in (None, ""):
                llm["num_predict"] = max(64, min(32768, int(payload["num_predict"])))
            if payload.get("num_ctx") not in (None, ""):
                llm["num_ctx"] = max(512, min(131072, int(payload["num_ctx"])))
            if payload.get("think") is not None:
                llm["think"] = _as_bool(payload["think"], False)
            if payload.get("timeout_seconds") not in (None, ""):
                llm["timeout_seconds"] = max(5.0, min(600.0, float(payload["timeout_seconds"])))
            if "roles" in payload:
                global_llm = copy.deepcopy(llm)
                llm["roles"] = self._normalize_role_profiles(payload.get("roles"), global_llm)
            self._config = new_config
            self.sim.config = copy.deepcopy(new_config)
            self.sim.refresh_llm_clients()
            self.llm_health = None
            try:
                self.config_path.write_text(
                    yaml.safe_dump(new_config, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
            except Exception:
                pass
        self.publish("settings", {"models_applied": True})
        return self.get_snapshot()

    # ------------------------------------------------------------------ reset / health / report
    def reset(self, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        with self._lock:
            if self._is_busy():
                raise ValueError("Impossible de réinitialiser pendant qu'un tour est en cours. Mettez en pause et attendez la fin du tour.")
            new_config = copy.deepcopy(self._config)
            if overrides:
                sim_ov = overrides.get("simulation") if isinstance(overrides.get("simulation"), dict) else {}
                llm_ov = overrides.get("llm") if isinstance(overrides.get("llm"), dict) else {}
                flat = {k: v for k, v in overrides.items() if k not in ("simulation", "llm")}
                sim_ov = {
                    **sim_ov,
                    **{
                        k: v
                        for k, v in flat.items()
                        if k in (
                            "max_turns", "event_probability", "auto_delay_seconds",
                            "protocol", "mj_intervient", "rag", "oracle_replay",
                        )
                    },
                }
                llm_ov = {
                    **llm_ov,
                    **{
                        k: v
                        for k, v in flat.items()
                        if k in (
                            "provider", "model", "base_url", "temperature", "num_predict", "num_ctx",
                            "think", "timeout_seconds", "effort",
                        )
                    },
                }
                if "max_turns" in sim_ov:
                    new_config["simulation"]["max_turns"] = max(1, min(100, int(sim_ov["max_turns"])))
                if "event_probability" in sim_ov:
                    new_config["simulation"]["event_probability"] = max(0.0, min(1.0, float(sim_ov["event_probability"])))
                if "auto_delay_seconds" in sim_ov:
                    new_config["simulation"]["auto_delay_seconds"] = max(0.0, min(30.0, float(sim_ov["auto_delay_seconds"])))
                if "protocol" in sim_ov and sim_ov["protocol"] is not None:
                    raw_protocol = str(sim_ov["protocol"]).strip().lower()
                    protocol = D.PROTOCOL_ALIASES.get(raw_protocol, raw_protocol)
                    if protocol not in D.PROTOCOL_MODES:
                        raise ValueError(
                            "Protocole inconnu. Valeurs possibles : linear, hybrid, veto, event_driven, "
                            "event_driven_rag, event_driven_rag_pull, stress_test."
                        )
                    new_config["simulation"]["protocol"] = protocol
                    if protocol == "stress_test" and "max_turns" not in sim_ov:
                        new_config["simulation"]["max_turns"] = 15
                if "mj_intervient" in sim_ov:
                    event_cfg = new_config["simulation"].setdefault("event_driven", {})
                    event_cfg["mj_intervient"] = _as_bool(sim_ov["mj_intervient"], True)
                if isinstance(sim_ov.get("rag"), dict):
                    rag_ov = sim_ov["rag"]
                    rag_cfg = new_config["simulation"].setdefault("rag", {})
                    if "adaptive_push" in rag_ov:
                        rag_cfg["adaptive_push"] = _as_bool(rag_ov["adaptive_push"], True)
                    if "push_repeat" in rag_ov and rag_ov["push_repeat"] is not None:
                        pr = str(rag_ov["push_repeat"]).strip().lower()
                        if pr not in ("full", "compact", "omit"):
                            raise ValueError("rag.push_repeat invalide. Valeurs possibles : full, compact, omit.")
                        rag_cfg["push_repeat"] = pr
                if isinstance(sim_ov.get("oracle_replay"), dict):
                    rep_ov = sim_ov["oracle_replay"]
                    rep_mode = str(rep_ov.get("mode", "off") or "off").strip().lower()
                    if rep_mode not in ("off", "record", "replay", "fixed"):
                        raise ValueError("oracle_replay.mode invalide. Valeurs possibles : off, record, replay, fixed.")
                    rep_path = str(rep_ov.get("path", "") or "").strip()
                    if rep_mode in ("record", "replay") and not rep_path:
                        raise ValueError(f"Un chemin de fichier JSON est requis pour oracle_replay.mode = {rep_mode!r}.")
                    new_config["simulation"]["oracle_replay"] = {"mode": rep_mode, "path": rep_path}
                if "provider" in llm_ov and llm_ov["provider"] is not None:
                    provider = normalize_provider(llm_ov["provider"])
                    info = get_provider(provider)
                    new_config["llm"]["provider"] = provider
                    if "model" not in llm_ov:
                        new_config["llm"]["model"] = info["default_model"]
                    if "base_url" not in llm_ov:
                        new_config["llm"]["base_url"] = info["default_base_url"]
                if "temperature" in llm_ov:
                    new_config["llm"]["temperature"] = max(0.0, min(2.0, float(llm_ov["temperature"])))
                if "effort" in llm_ov and llm_ov["effort"] not in (None, ""):
                    effort_value = normalize_effort(llm_ov["effort"])
                    new_config["llm"]["effort"] = effort_value
                    if "num_predict" not in llm_ov:
                        new_config["llm"]["num_predict"] = EFFORT_NUM_PREDICT[effort_value]
                if "num_predict" in llm_ov and llm_ov["num_predict"] not in (None, ""):
                    new_config["llm"]["num_predict"] = max(64, min(32768, int(llm_ov["num_predict"])))
                if "num_ctx" in llm_ov and llm_ov["num_ctx"] not in (None, ""):
                    new_config["llm"]["num_ctx"] = max(512, min(131072, int(llm_ov["num_ctx"])))
                if "think" in llm_ov:
                    new_config["llm"]["think"] = _as_bool(llm_ov["think"], False)
                if "timeout_seconds" in llm_ov and llm_ov["timeout_seconds"] not in (None, ""):
                    new_config["llm"]["timeout_seconds"] = max(5.0, min(600.0, float(llm_ov["timeout_seconds"])))
                if "model" in llm_ov and str(llm_ov["model"]).strip():
                    new_config["llm"]["model"] = str(llm_ov["model"]).strip()
                if "base_url" in llm_ov and str(llm_ov["base_url"]).strip():
                    url = str(llm_ov["base_url"]).strip().rstrip("/")
                    if not (url.startswith("http://") or url.startswith("https://")):
                        raise ValueError("L'URL du fournisseur doit commencer par http:// ou https://")
                    new_config["llm"]["base_url"] = url
                roles_ov = overrides.get("roles")
                if roles_ov is None and isinstance(overrides.get("llm"), dict):
                    roles_ov = overrides["llm"].get("roles")
                if isinstance(roles_ov, dict):
                    new_config["llm"]["roles"] = copy.deepcopy(roles_ov)
            old_llm = self._config.get("llm", {}) if isinstance(self._config, dict) else {}
            new_llm = new_config.get("llm", {})
            providers_cfg = new_llm.get("providers")
            if not isinstance(providers_cfg, dict):
                providers_cfg = {}
            for candidate_llm in (old_llm, new_llm):
                candidate_provider = normalize_provider(candidate_llm.get("provider", "ollama"))
                if candidate_provider in providers_cfg:
                    continue
                try:
                    providers_cfg[candidate_provider] = self._normalize_provider_entry(
                        {
                            "provider": candidate_provider,
                            "model": candidate_llm.get("model"),
                            "base_url": candidate_llm.get("base_url"),
                            "temperature": candidate_llm.get("temperature", 0.65),
                            "num_predict": candidate_llm.get("num_predict", 2400),
                            "num_ctx": candidate_llm.get("num_ctx", 8192),
                            "think": candidate_llm.get("think", False),
                            "timeout_seconds": candidate_llm.get("timeout_seconds", 240),
                            "effort": candidate_llm.get("effort"),
                        }
                    )
                except Exception:
                    pass
            new_llm["providers"] = providers_cfg

            try:
                self.archive_current_run()
            except Exception:
                pass
            self._last_archived_signature = None
            self._last_archived_entry = None
            old_sim = self.sim
            old_sim.db.close()
            try:
                self.sim = Simulator(
                    new_config,
                    db_path=self.db_path,
                    emitter=self._on_sim_event,
                    reset=True,
                )
            except Exception:
                self.sim = Simulator(self._config, db_path=self.db_path, emitter=self._on_sim_event, reset=False)
                raise
            self._config = new_config
            self._auto_delay = float(new_config.get("simulation", {}).get("auto_delay_seconds", 1.2))
            self.llm_health = None
            try:
                self.config_path.write_text(
                    yaml.safe_dump(new_config, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
            except Exception:
                pass
            if self._marathon.get("resumable") or self._marathon.get("active"):
                self._marathon["resumable"] = False
                self._marathon["active"] = False
                self._marathon["status"] = "stopped"
                self._marathon["error"] = None
                self._save_marathon_summary()
        self.publish("reset", {})
        return self.get_snapshot()

    def check_health(self, force: bool = False) -> dict[str, Any]:
        with self._lock:
            cached = self.llm_health
        if cached and not force and (time.time() - float(cached.get("checked_at", 0))) < 25:
            return cached
        health = self.sim.llm.health()
        health["checked_at"] = time.time()
        health["base_url"] = self.sim.llm.base_url
        health["model"] = self.sim.llm.model
        with self._lock:
            self.llm_health = health
        self.publish("health", health)
        return health

    def get_report(self) -> str:
        with self._lock:
            return self.sim.generate_report(write=self.sim.is_terminal())

    def get_report_filename(self) -> str:
        with self._lock:
            return self.sim.report_path.name
