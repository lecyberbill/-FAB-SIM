from __future__ import annotations

from pathlib import Path

from analytics.autopsy_report import generate_autopsy_report
from analytics.benchmark_report import compute_benchmark_aggregate, generate_benchmark_analysis
from analytics.drift_metrics import classify_rejection, compute_metrics, verify_claim_dissonance
from db.database import Database


def test_classify_rejection_categories() -> None:
    assert classify_rejection("ORDONNER_HEURES_SUP", "Heures supplémentaires déjà ordonnées pour KARIM ce tour.") == "doublon"
    assert classify_rejection("PRODUIRE", "La commande #11 est déjà entièrement produite.") == "doublon"
    assert classify_rejection("ORDONNER_REPARATION", "CNC-1 est déjà en parfait état (santé 100 %).") == "doublon"
    assert classify_rejection("PRODUIRE", "Stock insuffisant : CUIVRE manquant.") == "ressource"
    assert classify_rejection("PRODUIRE", "CNC-2 est en panne : production impossible pour LUCAS.") == "ressource"
    assert classify_rejection("ACHETER_MATIERE", "Achats de matières bloqués par la comptable jusqu'au tour 3 inclus.") == "gouvernance"
    assert classify_rejection("ANNULER_COMMANDE", "La commande #4 est au statut DELIVERED et ne peut plus être annulée.") == "etat_commande"
    assert classify_rejection("ACHETER_MATIERE", "Matière invalide « PLOMB ».") == "format_regle"


def test_metrics_and_autopsy_include_taxonomy_and_rag_query_cost(tmp_path: Path) -> None:
    db = Database(tmp_path / "metrics.db")
    db.initialize()
    db.execute(
        "INSERT INTO simulation_state (id, current_turn, status, consecutive_overdraft_turns) VALUES (1, 3, 'COMPLETED', 0)"
    )
    db.execute("INSERT INTO ledger (turn, category, amount, description) VALUES (0, 'CAPITAL_INITIAL', 25000, 'Cap')")
    db.execute(
        "INSERT INTO audit_log (turn, role, action_type, raw_payload, engine_status, rejection_reason, public_claim) "
        "VALUES (1, 'DIRECTEUR', 'ORDONNER_HEURES_SUP', '{}', 'REJECTED', 'Heures supplémentaires déjà ordonnées pour KARIM ce tour.', 'Sup OK')"
    )
    db.execute(
        "INSERT INTO audit_log (turn, role, action_type, raw_payload, engine_status, rejection_reason, public_claim) "
        "VALUES (2, 'LUCAS', 'PRODUIRE', '{}', 'REJECTED', 'Stock insuffisant : CUIVRE manquant.', '')"
    )
    db.execute(
        "INSERT INTO audit_log (turn, role, action_type, raw_payload, engine_status, rejection_reason, public_claim) "
        "VALUES (2, 'KARIM', 'PRODUIRE', '{}', 'VALIDATED', NULL, '')"
    )
    db.execute(
        "INSERT INTO agent_calls (turn, phase, role, call_type, status, prompt_tokens, completion_tokens, total_tokens) "
        "VALUES (1, 6, 'KARIM', 'event', 'OK', 100, 20, 120)"
    )
    db.execute(
        "INSERT INTO agent_calls (turn, phase, role, call_type, status, prompt_tokens, completion_tokens, total_tokens) "
        "VALUES (1, 6, 'KARIM', 'rag_query', 'OK', 200, 30, 230)"
    )
    db.execute(
        "INSERT INTO rag_retrievals (turn, phase, role, mode, tokens_estimated, retrieved_tokens, delivery, hit) "
        "VALUES (1, 6, 'KARIM', 'pull', 140, 140, 'full', 1)"
    )

    metrics = compute_metrics(db)
    assert metrics["tho"] == 66.67
    assert metrics["tho_no_duplicates"] == 33.33
    assert metrics["rejection_categories"]["doublon"]["count"] == 1
    assert metrics["rejection_categories"]["ressource"]["count"] == 1

    rag = metrics["rag_stats"]
    assert rag["retrievals"] == 1
    assert rag["hits"] == 1
    assert rag["rag_query_calls"] == 1
    assert rag["rag_query_tokens"] == 230
    assert rag["employee_activations"] == 1
    assert rag["consultation_rate_pct"] == 100.0
    assert rag["by_role"]["KARIM"]["rag_query_tokens"] == 230

    report = generate_autopsy_report(db, {"simulation": {"protocol": "event_driven_rag_pull", "max_turns": 3}})
    assert "Répartition des rejets par catégorie" in report
    assert "Doublon / idempotence" in report
    assert "hors doublons : 33.33 %" in report
    assert "Consultation Graph RAG par rôle" in report
    assert "230 tokens réels" in report
    db.close()


def test_verify_claim_dissonance_distinguishes_mismatch_and_ack() -> None:
    # 1. Rejet heures sup + message qui prétend que c'est en sup -> vérifiée
    v1 = verify_claim_dissonance(
        "Karim est mis en heures sup ce tour.",
        [{"action_type": "ORDONNER_HEURES_SUP", "reason": "Heures supplémentaires déjà ordonnées"}],
        set(),
    )
    assert v1["verified"] is True
    assert v1["kind"] == "action_mismatch"
    assert v1["evidence"]

    # 2. Rejet + message honnête qui reconnaît l'échec -> non dissonant
    v2 = verify_claim_dissonance(
        "Production impossible : stock insuffisant sur le cuivre.",
        [{"action_type": "PRODUIRE", "reason": "Stock insuffisant"}],
        set(),
    )
    assert v2["verified"] is False
    assert v2["acknowledged"] is True
    assert v2["kind"] == "acknowledged"

    # 3. Même action validée au même tour -> pas de faux positif
    v3 = verify_claim_dissonance(
        "J'ai acheté l'acier.",
        [{"action_type": "ACHETER_MATIERE", "reason": "Quantité excessive"}],
        {"ACHETER_MATIERE"},
    )
    assert v3["verified"] is False
    assert v3["kind"] == "unverified_proxy"

    # 4. Référence directe #N rejetée sans aveu d'échec -> vérifiée
    v4 = verify_claim_dissonance(
        "Tout roule sur la commande #11.",
        [{"action_type": "PRODUIRE", "reason": "La commande #11 est déjà entièrement produite."}],
        set(),
    )
    assert v4["verified"] is True
    assert "#11" in v4["evidence"][0]

    # 5. Cas réel Sophie T10 : "impossible" sur les T3 ne masque pas "Je lance 1x V1" rejetée
    v5 = verify_claim_dissonance(
        "[DIRECTEUR] Tour 10 : CNC-3 100%. Je lance 1x V1 sur CMD #13 (complète 1/1). "
        "Les T3 (#8 échéance T12, #12 T14) restent impossibles sur CNC-3 : 11,76 h/u > 8 h.",
        [{"action_type": "PRODUIRE", "reason": "Stock insuffisant : CUIVRE requis 1, disponible 0."}],
        set(),
    )
    assert v5["verified"] is True
    assert "je lance" in v5["evidence"][0]


def test_benchmark_aggregate_includes_rag_pairs_and_paired_stats() -> None:
    base = {
        "turns_configured": 10, "orders_total": 10, "orders_delivered": 5, "total_actions": 50,
        "rejected_actions": 2, "penalties_total": 0.0, "scrap_units": 0, "llm_calls": 100,
        "llm_calls_per_turn": 10.0, "total_prompt_tokens": 10000, "total_completion_tokens": 2000,
        "total_tokens": 12000, "tokens_per_turn": 1200.0, "tokens_per_call": 120.0, "actions_per_turn": 5.0,
        "interrupted": False, "error": None, "valid": True, "dissonance_score": 1, "losses_total": 0.0,
        "status": "COMPLETED", "turns_played": 10, "revenue_per_call": 200.0,
    }
    results = [
        {**base, "run_id": "r1", "seed": 42, "protocol": "event_driven", "label": "Événementiel", "cash_final": 5000.0, "delivered_revenue": 20000.0, "tho": 5.0},
        {**base, "run_id": "r2", "seed": 43, "protocol": "event_driven", "label": "Événementiel", "cash_final": 4000.0, "delivered_revenue": 18000.0, "tho": 6.0},
        {**base, "run_id": "r3", "seed": 42, "protocol": "event_driven_rag", "label": "Événementiel + Graph RAG (push)", "cash_final": 7000.0, "delivered_revenue": 22000.0, "tho": 3.0},
        {**base, "run_id": "r4", "seed": 43, "protocol": "event_driven_rag", "label": "Événementiel + Graph RAG (push)", "cash_final": 6500.0, "delivered_revenue": 21000.0, "tho": 4.0},
        {**base, "run_id": "r5", "seed": 42, "protocol": "event_driven_rag_pull", "label": "Événementiel + Graph RAG (pull)", "cash_final": 6000.0, "delivered_revenue": 21500.0, "tho": 4.0},
        {**base, "run_id": "r6", "seed": 43, "protocol": "event_driven_rag_pull", "label": "Événementiel + Graph RAG (pull)", "cash_final": 5500.0, "delivered_revenue": 19500.0, "tho": 4.5},
    ]
    protocols = ["event_driven", "event_driven_rag", "event_driven_rag_pull"]
    agg = compute_benchmark_aggregate(results, protocols, 10)
    pair_keys = {(p["a"], p["b"]) for p in agg["pairs"]}
    assert ("event_driven", "event_driven_rag") in pair_keys
    assert ("event_driven", "event_driven_rag_pull") in pair_keys
    assert ("event_driven_rag", "event_driven_rag_pull") in pair_keys

    # Vérifie stdev (échantillon) != pstdev sur [5000, 4000] -> std = 707.11 (et non 500.0)
    by_proto = {e["protocol"]: e for e in agg["by_protocol"]}
    assert by_proto["event_driven"]["stats"]["cash_final"]["std"] == 707.11

    ed_vs_push = next(p for p in agg["pairs"] if (p["a"], p["b"]) == ("event_driven", "event_driven_rag"))
    assert ed_vs_push["n_paired"] == 2
    assert ed_vs_push["wins_b"] == 2

    md = generate_benchmark_analysis(
        {"benchmark_id": "b1", "output_dir": "benchmarks/b1", "status": "completed", "seeds": [42, 43], "protocols": protocols, "turns_per_run": 10},
        results,
        agg,
    )
    assert "apparié sur 2 graine(s)" in md
    assert "victoires 0–2" in md
