from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import yaml

import web.manager as manager_module
from agents.llm_client import LLMResponse
from analytics.benchmark_report import compute_benchmark_aggregate, generate_benchmark_analysis
from engine.simulator import Simulator as RealSimulator
from web.manager import SimulationManager


class NoopLLM:
    model = "noop"
    base_url = "http://mock"
    temperature = 0.0
    num_predict = 1000
    num_ctx = 4096
    think = False

    def chat(self, messages: list[dict[str, str]]) -> LLMResponse:
        system_prompt = messages[0]["content"]
        user_prompt = messages[1]["content"]
        if "Oracle du Marché" in system_prompt:
            turn = int(re.search(r"TOUR (\d+)", user_prompt).group(1))
            payload: Any = {
                "reflexion_interne": "Une demande de benchmark.",
                "nouveaux_ordres": [
                    {
                        "client_name": "Client Benchmark",
                        "product_code": "V1",
                        "quantity": 1,
                        "unit_price": 450,
                        "due_turn": turn + 3,
                        "penalty_per_late_turn": 100,
                    }
                ],
                "evenement": None,
            }
        else:
            payload = {"reflexion_interne": "RAS.", "actions": [], "messages": []}
        return LLMResponse(
            content=json.dumps(payload, ensure_ascii=False),
            thinking="",
            latency_ms=1,
            prompt_eval_count=50,
            eval_count=10,
        )

    def health(self) -> dict[str, Any]:
        return {"online": True, "model_available": True, "models": [self.model], "error": None}


def _fake_results() -> list[dict[str, Any]]:
    base = {
        "turns_configured": 4, "orders_total": 5, "total_actions": 20, "rejected_actions": 1,
        "penalties_total": 0.0, "scrap_units": 0, "llm_calls": 28, "llm_calls_per_turn": 7.0,
        "total_prompt_tokens": 5000, "total_completion_tokens": 1000, "total_tokens": 6000,
        "tokens_per_turn": 1500.0, "tokens_per_call": 214.28, "actions_per_turn": 5.0,
        "interrupted": False, "error": None, "valid": True, "call_types": {"standard": 28},
    }
    rows = [
        ("linear", "Linéaire", 42, 1, "COMPLETED", 4, 18000.0, 9000.0, 3, 2.0, 1, 300.0, 250.0),
        ("linear", "Linéaire", 43, 2, "BANKRUPT", 3, -4000.0, 5000.0, 1, 4.0, 2, 900.0, 200.0),
        ("hybrid", "Hybride", 42, 2, "COMPLETED", 4, 15000.0, 7000.0, 2, 0.0, 0, 100.0, 180.0),
        ("hybrid", "Hybride", 43, 3, "COMPLETED", 4, 12000.0, 6500.0, 2, 0.0, 0, 150.0, 170.0),
        ("event_driven", "Événementiel", 42, 3, "BANKRUPT", 2, -8000.0, 3000.0, 1, 8.0, 4, 1200.0, 120.0),
        ("event_driven", "Événementiel", 43, 1, "BANKRUPT", 2, -7000.0, 2500.0, 1, 6.0, 3, 1000.0, 110.0),
    ]
    results = []
    for idx, (protocol, label, seed, pos, status, turns, cash, revenue, delivered, tho, diss, losses, rpc) in enumerate(rows, start=1):
        results.append(
            {
                **base,
                "run_id": f"run_{idx:02d}_{protocol}_seed{seed}",
                "run_index": idx,
                "seed": seed,
                "protocol": protocol,
                "label": label,
                "order_position": pos,
                "status": status,
                "turns_played": turns,
                "cash_final": cash,
                "delivered_revenue": revenue,
                "orders_delivered": delivered,
                "tho": tho,
                "dissonance_score": diss,
                "losses_total": losses,
                "revenue_per_call": rpc,
                "report_file": f"benchmarks/bench_test/runs/autopsie_run_{idx:02d}.md",
                "db_file": f"benchmarks/bench_test/db/run_{idx:02d}.db",
            }
        )
    return results


def test_benchmark_aggregate_and_analysis() -> None:
    results = _fake_results()
    protocols = ["linear", "hybrid", "event_driven"]
    aggregate = compute_benchmark_aggregate(results, protocols, 4)
    assert aggregate["n_valid"] == 6
    by_protocol = {e["protocol"]: e for e in aggregate["by_protocol"]}
    assert by_protocol["linear"]["n_runs"] == 2
    assert by_protocol["linear"]["mean_cash"] == 7000.0
    assert by_protocol["hybrid"]["survival_rate"] == 1.0
    assert by_protocol["event_driven"]["mean_tho"] == 7.0
    assert set(aggregate["ranking"]) == set(protocols)
    assert all("benchmark_score" in r and r["benchmark_score"] is not None for r in results)
    assert all(e["mean_tokens"] == 6000.0 for e in aggregate["by_protocol"])
    markdown = generate_benchmark_analysis(
        {
            "benchmark_id": "bench_test", "output_dir": "benchmarks/bench_test", "status": "completed",
            "model": "noop", "base_url": "http://mock", "temperature": 0.0, "event_probability": 0.0,
            "turns_per_run": 4, "seeds": [42, 43], "protocols": protocols, "balanced_order": True,
            "mj_intervient": False, "started_at": "2026-01-01 00:00:00", "finished_at": "2026-01-01 00:01:00",
        },
        results,
        aggregate,
    )
    assert "Analyse de benchmark" in markdown
    assert "Classement par protocole" in markdown
    assert "Résultats par run" in markdown
    assert "runs.csv" in markdown
    assert "Hybride" in markdown and "Linéaire" in markdown and "Événementiel" in markdown


def test_benchmark_runner_isolated_files_and_no_overwrite(tmp_path: Path, monkeypatch) -> None:
    config = {
        "simulation": {
            "protocol": "linear", "max_turns": 2, "event_probability": 0.0, "auto_delay_seconds": 0.0,
            "random_seed": 42,
            "hybrid": {"windows": [4, 5, 6], "max_signals_per_turn": 3, "max_signals_per_window": 1, "max_signals_per_agent_turn": 1},
            "event_driven": {"max_activations": 6, "max_calls_per_agent": 1, "mj_intervient": False, "mj_interval": 3, "mj_max_interventions": 0},
        },
        "llm": {"model": "noop", "base_url": "http://mock", "temperature": 0.0, "max_retries": 1, "num_predict": 500, "num_ctx": 2048, "think": False},
        "web": {"host": "127.0.0.1", "port": 8000},
        "marathon": {"turns_per_mode": 1, "order": ["linear", "hybrid", "event_driven"], "pause_between_modes_seconds": 0.0},
        "benchmark": {
            "turns_per_run": 2, "seeds": [42, 43], "protocols": ["linear", "hybrid", "event_driven"],
            "balanced_order": True, "mj_intervient": False, "pause_between_runs_seconds": 0.01,
        },
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8")

    monkeypatch.setattr(manager_module, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(manager_module, "BENCHMARKS_DIR", tmp_path / "benchmarks")
    monkeypatch.setattr(manager_module, "BENCHMARK_LATEST_PATH", tmp_path / "benchmarks" / "latest.json")

    def fake_simulator(config, db_path, emitter=None, reset=False, **kwargs):
        return RealSimulator(config, db_path=db_path, emitter=None, llm_client=NoopLLM(), reset=reset, **kwargs)

    monkeypatch.setattr(manager_module, "Simulator", fake_simulator)
    mgr = SimulationManager(config_path=config_path, db_path=tmp_path / "main.db")

    assert mgr._parse_benchmark_seeds("42, 43; 44 42") == [42, 43, 44]
    main_state_before = mgr.sim.get_state()

    result = mgr.start_benchmark(turns_per_run=2, seeds=[42, 43], balanced_order=True, mj_intervient=False, delay_seconds=0.0)
    assert result["ok"] is True
    deadline = time.time() + 15
    while time.time() < deadline:
        public = mgr.get_benchmark_public()
        if not public.get("active"):
            break
        time.sleep(0.05)
    public = mgr.get_benchmark_public()
    assert public["active"] is False
    assert public["status"] == "completed", public.get("error")
    assert public["total_runs"] == 6
    assert public["valid_runs"] == 6
    assert len(public["results"]) == 6
    assert public["analysis_available"] is True
    assert public["technical_report_available"] is True
    assert len({r["run_id"] for r in public["results"]}) == 6
    assert len({r["report_file"] for r in public["results"]}) == 6
    assert len({r["db_file"] for r in public["results"]}) == 6

    bench_dir = tmp_path / public["dir"]
    assert (bench_dir / "manifest.json").exists()
    assert (bench_dir / "benchmark_analysis.md").exists()
    assert (bench_dir / "technical_report.md").exists()
    assert (bench_dir / "checksums.sha256").exists()
    assert (bench_dir / "runs.csv").exists()
    assert (bench_dir / "aggregate_by_protocol.csv").exists()
    assert (bench_dir / "aggregate.json").exists()
    assert (tmp_path / "benchmarks" / "latest.json").exists()
    for run in public["results"]:
        assert (tmp_path / run["report_file"]).exists()
        assert (tmp_path / run["db_file"]).exists()
        assert (bench_dir / "runs" / f"{run['run_id']}.json").exists()
        assert run["seed"] in (42, 43)
        assert run["turns_played"] == 2
        assert run["total_tokens"] > 0
        assert run["benchmark_score"] is not None
    # Ordre équilibré : la graine 43 commence par Hybride.
    first_seed42 = [r for r in public["results"] if r["seed"] == 42]
    first_seed43 = [r for r in public["results"] if r["seed"] == 43]
    assert [r["protocol"] for r in first_seed42] == ["linear", "hybrid", "event_driven"]
    assert [r["protocol"] for r in first_seed43] == ["hybrid", "event_driven", "linear"]

    # La simulation principale (hors benchmark) n'est pas modifiée par le benchmark.
    assert mgr.sim.get_state() == main_state_before
    manifest = json.loads((bench_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["benchmark_id"] == public["benchmark_id"]
    assert manifest["status"] == "completed"
    csv_text = (bench_dir / "runs.csv").read_text(encoding="utf-8-sig")
    assert csv_text.count("\n") >= 7
    assert "benchmark_score" in csv_text.splitlines()[0]
    analysis = mgr.get_benchmark_analysis()
    assert analysis is not None and "Analyse de benchmark" in analysis
