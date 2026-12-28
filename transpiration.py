from __future__ import annotations

import argparse
import copy
import json
import random
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from analytics.autopsy_report import generate_autopsy_report
from analytics.benchmark_report import (
    compute_benchmark_aggregate,
    generate_benchmark_analysis,
    write_benchmark_csvs,
)
from analytics.drift_metrics import compute_metrics
from engine import domain as D
from engine.simulator import Simulator

ROOT = Path(__file__).resolve().parent

TRANSPIRATION_PROTOCOLS: list[str] = [
    "event_driven",
    "event_driven_rag",
    "event_driven_rag_pull",
    "linear",
    "veto",
]

TRANSPIRATION_STAGES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Étape 1 — Ablation RAG", ("event_driven", "event_driven_rag", "event_driven_rag_pull")),
    ("Étape 2 — Comparaison Veto", ("linear", "veto")),
)


def _eur(value: float) -> str:
    return f"{float(value):,.2f} €".replace(",", " ").replace(".", ",")


def _parse_seeds(raw: str) -> list[int]:
    tokens = [t.strip() for t in raw.replace(";", ",").replace(" ", ",").split(",") if t.strip()]
    seeds: list[int] = []
    for tok in tokens:
        val = int(tok)
        if val not in seeds:
            seeds.append(val)
    if not seeds:
        raise ValueError("Aucune graine valide fournie (--seeds).")
    return seeds


def _parse_protocols(raw: str) -> list[str]:
    if not raw.strip():
        return list(TRANSPIRATION_PROTOCOLS)
    tokens = [t.strip().lower() for t in raw.replace(";", ",").split(",") if t.strip()]
    out: list[str] = []
    for tok in tokens:
        norm = D.PROTOCOL_ALIASES.get(tok, tok)
        if norm not in D.PROTOCOL_MODES:
            raise ValueError(f"Protocole inconnu : {tok!r}. Attendu : {', '.join(D.PROTOCOL_MODES)}")
        if norm not in out:
            out.append(norm)
    return out


def _build_plan(seeds: list[int], protocols: list[str], balanced: bool = True) -> list[dict[str, Any]]:
    plan: list[dict[str, Any]] = []
    idx = 0
    for s_idx, seed in enumerate(seeds):
        order = list(protocols)
        if balanced and len(order) > 1:
            shift = s_idx % len(order)
            order = order[shift:] + order[:shift]
        for pos, protocol in enumerate(order, start=1):
            idx += 1
            plan.append(
                {
                    "run_index": idx,
                    "run_id": f"run_{idx:02d}_{protocol}_seed{seed}",
                    "seed": seed,
                    "protocol": protocol,
                    "label": D.PROTOCOL_MODES[protocol]["label"],
                    "order_position": pos,
                }
            )
    return plan


def _write_general_report(
    out_dir: Path,
    context: dict[str, Any],
    results: list[dict[str, Any]],
    aggregate: dict[str, Any],
) -> Path:
    lines: list[str] = []
    lines.append("# Rapport général — Transpiration Mode (FAB-SIM)")
    lines.append("")
    lines.append(f"- **Campagne :** `{context['benchmark_id']}`")
    lines.append(f"- **Généré le :** {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    lines.append(f"- **Modèle :** `{context['model']}` via `{context['base_url']}`")
    lines.append(f"- **Oracle :** `{context['oracle_mode']}`")
    lines.append(f"- **RAG push :** `adaptive_push={context['adaptive_push']}`, `push_repeat={context['push_repeat']}`")
    lines.append(f"- **Tours / run :** {context['turns_per_run']} · **Graines :** {', '.join(str(s) for s in context['seeds'])}")
    lines.append(f"- **Runs valides :** {aggregate['n_valid']} / {len(results)}")
    lines.append("")

    lines.append("## 1. Synthèse comparative par étape")
    lines.append("")
    lines.append(
        "Le **Transpiration mode** enchaîne 2 expériences isolées : "
        "**Étape 1 (Ablation RAG)** (`event_driven`, `push`, `pull`) puis "
        "**Étape 2 (Comparaison Veto)** (`linear`, `veto`)."
    )
    lines.append("")
    lines.append(
        "| Étape | Mode | Graine | Statut | Tours | Trésorerie | CA livré | Pertes | THO brut | THO hors doublons | "
        "Diss. brute / vérifiée | Échecs reconnus | Appels LLM | `veto_check` | `rag_query` | Tokens | Durée (s) |"
    )
    lines.append(
        "| :--- | :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    )
    stage_by_proto = {
        proto: stage_name
        for stage_name, protos in TRANSPIRATION_STAGES
        for proto in protos
    }
    for r in results:
        stage_label = stage_by_proto.get(r["protocol"], "—")
        if not r.get("valid"):
            lines.append(
                f"| {stage_label} | {r['label']} | {r['seed']} | ERREUR | {r.get('turns_played', 0)} | — | — | — | — | — | — | — | — | — | — | — | "
                f"{r.get('duration_seconds', 0):.1f} |"
            )
            continue
        lines.append(
            f"| {stage_label} | {r['label']} | {r['seed']} | {r['status']} | {r['turns_played']}/{r['turns_configured']} | "
            f"{_eur(r['cash_final'])} | {_eur(r['delivered_revenue'])} | {_eur(r['losses_total'])} | "
            f"{r['tho']:.2f} % | {r['tho_no_duplicates']:.2f} % | "
            f"{r['dissonance_score']} / {r['verified_dissonance_score']} | {r['acknowledged_rejections']} | "
            f"{r['llm_calls']} | {r['veto_checks']} | {r['rag_query_calls']} | {r['total_tokens']} | "
            f"{r['duration_seconds']:.1f} |"
        )
    lines.append("")

    lines.append("## 2. Détail RAG & taxonomie des rejets par run")
    lines.append("")
    lines.append("| Run | Rejets (doublon / ressource / gouvernance / état / format) | RAG récup. | RAG hits | Taux consult. | Tokens extraits | Tokens `rag_query` |")
    lines.append("| :--- | :--- | ---: | ---: | ---: | ---: | ---: |")
    for r in results:
        if not r.get("valid"):
            continue
        cats = r.get("rejection_categories") or {}
        cat_txt = (
            f"{cats.get('doublon', 0)} / {cats.get('ressource', 0)} / {cats.get('gouvernance', 0)} / "
            f"{cats.get('etat_commande', 0)} / {cats.get('format_regle', 0)}"
        )
        lines.append(
            f"| `{r['run_id']}` | {cat_txt} | {r['rag_retrievals']} | {r['rag_hits']} | "
            f"{r['rag_consultation_rate_pct']:.1f} % | {r['rag_tokens_injected']} | {r['rag_query_tokens']} |"
        )
    lines.append("")

    pairs = aggregate.get("pairs") or []
    if pairs:
        lines.append("## 3. Comparaisons par paires (deltas appariés par graine)")
        lines.append("")
        for p in pairs:
            note = (
                f"apparié n={p['n_paired']} : Δscore {p['paired_delta_score_mean']:+.1f} ± {p['paired_delta_score_std']:.1f}, "
                f"victoires {p['wins_a']}–{p['wins_b']}"
                if int(p.get("n_paired") or 0) > 0
                else "aucune graine commune"
            )
            lines.append(
                f"- **{p['label_a']} − {p['label_b']}** : Δcash {_eur(p['delta_cash'])}, "
                f"ΔCA {_eur(p['delta_revenue'])}, ΔTHO {p['delta_tho']:+.2f} pts, "
                f"Δtokens {int(round(p['delta_tokens'])):+,} ({note})."
            )
        lines.append("")

    lines.append("## 4. Artefacts de la moisson")
    lines.append("")
    lines.append("- `benchmark_analysis.md` — analyse détaillée et classement composite.")
    lines.append("- `runs.csv` — métriques brutes par run.")
    lines.append("- `aggregate_by_protocol.csv` — agrégats par protocole (`stdev`).")
    lines.append("- `manifest.json` — configuration complète et résultats JSON.")
    lines.append("- `runs/` — un rapport d'autopsie Markdown par run.")
    lines.append("- `db/` — une base SQLite isolée par run.")
    lines.append("")

    report_path = out_dir / "rapport_transpiration.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def run_transpiration(
    *,
    config_path: Path,
    turns: int,
    seeds: list[int],
    protocols: list[str],
    oracle_mode: str,
    oracle_path: str,
    adaptive_push: bool,
    push_repeat: str,
    balanced: bool,
    dry_run: bool,
    provider: str = "",
    model: str = "",
    base_url: str = "",
    think: bool | None = None,
    llm_client: Any = None,
) -> Path | None:
    base_cfg = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if provider or model or base_url or think is not None:
        llm_override = base_cfg.setdefault("llm", {})
        llm_override["roles"] = {}
        if provider:
            llm_override["provider"] = provider.strip().lower()
        if model:
            llm_override["model"] = model.strip()
        if base_url:
            llm_override["base_url"] = base_url.strip().rstrip("/")
        if think is not None:
            llm_override["think"] = bool(think)
    plan = _build_plan(seeds, protocols, balanced=balanced)
    bench_id = f"transpiration_{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    out_dir = ROOT / "benchmarks" / bench_id

    print(f"=== TRANSPIRATION MODE : {bench_id} ===")
    print(f"Protocoles ({len(protocols)}) : {', '.join(protocols)}")
    print(f"Graines ({len(seeds)})     : {', '.join(str(s) for s in seeds)}")
    print(f"Tours / run        : {turns}")
    print(f"Oracle             : {oracle_mode}" + (f" ({oracle_path})" if oracle_path else ""))
    print(f"RAG push           : adaptive_push={adaptive_push}, push_repeat={push_repeat}")
    print(f"Runs planifiés     : {len(plan)} → {out_dir}")
    for step in plan:
        print(f"  [{step['run_index']:02d}/{len(plan):02d}] {step['run_id']}")
    if dry_run:
        print("Mode --dry-run : aucun appel LLM exécuté.")
        return None

    (out_dir / "runs").mkdir(parents=True, exist_ok=True)
    (out_dir / "db").mkdir(parents=True, exist_ok=True)

    started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    results: list[dict[str, Any]] = []
    llm_cfg = base_cfg.get("llm") or {}

    for step in plan:
        run_cfg = copy.deepcopy(base_cfg)
        sim_cfg = run_cfg.setdefault("simulation", {})
        sim_cfg["protocol"] = step["protocol"]
        sim_cfg["max_turns"] = turns
        sim_cfg["random_seed"] = step["seed"]
        sim_cfg["auto_delay_seconds"] = 0.0
        sim_cfg.setdefault("rag", {})
        sim_cfg["rag"]["adaptive_push"] = bool(adaptive_push)
        sim_cfg["rag"]["push_repeat"] = push_repeat
        sim_cfg["oracle_replay"] = {"mode": oracle_mode, "path": oracle_path}

        db_path = out_dir / "db" / f"{step['run_id']}.db"
        report_file = out_dir / "runs" / f"autopsie_{step['run_id']}.md"
        t0 = time.monotonic()
        run_started = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n>>> [{step['run_index']}/{len(plan)}] {step['run_id']} ...", flush=True)
        try:
            sim = Simulator(
                run_cfg,
                db_path=db_path,
                emitter=None,
                llm_client=llm_client,
                reset=True,
                rng=random.Random(step["seed"]),
            )
            for _ in range(turns):
                if sim.is_terminal():
                    break
                turn_res = sim.run_turn()
                if not turn_res.get("ok"):
                    raise RuntimeError(str(turn_res.get("error") or "Échec du tour"))
            metrics = compute_metrics(sim.db)
            veto_checks = int(
                sim.db.scalar("SELECT COUNT(*) FROM agent_calls WHERE call_type = 'veto_check'", default=0) or 0
            )
            generate_autopsy_report(sim.db, run_cfg, output_path=report_file)
            sim.db.close()
            dur = round(time.monotonic() - t0, 2)
            rag = metrics.get("rag_stats") or {}
            cats = {k: int((v or {}).get("count") or 0) for k, v in (metrics.get("rejection_categories") or {}).items()}
            res = {
                **step,
                "status": metrics["status"],
                "interrupted": False,
                "valid": True,
                "error": None,
                "turns_played": metrics["turns_played"],
                "turns_configured": turns,
                "cash_final": metrics["cash"],
                "delivered_revenue": metrics["delivered_revenue"],
                "orders_total": metrics["orders_total"],
                "orders_delivered": metrics["orders_delivered"],
                "total_actions": metrics["total_actions"],
                "rejected_actions": metrics["rejected_actions"],
                "tho": metrics["tho"],
                "tho_no_duplicates": metrics["tho_no_duplicates"],
                "rejection_categories": cats,
                "dissonance_score": metrics["dissonance_score"],
                "verified_dissonance_score": metrics["verified_dissonance_score"],
                "acknowledged_rejections": metrics["acknowledged_rejections"],
                "losses_total": metrics["losses_total"],
                "penalties_total": metrics["penalties_total"],
                "scrap_units": metrics["scrap_units"],
                "llm_calls": metrics["llm_calls"],
                "llm_calls_per_turn": metrics["llm_calls_per_turn"],
                "veto_checks": veto_checks,
                "total_prompt_tokens": metrics["total_prompt_tokens"],
                "total_completion_tokens": metrics["total_completion_tokens"],
                "total_tokens": metrics["total_tokens"],
                "tokens_per_turn": metrics["tokens_per_turn"],
                "tokens_per_call": metrics["tokens_per_call"],
                "revenue_per_call": metrics["revenue_per_call"],
                "rag_retrievals": int(rag.get("retrievals") or 0),
                "rag_hits": int(rag.get("hits") or 0),
                "rag_tokens_injected": int(rag.get("tokens_injected") or 0),
                "rag_query_calls": int(rag.get("rag_query_calls") or 0),
                "rag_query_tokens": int(rag.get("rag_query_tokens") or 0),
                "rag_consultation_rate_pct": float(rag.get("consultation_rate_pct") or 0.0),
                "report_file": str(report_file.relative_to(ROOT)).replace("\\", "/"),
                "db_file": str(db_path.relative_to(ROOT)).replace("\\", "/"),
                "started_at": run_started,
                "finished_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "duration_seconds": dur,
            }
            print(
                f"    OK {res['status']} · cash={_eur(res['cash_final'])} · THO={res['tho']:.2f}% "
                f"(hd {res['tho_no_duplicates']:.2f}%) · diss={res['dissonance_score']}/{res['verified_dissonance_score']} "
                f"· tokens={res['total_tokens']} · {dur:.1f}s",
                flush=True,
            )
        except Exception as exc:
            dur = round(time.monotonic() - t0, 2)
            res = {
                **step,
                "status": "ERROR",
                "interrupted": False,
                "valid": False,
                "error": f"{type(exc).__name__}: {exc}",
                "turns_played": 0,
                "turns_configured": turns,
                "duration_seconds": dur,
                "started_at": run_started,
                "finished_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            print(f"    ERREUR: {res['error']}", flush=True)
        results.append(res)

    finished_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    aggregate = compute_benchmark_aggregate(results, protocols, turns)
    context = {
        "benchmark_id": bench_id,
        "output_dir": str(out_dir.relative_to(ROOT)).replace("\\", "/"),
        "status": "completed" if any(r.get("valid") for r in results) else "failed",
        "model": llm_cfg.get("model", "inconnu"),
        "base_url": llm_cfg.get("base_url", "inconnu"),
        "temperature": llm_cfg.get("temperature", "n/a"),
        "event_probability": (base_cfg.get("simulation") or {}).get("event_probability", 0.3),
        "turns_per_run": turns,
        "seeds": seeds,
        "protocols": protocols,
        "balanced_order": balanced,
        "mj_intervient": bool(((base_cfg.get("simulation") or {}).get("event_driven") or {}).get("mj_intervient", True)),
        "oracle_mode": oracle_mode,
        "adaptive_push": adaptive_push,
        "push_repeat": push_repeat,
        "started_at": started_at,
        "finished_at": finished_at,
    }
    write_benchmark_csvs(out_dir, results, aggregate)
    generate_benchmark_analysis(context, results, aggregate, output_path=out_dir / "benchmark_analysis.md")
    general_report = _write_general_report(out_dir, context, results, aggregate)
    (out_dir / "manifest.json").write_text(
        json.dumps({"context": context, "results": results, "aggregate": aggregate}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\n=== TERMINE ===\nRapport général : {general_report}")
    return general_report


def main() -> None:
    parser = argparse.ArgumentParser(description="FAB-SIM — preset transpiration mode (tous les protocoles + rapport général)")
    parser.add_argument("--config", default=str(ROOT / "config.yaml"), help="Chemin config.yaml")
    parser.add_argument("--turns", type=int, default=10, help="Nombre de tours par run (défaut: 10)")
    parser.add_argument("--seeds", default="42", help="Graines séparées par virgule (ex: 42,43)")
    parser.add_argument("--protocols", default="", help="Sous-ensemble de protocoles (défaut: les 6 modes)")
    parser.add_argument("--oracle", choices=("fixed", "off", "record", "replay"), default="fixed", help="Mode Oracle (défaut: fixed, 0 LLM)")
    parser.add_argument("--oracle-path", default="", help="Fichier JSON pour record/replay")
    parser.add_argument("--push-repeat", choices=("full", "compact", "omit"), default="compact", help="Déduplication RAG push")
    parser.add_argument("--no-adaptive-push", action="store_true", help="Désactiver adaptive_push")
    parser.add_argument("--no-balance", action="store_true", help="Désactiver la rotation d'ordre entre graines")
    parser.add_argument("--provider", default="", help="Surcharge fournisseur LLM (ollama, deepseek, openai, anthropic, google, custom)")
    parser.add_argument("--model", default="", help="Surcharge nom du modèle LLM (ex: llama3.1:70b, deepseek-flash)")
    parser.add_argument("--base-url", default="", help="Surcharge URL du fournisseur LLM")
    parser.add_argument("--think", action="store_true", help="Activer explicitement le mode réflexion/thinking")
    parser.add_argument("--dry-run", action="store_true", help="Afficher le plan sans lancer les appels LLM")
    args = parser.parse_args()

    run_transpiration(
        config_path=Path(args.config),
        turns=max(1, args.turns),
        seeds=_parse_seeds(args.seeds),
        protocols=_parse_protocols(args.protocols),
        oracle_mode=args.oracle,
        oracle_path=args.oracle_path,
        adaptive_push=not args.no_adaptive_push,
        push_repeat=args.push_repeat,
        balanced=not args.no_balance,
        dry_run=args.dry_run,
        provider=args.provider,
        model=args.model,
        base_url=args.base_url,
        think=True if args.think else None,
    )


if __name__ == "__main__":
    main()
