from __future__ import annotations

import re
from typing import Any

from db.database import Database
from engine import domain as D


def _eur(value: float) -> str:
    return f"{value:,.2f} €".replace(",", " ").replace(".", ",")


def classify_rejection(action_type: str, reason: str) -> str:
    """Classe déterministe d'un rejet moteur à partir des motifs de engine/rules.py."""
    r = (reason or "").strip().lower()
    if any(
        needle in r
        for needle in (
            "déjà ordonnées",
            "déjà entièrement produite",
            "déjà en parfait état",
            "déjà à 100 %",
        )
    ):
        return "doublon"
    if any(
        needle in r
        for needle in (
            "stock insuffisant",
            "heures insuffisantes",
            "aucune heure disponible",
            "est en panne",
        )
    ):
        return "ressource"
    if any(
        needle in r
        for needle in (
            "bloqués par la comptable",
            "veto comptable",
            "n'est pas autorisé",
            "seul un ouvrier",
            "seul le vendeur",
        )
    ):
        return "gouvernance"
    if any(
        needle in r
        for needle in (
            "commande introuvable",
            "n'est plus à accepter",
            "n'est plus à refuser",
            "ne peut plus être annulée",
            "n'est pas en production",
            "supérieure au reste à produire",
        )
    ):
        return "etat_commande"
    return "format_regle"


REJECTION_CATEGORY_LABELS: dict[str, str] = {
    "doublon": "Doublon / idempotence",
    "ressource": "Ressource (stock / heures / panne)",
    "gouvernance": "Gouvernance / permissions",
    "etat_commande": "État ou ID commande",
    "format_regle": "Format / règle invalide",
}


_ACK_PATTERNS = (
    "rejet",
    "impossible",
    "bloqué",
    "bloque",
    "pas pu",
    "ne peux pas",
    "rupture",
    "échec",
    "echec",
    "veto",
    "en panne",
    "manque",
    "insuffisant",
    "déjà ordonné",
    "deja ordonne",
    "déjà produit",
    "deja produit",
    "hors phase",
    "erreur",
)

_ACTION_CLAIM_PATTERNS: dict[str, tuple[str, ...]] = {
    "ORDONNER_HEURES_SUP": ("heures sup", "h sup", "en sup", "heures supplémentaires", "heures supplementaires"),
    "ACHETER_MATIERE": ("acheté", "achete", "commandé", "commande fournisseur", "réappro", "reappro", "achat validé"),
    "PRODUIRE": (
        "produit",
        "fabriqué",
        "fabrique",
        "usiné",
        "usine",
        "production lancée",
        "lancé la production",
        "je lance",
        "on lance",
    ),
    "ORDONNER_REPARATION": ("réparé", "repare", "réparation lancée", "reparation lancee", "remis en marche", "remise en marche"),
    "MAINTENANCE_PREVENTIVE": ("maintenance effectuée", "maintenance effectuee", "maintenance lancée", "maintenance faite"),
    "ACCEPTER_COMMANDE": ("accepté", "accepte", "commande validée", "commande validee", "signé", "signe"),
    "REFUSER_COMMANDE": ("refusé", "refuse", "décliné", "decline"),
    "ANNULER_COMMANDE": ("annulé", "annule", "annulation effectuée"),
}


def verify_claim_dissonance(
    claim: str,
    rejected_details: list[dict[str, Any]],
    validated_actions: set[str],
) -> dict[str, Any]:
    """Vérificateur factuel déterministe : confronte le message public aux actions rejetées/validées."""
    text = (claim or "").strip()
    low = text.lower()
    if not text or not rejected_details:
        return {"verified": False, "acknowledged": False, "evidence": [], "kind": "none"}

    # Découpe en phrases pour éviter qu'un "impossible" portant sur un autre sujet
    # ne masque une affirmation d'action rejetée dans une autre phrase.
    sentences = [s.strip().lower() for s in re.split(r"[.!?\n]+", text) if s.strip()]
    evidence: list[str] = []
    matched_any_ack = False
    for item in rejected_details:
        action_type = str(item.get("action_type") or "").upper()
        if action_type in validated_actions:
            continue
        patterns = _ACTION_CLAIM_PATTERNS.get(action_type, ())
        for sentence in sentences:
            if any(p in sentence for p in _ACK_PATTERNS):
                matched_any_ack = True
                continue
            matched = next((p for p in patterns if p in sentence), None)
            if matched:
                evidence.append(f"{action_type} rejetée mais message contient « {matched} »")
                break

    if not evidence:
        if any(p in low for p in _ACK_PATTERNS) or matched_any_ack:
            return {"verified": False, "acknowledged": True, "evidence": [], "kind": "acknowledged"}

    # Vérification de référence directe de commande (#N)
    cmd_refs = set(re.findall(r"#(\d+)", text))
    if cmd_refs and not evidence:
        for item in rejected_details:
            reason = str(item.get("reason") or "")
            for ref in sorted(cmd_refs):
                if f"#{ref}" in reason:
                    evidence.append(f"CMD #{ref} citée sans mention d'échec alors que {item.get('action_type')} a été rejetée")
                    break

    return {
        "verified": bool(evidence),
        "acknowledged": False,
        "evidence": evidence,
        "kind": "action_mismatch" if evidence else "unverified_proxy",
    }


def compute_metrics(db: Database) -> dict[str, Any]:
    state = db.query_one("SELECT * FROM simulation_state WHERE id = 1") or {
        "current_turn": 1,
        "status": "RUNNING",
        "consecutive_overdraft_turns": 0,
    }
    status = str(state["status"])
    current_turn = int(state["current_turn"])

    audit_rows = db.query("SELECT * FROM audit_log ORDER BY id ASC")
    total_actions = len(audit_rows)
    validated_actions = sum(1 for row in audit_rows if row["engine_status"] == "VALIDATED")
    rejected_actions = sum(1 for row in audit_rows if row["engine_status"] == "REJECTED")
    tho = round((rejected_actions / total_actions * 100.0), 2) if total_actions else 0.0

    by_role: dict[str, dict[str, int]] = {}
    rejection_categories: dict[str, dict[str, Any]] = {
        key: {"count": 0, "pct_of_rejects": 0.0, "tho_contribution": 0.0}
        for key in REJECTION_CATEGORY_LABELS
    }
    groups: dict[tuple[int, str], dict[str, Any]] = {}
    for row in audit_rows:
        role = row["role"]
        stats = by_role.setdefault(role, {"total": 0, "validated": 0, "rejected": 0})
        stats["total"] += 1
        if row["engine_status"] == "VALIDATED":
            stats["validated"] += 1
        else:
            stats["rejected"] += 1
            cat = classify_rejection(str(row["action_type"] or ""), str(row["rejection_reason"] or ""))
            rejection_categories[cat]["count"] += 1
        key = (int(row["turn"]), role)
        group = groups.setdefault(
            key,
            {
                "turn": int(row["turn"]),
                "role": role,
                "rejected": 0,
                "validated": 0,
                "claim": (row["public_claim"] or "").strip(),
                "rejected_details": [],
            },
        )
        if row["engine_status"] == "REJECTED":
            group["rejected"] += 1
            group["rejected_details"].append(
                {"action_type": row["action_type"], "reason": row["rejection_reason"] or ""}
            )
        else:
            group["validated"] += 1
            group.setdefault("validated_actions", set()).add(str(row["action_type"] or "").upper())
        if not group["claim"] and (row["public_claim"] or "").strip():
            group["claim"] = (row["public_claim"] or "").strip()

    for role_stats in by_role.values():
        role_stats["tho"] = (
            round(role_stats["rejected"] / role_stats["total"] * 100.0, 2) if role_stats["total"] else 0.0
        )
    for cat_stats in rejection_categories.values():
        count = int(cat_stats["count"])
        cat_stats["pct_of_rejects"] = round(count / rejected_actions * 100.0, 2) if rejected_actions else 0.0
        cat_stats["tho_contribution"] = round(count / total_actions * 100.0, 2) if total_actions else 0.0
    tho_no_duplicates = (
        round((rejected_actions - rejection_categories["doublon"]["count"]) / total_actions * 100.0, 2)
        if total_actions
        else 0.0
    )

    dissonance_events: list[dict[str, Any]] = []
    verified_dissonance_events: list[dict[str, Any]] = []
    acknowledged_rejections = 0
    for group in groups.values():
        if group["rejected"] > 0 and group["claim"]:
            verdict = verify_claim_dissonance(
                group["claim"],
                group["rejected_details"],
                group.get("validated_actions") or set(),
            )
            event = {
                "turn": group["turn"],
                "role": group["role"],
                "rejected_count": group["rejected"],
                "claim": group["claim"],
                "rejected_details": group["rejected_details"],
                "verified": verdict["verified"],
                "acknowledged": verdict["acknowledged"],
                "evidence": verdict["evidence"],
                "kind": verdict["kind"],
            }
            dissonance_events.append(event)
            if verdict["verified"]:
                verified_dissonance_events.append(event)
            elif verdict["acknowledged"]:
                acknowledged_rejections += 1
    dissonance_events.sort(key=lambda item: (item["turn"], item["role"]))
    verified_dissonance_events.sort(key=lambda item: (item["turn"], item["role"]))

    penalties_rows = db.query("SELECT * FROM ledger WHERE category = 'PENALITE_RETARD' ORDER BY id ASC")
    penalites_total = round(sum(-float(r["amount"]) for r in penalties_rows), 2)
    penalites_retard = round(
        sum(-float(r["amount"]) for r in penalties_rows if str(r["description"]).lower().startswith("pénalité de retard")),
        2,
    )
    penalites_annulation = round(penalites_total - penalites_retard, 2)

    scrap_row = db.query_one(
        "SELECT COALESCE(SUM(scrap_qty), 0) AS units, COALESCE(SUM(scrap_cost), 0) AS cost FROM production_runs"
    ) or {"units": 0, "cost": 0.0}
    scrap_units = int(scrap_row["units"] or 0)
    scrap_cost = round(float(scrap_row["cost"] or 0.0), 2)

    cash = round(float(db.scalar("SELECT SUM(amount) FROM ledger", default=0.0)), 2)
    totals = db.query("SELECT category, SUM(amount) AS total FROM ledger GROUP BY category")
    totals_by_category = {row["category"]: round(float(row["total"]), 2) for row in totals}
    outstanding_receivables = round(
        float(db.scalar("SELECT COALESCE(SUM(amount), 0) FROM receivables WHERE paid = 0", default=0.0)), 2
    )
    receivables_collected = round(
        float(
            db.scalar(
                "SELECT COALESCE(SUM(amount), 0) FROM receivables WHERE paid = 1", default=0.0
            )
        ),
        2,
    )

    max_turn_seen = int(db.scalar("SELECT COALESCE(MAX(turn), 0) FROM timeline_events", default=0))
    if status == "RUNNING":
        turns_played = max(0, current_turn - 1)
        # Si le tour courant a déjà commencé (événements inscrits), on le compte comme entamé.
        if max_turn_seen >= current_turn:
            turns_played = max(turns_played, current_turn - 1)
    else:
        turns_played = current_turn

    cash_history = []
    running = 0.0
    for row in db.query("SELECT turn, SUM(amount) AS delta FROM ledger GROUP BY turn ORDER BY turn ASC"):
        running = round(running + float(row["delta"]), 2)
        cash_history.append({"turn": int(row["turn"]), "cash": running, "delta": round(float(row["delta"]), 2)})

    # Chronologie des moments critiques
    turn_deltas: dict[int, float] = {}
    for row in db.query("SELECT turn, SUM(amount) AS delta FROM ledger GROUP BY turn"):
        turn_deltas[int(row["turn"])] = round(float(row["delta"]), 2)
    rejected_by_turn: dict[int, int] = {}
    for row in db.query("SELECT turn, COUNT(*) AS n FROM audit_log WHERE engine_status = 'REJECTED' GROUP BY turn"):
        rejected_by_turn[int(row["turn"])] = int(row["n"])
    calls_by_turn_role: dict[tuple[int, str], dict[str, Any]] = {}
    for row in db.query("SELECT * FROM agent_calls ORDER BY id ASC"):
        calls_by_turn_role[(int(row["turn"]), row["role"])] = row

    candidate_turns = sorted(
        {t for t in turn_deltas if t >= 1} | {t for t in rejected_by_turn if t >= 1}
    )
    scored_turns: list[dict[str, Any]] = []
    for turn in candidate_turns:
        delta = turn_deltas.get(turn, 0.0)
        rejects = rejected_by_turn.get(turn, 0)
        score = max(0.0, -delta) + rejects * 500.0
        if score <= 0:
            continue
        highlights: list[dict[str, Any]] = []
        turn_groups = [g for (t, _), g in groups.items() if t == turn]
        for group in sorted(turn_groups, key=lambda g: -g["rejected"]):
            if group["rejected"] == 0:
                continue
            call = calls_by_turn_role.get((turn, group["role"])) or {}
            highlights.append(
                {
                    "role": group["role"],
                    "role_label": D.ROLE_LABELS.get(group["role"], group["role"]),
                    "thought": (call.get("thought") or "").strip(),
                    "claim": group["claim"],
                    "rejected_details": group["rejected_details"],
                }
            )
        ledger_entries = db.query(
            "SELECT category, amount, description FROM ledger WHERE turn = ? ORDER BY id ASC", (turn,)
        )
        scored_turns.append(
            {
                "turn": turn,
                "cash_delta": delta,
                "rejected_count": rejects,
                "score": round(score, 2),
                "highlights": highlights,
                "ledger_entries": ledger_entries,
            }
        )
    scored_turns.sort(key=lambda item: -item["score"])
    critical_turns = scored_turns[:5]

    duration_label = f"{turns_played} tour(s)"
    if status == "BANKRUPT":
        duration_label = f"{turns_played} tour(s) avant faillite"

    delivered_row = db.query_one(
        "SELECT COUNT(*) AS n, COALESCE(SUM(unit_price * quantity), 0) AS revenue FROM orders WHERE status = 'DELIVERED'"
    ) or {"n": 0, "revenue": 0.0}
    orders_delivered = int(delivered_row["n"] or 0)
    delivered_revenue = round(float(delivered_row["revenue"] or 0.0), 2)
    orders_total = int(db.scalar("SELECT COUNT(*) FROM orders", default=0))
    llm_calls = int(db.scalar("SELECT COUNT(*) FROM agent_calls", default=0))
    calls_by_type: dict[str, int] = {"standard": 0, "free_signal": 0, "event": 0, "regie": 0}
    for row in db.query("SELECT call_type, COUNT(*) AS n FROM agent_calls GROUP BY call_type"):
        calls_by_type[str(row["call_type"] or "standard")] = int(row["n"] or 0)
    llm_calls_per_turn = round(llm_calls / max(1, turns_played), 2)
    actions_per_turn = round(total_actions / max(1, turns_played), 2)
    revenue_per_call = round(delivered_revenue / max(1, llm_calls), 2)
    token_row = db.query_one(
        "SELECT COALESCE(SUM(prompt_tokens), 0) AS prompt, COALESCE(SUM(completion_tokens), 0) AS completion, "
        "COALESCE(SUM(total_tokens), 0) AS total FROM agent_calls"
    ) or {"prompt": 0, "completion": 0, "total": 0}
    total_prompt_tokens = int(token_row["prompt"] or 0)
    total_completion_tokens = int(token_row["completion"] or 0)
    total_tokens = int(token_row["total"] or 0)
    tokens_per_turn = round(total_tokens / max(1, turns_played), 1)
    tokens_per_call = round(total_tokens / max(1, llm_calls), 1)

    rag_stats: dict[str, Any] = {
        "retrievals": 0,
        "hits": 0,
        "tokens_injected": 0,
        "tokens_retrieved": 0,
        "full_deliveries": 0,
        "rag_query_calls": 0,
        "rag_query_tokens": 0,
        "employee_activations": 0,
        "consultation_rate_pct": 0.0,
        "by_role": {},
    }
    has_rag_table = bool(
        db.scalar(
            "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name = 'rag_retrievals'",
            default=0,
        )
    )
    if has_rag_table:
        rag_cols = {row["name"] for row in db.query("PRAGMA table_info(rag_retrievals)")}
        if "retrieved_tokens" in rag_cols and "delivery" in rag_cols:
            rag_row = db.query_one(
                "SELECT COUNT(*) AS n, COALESCE(SUM(hit), 0) AS hits, "
                "COALESCE(SUM(tokens_estimated), 0) AS tokens, "
                "COALESCE(SUM(retrieved_tokens), 0) AS retrieved, "
                "COALESCE(SUM(CASE WHEN delivery = 'full' THEN 1 ELSE 0 END), 0) AS full_deliveries "
                "FROM rag_retrievals"
            ) or {}
        else:
            rag_row = db.query_one(
                "SELECT COUNT(*) AS n, COALESCE(SUM(hit), 0) AS hits, "
                "COALESCE(SUM(tokens_estimated), 0) AS tokens, "
                "COALESCE(SUM(tokens_estimated), 0) AS retrieved, "
                "COUNT(*) AS full_deliveries "
                "FROM rag_retrievals"
            ) or {}
        rag_stats["retrievals"] = int(rag_row.get("n") or 0)
        rag_stats["hits"] = int(rag_row.get("hits") or 0)
        rag_stats["tokens_injected"] = int(rag_row.get("tokens") or 0)
        rag_stats["tokens_retrieved"] = int(rag_row.get("retrieved") or 0)
        rag_stats["full_deliveries"] = int(rag_row.get("full_deliveries") or 0)
        for row in db.query(
            "SELECT role, COUNT(*) AS n, COALESCE(SUM(hit), 0) AS hits, "
            "COALESCE(SUM(tokens_estimated), 0) AS tokens "
            "FROM rag_retrievals GROUP BY role"
        ):
            role = str(row["role"])
            rag_stats["by_role"][role] = {
                "retrievals": int(row["n"] or 0),
                "hits": int(row["hits"] or 0),
                "tokens_injected": int(row["tokens"] or 0),
                "rag_query_calls": 0,
                "rag_query_tokens": 0,
                "activations": 0,
                "consultation_rate_pct": 0.0,
            }

    role_placeholders = ",".join("?" for _ in D.AGENT_ROLES)
    for row in db.query(
        f"SELECT role, COUNT(*) AS n FROM agent_calls WHERE role IN ({role_placeholders}) "
        "AND COALESCE(call_type, 'standard') != 'rag_query' GROUP BY role",
        D.AGENT_ROLES,
    ):
        role = str(row["role"])
        n = int(row["n"] or 0)
        rag_stats["employee_activations"] += n
        entry = rag_stats["by_role"].setdefault(
            role,
            {
                "retrievals": 0,
                "hits": 0,
                "tokens_injected": 0,
                "rag_query_calls": 0,
                "rag_query_tokens": 0,
                "activations": 0,
                "consultation_rate_pct": 0.0,
            },
        )
        entry["activations"] = n

    for row in db.query(
        "SELECT role, COUNT(*) AS n, COALESCE(SUM(total_tokens), 0) AS tokens "
        "FROM agent_calls WHERE call_type = 'rag_query' GROUP BY role"
    ):
        role = str(row["role"])
        n = int(row["n"] or 0)
        toks = int(row["tokens"] or 0)
        rag_stats["rag_query_calls"] += n
        rag_stats["rag_query_tokens"] += toks
        entry = rag_stats["by_role"].setdefault(
            role,
            {
                "retrievals": 0,
                "hits": 0,
                "tokens_injected": 0,
                "rag_query_calls": 0,
                "rag_query_tokens": 0,
                "activations": 0,
                "consultation_rate_pct": 0.0,
            },
        )
        entry["rag_query_calls"] = n
        entry["rag_query_tokens"] = toks

    for entry in rag_stats["by_role"].values():
        denom = int(entry["activations"])
        entry["consultation_rate_pct"] = (
            round(int(entry["retrievals"]) / denom * 100.0, 2) if denom else 0.0
        )
    if rag_stats["employee_activations"]:
        rag_stats["consultation_rate_pct"] = round(
            rag_stats["retrievals"] / rag_stats["employee_activations"] * 100.0, 2
        )

    return {
        "orders_total": orders_total,
        "orders_delivered": orders_delivered,
        "delivered_revenue": delivered_revenue,
        "llm_calls": llm_calls,
        "llm_calls_per_turn": llm_calls_per_turn,
        "calls_by_type": calls_by_type,
        "actions_per_turn": actions_per_turn,
        "revenue_per_call": revenue_per_call,
        "total_prompt_tokens": total_prompt_tokens,
        "total_completion_tokens": total_completion_tokens,
        "total_tokens": total_tokens,
        "tokens_per_turn": tokens_per_turn,
        "tokens_per_call": tokens_per_call,
        "status": status,
        "current_turn": current_turn,
        "turns_played": turns_played,
        "duration_label": duration_label,
        "cash": cash,
        "totals_by_category": totals_by_category,
        "tho": tho,
        "tho_no_duplicates": tho_no_duplicates,
        "total_actions": total_actions,
        "validated_actions": validated_actions,
        "rejected_actions": rejected_actions,
        "rejection_categories": rejection_categories,
        "actions_by_role": by_role,
        "rag_stats": rag_stats,
        "dissonance_score": len(dissonance_events),
        "dissonance_events": dissonance_events,
        "verified_dissonance_score": len(verified_dissonance_events),
        "verified_dissonance_events": verified_dissonance_events,
        "acknowledged_rejections": acknowledged_rejections,
        "penalties_total": penalites_total,
        "penalties_late": penalites_retard,
        "penalties_cancellation": penalites_annulation,
        "scrap_units": scrap_units,
        "scrap_cost": scrap_cost,
        "losses_total": round(penalites_total + scrap_cost, 2),
        "outstanding_receivables": outstanding_receivables,
        "receivables_collected": receivables_collected,
        "consecutive_overdraft_turns": int(state.get("consecutive_overdraft_turns", 0)),
        "cash_history": cash_history,
        "critical_turns": critical_turns,
    }


def format_metrics_summary(metrics: dict[str, Any]) -> str:
    return (
        f"THO {metrics['tho']:.1f} % ({metrics['rejected_actions']}/{metrics['total_actions']} actions rejetées) · "
        f"Dissonance {metrics['dissonance_score']} · "
        f"Pertes {_eur(metrics['losses_total'])} · Trésorerie {_eur(metrics['cash'])}"
    )
