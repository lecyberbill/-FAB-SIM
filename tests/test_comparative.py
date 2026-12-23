from __future__ import annotations

from analytics.comparative_report import generate_comparative_analysis, score_results


def _marathon_results() -> list[dict]:
    return [
        {
            "protocol": "linear", "label": "Linéaire", "status": "BANKRUPT", "turns_played": 21,
            "turns_configured": 30, "cash_final": -17015.0, "delivered_revenue": 39085.0,
            "orders_total": 57, "orders_delivered": 18, "total_actions": 202, "rejected_actions": 5,
            "tho": 2.48, "dissonance_score": 5, "losses_total": 15319.0, "penalties_total": 14910.0,
            "scrap_units": 2, "llm_calls": 147, "llm_calls_per_turn": 7.0, "revenue_per_call": 265.88,
        },
        {
            "protocol": "hybrid", "label": "Hybride", "status": "BANKRUPT", "turns_played": 26,
            "turns_configured": 30, "cash_final": -11138.5, "delivered_revenue": 23605.0,
            "orders_total": 73, "orders_delivered": 10, "total_actions": 176, "rejected_actions": 0,
            "tho": 0.0, "dissonance_score": 0, "losses_total": 546.5, "penalties_total": 0.0,
            "scrap_units": 2, "llm_calls": 245, "llm_calls_per_turn": 9.4, "revenue_per_call": 96.35,
        },
        {
            "protocol": "event_driven", "label": "Événementiel", "status": "BANKRUPT", "turns_played": 16,
            "turns_configured": 30, "cash_final": -13775.0, "delivered_revenue": 28935.0,
            "orders_total": 39, "orders_delivered": 14, "total_actions": 181, "rejected_actions": 16,
            "tho": 8.84, "dissonance_score": 11, "losses_total": 13480.0, "penalties_total": 12930.0,
            "scrap_units": 2, "llm_calls": 192, "llm_calls_per_turn": 12.0, "revenue_per_call": 150.70,
        },
    ]


def test_score_does_not_reward_negative_cash() -> None:
    ranked = score_results(_marathon_results(), 30)
    assert [item["result"]["protocol"] for item in ranked] == ["linear", "hybrid", "event_driven"]
    assert all(item["breakdown"]["solvabilité"] == 0.0 for item in ranked)
    # Linéaire : 21 + 0 + 0 + 15 + 7.6 + 3.5 + 5 = 52.1
    assert ranked[0]["score"] == 52.1
    # Hybride : 26 + 0 + 0 + 0 + 8 + 7 + 0 = 41.0
    assert ranked[1]["score"] == 41.0


def test_solvency_is_absolute_and_scales_up_to_full_cash() -> None:
    base = {
        "status": "COMPLETED", "turns_played": 10, "delivered_revenue": 0.0, "tho": 0.0,
        "dissonance_score": 0, "revenue_per_call": 0.0,
    }
    results = [
        {**base, "protocol": "a", "label": "A", "cash_final": 25_000.0},
        {**base, "protocol": "b", "label": "B", "cash_final": 12_500.0},
        {**base, "protocol": "c", "label": "C", "cash_final": -5_000.0},
    ]
    ranked = {item["result"]["protocol"]: item for item in score_results(results, 10)}
    assert ranked["a"]["breakdown"]["solvabilité"] == 25.0
    assert ranked["b"]["breakdown"]["solvabilité"] == 12.5
    assert ranked["c"]["breakdown"]["solvabilité"] == 0.0
    assert ranked["a"]["score"] > ranked["b"]["score"] > ranked["c"]["score"]


def test_comparative_report_wording_with_all_negative_cash() -> None:
    markdown = generate_comparative_analysis(_marathon_results(), {"turns_per_mode": 30, "order": ["linear", "hybrid", "event_driven"]})
    assert "Aucun mode n'a survécu" in markdown
    assert "aucune trésorerie positive" in markdown.lower()
    assert "en tête avec -" not in markdown
    assert "solvabilité 25 pts" in markdown
    assert "Linéaire" in markdown and "Hybride" in markdown and "Événementiel" in markdown
