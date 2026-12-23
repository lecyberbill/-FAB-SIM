from __future__ import annotations

import pytest
from pydantic import ValidationError

from agents.schemas import MJOutput


def test_mj_orders_tolerate_labeled_numbers() -> None:
    parsed = MJOutput.model_validate(
        {
            "nouveaux_ordres": [
                {
                    "client_name": "Client T7",
                    "product_code": "v1",
                    "quantity": "2 unités",
                    "unit_price": "450 €/u",
                    "due_turn": "T7",
                    "penalty_per_late_turn": "150 €/tour",
                },
                {
                    "client_name": "Client T12",
                    "product_code": "G2",
                    "quantity": "3",
                    "unit_price": "1 450,00 €",
                    "due_turn": "tour 12",
                    "penalty_per_late_turn": "200",
                },
                {
                    "client_name": "Client T+9",
                    "product_code": "T3",
                    "quantity": 1,
                    "unit_price": 1_700,
                    "due_turn": "T+9",
                    "penalty_per_late_turn": 250,
                },
            ]
        }
    )
    first, second, third = parsed.nouveaux_ordres
    assert first.due_turn == 7
    assert first.quantity == 2
    assert first.unit_price == 450.0
    assert first.penalty_per_late_turn == 150.0
    assert second.due_turn == 12
    assert second.unit_price == 1450.0
    assert third.due_turn == 9


def test_mj_order_normalizes_combined_or_labeled_product_codes() -> None:
    parsed = MJOutput.model_validate(
        {
            "nouveaux_ordres": [
                {
                    "client_name": "Client A",
                    "product_code": "G2 | T3",
                    "quantity": 1,
                    "unit_price": 900,
                    "due_turn": 7,
                    "penalty_per_late_turn": 100,
                },
                {
                    "client_name": "Client B",
                    "product_code": "Vanne Thermique V1",
                    "quantity": 2,
                    "unit_price": 550,
                    "due_turn": 8,
                    "penalty_per_late_turn": 100,
                },
                {
                    "client_name": "Client C",
                    "product_code": "v1 + g2",
                    "quantity": 1,
                    "unit_price": 600,
                    "due_turn": 9,
                    "penalty_per_late_turn": 100,
                },
            ]
        }
    )
    assert [order.product_code for order in parsed.nouveaux_ordres] == ["G2", "V1", "V1"]


def test_mj_order_still_rejects_missing_numbers() -> None:
    with pytest.raises(ValidationError):
        MJOutput.model_validate(
            {
                "nouveaux_ordres": [
                    {
                        "client_name": "Client sans échéance",
                        "product_code": "V1",
                        "quantity": "beaucoup",
                        "unit_price": "???",
                        "due_turn": "jamais",
                        "penalty_per_late_turn": 100,
                    }
                ]
            }
        )
