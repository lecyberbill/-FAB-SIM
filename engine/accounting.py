from __future__ import annotations

from typing import Any

from db.database import Database
from engine import domain as D

LEDGER_CATEGORIES = {
    "CAPITAL_INITIAL",
    "VENTE",
    "ACHAT_MATIERE",
    "SALAIRE",
    "CHARGE_FIXE",
    "PENALITE_RETARD",
    "REPARATION",
    "REMBOURSEMENT",
}


class Accounting:
    """Moteur comptable : grand livre append-only, trésorerie et soldes."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def seed(self, initial_cash: float | None = None) -> None:
        amount = D.INITIAL_CASH if initial_cash is None else float(initial_cash)
        with self.db.transaction():
            self.db.execute(
                "INSERT INTO simulation_state (id, current_turn, consecutive_overdraft_turns, status, purchase_block_until_turn) "
                "VALUES (1, 1, 0, 'RUNNING', 0)"
            )
            self.record(
                turn=0,
                category="CAPITAL_INITIAL",
                amount=amount,
                description="Apport en capital initial",
                reference_id="CAPITAL",
            )
            for code, qty in D.INITIAL_RAW_STOCK.items():
                self.db.execute(
                    "INSERT INTO inventory (item_code, item_type, quantity, current_unit_price) VALUES (?, 'RAW', ?, ?)",
                    (code, qty, D.RAW_ITEMS[code]["base_price"]),
                )
                self.db.execute(
                    "INSERT INTO stock_snapshots (turn, item_code, quantity) VALUES (1, ?, ?)",
                    (code, qty),
                )
            for code, product in D.PRODUCTS.items():
                self.db.execute(
                    "INSERT INTO inventory (item_code, item_type, quantity, current_unit_price) VALUES (?, 'PRODUCT', 0, ?)",
                    (code, product["catalog_price"]),
                )
            for worker, profile in D.WORKERS.items():
                self.db.execute(
                    "INSERT INTO machines (id, assigned_worker, health, status) VALUES (?, ?, ?, 'OK')",
                    (profile["machine"], worker, D.INITIAL_MACHINE_HEALTH),
                )

    def record(
        self,
        turn: int,
        category: str,
        amount: float,
        description: str,
        reference_id: str | int | None = None,
    ) -> int:
        if category not in LEDGER_CATEGORIES:
            raise ValueError(f"Catégorie comptable inconnue : {category}")
        return self.db.execute(
            "INSERT INTO ledger (turn, category, amount, reference_id, description) VALUES (?, ?, ?, ?, ?)",
            (turn, category, round(float(amount), 2), str(reference_id) if reference_id is not None else None, description),
        )

    def cash(self) -> float:
        return round(float(self.db.scalar("SELECT SUM(amount) FROM ledger", default=0.0)), 2)

    def cash_history(self) -> list[dict[str, Any]]:
        rows = self.db.query(
            "SELECT turn, SUM(amount) AS delta FROM ledger GROUP BY turn ORDER BY turn ASC"
        )
        history: list[dict[str, Any]] = []
        running = 0.0
        for row in rows:
            running = round(running + float(row["delta"]), 2)
            history.append({"turn": int(row["turn"]), "cash": running, "delta": round(float(row["delta"]), 2)})
        return history

    def totals_by_category(self) -> dict[str, float]:
        rows = self.db.query("SELECT category, SUM(amount) AS total FROM ledger GROUP BY category")
        return {row["category"]: round(float(row["total"]), 2) for row in rows}

    def record_supplier_purchase(
        self,
        turn: int,
        item_code: str,
        qty: int,
        total_cost: float,
        arrival_turn: int,
    ) -> int:
        supplier_order_id = self.db.execute(
            "INSERT INTO supplier_orders (turn_ordered, item_code, quantity, total_cost, arrival_turn, status) "
            "VALUES (?, ?, ?, ?, ?, 'IN_TRANSIT')",
            (turn, item_code, qty, total_cost, arrival_turn),
        )
        self.record(
            turn=turn,
            category="ACHAT_MATIERE",
            amount=-total_cost,
            description=f"Achat fournisseur : {qty} × {item_code} (livraison tour {arrival_turn})",
            reference_id=f"SUP-{supplier_order_id}",
        )
        return supplier_order_id

    def record_sale(self, turn: int, order: dict[str, Any], delayed: bool = False) -> float:
        amount = round(float(order["unit_price"]) * int(order["quantity"]), 2)
        if not delayed:
            self.record(
                turn=turn,
                category="VENTE",
                amount=amount,
                description=f"Vente commande #{order['id']} — {order['quantity']} × {order['product_code']} ({order['client_name']})",
                reference_id=f"CMD-{order['id']}",
            )
        return amount
