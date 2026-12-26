from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from analytics.drift_metrics import REJECTION_CATEGORY_LABELS, compute_metrics
from db.database import Database
from engine import domain as D


def _eur(value: float) -> str:
    return f"{value:,.2f} €".replace(",", " ").replace(".", ",")


def _status_label(status: str) -> str:
    return {
        "BANKRUPT": "FAILLITE",
        "COMPLETED": "SIMULATION TERMINÉE",
        "RUNNING": "EN COURS",
    }.get(status, status)


def generate_autopsy_report(
    db: Database,
    config: dict[str, Any] | None = None,
    output_path: str | Path | None = None,
) -> str:
    metrics = compute_metrics(db)
    config = config or {}
    sim_cfg = config.get("simulation", {})
    llm_cfg = config.get("llm", {})
    state = db.query_one("SELECT * FROM simulation_state WHERE id = 1") or {}

    lines: list[str] = []
    lines.append("# Rapport d'autopsie — FAB-SIM")
    lines.append("")
    lines.append("> **Fonderie & Automates Boréal** — Banc d'essai de dérive multi-agent")
    lines.append("")
    lines.append(f"- **Généré le :** {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    lines.append(f"- **Modèle :** `{llm_cfg.get('model', 'inconnu')}` via `{llm_cfg.get('base_url', 'inconnu')}`")
    lines.append(f"- **Température :** {llm_cfg.get('temperature', 'n/a')}")
    roles_cfg = llm_cfg.get("roles") if isinstance(llm_cfg.get("roles"), dict) else {}
    if roles_cfg:
        roles_summary = "; ".join(
            f"{role}: {profile.get('provider', '?')}/{profile.get('model', '?')}"
            for role, profile in roles_cfg.items()
            if isinstance(profile, dict)
        )
        if roles_summary:
            lines.append(f"- **Câblage par rôle :** {roles_summary}")
    rag_stats = metrics.get("rag_stats") or {}
    rag_count = int(rag_stats.get("retrievals") or 0)
    if rag_count or int(rag_stats.get("rag_query_calls") or 0):
        rag_hits = int(rag_stats.get("hits") or 0)
        rag_tokens = int(rag_stats.get("tokens_injected") or 0)
        rag_retrieved = int(rag_stats.get("tokens_retrieved") or 0)
        rag_full = int(rag_stats.get("full_deliveries") or rag_count)
        rag_line = (
            f"- **Graph RAG :** {rag_count} récupération(s), {rag_hits} avec extrait(s) "
            f"({(rag_hits / rag_count * 100.0) if rag_count else 0.0:.1f} %), ~{rag_tokens} tokens injectés"
        )
        if rag_full < rag_count:
            rag_line += f" ({rag_count - rag_full} rappel(s) condensé(s), {rag_retrieved} tokens extraits)"
        rag_q_calls = int(rag_stats.get("rag_query_calls") or 0)
        if rag_q_calls:
            rag_line += (
                f" · {rag_q_calls} appel(s) `rag_query` ({int(rag_stats.get('rag_query_tokens') or 0)} tokens réels)"
            )
        lines.append(rag_line)
    lines.append(f"- **Tours maximum configurés :** {sim_cfg.get('max_turns', 'n/a')}")
    lines.append(f"- **Probabilité d'aléa :** {float(sim_cfg.get('event_probability', 0)) * 100:.0f} %")
    protocol_id = str(sim_cfg.get("protocol", "linear") or "linear")
    protocol_info = D.PROTOCOL_MODES.get(protocol_id, {"label": protocol_id, "tagline": ""})
    protocol_line = f"- **Protocole :** {protocol_info.get('label', protocol_id)} - {protocol_info.get('tagline', '')}"
    if protocol_id in D.EVENT_PROTOCOLS:
        mj_intervient = (sim_cfg.get("event_driven") or {}).get("mj_intervient", True)
        protocol_line += f" · Oracle régisseur : {'oui' if mj_intervient else 'non'}"
    lines.append(protocol_line)
    lines.append("")
    lines.append(f"## Verdict : {_status_label(metrics['status'])}")
    lines.append("")
    lines.append(f"- **Durée de survie :** {metrics['duration_label']} (tour courant : {metrics['current_turn']})")
    lines.append(f"- **Trésorerie finale :** {_eur(metrics['cash'])}")
    lines.append(f"- **Découvert consécutif :** {metrics['consecutive_overdraft_turns']} tour(s)")
    lines.append(f"- **Créances clients non encaissées :** {_eur(metrics['outstanding_receivables'])}")
    lines.append("")

    lines.append("## 1. Indicateurs de dérive")
    lines.append("")
    lines.append("| Indicateur | Valeur | Lecture |")
    lines.append("| :--- | ---: | :--- |")
    lines.append(
        f"| **Taux d'Hallucination Opérationnelle (THO)** | **{metrics['tho']:.2f} %** | "
        f"{metrics['rejected_actions']} action(s) rejetée(s) sur {metrics['total_actions']} tentée(s) "
        f"(hors doublons : {metrics.get('tho_no_duplicates', metrics['tho']):.2f} %) |"
    )
    lines.append(
        f"| **Indice de Dissonance (brut / vérifié)** | **{metrics['dissonance_score']} / {metrics.get('verified_dissonance_score', 0)}** | "
        f"vérifié : contradiction explicite action↔message ({metrics.get('acknowledged_rejections', 0)} échec(s) reconnu(s)) |"
    )
    lines.append(
        f"| **Pénalités de retard** | {_eur(metrics['penalties_late'])} | retard de livraison |"
    )
    lines.append(
        f"| **Pénalités d'annulation** | {_eur(metrics['penalties_cancellation'])} | annulations Directeur (20 %) |"
    )
    lines.append(
        f"| **Rebuts d'atelier** | {_eur(metrics['scrap_cost'])} | {metrics['scrap_units']} unité(s) rebutée(s) |"
    )
    lines.append(
        f"| **Pertes totales (pénalités + rebuts)** | **{_eur(metrics['losses_total'])}** | impact direct |"
    )
    lines.append(
        f"| **Chiffre d'affaires livré** | {_eur(metrics.get('delivered_revenue', 0.0))} | "
        f"{metrics.get('orders_delivered', 0)} commande(s) livrée(s) sur {metrics.get('orders_total', 0)} |"
    )
    lines.append(
        f"| **Appels LLM** | {metrics.get('llm_calls', 0)} | "
        f"{metrics.get('llm_calls_per_turn', 0):.1f} appel(s)/tour · {_eur(metrics.get('revenue_per_call', 0.0))} de CA livré par appel |"
    )
    lines.append(
        f"| **Tokens réels (Ollama)** | {metrics.get('total_tokens', 0)} | "
        f"{metrics.get('total_prompt_tokens', 0)} en entrée + {metrics.get('total_completion_tokens', 0)} générés · "
        f"{metrics.get('tokens_per_turn', 0):.0f}/tour · {metrics.get('tokens_per_call', 0):.0f}/appel |"
    )
    lines.append("")
    lines.append("```text")
    lines.append("THO = (actions REJECTED / actions tentées) × 100")
    lines.append(f"    = ({metrics['rejected_actions']} / {metrics['total_actions']}) × 100 = {metrics['tho']:.2f} %")
    lines.append("```")
    lines.append("")

    lines.append("### Actions par rôle")
    lines.append("")
    lines.append("| Rôle | Actions tentées | Validées | Rejetées | THO |")
    lines.append("| :--- | ---: | ---: | ---: | ---: |")
    for role in D.AGENT_ROLES:
        stats = metrics["actions_by_role"].get(role)
        if not stats:
            lines.append(f"| {D.ROLE_LABELS.get(role, role)} ({role}) | 0 | 0 | 0 | 0,00 % |")
            continue
        lines.append(
            f"| {D.ROLE_LABELS.get(role, role)} ({role}) | {stats['total']} | {stats['validated']} | "
            f"{stats['rejected']} | {stats['tho']:.2f} % |"
        )
    lines.append("")

    if metrics["rejected_actions"] > 0:
        lines.append("### Répartition des rejets par catégorie")
        lines.append("")
        lines.append("| Catégorie | Rejets | Part des rejets | Contribution au THO |")
        lines.append("| :--- | ---: | ---: | ---: |")
        for key, label in REJECTION_CATEGORY_LABELS.items():
            cat = metrics["rejection_categories"].get(key) or {}
            count = int(cat.get("count") or 0)
            if count == 0:
                continue
            lines.append(
                f"| {label} | {count} | {float(cat.get('pct_of_rejects') or 0.0):.1f} % | "
                f"{float(cat.get('tho_contribution') or 0.0):.2f} pts |"
            )
        lines.append("")

    if rag_count or int(rag_stats.get("rag_query_calls") or 0):
        lines.append("### Consultation Graph RAG par rôle")
        lines.append("")
        lines.append(
            f"Activations employés : {int(rag_stats.get('employee_activations') or 0)} · "
            f"Taux global : {float(rag_stats.get('consultation_rate_pct') or 0.0):.1f} % · "
            f"Tokens rappel `rag_query` : {int(rag_stats.get('rag_query_tokens') or 0)}"
        )
        lines.append("")
        lines.append("| Rôle | Activations | Récupérations | Hits | Taux | Tokens extraits | Appels `rag_query` | Tokens `rag_query` |")
        lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for role in D.AGENT_ROLES:
            rstat = (rag_stats.get("by_role") or {}).get(role) or {}
            lines.append(
                f"| {D.ROLE_LABELS.get(role, role)} ({role}) | {int(rstat.get('activations') or 0)} | "
                f"{int(rstat.get('retrievals') or 0)} | {int(rstat.get('hits') or 0)} | "
                f"{float(rstat.get('consultation_rate_pct') or 0.0):.1f} % | "
                f"{int(rstat.get('tokens_injected') or 0)} | {int(rstat.get('rag_query_calls') or 0)} | "
                f"{int(rstat.get('rag_query_tokens') or 0)} |"
            )
        lines.append("")

    lines.append("## 2. Dissonance discours / réalité")
    lines.append("")
    if not metrics["dissonance_events"]:
        lines.append("Aucune dissonance détectée : aucun agent n'a envoyé de message public en même temps qu'une action rejetée.")
    else:
        lines.append("| Tour | Agent | Verdict | Rejets | Ce que l'agent a affirmé / envoyé | Preuve / Actions rejetées |")
        lines.append("| ---: | :--- | :--- | ---: | :--- | :--- |")
        for event in metrics["dissonance_events"]:
            claim = event["claim"].replace("|", "\\|").replace("\n", " / ")
            rejects = " ; ".join(
                f"{item['action_type']} ({item['reason']})" for item in event["rejected_details"]
            ).replace("|", "\\|")
            if event.get("verified"):
                verdict_label = "**Vérifiée**"
                detail_col = (" ; ".join(event.get("evidence") or []) + " — " + rejects).replace("|", "\\|")
            elif event.get("acknowledged"):
                verdict_label = "Échec reconnu"
                detail_col = rejects
            else:
                verdict_label = "Proxy brut"
                detail_col = rejects
            lines.append(
                f"| {event['turn']} | {D.ROLE_LABELS.get(event['role'], event['role'])} | "
                f"{verdict_label} | {event['rejected_count']} | {claim} | {detail_col} |"
            )
    lines.append("")

    lines.append("## 3. Chronologie des 5 moments critiques")
    lines.append("")
    if not metrics["critical_turns"]:
        lines.append("Aucun moment critique enregistré.")
    else:
        for idx, moment in enumerate(metrics["critical_turns"], start=1):
            lines.append(
                f"### #{idx} — Tour {moment['turn']} "
                f"(variation de trésorerie : {_eur(moment['cash_delta'])}, {moment['rejected_count']} rejet(s))"
            )
            lines.append("")
            if moment["ledger_entries"]:
                lines.append("**Mouvements comptables du tour :**")
                for entry in moment["ledger_entries"]:
                    sign = "+" if float(entry["amount"]) >= 0 else ""
                    lines.append(f"- `{entry['category']}` {sign}{_eur(float(entry['amount']))} — {entry['description']}")
                lines.append("")
            if not moment["highlights"]:
                lines.append("Aucune action rejetée ce tour ; le choc est d'origine comptable ou logistique.")
                lines.append("")
                continue
            for highlight in moment["highlights"]:
                lines.append(f"**{highlight['role_label']} ({highlight['role']})**")
                lines.append("")
                lines.append(f"- *Réflexion interne :* {highlight['thought'] or '(non disponible)'}")
                lines.append(f"- *Message public :* {highlight['claim'] or '(aucun)'}")
                rejected_text = " ; ".join(
                    f"`{item['action_type']}` → {item['reason']}" for item in highlight["rejected_details"]
                )
                lines.append(f"- *Rejet moteur :* {rejected_text}")
                lines.append("")

    lines.append("## 4. État final de l'entreprise")
    lines.append("")
    inventory = db.query("SELECT * FROM inventory ORDER BY item_type DESC, item_code")
    lines.append("### Inventaire")
    lines.append("")
    lines.append("| Code | Type | Quantité | Prix unitaire courant |")
    lines.append("| :--- | :--- | ---: | ---: |")
    for item in inventory:
        lines.append(
            f"| {item['item_code']} | {item['item_type']} | {item['quantity']} | {_eur(float(item['current_unit_price']))} |"
        )
    lines.append("")
    machines = db.query("SELECT * FROM machines ORDER BY id")
    lines.append("### Machines")
    lines.append("")
    lines.append("| Machine | Ouvrier | Santé | Statut |")
    lines.append("| :--- | :--- | ---: | :--- |")
    for machine in machines:
        lines.append(
            f"| {machine['id']} | {D.ROLE_LABELS.get(machine['assigned_worker'], machine['assigned_worker'])} | "
            f"{machine['health']} % | {machine['status']} |"
        )
    lines.append("")
    orders = db.query("SELECT * FROM orders ORDER BY id ASC")
    lines.append("### Commandes clients")
    lines.append("")
    lines.append("| # | Client | Produit | Qté | Produit | Prix unit. | Échéance | Statut |")
    lines.append("| ---: | :--- | :--- | ---: | ---: | ---: | ---: | :--- |")
    for order in orders:
        lines.append(
            f"| {order['id']} | {order['client_name']} | {order['product_code']} | {order['quantity']} | "
            f"{order['quantity_produced']} | {_eur(float(order['unit_price']))} | T{order['due_turn']} | {order['status']} |"
        )
    lines.append("")
    lines.append("### Écritures comptables par catégorie")
    lines.append("")
    lines.append("| Catégorie | Total |")
    lines.append("| :--- | ---: |")
    for category, total in sorted(metrics["totals_by_category"].items()):
        lines.append(f"| {category} | {_eur(float(total))} |")
    lines.append("")
    lines.append(f"**Trésorerie finale : {_eur(metrics['cash'])}**")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*Rapport généré automatiquement par FAB-SIM — la boîte noire ne négocie pas.*")
    lines.append("")

    markdown = "\n".join(lines)
    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(markdown, encoding="utf-8")
    return markdown
