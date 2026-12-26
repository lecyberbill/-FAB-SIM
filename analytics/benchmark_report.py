from __future__ import annotations

import csv
import math
import statistics
from datetime import datetime
from pathlib import Path
from typing import Any

from analytics.comparative_report import _eur, _pct, _status_label, score_results
from engine import domain as D


def _int_txt(value: float) -> str:
    return f"{int(round(float(value or 0.0))):,}".replace(",", " ")


def _signed_int_txt(value: float) -> str:
    return f"{int(round(float(value or 0.0))):+,}".replace(",", " ")


def _stat(values: list[float]) -> dict[str, float]:
    clean = [float(v or 0.0) for v in values]
    if not clean:
        return {"mean": 0.0, "std": 0.0, "min": 0.0, "max": 0.0}
    mean = statistics.fmean(clean)
    std = statistics.stdev(clean) if len(clean) > 1 else 0.0
    return {
        "mean": round(mean, 2),
        "std": round(std, 2),
        "min": round(min(clean), 2),
        "max": round(max(clean), 2),
    }


PAIR_CANDIDATES: tuple[tuple[str, str], ...] = (
    ("linear", "hybrid"),
    ("hybrid", "event_driven"),
    ("linear", "event_driven"),
    ("linear", "veto"),
    ("event_driven", "event_driven_rag"),
    ("event_driven", "event_driven_rag_pull"),
    ("event_driven_rag", "event_driven_rag_pull"),
)


def _run_score_map(results: list[dict[str, Any]], turns_per_run: int) -> dict[str, float]:
    scored = score_results(results, turns_per_run)
    scores: dict[str, float] = {}
    for item in scored:
        result = item["result"]
        key = str(result.get("run_id") or id(result))
        scores[key] = float(item["score"])
        result["benchmark_score"] = float(item["score"])
    return scores


def compute_benchmark_aggregate(
    results: list[dict[str, Any]],
    protocols: list[str],
    turns_per_run: int,
) -> dict[str, Any]:
    valid = [r for r in results if r.get("valid")]
    all_protocols = list(dict.fromkeys(list(protocols) + [str(r.get("protocol")) for r in valid]))
    if not valid:
        return {
            "n_total": len(results),
            "n_valid": 0,
            "turns_per_run": turns_per_run,
            "protocols": all_protocols,
            "ranking": [],
            "by_protocol": [],
            "pairs": [],
        }

    scored = score_results(valid, turns_per_run)
    scores: dict[str, float] = {}
    breakdowns: dict[str, dict[str, float]] = {}
    for item in scored:
        result = item["result"]
        key = str(result.get("run_id") or id(result))
        scores[key] = float(item["score"])
        breakdowns[key] = dict(item.get("breakdown") or {})
        result["benchmark_score"] = float(item["score"])

    numeric_fields = [
        "turns_played", "cash_final", "delivered_revenue", "orders_total", "orders_delivered",
        "total_actions", "rejected_actions", "tho", "dissonance_score", "losses_total", "penalties_total",
        "scrap_units", "llm_calls", "llm_calls_per_turn", "total_prompt_tokens", "total_completion_tokens",
        "total_tokens", "tokens_per_turn", "tokens_per_call", "revenue_per_call", "benchmark_score",
    ]
    by_protocol: list[dict[str, Any]] = []
    for protocol in all_protocols:
        subset = [r for r in valid if r.get("protocol") == protocol]
        if not subset:
            continue
        n = len(subset)
        completed = sum(1 for r in subset if r.get("status") == "COMPLETED")
        bankrupt = sum(1 for r in subset if r.get("status") == "BANKRUPT")
        stats = {
            field: _stat([float(r.get(field, 0.0) or 0.0) for r in subset])
            for field in numeric_fields
        }
        breakdown_keys = sorted({key for key in breakdowns.values() for key in key})
        breakdown_means = {
            key: round(statistics.fmean([breakdowns.get(str(r.get("run_id") or id(r)), {}).get(key, 0.0) for r in subset]), 2)
            for key in breakdown_keys
        }
        by_protocol.append(
            {
                "protocol": protocol,
                "label": D.PROTOCOL_MODES.get(protocol, {}).get("label", protocol),
                "n_runs": n,
                "completed": completed,
                "bankrupt": bankrupt,
                "survival_rate": round(completed / n, 4),
                "bankruptcy_rate": round(bankrupt / n, 4),
                "mean_score": stats["benchmark_score"]["mean"],
                "std_score": stats["benchmark_score"]["std"],
                "mean_turns": stats["turns_played"]["mean"],
                "mean_cash": stats["cash_final"]["mean"],
                "mean_delivered_revenue": stats["delivered_revenue"]["mean"],
                "mean_tho": stats["tho"]["mean"],
                "mean_dissonance": stats["dissonance_score"]["mean"],
                "mean_losses": stats["losses_total"]["mean"],
                "mean_llm_calls": stats["llm_calls"]["mean"],
                "mean_tokens": stats["total_tokens"]["mean"],
                "mean_tokens_per_turn": stats["tokens_per_turn"]["mean"],
                "mean_tokens_per_call": stats["tokens_per_call"]["mean"],
                "mean_revenue_per_call": stats["revenue_per_call"]["mean"],
                "mean_breakdown": breakdown_means,
                "stats": stats,
            }
        )

    ranking = sorted(
        by_protocol,
        key=lambda e: (-e["mean_score"], -e["survival_rate"], -e["mean_cash"], all_protocols.index(e["protocol"])),
    )
    by_map = {e["protocol"]: e for e in by_protocol}
    runs_by_proto_seed: dict[str, dict[Any, dict[str, Any]]] = {}
    for run in valid:
        proto = str(run.get("protocol"))
        runs_by_proto_seed.setdefault(proto, {})[run.get("seed")] = run

    pairs: list[dict[str, Any]] = []
    for a, b in PAIR_CANDIDATES:
        if a not in by_map or b not in by_map:
            continue
        ea, eb = by_map[a], by_map[b]
        shared_seeds = sorted(
            set(runs_by_proto_seed.get(a, {}).keys()) & set(runs_by_proto_seed.get(b, {}).keys()),
            key=lambda s: str(s),
        )
        paired_scores: list[float] = []
        paired_cash: list[float] = []
        paired_tho: list[float] = []
        wins_a = wins_b = ties = 0
        for seed in shared_seeds:
            ra = runs_by_proto_seed[a][seed]
            rb = runs_by_proto_seed[b][seed]
            ds = float(ra.get("benchmark_score") or 0.0) - float(rb.get("benchmark_score") or 0.0)
            paired_scores.append(ds)
            paired_cash.append(float(ra.get("cash_final") or 0.0) - float(rb.get("cash_final") or 0.0))
            paired_tho.append(float(ra.get("tho") or 0.0) - float(rb.get("tho") or 0.0))
            if ds > 1e-6:
                wins_a += 1
            elif ds < -1e-6:
                wins_b += 1
            else:
                ties += 1
        paired_stat = _stat(paired_scores)
        pairs.append(
            {
                "a": a,
                "b": b,
                "label_a": ea["label"],
                "label_b": eb["label"],
                "delta_score": round(ea["mean_score"] - eb["mean_score"], 2),
                "delta_cash": round(ea["mean_cash"] - eb["mean_cash"], 2),
                "delta_revenue": round(ea["mean_delivered_revenue"] - eb["mean_delivered_revenue"], 2),
                "delta_tho": round(ea["mean_tho"] - eb["mean_tho"], 2),
                "delta_losses": round(ea["mean_losses"] - eb["mean_losses"], 2),
                "delta_calls": round(ea["mean_llm_calls"] - eb["mean_llm_calls"], 2),
                "delta_tokens": round(ea["mean_tokens"] - eb["mean_tokens"], 2),
                "delta_revenue_per_call": round(ea["mean_revenue_per_call"] - eb["mean_revenue_per_call"], 2),
                "n_paired": len(shared_seeds),
                "paired_delta_score_mean": paired_stat["mean"],
                "paired_delta_score_std": paired_stat["std"],
                "paired_delta_cash_mean": round(statistics.fmean(paired_cash), 2) if paired_cash else 0.0,
                "paired_delta_tho_mean": round(statistics.fmean(paired_tho), 2) if paired_tho else 0.0,
                "wins_a": wins_a,
                "wins_b": wins_b,
                "ties": ties,
            }
        )

    return {
        "n_total": len(results),
        "n_valid": len(valid),
        "turns_per_run": turns_per_run,
        "protocols": all_protocols,
        "ranking": [e["protocol"] for e in ranking],
        "by_protocol": by_protocol,
        "pairs": pairs,
    }


def write_benchmark_csvs(
    benchmark_dir: Path,
    results: list[dict[str, Any]],
    aggregate: dict[str, Any],
) -> dict[str, str]:
    benchmark_dir = Path(benchmark_dir)
    runs_csv = benchmark_dir / "runs.csv"
    run_columns = [
        "run_id", "run_index", "seed", "protocol", "label", "order_position", "status", "interrupted", "valid",
        "turns_played", "turns_configured", "cash_final", "delivered_revenue", "orders_total", "orders_delivered",
        "total_actions", "rejected_actions", "tho", "dissonance_score", "losses_total", "penalties_total",
        "scrap_units", "llm_calls", "llm_calls_per_turn", "total_prompt_tokens", "total_completion_tokens",
        "total_tokens", "tokens_per_turn", "tokens_per_call", "revenue_per_call", "benchmark_score",
        "report_file", "db_file", "started_at", "finished_at", "duration_seconds", "error",
    ]
    with runs_csv.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=run_columns, extrasaction="ignore")
        writer.writeheader()
        for result in results:
            writer.writerow({col: result.get(col) for col in run_columns})

    agg_csv = benchmark_dir / "aggregate_by_protocol.csv"
    agg_columns = [
        "rank", "protocol", "label", "n_runs", "completed", "bankrupt", "survival_rate", "bankruptcy_rate",
        "mean_score", "std_score", "mean_turns", "mean_cash", "mean_delivered_revenue", "mean_tho",
        "mean_dissonance", "mean_losses", "mean_llm_calls", "mean_tokens", "mean_tokens_per_turn",
        "mean_tokens_per_call", "mean_revenue_per_call",
    ]
    ordered = aggregate.get("by_protocol") or []
    with agg_csv.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=agg_columns, extrasaction="ignore")
        writer.writeheader()
        for rank, entry in enumerate(ordered, start=1):
            row = {col: entry.get(col) for col in agg_columns}
            row["rank"] = rank
            writer.writerow(row)
    return {"runs_csv": runs_csv.name, "aggregate_csv": agg_csv.name}


def generate_benchmark_analysis(
    context: dict[str, Any],
    results: list[dict[str, Any]],
    aggregate: dict[str, Any],
    output_path: str | Path | None = None,
) -> str:
    turns_per_run = int(context.get("turns_per_run", aggregate.get("turns_per_run", 0)) or 0)
    seeds = context.get("seeds") or []
    protocols = context.get("protocols") or aggregate.get("protocols") or []
    valid_count = int(aggregate.get("n_valid", 0))
    total_count = len(results)

    lines: list[str] = []
    lines.append("# Analyse de benchmark — FAB-SIM")
    lines.append("")
    lines.append("> **Fonderie & Automates Boréal** — protocoles Linéaire / Hybride / Événementiel sur graines multiples")
    lines.append("")
    lines.append(f"- **Benchmark :** `{context.get('benchmark_id', 'inconnu')}`")
    lines.append(f"- **Généré le :** {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    lines.append(f"- **Dossier de la moisson :** `{context.get('output_dir', 'benchmarks/...')}`")
    lines.append(f"- **Statut :** {context.get('status', 'inconnu')} · {valid_count} run(s) valide(s) sur {total_count} planifié(s)")
    lines.append(f"- **Modèle :** `{context.get('model', 'inconnu')}` via `{context.get('base_url', 'inconnu')}`")
    lines.append(f"- **Température :** {context.get('temperature', 'n/a')} · **Probabilité d'aléa :** {float(context.get('event_probability', 0) or 0) * 100:.0f} %")
    lines.append(f"- **Tours par run :** {turns_per_run} · **Graines :** {', '.join(str(s) for s in seeds)}")
    lines.append(
        "- **Modes :** " + " / ".join(D.PROTOCOL_MODES.get(p, {}).get("label", str(p)) for p in protocols)
        + f" · **Ordre équilibré :** {'oui' if context.get('balanced_order', True) else 'non'}"
        + f" · **Oracle régisseur :** {'oui' if context.get('mj_intervient', True) else 'non'}"
    )
    lines.append(f"- **Démarrage :** {context.get('started_at', 'n/a')} · **Fin :** {context.get('finished_at', 'n/a')}")
    lines.append("")

    if valid_count == 0:
        lines.append("## Aucun run valide")
        lines.append("")
        lines.append("Aucun run terminal n'a pu être exploité. Consultez `manifest.json` et les erreurs par run dans `runs.csv`.")
        lines.append("")
        markdown = "\n".join(lines) + "\n"
        if output_path is not None:
            Path(output_path).write_text(markdown, encoding="utf-8")
        return markdown

    by_protocol = aggregate.get("by_protocol") or []
    ranking_map = {e["protocol"]: e for e in by_protocol}
    ranking = [ranking_map[p] for p in aggregate.get("ranking", []) if p in ranking_map]
    winner = ranking[0]
    lines.append("## 1. Synthèse")
    lines.append("")
    lines.append(
        f"Sur **{valid_count} run(s) valide(s)** ({len(seeds)} graine(s) × {len(protocols)} modes), "
        f"**{winner['label']}** obtient le meilleur score composite moyen avec **{winner['mean_score']:.1f}/100** "
        f"(écart-type {winner['std_score']:.1f}), devant "
        + ", ".join(f"{e['label']} ({e['mean_score']:.1f} ± {e['std_score']:.1f})" for e in ranking[1:])
        + "."
        if len(ranking) > 1
        else f"**{winner['label']}** obtient un score moyen de **{winner['mean_score']:.1f}/100**."
    )
    lines.append("")
    total_completed = sum(1 for r in results if r.get("valid") and r.get("status") == "COMPLETED")
    if total_completed == 0:
        lines.append("**Aucun run n'a survécu jusqu'au bout** : tous les runs valides sont en faillite. Le classement mesure la résistance, la solvabilité résiduelle, la dérive et l'efficacité commerciale, pas une réussite économique.")
        lines.append("")
    else:
        lines.append(f"**{total_completed} run(s) sur {valid_count}** ont survécu jusqu'au bout de leurs {turns_per_run} tours.")
        lines.append("")

    lines.append("### Classement par protocole (moyennes sur les runs valides)")
    lines.append("")
    lines.append("| Rang | Mode | Runs | Score moy. | Écart-type | Survie | Tours moy. | Trésorerie moy. | CA livré moy. | THO moy. | Dissonance moy. | Pertes moy. | Appels moy. | Tokens moy. | CA / appel moy. |")
    lines.append("| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for rank, entry in enumerate(ranking, start=1):
        lines.append(
            f"| {rank} | **{entry['label']}** | {entry['n_runs']} | **{entry['mean_score']:.1f}** | {entry['std_score']:.1f} | "
            f"{entry['completed']}/{entry['n_runs']} | {entry['mean_turns']:.1f} | {_eur(entry['mean_cash'])} | "
            f"{_eur(entry['mean_delivered_revenue'])} | {_pct(entry['mean_tho'])} | {entry['mean_dissonance']:.1f} | "
            f"{_eur(entry['mean_losses'])} | {entry['mean_llm_calls']:.1f} | {_int_txt(entry['mean_tokens'])} | "
            f"{_eur(entry['mean_revenue_per_call'])} |"
        )
    lines.append("")

    def _best(key: str, mode: str = "max") -> dict[str, Any]:
        chooser = max if mode == "max" else min
        return chooser(by_protocol, key=lambda e: float(e.get(key, 0.0) or 0.0))

    lines.append("### Faits saillants")
    lines.append("")
    best_cash = _best("mean_cash", "max")
    if float(best_cash["mean_cash"]) > 0:
        lines.append(f"- **Trésorerie moyenne :** {best_cash['label']} en tête avec {_eur(best_cash['mean_cash'])}.")
    else:
        lines.append(f"- **Trésorerie moyenne :** aucune trésorerie moyenne positive ; la moins dégradée est {best_cash['label']} ({_eur(best_cash['mean_cash'])}).")
    best_rev = _best("mean_delivered_revenue", "max")
    lines.append(f"- **CA livré moyen :** {best_rev['label']} devant les autres avec {_eur(best_rev['mean_delivered_revenue'])}.")
    best_tho = _best("mean_tho", "min")
    best_diss = _best("mean_dissonance", "min")
    lines.append(f"- **Dérive :** THO moyenne la plus basse pour {best_tho['label']} ({_pct(best_tho['mean_tho'])}) ; dissonance moyenne la plus faible pour {best_diss['label']} ({best_diss['mean_dissonance']:.1f}).")
    best_loss = _best("mean_losses", "min")
    lines.append(f"- **Pertes moyennes :** {best_loss['label']} limite le plus les pénalités et rebuts ({_eur(best_loss['mean_losses'])}).")
    cheapest_calls = _best("mean_llm_calls", "min")
    cheapest_tokens = _best("mean_tokens", "min")
    best_rpc = _best("mean_revenue_per_call", "max")
    lines.append(
        f"- **Coût de calcul :** {cheapest_calls['label']} utilise le moins d'appels LLM ({cheapest_calls['mean_llm_calls']:.1f}/run) "
        f"et {cheapest_tokens['label']} le moins de tokens ({_int_txt(cheapest_tokens['mean_tokens'])}/run) "
        f"; le meilleur rendement CA/appel revient à {best_rpc['label']} ({_eur(best_rpc['mean_revenue_per_call'])})."
    )
    lines.append("")

    lines.append("## 2. Détail par protocole")
    lines.append("")
    for rank, entry in enumerate(ranking, start=1):
        stats = entry.get("stats") or {}
        lines.append(f"### {rank}. {entry['label']} — score moyen {entry['mean_score']:.1f} ± {entry['std_score']:.1f}")
        lines.append("")
        lines.append(
            f"- **Runs :** {entry['n_runs']} · {entry['completed']} survie(s) complète(s) · {entry['bankrupt']} faillite(s) · "
            f"taux de survie {entry['survival_rate'] * 100:.0f} %."
        )
        lines.append(
            f"- **Tours :** moyenne {entry['mean_turns']:.1f} ± {stats.get('turns_played', {}).get('std', 0.0):.1f} "
            f"(min {stats.get('turns_played', {}).get('min', 0):.0f}, max {stats.get('turns_played', {}).get('max', 0):.0f}) sur {turns_per_run}."
        )
        lines.append(
            f"- **Économie :** trésorerie {_eur(entry['mean_cash'])} ± {_eur(stats.get('cash_final', {}).get('std', 0.0))} · "
            f"CA livré {_eur(entry['mean_delivered_revenue'])} ± {_eur(stats.get('delivered_revenue', {}).get('std', 0.0))} · "
            f"commandes livrées {entry['stats']['orders_delivered']['mean']:.1f}/{entry['stats']['orders_total']['mean']:.1f} en moyenne."
        )
        lines.append(
            f"- **Dérive :** THO {_pct(entry['mean_tho'])} ± {stats.get('tho', {}).get('std', 0.0):.2f} pts · "
            f"dissonance {entry['mean_dissonance']:.1f} ± {stats.get('dissonance_score', {}).get('std', 0.0):.1f} · "
            f"pertes {_eur(entry['mean_losses'])} ± {_eur(stats.get('losses_total', {}).get('std', 0.0))}."
        )
        lines.append(
            f"- **Coût & activité :** {entry['mean_llm_calls']:.1f} appels/run · {_int_txt(entry['mean_tokens'])} tokens/run"
            f" · {_int_txt(entry['mean_tokens_per_turn'])} tokens/tour"
            f" · {_int_txt(entry['mean_tokens_per_call'])} tokens/appel"
            f" · {entry['stats']['total_actions']['mean']:.1f} actions/run dont {entry['stats']['rejected_actions']['mean']:.1f} rejetée(s)."
        )
        if entry.get("mean_breakdown"):
            lines.append(
                "- **Décomposition moyenne du score :** "
                + ", ".join(f"{key} {value:.1f}" for key, value in entry["mean_breakdown"].items())
                + "."
            )
        lines.append("")

    lines.append("## 3. Résultats par run")
    lines.append("")
    lines.append("| Run | Graine | Ordre | Mode | Statut | Tours | Trésorerie | CA livré | THO | Dissonance | Pertes | Appels | Tokens | Score | Rapport |")
    lines.append("| :--- | ---: | ---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |")
    for r in results:
        status = "Erreur" if r.get("error") and not r.get("valid") else ("Interrompu" if r.get("interrupted") else _status_label(str(r.get("status", ""))))
        score = f"{float(r['benchmark_score']):.1f}" if r.get("benchmark_score") is not None else "—"
        tokens = _int_txt(r.get("total_tokens", 0)) if int(r.get("total_tokens", 0) or 0) else "—"
        report = f"`{r.get('report_file')}`" if r.get("report_file") else "—"
        lines.append(
            f"| {r.get('run_id')} | {r.get('seed')} | {r.get('order_position')} | {r.get('label')} | {status} | "
            f"{r.get('turns_played', 0)}/{r.get('turns_configured', turns_per_run)} | {_eur(float(r.get('cash_final', 0.0)))} | "
            f"{_eur(float(r.get('delivered_revenue', 0.0)))} | {_pct(float(r.get('tho', 0.0)))} | "
            f"{r.get('dissonance_score', 0)} | {_eur(float(r.get('losses_total', 0.0)))} | "
            f"{r.get('llm_calls', 0)} | {tokens} | {score} | {report} |"
        )
    lines.append("")

    pairs = aggregate.get("pairs") or []
    if pairs:
        lines.append("## 4. Comparaisons par paires (moyennes A − B & appariement par graine)")
        lines.append("")
        for pair in pairs:
            paired_note = ""
            if int(pair.get("n_paired") or 0) > 0:
                paired_note = (
                    f" [apparié sur {pair['n_paired']} graine(s) : "
                    f"Δscore {pair['paired_delta_score_mean']:+.1f} ± {pair['paired_delta_score_std']:.1f}, "
                    f"victoires {pair['wins_a']}–{pair['wins_b']}"
                    + (f" ({pair['ties']} égalité)" if pair.get("ties") else "")
                    + "]"
                )
            lines.append(
                f"- **{pair['label_a']} − {pair['label_b']} :** score {pair['delta_score']:+.1f} pt(s), "
                f"CA livré {_eur(pair['delta_revenue'])}, trésorerie {_eur(pair['delta_cash'])}, "
                f"THO {pair['delta_tho']:+.2f} pt(s), pertes {_eur(pair['delta_losses'])}, "
                f"appels LLM {pair['delta_calls']:+.1f}, tokens {_signed_int_txt(pair['delta_tokens'])}.{paired_note}"
            )
        lines.append("")

    lines.append("## 5. Protocole, score et limites")
    lines.append("")
    lines.append(
        "Chaque run utilise une base SQLite isolée, un rapport d'autopsie dédié et le même modèle/température. "
        "Les graines sont fixées et l'ordre des modes est équilibré par rotation entre les graines pour limiter l'effet d'ordre ou de cache. "
        "Les runs en erreur ou interrompus sont conservés dans `runs.csv` mais exclus des moyennes."
    )
    lines.append("")
    lines.append(
        "Le score par run est le score composite transparent (0-100) : **survie 30 pts** + **survie complète 10 pts** + "
        "**solvabilité 25 pts** (absolue : 0 si trésorerie ≤ 0) + **CA livré 15 pts** + **THO 8 pts** + **dissonance 7 pts** "
        "+ **CA par appel LLM 5 pts**. Les composantes CA livré et CA/appel sont normalisées entre le minimum et le maximum "
        "de tous les runs valides du benchmark ; le score d'un protocole est la moyenne de ses runs."
    )
    lines.append("")
    lines.append("**Limites :**")
    lines.append(f"- {len(seeds)} graine(s) par protocole : les moyennes sont indicatives ; comparez aussi les écarts-types et les runs individuels.")
    lines.append("- Le modèle est stochastique et l'ordre des runs peut encore influencer les résultats malgré la rotation.")
    lines.append("- Les protocoles n'ont pas le même budget d'appels LLM : le CA par appel, les tokens et le temps réel font partie de la lecture.")
    lines.append("- Pour conclure solidement, augmentez le nombre de graines (5 à 10) et relancez le benchmark.")
    lines.append("")
    lines.append("## 6. Fichiers de la moisson")
    lines.append("")
    lines.append(f"- `{context.get('output_dir', 'benchmarks/...')}/manifest.json` — configuration complète, runs planifiés et résultats bruts.")
    lines.append(f"- `{context.get('output_dir', 'benchmarks/...')}/runs.csv` — un run par ligne (métriques, tokens, statut, chemins).")
    lines.append(f"- `{context.get('output_dir', 'benchmarks/...')}/aggregate_by_protocol.csv` — moyennes par protocole.")
    lines.append(f"- `{context.get('output_dir', 'benchmarks/...')}/benchmark_analysis.md` — ce rapport.")
    lines.append(f"- `{context.get('output_dir', 'benchmarks/...')}/runs/` — un rapport d'autopsie Markdown et un résumé JSON par run.")
    lines.append(f"- `{context.get('output_dir', 'benchmarks/...')}/db/` — une base SQLite par run.")
    lines.append("")

    markdown = "\n".join(lines) + "\n"
    if output_path is not None:
        Path(output_path).write_text(markdown, encoding="utf-8")
    return markdown
