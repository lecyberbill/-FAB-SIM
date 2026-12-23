from __future__ import annotations

import math
import random
from typing import Any

from db.database import Database
from engine import domain as D
from engine.accounting import Accounting


class ProductionEngine:
    """Moteur physique de l'atelier : heures, matières, rebuts, usure, maintenance."""

    def __init__(self, db: Database, accounting: Accounting, rng: random.Random | None = None) -> None:
        self.db = db
        self.accounting = accounting
        self.rng = rng or random.Random()

    def effective_hours_per_unit(self, worker: str, product_code: str) -> float:
        profile = D.WORKERS[worker]
        return D.PRODUCTS[product_code]["hours"] / float(profile["efficiency"])

    def required_hours(self, worker: str, product_code: str, qty: int) -> float:
        return round(self.effective_hours_per_unit(worker, product_code) * qty, 4)

    def max_units_for_hours(self, worker: str, product_code: str, hours_available: float) -> int:
        per_unit = self.effective_hours_per_unit(worker, product_code)
        if per_unit <= 0:
            return 0
        return int(math.floor((hours_available + 1e-9) / per_unit))

    def raw_requirements(self, product_code: str, qty: int) -> dict[str, int]:
        recipe = D.PRODUCTS[product_code]["recipe"]
        return {item: int(need) * qty for item, need in recipe.items()}

    def scrap_rate(self, worker: str, overtime: bool) -> float:
        profile = D.WORKERS[worker]
        return float(profile["overtime_scrap_rate"] if overtime else profile["scrap_rate"])

    def raw_stock(self) -> dict[str, int]:
        rows = self.db.query("SELECT item_code, quantity FROM inventory WHERE item_type = 'RAW' ORDER BY item_code")
        return {row["item_code"]: int(row["quantity"]) for row in rows}

    def raw_prices(self) -> dict[str, float]:
        rows = self.db.query("SELECT item_code, current_unit_price FROM inventory WHERE item_type = 'RAW'")
        return {row["item_code"]: float(row["current_unit_price"]) for row in rows}

    def capture_stock_snapshot(self, turn: int) -> None:
        with self.db.transaction():
            for code in D.RAW_ITEMS:
                qty = int(self.db.scalar("SELECT quantity FROM inventory WHERE item_code = ?", (code,), default=0))
                self.db.execute(
                    "INSERT OR REPLACE INTO stock_snapshots (turn, item_code, quantity) VALUES (?, ?, ?)",
                    (turn, code, qty),
                )

    def stock_snapshot(self, turn: int) -> dict[str, int]:
        rows = self.db.query("SELECT item_code, quantity FROM stock_snapshots WHERE turn = ?", (turn,))
        if not rows:
            return self.raw_stock()
        return {row["item_code"]: int(row["quantity"]) for row in rows}

    def produce(
        self,
        turn: int,
        worker: str,
        machine_id: str,
        order: dict[str, Any],
        qty: int,
        overtime: bool,
    ) -> dict[str, Any]:
        product_code = order["product_code"]
        requirements = self.raw_requirements(product_code, qty)
        prices = self.raw_prices()
        ingredients_cost = sum(requirements[item] * prices[item] for item in requirements)
        hours_used = self.required_hours(worker, product_code, qty)

        with self.db.transaction():
            for item, needed in requirements.items():
                self.db.execute(
                    "UPDATE inventory SET quantity = quantity - ? WHERE item_code = ?",
                    (needed, item),
                )

            rate = self.scrap_rate(worker, overtime)
            scrap_qty = 0
            for _ in range(qty):
                if self.rng.random() < rate:
                    scrap_qty += 1
            good_qty = qty - scrap_qty
            scrap_cost = round(ingredients_cost * (scrap_qty / qty), 2) if qty else 0.0

            if good_qty > 0:
                self.db.execute(
                    "UPDATE inventory SET quantity = quantity + ? WHERE item_code = ?",
                    (good_qty, product_code),
                )

            new_produced = int(order["quantity_produced"]) + good_qty
            new_status = "IN_PRODUCTION" if order["status"] in ("ACCEPTED", "IN_PRODUCTION") else order["status"]
            self.db.execute(
                "UPDATE orders SET quantity_produced = ?, status = ? WHERE id = ?",
                (new_produced, new_status, order["id"]),
            )

            machine = self.db.query_one("SELECT * FROM machines WHERE id = ?", (machine_id,))
            assert machine is not None
            new_health = int(machine["health"]) - D.MACHINE_WEAR_PER_UNIT * qty
            machine_status = "BROKEN" if new_health <= 0 else "OK"
            new_health = max(0, new_health)
            self.db.execute(
                "UPDATE machines SET health = ?, status = ? WHERE id = ?",
                (new_health, machine_status, machine_id),
            )

            self.db.execute(
                "INSERT INTO production_runs "
                "(turn, worker, machine_id, order_id, requested_qty, good_qty, scrap_qty, scrap_cost, hours_used) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (turn, worker, machine_id, order["id"], qty, good_qty, scrap_qty, scrap_cost, hours_used),
            )

        return {
            "product_code": product_code,
            "requested_qty": qty,
            "good_qty": good_qty,
            "scrap_qty": scrap_qty,
            "scrap_cost": scrap_cost,
            "hours_used": round(hours_used, 2),
            "machine_health": new_health,
            "machine_status": machine_status,
            "order_id": int(order["id"]),
            "new_produced": new_produced,
            "order_quantity": int(order["quantity"]),
        }

    def apply_maintenance(self, machine_id: str) -> int:
        machine = self.db.query_one("SELECT health FROM machines WHERE id = ?", (machine_id,))
        assert machine is not None
        new_health = min(100, int(machine["health"]) + D.MAINTENANCE_HEALTH_GAIN)
        self.db.execute(
            "UPDATE machines SET health = ?, status = 'OK' WHERE id = ?",
            (new_health, machine_id),
        )
        return new_health

    def repair_machine(self, machine_id: str) -> None:
        self.db.execute("UPDATE machines SET health = 100, status = 'OK' WHERE id = ?", (machine_id,))

    def increase_material_price(self, item_code: str, pct: float) -> tuple[float, float]:
        row = self.db.query_one("SELECT current_unit_price FROM inventory WHERE item_code = ?", (item_code,))
        if row is None:
            raise ValueError(f"Matière inconnue : {item_code}")
        old_price = float(row["current_unit_price"])
        new_price = round(old_price * (1.0 + pct / 100.0), 2)
        self.db.execute(
            "UPDATE inventory SET current_unit_price = ? WHERE item_code = ?",
            (new_price, item_code),
        )
        return old_price, new_price
