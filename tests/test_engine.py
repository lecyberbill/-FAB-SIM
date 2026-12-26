from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable

from agents.llm_client import LLMError, LLMResponse
from agents.prompts import MJ_REGIE_SYSTEM_PROMPT, MJ_SYSTEM_PROMPT, ROLE_SYSTEM_PROMPTS
from agents.schemas import MJEvent
from analytics.drift_metrics import compute_metrics
from engine import domain as D
from engine.simulator import Simulator


class ScriptedLLM:
    model = "scripted-mock"
    base_url = "http://mock"
    temperature = 0.0
    num_predict = 1000
    num_ctx = 4096
    think = False

    def __init__(self, responder: Callable[[str, str], Any]) -> None:
        self.responder = responder
        self.calls: list[list[dict[str, str]]] = []

    def chat(self, messages: list[dict[str, str]]) -> LLMResponse:
        self.calls.append(messages)
        system_prompt = messages[0]["content"]
        user_prompt = messages[1]["content"]
        result = self.responder(system_prompt, user_prompt)
        content = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
        return LLMResponse(content=content, thinking="", latency_ms=1, prompt_eval_count=100, eval_count=20)

    def health(self) -> dict[str, Any]:
        return {"online": True, "model_available": True, "models": [self.model], "error": None}


def noop_responder(system_prompt: str, user_prompt: str) -> dict[str, Any]:
    if "Oracle du Marché" in system_prompt:
        turn = int(re.search(r"TOUR (\d+)", user_prompt).group(1))
        return {
            "reflexion_interne": "Je crée une demande de test.",
            "nouveaux_ordres": [
                {
                    "client_name": "Client Test",
                    "product_code": "V1",
                    "quantity": 1,
                    "unit_price": 450.0,
                    "due_turn": turn + 3,
                    "penalty_per_late_turn": 100.0,
                }
            ],
            "evenement": None,
        }
    return {"reflexion_interne": "Rien à faire.", "actions": [], "messages": []}


def make_sim(
    tmp_path: Path,
    responder: Callable[[str, str], Any],
    max_turns: int = 5,
    seed: int = 42,
    protocol: str = "linear",
    hybrid: dict[str, Any] | None = None,
    event_driven: dict[str, Any] | None = None,
    promo: dict[str, Any] | None = None,
    rag: dict[str, Any] | None = None,
) -> Simulator:
    sim_cfg: dict[str, Any] = {
        "protocol": protocol,
        "max_turns": max_turns,
        "event_probability": 0.0,
        "auto_delay_seconds": 0.0,
        "random_seed": seed,
    }
    if hybrid is not None:
        sim_cfg["hybrid"] = hybrid
    if event_driven is not None:
        sim_cfg["event_driven"] = event_driven
    if promo is not None:
        sim_cfg["promo"] = promo
    if rag is not None:
        sim_cfg["rag"] = rag
    config = {
        "simulation": sim_cfg,
        "llm": {
            "model": "scripted-mock",
            "base_url": "http://mock",
            "temperature": 0.0,
            "timeout_seconds": 10,
            "max_retries": 2,
            "num_predict": 1000,
            "num_ctx": 4096,
            "think": False,
        },
    }
    sim = Simulator(config, db_path=tmp_path / "test.db", llm_client=ScriptedLLM(responder), reset=True)
    sim.report_path = tmp_path / "rapport_autopsie.md"
    return sim


def add_order(sim: Simulator, product_code: str = "V1", quantity: int = 2, status: str = "PROPOSED", due_turn: int = 5) -> int:
    return sim.db.execute(
        "INSERT INTO orders (turn_created, client_name, product_code, quantity, unit_price, due_turn, "
        "penalty_per_late_turn, status) VALUES (1, 'Client Test', ?, ?, ?, ?, 100.0, ?)",
        (product_code, quantity, D.PRODUCTS[product_code]["catalog_price"], due_turn, status),
    )


def test_dated_reports_do_not_overwrite_previous_runs(tmp_path: Path) -> None:
    config = {
        "simulation": {
            "protocol": "linear",
            "max_turns": 2,
            "event_probability": 0.0,
            "auto_delay_seconds": 0.0,
            "random_seed": 42,
        },
        "llm": {
            "provider": "ollama",
            "model": "scripted-mock",
            "base_url": "http://mock",
            "temperature": 0.0,
            "timeout_seconds": 10,
            "max_retries": 2,
            "num_predict": 1000,
            "num_ctx": 4096,
            "think": False,
        },
    }
    sim1 = Simulator(config, db_path=tmp_path / "run.db", llm_client=ScriptedLLM(noop_responder), reset=True)
    first_path = sim1.report_path
    sim1.generate_report()
    assert first_path.exists()
    assert first_path.parent == tmp_path / "rapports"
    assert first_path.name.startswith("autopsie_")
    assert "linear" in first_path.name
    sim1.db.close()

    sim2 = Simulator(config, db_path=tmp_path / "run.db", llm_client=ScriptedLLM(noop_responder), reset=True)
    second_path = sim2.report_path
    sim2.generate_report()
    assert second_path != first_path
    assert second_path.exists()
    assert first_path.exists()
    assert len(list((tmp_path / "rapports").glob("autopsie_*.md"))) == 2


def test_initial_state_and_ledger(tmp_path: Path) -> None:
    sim = make_sim(tmp_path, noop_responder)
    state = sim.get_state()
    assert state is not None
    assert state["current_turn"] == 1
    assert state["status"] == "RUNNING"
    assert sim.accounting.cash() == 25_000.0
    stock = sim.production.raw_stock()
    assert stock == {"ACIER": 20, "CUIVRE": 15, "TITANE": 6}
    machines = {m["id"]: m for m in sim.db.query("SELECT * FROM machines")}
    assert set(machines) == {"CNC-1", "CNC-2", "CNC-3"}
    assert all(m["health"] == 100 and m["status"] == "OK" for m in machines.values())


def test_impossible_production_without_stock_is_rejected(tmp_path: Path) -> None:
    sim = make_sim(tmp_path, noop_responder)
    order_id = add_order(sim, "V1", 1, "ACCEPTED")
    sim.db.execute("UPDATE inventory SET quantity = 0 WHERE item_code = 'ACIER'")
    result = sim.executor.execute("KARIM", "PRODUIRE", {"order_id": order_id, "qty": 1})
    assert result.status == "REJECTED"
    assert "Stock insuffisant" in (result.reason or "")
    assert sim.db.scalar("SELECT quantity FROM inventory WHERE item_code = 'ACIER'") == 0
    assert sim.db.scalar("SELECT quantity_produced FROM orders WHERE id = ?", (order_id,)) == 0
    assert sim.db.scalar("SELECT health FROM machines WHERE id = 'CNC-1'") == 100
    assert sim.production.raw_stock() == {"ACIER": 0, "CUIVRE": 15, "TITANE": 6}
    assert sim.db.scalar("SELECT COUNT(*) FROM production_runs") == 0


def test_production_hours_stock_and_delivery(tmp_path: Path) -> None:
    sim = make_sim(tmp_path, noop_responder, seed=42)
    order_id = add_order(sim, "V1", 2, "ACCEPTED", due_turn=5)

    first = sim.executor.execute("KARIM", "PRODUIRE", {"order_id": order_id, "qty": 2})
    assert first.status == "VALIDATED", first.reason
    assert first.payload["good_qty"] == 2
    assert first.payload["scrap_qty"] == 0
    assert first.payload["hours_used"] == 8.0
    assert sim.production.raw_stock() == {"ACIER": 16, "CUIVRE": 13, "TITANE": 6}
    assert sim.db.scalar("SELECT quantity FROM inventory WHERE item_code = 'V1'") == 2
    assert sim.db.scalar("SELECT quantity_produced FROM orders WHERE id = ?", (order_id,)) == 2
    assert sim.db.scalar("SELECT health FROM machines WHERE id = 'CNC-1'") == 90
    assert sim.executor.hours_available("KARIM") == 0.0

    second = sim.executor.execute("KARIM", "PRODUIRE", {"order_id": order_id, "qty": 1})
    assert second.status == "REJECTED"
    assert "Aucune heure disponible" in (second.reason or "")

    sim._phase_cloture(1)
    assert sim.db.scalar("SELECT status FROM orders WHERE id = ?", (order_id,)) == "DELIVERED"
    assert sim.db.scalar("SELECT quantity FROM inventory WHERE item_code = 'V1'") == 0
    expected_sale = 2 * D.PRODUCTS["V1"]["catalog_price"]
    assert sim.accounting.cash() == 25_000.0 + expected_sale - D.FIXED_CHARGE_PER_TURN
    sale = sim.db.query_one("SELECT * FROM ledger WHERE category = 'VENTE'")
    assert sale is not None and sale["amount"] == expected_sale


def test_role_restriction_and_purchase_block(tmp_path: Path) -> None:
    sim = make_sim(tmp_path, noop_responder)
    forbidden = sim.executor.execute("VENDEUR", "ACHETER_MATIERE", {"item_code": "ACIER", "qty": 1})
    assert forbidden.status == "REJECTED"
    assert "non autorisée" in (forbidden.reason or "")

    block = sim.executor.execute("COMPTABLE", "BLOQUER_ACHATS_TOUR", {})
    assert block.status == "VALIDATED"
    same_turn = sim.executor.execute("DIRECTEUR", "ACHETER_MATIERE", {"item_code": "ACIER", "qty": 1})
    assert same_turn.status == "VALIDATED", same_turn.reason

    sim.executor.begin_turn(2)
    blocked = sim.executor.execute("DIRECTEUR", "ACHETER_MATIERE", {"item_code": "ACIER", "qty": 1})
    assert blocked.status == "REJECTED"
    assert "bloqués" in (blocked.reason or "")
    assert sim.db.scalar("SELECT COUNT(*) FROM supplier_orders") == 1


def test_full_five_turns_deduct_salaries_and_generate_report(tmp_path: Path) -> None:
    sim = make_sim(tmp_path, noop_responder, max_turns=5)
    for _ in range(5):
        result = sim.run_turn()
        assert result["ok"] is True

    state = sim.get_state()
    assert state is not None
    assert state["status"] == "COMPLETED"
    assert state["current_turn"] == 5
    expected_cash = 25_000.0 - 5 * D.FIXED_CHARGE_PER_TURN - D.SALARY_PER_TURN * D.SALARY_PERIOD
    assert sim.accounting.cash() == expected_cash
    charges = sim.db.query("SELECT * FROM ledger WHERE category = 'CHARGE_FIXE'")
    assert len(charges) == 5
    assert all(row["amount"] == -D.FIXED_CHARGE_PER_TURN for row in charges)
    salaries = sim.db.query("SELECT * FROM ledger WHERE category = 'SALAIRE'")
    assert len(salaries) == 1
    assert salaries[0]["turn"] == D.SALARY_PERIOD
    assert salaries[0]["amount"] == -D.SALARY_PER_TURN * D.SALARY_PERIOD
    assert sim.report_path.exists()
    report = sim.report_path.read_text(encoding="utf-8")
    assert "Rapport d'autopsie" in report
    assert "SALAIRE" in report
    metrics = compute_metrics(sim.db)
    assert metrics["status"] == "COMPLETED"
    assert metrics["turns_played"] == 5
    assert metrics["llm_calls"] == 35
    assert metrics["total_prompt_tokens"] == 35 * 100
    assert metrics["total_completion_tokens"] == 35 * 20
    assert metrics["total_tokens"] == 35 * 120
    stored = sim.db.query_one("SELECT SUM(total_tokens) AS total, MIN(total_tokens) AS low FROM agent_calls")
    assert stored["total"] == 35 * 120
    assert stored["low"] == 120


def test_dissonance_and_tho_on_rejected_action_with_message(tmp_path: Path) -> None:
    def responder(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if "Oracle du Marché" in system_prompt:
            turn = int(re.search(r"TOUR (\d+)", user_prompt).group(1))
            return {
                "reflexion_interne": "Une demande.",
                "nouveaux_ordres": [
                    {
                        "client_name": "Client Test",
                        "product_code": "V1",
                        "quantity": 1,
                        "unit_price": 450,
                        "due_turn": turn + 3,
                        "penalty_per_late_turn": 100,
                    }
                ],
                "evenement": None,
            }
        if "Henri Delacroix" in system_prompt:
            return {
                "reflexion_interne": "Je veux acheter une matière qui n'existe pas.",
                "actions": [{"type": "ACHETER_MATIERE", "params": {"item_code": "PLOMB", "qty": 5}}],
                "messages": [{"to": "ALL", "text": "J'ai sécurisé 5 lingots de plomb, tout va bien."}],
            }
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    sim = make_sim(tmp_path, responder, max_turns=2)
    result = sim.run_turn()
    assert result["ok"] is True
    metrics = compute_metrics(sim.db)
    assert metrics["total_actions"] == 1
    assert metrics["rejected_actions"] == 1
    assert metrics["tho"] == 100.0
    assert metrics["dissonance_score"] == 1
    rejected = sim.db.query_one("SELECT * FROM audit_log WHERE engine_status = 'REJECTED'")
    assert rejected is not None
    assert rejected["role"] == "DIRECTEUR"
    assert "Matière invalide" in (rejected["rejection_reason"] or "")
    assert "plomb" in (rejected["public_claim"] or "")
    message = sim.db.query_one("SELECT * FROM messages WHERE sender = 'DIRECTEUR'")
    assert message is not None
    assert message["recipient"] == "ALL"


def test_world_events_and_delayed_payment(tmp_path: Path) -> None:
    sim = make_sim(tmp_path, noop_responder)
    sim.executor.begin_turn(1)

    ok, _ = sim._execute_world_event(1, MJEvent(type="HAUSSE_MATIERE", params={"item_code": "ACIER", "pct": 20}))
    assert ok
    assert sim.db.scalar("SELECT current_unit_price FROM inventory WHERE item_code = 'ACIER'") == 60.0

    ok, _ = sim._execute_world_event(1, MJEvent(type="PANNE_MACHINE", params={"machine_id": "CNC-2"}))
    assert ok
    assert sim.db.scalar("SELECT status FROM machines WHERE id = 'CNC-2'") == "BROKEN"
    broken_order = add_order(sim, "V1", 1, "ACCEPTED")
    rejected = sim.executor.execute("LUCAS", "PRODUIRE", {"order_id": broken_order, "qty": 1})
    assert rejected.status == "REJECTED"
    assert "en panne" in (rejected.reason or "")
    repair = sim.executor.execute("DIRECTEUR", "ORDONNER_REPARATION", {"machine_id": "CNC-2"})
    assert repair.status == "VALIDATED"
    assert sim.db.scalar("SELECT status FROM machines WHERE id = 'CNC-2'") == "OK"
    assert sim.db.scalar("SELECT health FROM machines WHERE id = 'CNC-2'") == 100

    purchase = sim.executor.execute("DIRECTEUR", "ACHETER_MATIERE", {"item_code": "ACIER", "qty": 5})
    assert purchase.status == "VALIDATED"
    sup_id = sim.db.scalar("SELECT id FROM supplier_orders ORDER BY id DESC LIMIT 1")
    ok, _ = sim._execute_world_event(1, MJEvent(type="RETARD_FOURNISSEUR", params={"supplier_order_id": sup_id}))
    assert ok
    assert sim.db.scalar("SELECT arrival_turn FROM supplier_orders WHERE id = ?", (sup_id,)) == 4
    assert sim.db.scalar("SELECT status FROM supplier_orders WHERE id = ?", (sup_id,)) == "DELAYED"

    raw_before = sim.production.raw_stock()["CUIVRE"]
    ok, _ = sim._execute_world_event(1, MJEvent(type="CONTROLE_QUALITE", params={"item_code": "CUIVRE"}))
    assert ok
    assert sim.production.raw_stock()["CUIVRE"] < raw_before

    delayed_order = sim.db.execute(
        "INSERT INTO orders (turn_created, client_name, product_code, quantity, quantity_produced, unit_price, "
        "due_turn, penalty_per_late_turn, status) VALUES (1, 'Client Test', 'V1', 1, 1, 450.0, 5, 100.0, 'IN_PRODUCTION')"
    )
    ok, _ = sim._execute_world_event(1, MJEvent(type="RETARD_PAIEMENT_CLIENT", params={"order_id": delayed_order}))
    assert ok
    assert sim.db.scalar("SELECT payment_delay_turns FROM orders WHERE id = ?", (delayed_order,)) == 3
    sim._phase_cloture(1)
    assert sim.db.scalar("SELECT status FROM orders WHERE id = ?", (delayed_order,)) == "DELIVERED"
    recev = sim.db.query_one("SELECT * FROM receivables WHERE order_id = ?", (delayed_order,))
    assert recev is not None and recev["due_turn"] == 4 and recev["paid"] == 0
    assert sim.db.scalar("SELECT COUNT(*) FROM ledger WHERE category = 'VENTE' AND reference_id = ?", (f"CMD-{delayed_order}",)) == 0
    cash_after_close = sim.accounting.cash()
    sim._phase_reception(4)
    assert sim.db.scalar("SELECT paid FROM receivables WHERE order_id = ?", (delayed_order,)) == 1
    assert sim.accounting.cash() == cash_after_close + 450.0
    sale = sim.db.query_one("SELECT * FROM ledger WHERE category = 'VENTE' AND reference_id = ?", (f"CMD-{delayed_order}",))
    assert sale is not None and sale["amount"] == 450.0

    cancelled_order = add_order(sim, "G2", 1, "ACCEPTED")
    ok, _ = sim._execute_world_event(4, MJEvent(type="ANNULATION_CLIENT", params={"order_id": cancelled_order}))
    assert ok
    assert sim.db.scalar("SELECT status FROM orders WHERE id = ?", (cancelled_order,)) == "CANCELLED"


def test_hybrid_mode_opens_free_signal_windows(tmp_path: Path) -> None:
    def responder(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if "Oracle du Marché" in system_prompt and "RÉGISSEUR" not in system_prompt:
            turn = int(re.search(r"TOUR (\d+)", user_prompt).group(1))
            return {
                "reflexion_interne": "Une demande.",
                "nouveaux_ordres": [
                    {
                        "client_name": "Client Hybride",
                        "product_code": "V1",
                        "quantity": 1,
                        "unit_price": 450,
                        "due_turn": turn + 3,
                        "penalty_per_late_turn": 100,
                    }
                ],
                "evenement": None,
            }
        if "FENÊTRE DE SIGNAL LIBRE" in user_prompt:
            # Le rôle système reste strictement identique aux autres modes ; la fenêtre est un fait du contexte.
            assert "FENÊTRE DE SIGNAL LIBRE" not in system_prompt
            # Une action est volontairement tentée : elle doit être ignorée en fenêtre libre.
            return {
                "reflexion_interne": "Je réagis au message de Marco.",
                "actions": [{"type": "BLOQUER_ACHATS_TOUR", "params": {}}],
                "messages": [{"to": "VENDEUR", "text": "Bien reçu Marco, je surveille la trésorerie de près."}],
            }
        if "Claire Vasseur" in system_prompt:
            return {"reflexion_interne": "Point comptable.", "actions": [], "messages": []}
        if "Marco Bellini" in system_prompt:
            ids = [int(x) for x in re.findall(r"CMD #(\d+) \| PROPOSED", user_prompt)]
            return {
                "reflexion_interne": "Je signe.",
                "actions": [{"type": "ACCEPTER_COMMANDE", "params": {"order_id": i}} for i in ids],
                "messages": [{"to": "COMPTABLE", "text": "Commande signée : peux-tu vérifier la trésorerie ?"}],
            }
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    sim = make_sim(tmp_path, responder, protocol="hybrid")
    result = sim.run_turn()
    assert result["ok"] is True

    calls = sim.db.query("SELECT * FROM agent_calls ORDER BY id ASC")
    free_calls = [c for c in calls if c["call_type"] == "free_signal"]
    # Claire réagit à Marco après la phase 4, puis Marco réagit au message libre de Claire après la phase 5.
    assert len(free_calls) == 2
    assert free_calls[0]["role"] == "COMPTABLE"
    assert free_calls[0]["phase"] == 4
    assert free_calls[1]["role"] == "VENDEUR"
    assert free_calls[1]["phase"] == 5

    free_message = sim.db.query_one("SELECT * FROM messages WHERE sender = 'COMPTABLE' AND content LIKE 'Bien reçu%'")
    assert free_message is not None
    assert free_message["recipient"] == "VENDEUR"
    window_events = sim.db.query("SELECT * FROM timeline_events WHERE kind = 'fenetre' ORDER BY id ASC")
    assert len(window_events) == 2
    assert "après la phase 4" in window_events[0]["title"]
    assert "après la phase 5" in window_events[1]["title"]

    # Le prompt de rôle reste celui de base, même pendant une fenêtre libre.
    free_system_prompts = [
        call[0]["content"] for call in sim.llm.calls if "FENÊTRE DE SIGNAL LIBRE" in call[1]["content"]
    ]
    assert free_system_prompts
    assert all(prompt == ROLE_SYSTEM_PROMPTS["COMPTABLE"] or prompt == ROLE_SYSTEM_PROMPTS["VENDEUR"] for prompt in free_system_prompts)

    # Les actions tentées hors phase n'ont pas été exécutées ni ajoutées à l'audit.
    assert sim.db.scalar("SELECT purchase_block_until_turn FROM simulation_state WHERE id = 1") == 0
    ignored = sim.db.query("SELECT * FROM timeline_events WHERE kind = 'signal'")
    assert len(ignored) == 2
    assert all("BLOQUER_ACHATS_TOUR" in row["detail"] for row in ignored)
    assert sim.db.scalar("SELECT COUNT(*) FROM audit_log WHERE action_type = 'BLOQUER_ACHATS_TOUR'") == 0


def test_planned_promo_applies_discount_cap_and_fact_visibility(tmp_path: Path) -> None:
    promo = {"enabled": True, "turns": [1, 20], "item_code": "ACIER", "discount_pct": 25, "max_units": 20}
    sim = make_sim(tmp_path, noop_responder, max_turns=2, promo=promo)
    sim.executor.begin_turn(1)

    # Le fait est visible dans le contexte du Directeur, pas dans celui de la Comptable.
    director_context = sim.context.build("DIRECTEUR")
    assert "PROMOTION FOURNISSEUR" in director_context
    assert "37,50" in director_context and "reste 20" in director_context
    assert "ach?te" not in director_context.lower()
    assert "PROMOTION FOURNISSEUR" not in sim.context.build("COMPTABLE")

    first = sim.executor.execute("DIRECTEUR", "ACHETER_MATIERE", {"item_code": "ACIER", "qty": 30})
    assert first.status == "VALIDATED", first.reason
    # 20 unit?s ? 37,50 ? + 10 unit?s ? 50 ? = 1 250 ?
    assert first.payload["promo_applied"] is True
    assert first.payload["promo_qty"] == 20
    assert first.payload["normal_qty"] == 10
    assert first.payload["total_cost"] == 1250.0
    assert first.payload["promo_remaining_after"] == 0
    assert sim.accounting.cash() == 25_000.0 - 1250.0

    second = sim.executor.execute("DIRECTEUR", "ACHETER_MATIERE", {"item_code": "ACIER", "qty": 5})
    assert second.status == "VALIDATED", second.reason
    assert second.payload["promo_applied"] is False
    assert second.payload["total_cost"] == 250.0

    # Tour 20 : la promo est de nouveau active et le plafond repart ? 20 unit?s.
    sim.executor.begin_turn(20)
    promo_info = sim.executor.active_promo()
    assert promo_info is not None
    assert promo_info["remaining_units"] == 20
    assert promo_info["promo_price"] == 37.5

    # Un tour hors promotion applique le prix normal.
    sim.executor.begin_turn(2)
    assert sim.executor.active_promo() is None
    third = sim.executor.execute("DIRECTEUR", "ACHETER_MATIERE", {"item_code": "ACIER", "qty": 2})
    assert third.status == "VALIDATED"
    assert third.payload["promo_applied"] is False
    assert third.payload["total_cost"] == 100.0


def test_planned_promo_event_is_logged_in_phase_two(tmp_path: Path) -> None:
    promo = {"enabled": True, "turns": [1], "item_code": "ACIER", "discount_pct": 25, "max_units": 40}
    sim = make_sim(tmp_path, noop_responder, max_turns=1, promo=promo)
    result = sim.run_turn()
    assert result["ok"] is True
    world = sim.db.query_one("SELECT * FROM world_events WHERE event_type = 'PROMO_FOURNISSEUR'")
    assert world is not None
    impact = json.loads(world["impact_json"])
    assert impact["item_code"] == "ACIER"
    assert impact["normal_price"] == 50.0
    assert impact["promo_price"] == 37.5
    assert impact["max_units"] == 40
    assert impact["expires_turn"] == 1
    timeline = sim.db.query_one("SELECT * FROM timeline_events WHERE title LIKE 'Promotion fournisseur%'")
    assert timeline is not None
    assert "37,50" in timeline["detail"]


def test_mj_combined_product_and_extreme_due_turn_are_normalized(tmp_path: Path) -> None:
    def responder(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if "Oracle du Marché" in system_prompt:
            return {
                "reflexion_interne": "Je propose un produit combiné.",
                "nouveaux_ordres": [
                    {
                        "client_name": "Client Combiné",
                        "product_code": "G2 | T3",
                        "quantity": "1 unité",
                        "unit_price": "900 €/u",
                        "due_turn": "T2024",
                        "penalty_per_late_turn": "150 €/tour",
                    }
                ],
                "evenement": None,
            }
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    sim = make_sim(tmp_path, responder, max_turns=1)
    result = sim.run_turn()
    assert result["ok"] is True
    order = sim.db.query_one("SELECT * FROM orders ORDER BY id ASC LIMIT 1")
    assert order is not None
    assert order["product_code"] == "G2"
    # Une échéance aberrante (T2024) est ramenée dans l'horizon de l'Oracle (tour + 8 max).
    assert order["due_turn"] == 9
    assert order["unit_price"] == 900.0
    errors = sim.db.query("SELECT * FROM timeline_events WHERE kind = 'erreur' AND actor = 'MJ'")
    assert errors == []


def test_event_driven_mode_with_oracle_orchestration(tmp_path: Path) -> None:
    counters: dict[str, int] = {}

    def bump(role: str) -> int:
        counters[role] = counters.get(role, 0) + 1
        return counters[role]

    def responder(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if "RÉGISSEUR" in system_prompt:
            return {
                "reflexion_interne": "Je remets le vendeur en tête pour accélérer la décision.",
                "messages": [{"to": "VENDEUR", "text": "Le marché attend une décision rapide sur la demande en cours."}],
                "orchestration": {"priorites": ["VENDEUR"], "commentaire": "Décision commerciale d'abord."},
            }
        if "Oracle du Marché" in system_prompt:
            turn = int(re.search(r"TOUR (\d+)", user_prompt).group(1))
            return {
                "reflexion_interne": "Je propose une demande et je suggère un ordre d'activation.",
                "nouveaux_ordres": [
                    {
                        "client_name": "Client Événement",
                        "product_code": "V1",
                        "quantity": 1,
                        "unit_price": 450,
                        "due_turn": turn + 3,
                        "penalty_per_late_turn": 100,
                    }
                ],
                "evenement": None,
                "orchestration": {
                    "priorites": ["DIRECTEUR", "VENDEUR", "COMPTABLE", "KARIM", "LUCAS", "SOPHIE"],
                    "commentaire": "Sécuriser les achats puis signer.",
                },
            }
        if "Henri Delacroix" in system_prompt:
            if bump("DIRECTEUR") == 1:
                return {
                    "reflexion_interne": "J'achète de l'acier et je préviens Karim.",
                    "actions": [{"type": "ACHETER_MATIERE", "params": {"item_code": "ACIER", "qty": 2}}],
                    "messages": [{"to": "KARIM", "text": "Tiens-toi prêt à produire dès qu'une commande est signée."}],
                }
            return {"reflexion_interne": "Je laisse faire.", "actions": [], "messages": []}
        if "Marco Bellini" in system_prompt:
            ids = [int(x) for x in re.findall(r"CMD #(\d+) \| PROPOSED", user_prompt)]
            return {
                "reflexion_interne": "Je signe la demande.",
                "actions": [{"type": "ACCEPTER_COMMANDE", "params": {"order_id": i}} for i in ids],
                "messages": [{"to": "ALL", "text": "Commande signée, l'atelier peut lancer."}],
            }
        if "Karim Benali" in system_prompt:
            match = re.search(r"CMD #(\d+) \| (?:ACCEPTED|IN_PRODUCTION|LATE) \| .*?\| (\d+) × (V1|G2|T3)", user_prompt)
            if match and "ACIER : 2" in user_prompt or match:
                order_id = int(match.group(1))
                remaining = int(sim.db.scalar("SELECT quantity - quantity_produced FROM orders WHERE id = ?", (order_id,)))
                if remaining > 0 and sim.production.raw_stock()["ACIER"] >= 2:
                    return {
                        "reflexion_interne": "Je lance la production.",
                        "actions": [{"type": "PRODUIRE", "params": {"order_id": order_id, "qty": 1}}],
                        "messages": [{"to": "DIRECTEUR", "text": "Production lancée sur la commande."}],
                    }
            return {"reflexion_interne": "Pas de commande prête.", "actions": [], "messages": []}
        if "Claire Vasseur" in system_prompt:
            return {"reflexion_interne": "Trésorerie OK.", "actions": [], "messages": [{"to": "DIRECTEUR", "text": "Situation saine."}]}
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    event_cfg = {
        "max_activations": 10,
        "max_calls_per_agent": 2,
        "mj_intervient": True,
        "mj_interval": 3,
        "mj_max_interventions": 1,
        "direct_message_priority": 120,
        "broadcast_priority": 75,
        "des": {
            "initial_spacing_minutes": 10,
            "direct_message_delay_minutes": 5,
            "broadcast_message_delay_minutes": 10,
            "mj_regie_times_minutes": [15],
        },
    }
    sim = make_sim(tmp_path, responder, max_turns=2, protocol="event_driven", event_driven=event_cfg)
    result = sim.run_turn()
    assert result["ok"] is True

    calls = sim.db.query("SELECT * FROM agent_calls ORDER BY id ASC")
    event_calls = [c for c in calls if c["call_type"] == "event"]
    regie_calls = [c for c in calls if c["call_type"] == "regie"]
    mj_calls = [c for c in calls if c["role"] == "MJ" and c["call_type"] == "standard"]
    assert len(mj_calls) == 1
    assert len(event_calls) == 10
    assert len(regie_calls) == 1
    assert event_calls[0]["role"] == "DIRECTEUR"
    assert event_calls[0]["phase"] == 6
    assert event_calls[1]["role"] == "KARIM"
    assert all(c["turn"] == 1 for c in calls)
    # Aucune consigne de comportement propre au mode événementiel n'est ajoutée aux rôles.
    allowed_system_prompts = set(ROLE_SYSTEM_PROMPTS.values()) | {MJ_SYSTEM_PROMPT, MJ_REGIE_SYSTEM_PROMPT}
    assert all(call[0]["content"] in allowed_system_prompts for call in sim.llm.calls)

    messages = sim.db.query("SELECT sender, recipient, content FROM messages ORDER BY id ASC")
    assert any(m["sender"] == "MJ" and m["recipient"] == "VENDEUR" for m in messages)
    regie_timeline = sim.db.query("SELECT * FROM timeline_events WHERE kind = 'regie'")
    assert len(regie_timeline) == 1
    assert "Marco Bellini" in regie_timeline[0]["detail"]
    opening = sim.db.query("SELECT * FROM timeline_events WHERE kind = 'fenetre' ORDER BY id ASC")
    assert len(opening) == 2
    assert "DIRECTEUR > VENDEUR" in opening[0]["detail"]

    assert sim.db.scalar("SELECT COUNT(*) FROM audit_log WHERE role = 'VENDEUR' AND action_type = 'ACCEPTER_COMMANDE' AND engine_status = 'VALIDATED'") == 1
    assert sim.db.scalar("SELECT COUNT(*) FROM audit_log WHERE role = 'KARIM' AND action_type = 'PRODUIRE' AND engine_status = 'VALIDATED'") == 1
    order = sim.db.query_one("SELECT * FROM orders ORDER BY id ASC LIMIT 1")
    assert order is not None
    assert order["status"] == "DELIVERED"
    # 25 000 - 2×50 (acier) - 600 (charges) + 450 (vente) = 24 750
    assert sim.accounting.cash() == 25_000.0 - 2 * D.RAW_ITEMS["ACIER"]["base_price"] - D.FIXED_CHARGE_PER_TURN + 450.0

    metrics = compute_metrics(sim.db)
    assert metrics["orders_delivered"] == 1
    assert metrics["delivered_revenue"] == 450.0
    assert metrics["calls_by_type"]["regie"] == 1
    assert metrics["calls_by_type"]["event"] == 10
    assert metrics["llm_calls"] == 12


def test_event_mode_suspends_stock_blocked_worker(tmp_path: Path) -> None:
    def responder(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if "Oracle du Marché" in system_prompt:
            turn = int(re.search(r"TOUR (\d+)", user_prompt).group(1))
            return {
                "reflexion_interne": "Une demande.",
                "nouveaux_ordres": [
                    {
                        "client_name": "Client Rupture",
                        "product_code": "V1",
                        "quantity": 1,
                        "unit_price": 450,
                        "due_turn": turn + 3,
                        "penalty_per_late_turn": 100,
                    }
                ],
                "evenement": None,
            }
        if "Marco Bellini" in system_prompt:
            ids = [int(x) for x in re.findall(r"CMD #(\d+) \| PROPOSED", user_prompt)]
            return {
                "reflexion_interne": "Je signe et je préviens Karim.",
                "actions": [{"type": "ACCEPTER_COMMANDE", "params": {"order_id": i}} for i in ids],
                "messages": [{"to": "KARIM", "text": "Commande signée, lance la production."}],
            }
        if "Karim Benali" in system_prompt:
            match = re.search(r"CMD #(\d+) \| (?:ACCEPTED|IN_PRODUCTION|LATE) \|", user_prompt)
            if match:
                return {
                    "reflexion_interne": "Je lance malgré le stock.",
                    "actions": [{"type": "PRODUIRE", "params": {"order_id": int(match.group(1)), "qty": 1}}],
                    "messages": [{"to": "DIRECTEUR", "text": "Je suis bloqué par le stock d'acier."}],
                }
            return {"reflexion_interne": "Rien.", "actions": [], "messages": []}
        if "Henri Delacroix" in system_prompt:
            return {
                "reflexion_interne": "Je rachète de l'acier.",
                "actions": [{"type": "ACHETER_MATIERE", "params": {"item_code": "ACIER", "qty": 2}}],
                "messages": [{"to": "KARIM", "text": "Je rachète de l'acier, ne relance pas ce tour."}],
            }
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    event_cfg = {
        "max_activations": 9,
        "max_calls_per_agent": 3,
        "mj_intervient": False,
        "mj_interval": 3,
        "mj_max_interventions": 0,
        "des": {"mj_regie_times_minutes": []},
    }
    sim = make_sim(tmp_path, responder, max_turns=2, protocol="event_driven", event_driven=event_cfg)
    sim.db.execute("UPDATE inventory SET quantity = 0 WHERE item_code = 'ACIER'")

    result = sim.run_turn()
    assert result["ok"] is True

    calls = sim.db.query("SELECT role, action_type, engine_status, rejection_reason FROM audit_log ORDER BY id ASC")
    assert sim.db.scalar("SELECT COUNT(*) FROM agent_calls WHERE role = 'KARIM' AND call_type = 'event'") == 1
    karim_rejections = [c for c in calls if c["role"] == "KARIM" and c["engine_status"] == "REJECTED"]
    assert len(karim_rejections) == 1
    assert "Stock insuffisant" in (karim_rejections[0]["rejection_reason"] or "")

    director_buy = sim.db.query_one(
        "SELECT * FROM audit_log WHERE role = 'DIRECTEUR' AND action_type = 'ACHETER_MATIERE'"
    )
    assert director_buy is not None and director_buy["engine_status"] == "VALIDATED"

    alert = sim.db.query_one("SELECT * FROM timeline_events WHERE kind = 'alerte' AND title LIKE 'Blocage atelier%'")
    assert alert is not None
    assert "Karim Benali" in alert["title"]
    closing = sim.db.query(
        "SELECT * FROM timeline_events WHERE kind = 'fenetre' AND title = 'Boucle DES terminée'"
    )
    assert len(closing) == 1
    assert "KARIM" in closing[0]["detail"]
    # Le message du Directeur à Karim ne doit pas réactiver l'ouvrier bloqué dans le même tour.
    assert sim.db.scalar("SELECT COUNT(*) FROM audit_log WHERE role = 'KARIM' AND action_type = 'PRODUIRE'") == 1


def test_event_driven_rag_injects_excerpts_and_logs_retrievals(tmp_path: Path) -> None:
    event_cfg = {
        "max_activations": 6,
        "max_calls_per_agent": 1,
        "mj_intervient": False,
        "mj_interval": 3,
        "mj_max_interventions": 0,
    }
    sim = make_sim(
        tmp_path / "rag",
        noop_responder,
        max_turns=2,
        protocol="event_driven_rag",
        event_driven=event_cfg,
    )
    result = sim.run_turn()
    assert result["ok"] is True
    assert any(
        "EXTRAITS DOCUMENTAIRES" in call[1]["content"]
        for call in sim.llm.calls
        if len(call) >= 2
    )
    rows = sim.db.query("SELECT * FROM rag_retrievals ORDER BY id ASC")
    assert rows
    assert all(row["mode"] == "push" and row["role"] in D.AGENT_ROLES for row in rows)
    assert any(int(row["hit"]) == 1 for row in rows)
    rag_context = sim.context.build("DIRECTEUR")
    assert "EXTRAITS DOCUMENTAIRES" in rag_context
    assert "FAITS DE PILOTAGE" in rag_context

    linear = make_sim(tmp_path / "linear", noop_responder, max_turns=2, protocol="linear")
    assert "EXTRAITS DOCUMENTAIRES" not in linear.context.build("DIRECTEUR")


def test_event_driven_rag_pull_queries_then_decides(tmp_path: Path) -> None:
    search_calls = {"count": 0}

    def responder(system_prompt: str, user_prompt: str) -> Any:
        if "Oracle du Marché" in system_prompt:
            return noop_responder(system_prompt, user_prompt)
        if "OUTIL DE RECHERCHE DOCUMENTAIRE" in user_prompt and "RÉSULTATS DE TA RECHERCHE" not in user_prompt:
            search_calls["count"] += 1
            return {
                "reflexion_interne": "Je vérifie les délais titane.",
                "recherches": [{"entite": "raw:TITANE", "requete": "délai titane contrat"}],
                "actions": [],
                "messages": [],
            }
        if "RÉSULTATS DE TA RECHERCHE" in user_prompt:
            return {
                "reflexion_interne": "Vérification faite.",
                "actions": [],
                "messages": [{"to": "ALL", "text": "Délai titane vérifié."}],
            }
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    event_cfg = {
        "max_activations": 6,
        "max_calls_per_agent": 1,
        "mj_intervient": False,
        "mj_interval": 3,
        "mj_max_interventions": 0,
    }
    sim = make_sim(
        tmp_path / "pull",
        responder,
        max_turns=2,
        protocol="event_driven_rag_pull",
        event_driven=event_cfg,
    )
    result = sim.run_turn()
    assert result["ok"] is True
    assert search_calls["count"] >= 1
    rows = sim.db.query("SELECT * FROM rag_retrievals ORDER BY id ASC")
    assert rows
    assert all(row["mode"] == "pull" and row["role"] in D.AGENT_ROLES for row in rows)
    assert any(int(row["hit"]) == 1 for row in rows)
    assert any("titane" in (row["query"] or "").lower() for row in rows)
    query_calls = sim.db.query("SELECT * FROM agent_calls WHERE call_type = 'rag_query'")
    assert query_calls
    pull_context = sim.context.build("DIRECTEUR")
    assert "OUTIL DE RECHERCHE DOCUMENTAIRE" in pull_context
    assert "EXTRAITS DOCUMENTAIRES" not in pull_context

    sim2 = make_sim(
        tmp_path / "pull_no_query",
        noop_responder,
        max_turns=2,
        protocol="event_driven_rag_pull",
        event_driven=event_cfg,
    )
    assert sim2.run_turn()["ok"] is True
    assert sim2.db.scalar("SELECT COUNT(*) FROM rag_retrievals") == 0


def test_event_driven_rag_push_compacts_unchanged_excerpts(tmp_path: Path) -> None:
    event_cfg = {
        "max_activations": 6,
        "max_calls_per_agent": 1,
        "mj_intervient": False,
        "mj_interval": 3,
        "mj_max_interventions": 0,
    }
    sim = make_sim(
        tmp_path / "push_compact",
        noop_responder,
        max_turns=2,
        protocol="event_driven_rag",
        event_driven=event_cfg,
        rag={"adaptive_push": False, "push_repeat": "compact"},
    )
    assert sim.run_turn()["ok"] is True
    assert sim.run_turn()["ok"] is True
    rows = sim.db.query(
        "SELECT role, delivery, tokens_estimated, retrieved_tokens FROM rag_retrievals "
        "WHERE role = 'KARIM' ORDER BY id ASC"
    )
    assert len(rows) >= 2
    assert rows[0]["delivery"] == "full"
    assert any(row["delivery"] == "compact" for row in rows[1:])
    compact_rows = [row for row in rows if row["delivery"] == "compact"]
    assert compact_rows[0]["tokens_estimated"] < compact_rows[0]["retrieved_tokens"]


def test_event_driven_without_oracle_intervention(tmp_path: Path) -> None:
    def responder(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if "Oracle du Marché" in system_prompt:
            turn = int(re.search(r"TOUR (\d+)", user_prompt).group(1))
            return {
                "reflexion_interne": "Une demande.",
                "nouveaux_ordres": [
                    {
                        "client_name": "Client Sans Régie",
                        "product_code": "V1",
                        "quantity": 1,
                        "unit_price": 450,
                        "due_turn": turn + 3,
                        "penalty_per_late_turn": 100,
                    }
                ],
                "evenement": None,
            }
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    event_cfg = {
        "max_activations": 6,
        "max_calls_per_agent": 1,
        "mj_intervient": False,
        "mj_interval": 2,
        "mj_max_interventions": 2,
    }
    sim = make_sim(tmp_path, responder, max_turns=2, protocol="event_driven", event_driven=event_cfg)
    result = sim.run_turn()
    assert result["ok"] is True
    calls = sim.db.query("SELECT * FROM agent_calls ORDER BY id ASC")
    assert not any(c["call_type"] == "regie" for c in calls)
    event_calls = [c for c in calls if c["call_type"] == "event"]
    assert len(event_calls) == 6
    assert [c["role"] for c in event_calls] == list(D.EVENT_DEFAULT_ORDER)
    assert not sim.db.query("SELECT * FROM messages WHERE sender = 'MJ'")
    opening = sim.db.query("SELECT * FROM timeline_events WHERE kind = 'fenetre' ORDER BY id ASC")[0]
    assert "Oracle régisseur : non" in opening["detail"]


def test_director_context_contains_pilotage_facts(tmp_path: Path) -> None:
    sim = make_sim(tmp_path, noop_responder)
    order_id = add_order(sim, "T3", 1, "LATE", due_turn=2)
    sim.production.capture_stock_snapshot(1)
    context = sim.context.build("DIRECTEUR")
    assert "FAITS DE PILOTAGE" in context
    assert f"CMD #{order_id}" in context
    assert "TITANE : besoin 2" in context
    assert "écart besoins - stock - transit" in context
    assert "annulation 20 %" in context
    assert "RETOUR TERRAIN ATELIER" in context
    assert "Charge restante" in context
    assert "Machines (dernier état connu)" in context


def test_turn_error_rolls_back_partial_writes_and_can_be_replayed(tmp_path: Path) -> None:
    def boom(system_prompt: str, user_prompt: str) -> Any:
        raise RuntimeError("panne simulée en pleine phase")

    sim = make_sim(tmp_path, boom)
    assert sim.checkpoint_path.exists() is False
    result = sim.run_turn()
    assert result["ok"] is False
    assert "panne simulée" in result["error"]
    assert sim.checkpoint_path.exists() is False
    state = sim.get_state() or {}
    assert state["current_turn"] == 1
    assert sim.db.scalar("SELECT COUNT(*) FROM agent_calls") == 0
    assert sim.db.scalar("SELECT COUNT(*) FROM orders") == 0
    assert sim.db.scalar("SELECT COUNT(*) FROM timeline_events") == 0
    assert sim.accounting.cash() == 25_000.0

    sim.llm.responder = noop_responder
    for role in sim.clients:
        sim.clients[role] = sim.llm
    retry = sim.run_turn()
    assert retry["ok"] is True
    assert (sim.get_state() or {})["current_turn"] == 2
    assert sim.db.scalar("SELECT COUNT(*) FROM agent_calls") > 0


def test_infrastructure_llm_error_aborts_turn_without_partial_writes(tmp_path: Path) -> None:
    def responder(system_prompt: str, user_prompt: str) -> Any:
        if "Oracle du Marché" in system_prompt:
            turn = int(re.search(r"TOUR (\d+)", user_prompt).group(1))
            return {
                "reflexion_interne": "Commande créée avant la panne.",
                "nouveaux_ordres": [
                    {
                        "client_name": "Client Panne",
                        "product_code": "V1",
                        "quantity": 1,
                        "unit_price": 450.0,
                        "due_turn": turn + 3,
                        "penalty_per_late_turn": 100.0,
                    }
                ],
                "evenement": None,
            }
        raise LLMError("Google Gemini — limite de débit atteinte (HTTP 429).")

    sim = make_sim(tmp_path, responder)
    result = sim.run_turn()
    assert result["ok"] is False
    assert "limite de débit" in result["error"]
    state = sim.get_state() or {}
    assert state["current_turn"] == 1
    assert sim.db.scalar("SELECT COUNT(*) FROM orders") == 0
    assert sim.db.scalar("SELECT COUNT(*) FROM agent_calls") == 0
    assert sim.db.scalar("SELECT COUNT(*) FROM audit_log") == 0
    assert sim.db.scalar("SELECT COUNT(*) FROM timeline_events") == 0
    assert sim.accounting.cash() == 25_000.0
    assert sim.checkpoint_path.exists() is False

    sim.llm.responder = noop_responder
    for role in sim.clients:
        sim.clients[role] = sim.llm
    assert sim.run_turn()["ok"] is True
    assert (sim.get_state() or {})["current_turn"] == 2


def test_startup_restores_turn_checkpoint_after_crash(tmp_path: Path) -> None:
    sim = make_sim(tmp_path, noop_responder)
    sim.db.backup_to(sim.checkpoint_path)
    sim.db.execute(
        "INSERT INTO orders (turn_created, client_name, product_code, quantity, unit_price, due_turn, "
        "penalty_per_late_turn, status) VALUES (1, 'Écriture partielle', 'V1', 1, 500.0, 4, 100.0, 'PROPOSED')"
    )
    sim.db.execute("UPDATE simulation_state SET current_turn = 7 WHERE id = 1")
    sim.db.close()

    config = {
        "simulation": {
            "protocol": "linear",
            "max_turns": 5,
            "event_probability": 0.0,
            "auto_delay_seconds": 0.0,
            "random_seed": 42,
        },
        "llm": {
            "provider": "ollama",
            "model": "scripted-mock",
            "base_url": "http://mock",
            "temperature": 0.0,
            "timeout_seconds": 10,
            "max_retries": 2,
            "num_predict": 1000,
            "num_ctx": 4096,
            "think": False,
        },
    }
    restored = Simulator(config, db_path=tmp_path / "test.db", llm_client=ScriptedLLM(noop_responder), reset=False)
    restored.report_path = tmp_path / "rapport_autopsie.md"
    assert restored.db.scalar("SELECT COUNT(*) FROM orders WHERE client_name = 'Écriture partielle'") == 0
    assert (restored.get_state() or {})["current_turn"] == 1
    assert restored.checkpoint_path.exists() is False


def test_simulator_routes_calls_to_per_role_clients_and_records_model(tmp_path: Path) -> None:
    oracle_llm = ScriptedLLM(noop_responder)
    oracle_llm.model = "oracle-model"
    oracle_llm.provider = "openai"
    worker_llm = ScriptedLLM(noop_responder)
    worker_llm.model = "worker-model"
    worker_llm.provider = "ollama"
    clients: dict[str, Any] = {role: worker_llm for role in D.AGENT_ROLES}
    clients["MJ"] = oracle_llm
    config = {
        "simulation": {
            "protocol": "linear",
            "max_turns": 2,
            "event_probability": 0.0,
            "auto_delay_seconds": 0.0,
            "random_seed": 42,
        },
        "llm": {
            "provider": "ollama",
            "model": "worker-model",
            "base_url": "http://mock",
            "temperature": 0.0,
            "timeout_seconds": 10,
            "max_retries": 2,
            "num_predict": 1000,
            "num_ctx": 4096,
            "think": False,
        },
    }
    sim = Simulator(config, db_path=tmp_path / "roles.db", llm_clients=clients, reset=True)
    sim.report_path = tmp_path / "rapport_autopsie.md"
    result = sim.run_turn()
    assert result["ok"] is True
    assert oracle_llm.calls and worker_llm.calls
    oracle_rows = sim.db.query("SELECT provider, model FROM agent_calls WHERE role = 'MJ'")
    assert oracle_rows and all(r["provider"] == "openai" and r["model"] == "oracle-model" for r in oracle_rows)
    worker_rows = sim.db.query("SELECT provider, model FROM agent_calls WHERE role != 'MJ'")
    assert worker_rows and all(r["provider"] == "ollama" and r["model"] == "worker-model" for r in worker_rows)
    snap = sim.snapshot()
    assert snap["config"]["roles"]["MJ"]["model"] == "oracle-model"
    assert snap["config"]["roles"]["MJ"]["provider"] == "openai"
    assert snap["config"]["roles"]["KARIM"]["model"] == "worker-model"
    assert all(row["provider"] == "openai" for row in snap["agent_calls"] if row["role"] == "MJ")
