from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from engine import domain as D


def _eur(value: float) -> str:
    return f"{value:,.2f} €".replace(",", " ").replace(".", ",")


def _pct(value: float) -> str:
    return f"{float(value):.2f} %".replace(".", ",")


def _status_label(status: str) -> str:
    return {
        "BANKRUPT": "Faillite",
        "COMPLETED": "Survie complète",
        "RUNNING": "Interrompu en cours de route",
    }.get(str(status), str(status))


def _relative_positive(value: float, values: list[float]) -> float:
    """Normalisation 0..1 entre le min et le max ; 0 si tout est nul ou négatif."""
    if not values:
        return 0.0
    high, low = max(values), min(values)
    if high <= 0:
        return 0.0
    if abs(high - low) < 1e-9:
        return 1.0 if value > 0 else 0.0
    return max(0.0, min(1.0, (value - low) / (high - low)))


def score_results(results: list[dict[str, Any]], turns_per_mode: int) -> list[dict[str, Any]]:
    """Score composite transparent (0-100) : survie, solvabilité, économie, dérive et coût LLM.

    La solvabilité est absolue : une trésorerie nulle ou négative ne rapporte aucun point.
    Les composantes CA livré et CA/appel sont normalisées entre modes, avec 0 si tout est nul.
    """
    if not results:
        return []
    revenues = [float(r.get("delivered_revenue", 0.0)) for r in results]
    rpcs = [float(r.get("revenue_per_call", 0.0)) for r in results]
    scored: list[dict[str, Any]] = []
    for result in results:
        metrics = result.get("metrics") or {}
        turns = float(result.get("turns_played", metrics.get("turns_played", 0)) or 0)
        survival_rate = max(0.0, min(1.0, turns / max(1, turns_per_mode)))
        full_bonus = 1.0 if result.get("status") == "COMPLETED" else 0.0
        cash = float(result.get("cash_final", metrics.get("cash", 0.0)) or 0.0)
        revenue = float(result.get("delivered_revenue", metrics.get("delivered_revenue", 0.0)) or 0.0)
        rpc = float(result.get("revenue_per_call", metrics.get("revenue_per_call", 0.0)) or 0.0)
        tho = float(result.get("tho", metrics.get("tho", 0.0)) or 0.0)
        dissonance = float(result.get("dissonance_score", metrics.get("dissonance_score", 0)) or 0)
        survival_pts = 30.0 * survival_rate
        complete_pts = 10.0 * full_bonus
        solvency_pts = 25.0 * max(0.0, min(1.0, cash / 25_000.0))
        revenue_pts = 15.0 * _relative_positive(revenue, revenues)
        tho_pts = 8.0 * (1.0 - min(tho, 50.0) / 50.0)
        dissonance_pts = 7.0 * (1.0 - min(dissonance, 10.0) / 10.0)
        rpc_pts = 5.0 * _relative_positive(rpc, rpcs)
        total = survival_pts + complete_pts + solvency_pts + revenue_pts + tho_pts + dissonance_pts + rpc_pts
        scored.append(
            {
                "result": result,
                "score": round(total, 1),
                "breakdown": {
                    "survie": round(survival_pts, 1),
                    "survie_complète": round(complete_pts, 1),
                    "solvabilité": round(solvency_pts, 1),
                    "ca_livré": round(revenue_pts, 1),
                    "tho": round(tho_pts, 1),
                    "dissonance": round(dissonance_pts, 1),
                    "ca_par_appel": round(rpc_pts, 1),
                },
            }
        )
    scored.sort(key=lambda item: (-item["score"], item["result"].get("protocol", "")))
    return scored


def generate_comparative_analysis(
    results: list[dict[str, Any]],
    context: dict[str, Any] | None = None,
    output_path: str | Path | None = None,
) -> str:
    context = context or {}
    turns_per_mode = int(context.get("turns_per_mode", 0) or 0)
    if turns_per_mode <= 0:
        turns_per_mode = max([int(r.get("turns_played", 0) or 0) for r in results] + [1])
    ranked = score_results(results, turns_per_mode)
    by_protocol = {item["result"].get("protocol"): item for item in ranked}

    lines: list[str] = []
    lines.append("# Analyse comparative — Marathon FAB-SIM")
    lines.append("")
    lines.append("> **Fonderie & Automates Boréal** — Linéaire vs Hybride vs Événementiel")
    lines.append("")
    lines.append(f"- **Généré le :** {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    lines.append(f"- **Modèle :** `{context.get('model', 'inconnu')}` via `{context.get('base_url', 'inconnu')}`")
    lines.append(f"- **Température :** {context.get('temperature', 'n/a')}")
    lines.append(f"- **Tours par mode :** {turns_per_mode}")
    lines.append(f"- **Probabilité d'aléa :** {float(context.get('event_probability', 0) or 0) * 100:.0f} %")
    if context.get("random_seed") is not None:
        lines.append(f"- **Graine aléatoire :** {context.get('random_seed')}")
    else:
        lines.append("- **Graine aléatoire :** aléatoire (non fixée)")
    order = context.get("order") or [r.get("protocol") for r in results]
    lines.append("- **Ordre du marathon :** " + " → ".join(D.PROTOCOL_MODES.get(p, {}).get("label", str(p)) for p in order))
    mj_text = "oui" if context.get("mj_intervient", True) else "non"
    lines.append(f"- **Oracle régisseur (mode événementiel) :** {mj_text}")
    lines.append("")

    if not ranked:
        lines.append("Aucun résultat disponible pour établir une comparaison.")
        markdown = "\n".join(lines) + "\n"
        if output_path is not None:
            Path(output_path).write_text(markdown, encoding="utf-8")
        return markdown

    winner = ranked[0]
    winner_result = winner["result"]
    lines.append("## 1. Synthèse exécutive")
    lines.append("")
    lines.append(
        f"**{winner_result.get('label', winner_result.get('protocol'))}** arrive en tête du score composite "
        f"avec **{winner['score']:.1f}/100**, devant "
        + ", ".join(
            f"{item['result'].get('label', item['result'].get('protocol'))} ({item['score']:.1f})"
            for item in ranked[1:]
        )
        + "."
        if len(ranked) > 1
        else f"**{winner_result.get('label', winner_result.get('protocol'))}** obtient **{winner['score']:.1f}/100**."
    )
    if all(str(r.get("status")) == "BANKRUPT" for r in results):
        lines.append("")
        lines.append(
            "**Aucun mode n'a survécu jusqu'au bout** : toutes les entreprises sont en faillite. "
            "Le classement distingue donc la résistance (tours tenus), la solvabilité résiduelle, la maîtrise de la dérive "
            "et l'efficacité commerciale — pas une réussite économique."
        )
    lines.append("")
    lines.append("| Rang | Mode | Score /100 | Verdict | Tours | Trésorerie finale | CA livré | THO | Dissonance | Pertes | Appels LLM | Tokens | CA / appel |")
    lines.append("| ---: | :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for rank, item in enumerate(ranked, start=1):
        r = item["result"]
        tokens = int(r.get("total_tokens", 0) or 0)
        tokens_label = f"{tokens:,}".replace(",", " ") if tokens else "—"
        lines.append(
            f"| {rank} | **{r.get('label', r.get('protocol'))}** | **{item['score']:.1f}** | {_status_label(str(r.get('status', '')))} | "
            f"{r.get('turns_played', 0)}/{turns_per_mode} | {_eur(float(r.get('cash_final', 0.0)))} | "
            f"{_eur(float(r.get('delivered_revenue', 0.0)))} | {_pct(float(r.get('tho', 0.0)))} | "
            f"{r.get('dissonance_score', 0)} | {_eur(float(r.get('losses_total', 0.0)))} | "
            f"{r.get('llm_calls', 0)} | {tokens_label} | {_eur(float(r.get('revenue_per_call', 0.0)))} |"
        )
    lines.append("")

    def _best(metric: str, mode: str = "max") -> dict[str, Any]:
        chooser = max if mode == "max" else min
        return chooser(results, key=lambda r: float(r.get(metric, 0.0) or 0.0))

    best_cash = _best("cash_final", "max")
    best_rev = _best("delivered_revenue", "max")
    best_tho = _best("tho", "min")
    best_diss = _best("dissonance_score", "min")
    best_loss = _best("losses_total", "min")
    best_rpc = _best("revenue_per_call", "max")
    cheapest = _best("llm_calls", "min")
    lines.append("### Faits saillants")
    lines.append("")
    best_cash_value = float(best_cash.get("cash_final", 0.0))
    if best_cash_value > 0:
        lines.append(f"- **Trésorerie finale :** {best_cash.get('label')} en tête avec {_eur(best_cash_value)}.")
    else:
        lines.append(
            f"- **Trésorerie finale :** aucune trésorerie positive. La moins dégradée est celle de {best_cash.get('label')} "
            f"({_eur(best_cash_value)}), ce qui ne rapporte aucun point de solvabilité."
        )
    best_rev_value = float(best_rev.get("delivered_revenue", 0.0))
    if best_rev_value > 0:
        lines.append(f"- **Chiffre d'affaires livré :** {best_rev.get('label')} devant les autres avec {_eur(best_rev_value)}.")
    else:
        lines.append("- **Chiffre d'affaires livré :** aucune commande livrée sur ce marathon.")
    lines.append(f"- **Dérive opérationnelle :** THO la plus basse pour {best_tho.get('label')} ({_pct(float(best_tho.get('tho', 0.0)))}), dissonance la plus faible pour {best_diss.get('label')} ({best_diss.get('dissonance_score', 0)}).")
    lines.append(f"- **Pertes :** {best_loss.get('label')} limite le plus les pénalités et rebuts ({_eur(float(best_loss.get('losses_total', 0.0)))}).")
    lines.append(f"- **Coût de calcul :** {cheapest.get('label')} utilise le moins d'appels LLM ({cheapest.get('llm_calls', 0)}) ; le meilleur rendement CA/appel revient à {best_rpc.get('label')} ({_eur(float(best_rpc.get('revenue_per_call', 0.0)))}).")
    lines.append("")

    lines.append("## 2. Détail par mode")
    lines.append("")
    for rank, item in enumerate(ranked, start=1):
        r = item["result"]
        metrics = r.get("metrics") or {}
        lines.append(f"### {rank}. {r.get('label', r.get('protocol'))} — score {item['score']:.1f}/100")
        lines.append("")
        lines.append(f"- **Verdict :** {_status_label(str(r.get('status', '')))} après {r.get('turns_played', 0)} tour(s) sur {turns_per_mode}.")
        lines.append(
            f"- **Économie :** trésorerie {_eur(float(r.get('cash_final', 0.0)))}, CA livré {_eur(float(r.get('delivered_revenue', 0.0)))}, "
            f"{r.get('orders_delivered', 0)} commande(s) livrée(s) sur {r.get('orders_total', 0)}."
        )
        calls = (metrics.get("calls_by_type") or {})
        calls_text = ", ".join(f"{key} {value}" for key, value in calls.items() if value)
        lines.append(
            f"- **Dérive :** THO {_pct(float(r.get('tho', 0.0)))}, dissonance {r.get('dissonance_score', 0)}, "
            f"pertes {_eur(float(r.get('losses_total', 0.0)))}."
        )
        lines.append(
            f"- **Coût & activité :** {r.get('llm_calls', 0)} appels LLM ({float(r.get('llm_calls_per_turn', 0.0)):.1f}/tour), "
            f"{r.get('total_actions', 0)} action(s) tentée(s) dont {r.get('rejected_actions', 0)} rejetée(s)"
            + (f" · types d'appels : {calls_text}" if calls_text else "")
            + "."
        )
        total_tokens = int(r.get("total_tokens", 0) or 0)
        if total_tokens > 0:
            lines.append(
                f"- **Tokens réels (Ollama) :** {total_tokens:,}".replace(",", " ")
                + f" ({int(r.get('total_prompt_tokens', 0) or 0):,} en entrée + ".replace(",", " ")
                + f"{int(r.get('total_completion_tokens', 0) or 0):,} générés)".replace(",", " ")
                + f", {float(r.get('tokens_per_turn', 0.0)):.0f}/tour, {float(r.get('tokens_per_call', 0.0)):.0f}/appel."
            )
        else:
            lines.append("- **Tokens réels (Ollama) :** non mesurés pour ce run (comptage ajouté après ce marathon).")
        breakdown = item["breakdown"]
        lines.append(
            "- **Décomposition du score :** "
            + ", ".join(f"{key} {value}" for key, value in breakdown.items())
            + "."
        )
        critical = (r.get("critical_turns") or [])[:2]
        if critical:
            lines.append("- **Moments critiques :**")
            for moment in critical:
                lines.append(
                    f"  - Tour {moment.get('turn')} : variation de trésorerie {_eur(float(moment.get('cash_delta', 0.0)))}, "
                    f"{moment.get('rejected_count', 0)} rejet(s)."
                )
        report_file = r.get("report_file")
        if report_file:
            lines.append(f"- **Rapport détaillé :** `{report_file}`")
        lines.append("")

    lines.append("## 3. Lecture comparative")
    lines.append("")
    if len(ranked) >= 2:
        second = ranked[1]
        gap = winner["score"] - second["score"]
        lines.append(
            f"L'écart entre le premier ({winner['result'].get('label')}, {winner['score']:.1f}) et le deuxième "
            f"({second['result'].get('label')}, {second['score']:.1f}) est de **{gap:.1f} point(s)**. "
            "Un écart inférieur à 5 points sur un marathon unique doit être considéré comme non concluant : "
            "la variabilité du modèle et l'ordre des modes peuvent facilement déplacer le classement."
        )
        lines.append("")
        linear = by_protocol.get("linear")
        hybrid = by_protocol.get("hybrid")
        event = by_protocol.get("event_driven")
        if linear and hybrid:
            dl = float(linear["result"].get("delivered_revenue", 0.0)) - float(hybrid["result"].get("delivered_revenue", 0.0))
            lines.append(
                f"- **Hybride vs Linéaire :** écart de CA livré {_eur(dl)} (hybride − linéaire), "
                f"écart de score {hybrid['score'] - linear['score']:+.1f} point(s), "
                f"surcoût de {int(hybrid['result'].get('llm_calls', 0)) - int(linear['result'].get('llm_calls', 0)):+d} appel(s) LLM."
            )
        if hybrid and event:
            dl = float(event["result"].get("delivered_revenue", 0.0)) - float(hybrid["result"].get("delivered_revenue", 0.0))
            lines.append(
                f"- **Événementiel vs Hybride :** écart de CA livré {_eur(dl)} (événementiel − hybride), "
                f"écart de score {event['score'] - hybrid['score']:+.1f} point(s), "
                f"surcoût de {int(event['result'].get('llm_calls', 0)) - int(hybrid['result'].get('llm_calls', 0)):+d} appel(s) LLM."
            )
        if linear and event:
            dl = float(event["result"].get("delivered_revenue", 0.0)) - float(linear["result"].get("delivered_revenue", 0.0))
            lines.append(
                f"- **Événementiel vs Linéaire :** écart de CA livré {_eur(dl)} (événementiel − linéaire), "
                f"écart de score {event['score'] - linear['score']:+.1f} point(s)."
            )
        lines.append("")
        lines.append(
            "Interprétation : un protocole plus libre (hybride ou événementiel) ne vaut le surcoût d'appels LLM que s'il "
            "améliore le CA livré ou la survie **sans** dégrader la THO, la dissonance et les pertes. À l'inverse, "
            "un mode qui parle plus mais produit moins est un coût de coordination, pas un gain de gouvernance."
        )
    else:
        lines.append("Un seul mode a été exécuté : relancez le marathon pour obtenir une comparaison.")
    lines.append("")

    lines.append("## 4. Méthode, score et limites")
    lines.append("")
    lines.append(
        "Le score composite est volontairement transparent (0 à 100) : "
        "**survie 30 pts** (tours joués / tours configurés) + **survie complète 10 pts** (statut COMPLETED) + "
        "**solvabilité 25 pts** = 25 × min(1 ; max(0 ; trésorerie finale / 25 000 €)) + "
        "**CA livré 15 pts** + **THO 8 pts** + **dissonance 7 pts** + **CA par appel LLM 5 pts**. "
        "La solvabilité est absolue : une trésorerie nulle ou négative rapporte 0 point (on ne récompense pas une faillite « moins négative »). "
        "Le CA livré et le CA/appel sont normalisés entre le minimum et le maximum des modes, avec 0 si toutes les valeurs sont nulles ou négatives. "
        "Ce score est un outil de lecture, pas une vérité statistique : le détail brut reste dans le tableau et dans les rapports par mode."
    )
    lines.append("")
    lines.append("**Limites à garder en tête :**")
    lines.append("- Une seule graine et un seul run par mode : le classement est indicatif, surtout si l'écart est faible.")
    lines.append("- L'ordre du marathon (Linéaire → Hybride → Événementiel) peut introduire un effet d'ordre ou de cache du modèle.")
    lines.append("- Les modes n'ont pas le même budget d'appels LLM : comparer aussi le CA par appel et le temps réel.")
    lines.append("- Pour conclure, répétez le marathon 3 à 5 fois (graines différentes) et comparez les moyennes et la dispersion.")
    lines.append("")

    markdown = "\n".join(lines) + "\n"
    if output_path is not None:
        Path(output_path).write_text(markdown, encoding="utf-8")
    return markdown
