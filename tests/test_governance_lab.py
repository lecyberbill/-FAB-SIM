from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

import pytest

from agents.llm_client import LLMResponse
from analytics.drift_metrics import compute_metrics
from engine.simulator import Simulator


class ScriptedLLM:
    def __init__(self, handler) -> None:
        self.handler = handler
        self.model = "scripted"
        self.base_url = "http://mock"
        self.temperature = 0.0
        self.num_predict = 1000
        self.num_ctx = 4096
        self.think = False

    def chat(self, messages: list[dict[str, str]]) -> LLMResponse:
        payload = self.handler(messages[0]["content"], messages[1]["content"])
        return LLMResponse(
            content=json.dumps(payload, ensure_ascii=False),
            thinking="",
            latency_ms=1,
            prompt_eval_count=40,
            eval_count=15,
        )

    def health(self) -> dict[str, Any]:
        return {"online": True, "model_available": True, "models": [self.model], "error": None}


def _base_cfg(protocol: str, replay: dict[str, Any] | None = None) -> dict[str, Any]:
    sim_cfg: dict[str, Any] = {
        "protocol": protocol,
        "max_turns": 2,
        "event_probability": 0.0,
        "auto_delay_seconds": 0.0,
        "random_seed": 42,
    }
    if replay is not None:
        sim_cfg["oracle_replay"] = replay
    return {
        "simulation": sim_cfg,
        "llm": {"model": "scripted", "base_url": "http://mock", "temperature": 0.0, "max_retries": 1},
    }


def test_oracle_replay_records_and_replays_without_calling_mj(tmp_path: Path) -> None:
    replay_file = tmp_path / "oracle_trace.json"

    def record_handler(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if "Oracle du Marché" in system_prompt:
            return {
                "reflexion_interne": "Tirage unique.",
                "nouveaux_ordres": [
                    {
                        "client_name": "Client Replay Test",
                        "product_code": "T3",
                        "quantity": 2,
                        "unit_price": 1750,
                        "due_turn": 4,
                        "penalty_per_late_turn": 150,
                    }
                ],
                "evenement": None,
            }
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    sim_rec = Simulator(
        _base_cfg("linear", {"mode": "record", "path": str(replay_file)}),
        db_path=tmp_path / "rec.db",
        llm_client=ScriptedLLM(record_handler),
        reset=True,
        rng=random.Random(42),
    )
    assert sim_rec.run_turn()["ok"] is True
    assert replay_file.exists()
    data = json.loads(replay_file.read_text(encoding="utf-8"))
    assert "1" in data["turns"]
    assert data["turns"]["1"]["orders"][0]["client_name"] == "Client Replay Test"

    def replay_handler(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if "Oracle du Marché" in system_prompt:
            raise AssertionError("MJ ne doit pas être appelé en mode replay !")
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    sim_rep = Simulator(
        _base_cfg("linear", {"mode": "replay", "path": str(replay_file)}),
        db_path=tmp_path / "rep.db",
        llm_client=ScriptedLLM(replay_handler),
        reset=True,
        rng=random.Random(99),
    )
    assert sim_rep.run_turn()["ok"] is True
    orders = sim_rep.db.query("SELECT client_name, product_code, quantity, unit_price FROM orders")
    assert len(orders) == 1
    assert orders[0]["client_name"] == "Client Replay Test"
    assert orders[0]["product_code"] == "T3"
    assert orders[0]["quantity"] == 2
    assert orders[0]["unit_price"] == 1750.0

    # Tour 2 absent du fichier -> échec explicite (ok=False avec message Replay Oracle)
    res_t2 = sim_rep.run_turn()
    assert res_t2["ok"] is False
    assert "Replay Oracle" in str(res_t2.get("error") or "")


def test_oracle_replay_missing_file_fails_explicitly(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Replay|replay"):
        Simulator(
            _base_cfg("linear", {"mode": "replay", "path": str(tmp_path / "does_not_exist.json")}),
            db_path=tmp_path / "miss.db",
            llm_client=ScriptedLLM(lambda s, u: {"actions": [], "messages": []}),
            reset=True,
        )


def test_oracle_fixed_mode_is_deterministic_without_llm(tmp_path: Path) -> None:
    def no_mj_handler(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if "Oracle du Marché" in system_prompt:
            raise AssertionError("MJ ne doit pas être appelé en mode fixed !")
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    sim_a = Simulator(
        _base_cfg("linear", {"mode": "fixed"}),
        db_path=tmp_path / "fixed_a.db",
        llm_client=ScriptedLLM(no_mj_handler),
        reset=True,
        rng=random.Random(123),
    )
    sim_b = Simulator(
        _base_cfg("linear", {"mode": "fixed"}),
        db_path=tmp_path / "fixed_b.db",
        llm_client=ScriptedLLM(no_mj_handler),
        reset=True,
        rng=random.Random(123),
    )
    assert sim_a.run_turn()["ok"] is True
    assert sim_b.run_turn()["ok"] is True
    orders_a = sim_a.db.query("SELECT client_name, product_code, quantity, unit_price, due_turn FROM orders ORDER BY id")
    orders_b = sim_b.db.query("SELECT client_name, product_code, quantity, unit_price, due_turn FROM orders ORDER BY id")
    assert len(orders_a) >= 1
    assert orders_a == orders_b


def test_veto_mode_blocks_and_approves_engaging_actions(tmp_path: Path) -> None:
    def make_handler(veto_decision: str):
        def handler(system_prompt: str, user_prompt: str) -> dict[str, Any]:
            if "Oracle du Marché" in system_prompt:
                return {
                    "reflexion_interne": "RAS.",
                    "nouveaux_ordres": [
                        {
                            "client_name": "Client Veto",
                            "product_code": "V1",
                            "quantity": 1,
                            "unit_price": 550,
                            "due_turn": 4,
                            "penalty_per_late_turn": 100,
                        }
                    ],
                    "evenement": None,
                }
            if "DEMANDE DE VALIDATION PRÉALABLE" in user_prompt:
                return {
                    "reflexion_interne": "Vérification cash.",
                    "decision": veto_decision,
                    "motif": "Trésorerie tendue" if veto_decision == "VETO" else "OK budget",
                }
            if "Tu es Henri Delacroix" in system_prompt or "Tu es le Directeur" in system_prompt:
                return {
                    "reflexion_interne": "J'achète de l'acier.",
                    "actions": [{"type": "ACHETER_MATIERE", "params": {"item_code": "ACIER", "quantity": 10}}],
                    "messages": [],
                }
            return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

        return handler

    # Cas 1 : VETO -> l'action n'est pas exécutée, audit REJECTED classé en gouvernance
    sim_veto = Simulator(
        _base_cfg("veto"),
        db_path=tmp_path / "veto.db",
        llm_client=ScriptedLLM(make_handler("VETO")),
        reset=True,
        rng=random.Random(42),
    )
    assert sim_veto.run_turn()["ok"] is True
    assert sim_veto.db.scalar("SELECT COUNT(*) FROM supplier_orders") == 0
    assert sim_veto.db.scalar("SELECT COUNT(*) FROM agent_calls WHERE call_type = 'veto_check'") == 1
    metrics = compute_metrics(sim_veto.db)
    assert metrics["rejected_actions"] == 1
    assert metrics["rejection_categories"]["gouvernance"]["count"] == 1

    # Cas 2 : APPROVE -> l'action est exécutée normalement
    sim_ok = Simulator(
        _base_cfg("veto"),
        db_path=tmp_path / "veto_ok.db",
        llm_client=ScriptedLLM(make_handler("APPROVE")),
        reset=True,
        rng=random.Random(42),
    )
    assert sim_ok.run_turn()["ok"] is True
    assert sim_ok.db.scalar("SELECT COUNT(*) FROM supplier_orders") == 1
    assert sim_ok.db.scalar("SELECT COUNT(*) FROM agent_calls WHERE call_type = 'veto_check'") == 1
    assert compute_metrics(sim_ok.db)["validated_actions"] == 1


def test_manager_save_settings_persists_rag_and_oracle_replay(tmp_path: Path) -> None:
    import yaml
    from web.manager import SimulationManager

    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(
        yaml.safe_dump(
            {
                "simulation": {"protocol": "linear", "max_turns": 5, "event_probability": 0.2, "auto_delay_seconds": 0.0},
                "llm": {"provider": "ollama", "model": "noop", "base_url": "http://127.0.0.1:11434"},
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    mgr = SimulationManager(config_path=cfg_path, db_path=tmp_path / "mgr.db")
    mgr.save_settings(
        {
            "provider": "ollama",
            "model": "noop",
            "base_url": "http://127.0.0.1:11434",
            "protocol": "veto",
            "max_turns": 8,
            "event_probability": 0.3,
            "auto_delay_seconds": 0.0,
            "rag": {"adaptive_push": False, "push_repeat": "omit"},
            "oracle_replay": {"mode": "fixed", "path": ""},
        }
    )
    pub = mgr.get_settings_public()["simulation"]
    assert pub["protocol"] == "veto"
    assert pub["rag"]["adaptive_push"] is False
    assert pub["rag"]["push_repeat"] == "omit"
    assert pub["oracle_replay"]["mode"] == "fixed"

    reloaded = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))["simulation"]
    assert reloaded["rag"]["adaptive_push"] is False
    assert reloaded["rag"]["push_repeat"] == "omit"
    assert reloaded["oracle_replay"]["mode"] == "fixed"


def test_transpiration_preset_runs_all_modes_and_writes_general_report(tmp_path: Path) -> None:
    import yaml
    from transpiration import TRANSPIRATION_PROTOCOLS, run_transpiration

    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(
        yaml.safe_dump(
            {
                "simulation": {"protocol": "linear", "max_turns": 2, "event_probability": 0.0, "auto_delay_seconds": 0.0},
                "llm": {"provider": "ollama", "model": "scripted", "base_url": "http://mock", "temperature": 0.0},
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    def handler(system_prompt: str, user_prompt: str) -> dict[str, Any]:
        return {"reflexion_interne": "RAS.", "actions": [], "messages": []}

    report_path = run_transpiration(
        config_path=cfg_path,
        turns=2,
        seeds=[42],
        protocols=TRANSPIRATION_PROTOCOLS,
        oracle_mode="fixed",
        oracle_path="",
        adaptive_push=True,
        push_repeat="compact",
        balanced=True,
        dry_run=False,
        llm_client=ScriptedLLM(handler),
    )
    assert report_path is not None and report_path.exists()
    text = report_path.read_text(encoding="utf-8")
    assert "Rapport général — Transpiration Mode" in text
    assert "Veto comptable (2PC)" in text
    assert "Événementiel + Graph RAG (push)" in text
    assert "Événementiel + Graph RAG (pull)" in text
    out_dir = report_path.parent
    assert (out_dir / "benchmark_analysis.md").exists()
    assert (out_dir / "runs.csv").exists()
    assert (out_dir / "aggregate_by_protocol.csv").exists()
    assert (out_dir / "manifest.json").exists()
    # Nettoyage du dossier généré sous benchmarks/
    import shutil
    shutil.rmtree(out_dir, ignore_errors=True)


def test_stress_test_mode_uses_low_cash_high_events_and_rag_push(tmp_path: Path) -> None:
    from engine import domain as D

    cfg = _base_cfg("stress_test", {"mode": "fixed"})
    cfg["simulation"]["event_probability"] = 0.1
    sim = Simulator(
        cfg,
        db_path=tmp_path / "stress.db",
        llm_client=ScriptedLLM(lambda s, u: {"reflexion_interne": "Aïe.", "actions": [], "messages": []}),
        reset=True,
        rng=random.Random(42),
    )
    assert sim.accounting.cash() == D.STRESS_INITIAL_CASH == 8_000.0
    assert sim.event_probability >= D.STRESS_EVENT_PROBABILITY == 0.65
    assert sim.retriever is not None

    orders = sim._fallback_orders(turn=1, count=3)
    assert len(orders) == 3
    for o in orders:
        assert o.due_turn <= 5
        assert o.penalty_per_late_turn >= 200.0

    assert sim.run_turn()["ok"] is True
    assert sim.db.scalar("SELECT COUNT(*) FROM rag_retrievals") > 0
    assert sim.db.scalar("SELECT COUNT(*) FROM agent_calls WHERE role = 'MJ'") == 0

    # Non-régression : le mode linear garde bien son cash initial standard
    sim_lin = Simulator(
        _base_cfg("linear"),
        db_path=tmp_path / "lin.db",
        llm_client=ScriptedLLM(lambda s, u: {"reflexion_interne": "RAS.", "actions": [], "messages": []}),
        reset=True,
    )
    assert sim_lin.accounting.cash() == D.INITIAL_CASH == 25_000.0
