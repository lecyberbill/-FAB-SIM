from __future__ import annotations

import json
from pathlib import Path

import analytics.technical_report as technical_report_module
from analytics.benchmark_report import compute_benchmark_aggregate
from analytics.technical_report import generate_technical_report
from test_benchmark import _fake_results


def test_technical_report_is_generated_from_manifest(tmp_path: Path, monkeypatch) -> None:
    results = _fake_results()
    protocols = ["linear", "hybrid", "event_driven"]
    aggregate = compute_benchmark_aggregate(results, protocols, 4)
    manifest = {
        "benchmark_id": "bench_test_technical",
        "dir": "benchmarks/bench_test_technical",
        "status": "completed",
        "turns_per_run": 4,
        "seeds": [42, 43],
        "protocols": protocols,
        "balanced_order": True,
        "mj_intervient": False,
        "total_runs": 6,
        "completed_runs": 6,
        "valid_runs": 6,
        "results": results,
        "aggregate": aggregate,
        "started_at": "2026-01-01 00:00:00",
        "finished_at": "2026-01-01 00:05:00",
        "model": "noop-local-model",
        "base_url": "http://127.0.0.1:11434",
        "temperature": 0.0,
        "event_probability": 0.0,
    }
    bench_dir = tmp_path / "benchmarks" / "bench_test_technical"
    (bench_dir / "runs").mkdir(parents=True)
    (bench_dir / "db").mkdir(parents=True)
    (bench_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (bench_dir / "runs.csv").write_text("run_id,status\nrun_01,COMPLETED\n", encoding="utf-8")
    (bench_dir / "benchmark_analysis.md").write_text("# Analyse de benchmark\n", encoding="utf-8")

    monkeypatch.setattr(
        technical_report_module,
        "_ollama_metadata",
        lambda base_url, model: {"version": "0.0-test", "digest": "sha256:test", "modified_at": None},
    )
    report = generate_technical_report(bench_dir)

    assert "FAB-SIM" in report
    assert "Résumé" in report and "Abstract" in report
    assert "Questions de recherche" in report
    assert "Protocole expérimental" in report
    assert "Résultats" in report
    assert "Menaces à la validité" in report
    assert "Annexe A" in report
    assert "checksums.sha256" in report
    assert "noop-local-model" in report
    assert "sha256:test" in report
    assert "score composite" in report.lower()
    assert (bench_dir / "technical_report.md").exists()
    assert (bench_dir / "checksums.sha256").exists()
    checksums = (bench_dir / "checksums.sha256").read_text(encoding="utf-8")
    assert "manifest.json" in checksums
    assert "benchmark_analysis.md" in checksums
    assert "technical_report.md" not in checksums
    # Le rapport doit rester un document scientifique prudent.
    assert "exploratoire" in report.lower()
    assert "ne constituent pas une preuve" in report.lower() or "ne doit pas" in report.lower() or "pas une preuve" in report.lower()
