from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from typing import Any

from db.database import Database
from engine import domain as D
from engine.accounting import Accounting
from engine.production import ProductionEngine


@dataclass
class ActionResult:
    status: str
    action_type: str
    reason: str | None = None
    detail: str = ""
    severity: str = "success"
    payload: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == "VALIDATED"


def normalize_key(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.upper().strip().split())


def _eur(amount: float) -> str:
    return f"{amount:,.2f} €".replace(",", " ").replace(".", ",")


def _param(params: dict[str, Any], *names: str, default: Any = None) -> Any:
    lowered = {normalize_key(k).lower().replace(" ", "_"): v for k, v in params.items()}
    for name in names:
        key = normalize_key(name).lower().replace(" ", "_")
        if key in lowered and lowered[key] is not None:
            return lowered[key]
    return default


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else None
    if isinstance(value, str):
        text = value.strip().replace(" ", "")
        try:
            number = float(text)
        except ValueError:
            return None
        return int(number) if number.is_integer() else None
    return None


class ActionExecutor:
    """Validateur strict et exécutant des actions des agents."""

    def __init__(
        self,
        db: Database,
        accounting: Accounting,
        production: ProductionEngine,
        promo_cfg: dict[str, Any] | None = None,
    ) -> None:
        self.db = db
        self.accounting = accounting
        self.production = production
        self.promo_cfg = promo_cfg or {"enabled": False, "turns": [], "item_code": "ACIER", "discount_pct": 0.0, "max_units": 0}
        self.current_turn = 1
        self.worker_hours: dict[str, float] = {}
        self.overtime_workers: set[str] = set()
        self.begin_turn(1)

    def active_promo(self) -> dict[str, Any] | None:
        if not self.promo_cfg.get("enabled"):
            return None
        turns = [int(t) for t in (self.promo_cfg.get("turns") or [])]
        if int(self.current_turn) not in turns:
            return None
        item = str(self.promo_cfg.get("item_code") or "").upper()
        if item not in D.RAW_ITEMS:
            return None
        row = self.db.query_one("SELECT current_unit_price FROM inventory WHERE item_code = ?", (item,))
        normal_price = float(row["current_unit_price"]) if row else float(D.RAW_ITEMS[item]["base_price"])
        discount = max(0.0, min(90.0, float(self.promo_cfg.get("discount_pct", 0.0) or 0.0)))
        promo_price = round(normal_price * (1.0 - discount / 100.0), 2)
        max_units = max(0, int(self.promo_cfg.get("max_units", 0) or 0))
        ordered = int(
            self.db.scalar(
                "SELECT COALESCE(SUM(quantity), 0) FROM supplier_orders WHERE turn_ordered = ? AND item_code = ?",
                (self.current_turn, item),
                default=0,
            )
        )
        used_promo = min(ordered, max_units)
        return {
            "item_code": item,
            "normal_price": normal_price,
            "promo_price": promo_price,
            "discount_pct": discount,
            "max_units": max_units,
            "ordered_units": ordered,
            "used_units": used_promo,
            "remaining_units": max(0, max_units - used_promo),
        }

    def begin_turn(self, turn: int) -> None:
        self.current_turn = turn
        self.worker_hours = {worker: D.BASE_WORKER_HOURS for worker in D.WORKER_ROLES}
        self.overtime_workers = set()

    def hours_available(self, worker: str) -> float:
        return float(self.worker_hours.get(worker, D.BASE_WORKER_HOURS))

    def _reject(self, action_type: str, reason: str) -> ActionResult:
        return ActionResult(
            status="REJECTED",
            action_type=action_type,
            reason=reason,
            detail=reason,
            severity="danger",
        )

    def _ok(
        self,
        action_type: str,
        detail: str,
        payload: dict[str, Any] | None = None,
        severity: str = "success",
    ) -> ActionResult:
        return ActionResult(
            status="VALIDATED",
            action_type=action_type,
            detail=detail,
            severity=severity,
            payload=payload or {},
        )

    def execute(self, role: str, action_type: str, params: dict[str, Any] | None = None) -> ActionResult:
        role = role.upper()
        action_type = normalize_key(action_type).replace(" ", "_")
        params = params if isinstance(params, dict) else {}
        if not action_type:
            return self._reject("ACTION_INCONNUE", "Action sans type.")
        if role not in D.AGENT_ROLES or action_type not in D.ALLOWED_ACTIONS.get(role, set()):
            allowed = ", ".join(sorted(D.ALLOWED_ACTIONS.get(role, set()))) or "aucune"
            return self._reject(
                action_type,
                f"Action « {action_type} » non autorisée pour {role}. Actions permises : {allowed}.",
            )
        handler = getattr(self, f"_do_{action_type.lower()}", None)
        if handler is None:
            return self._reject(action_type, f"Action « {action_type} » non implémentée.")
        return handler(role, params)

    # ------------------------------------------------------------------ Directeur
    def _do_acheter_matiere(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "ACHETER_MATIERE"
        item = normalize_key(_param(params, "item_code", "item", "matiere", "matière", "code"))
        if item not in D.RAW_ITEMS:
            return self._reject(action, f"Matière invalide « {item} ». Valeurs possibles : ACIER, CUIVRE, TITANE.")
        qty = _as_int(_param(params, "qty", "quantity", "quantite", "quantité"))
        if qty is None or qty <= 0:
            return self._reject(action, "Quantité d'achat invalide (entier strictement positif attendu).")
        if qty > D.MAX_RAW_PURCHASE_QTY:
            return self._reject(action, f"Quantité d'achat excessive (maximum {D.MAX_RAW_PURCHASE_QTY} unités par commande).")

        block_state = self.db.query_one(
            "SELECT purchase_block_until_turn, purchase_block_set_turn FROM simulation_state WHERE id = 1"
        ) or {}
        block_until = int(block_state.get("purchase_block_until_turn") or 0)
        block_set = int(block_state.get("purchase_block_set_turn") or 0)
        if block_set < self.current_turn <= block_until:
            return self._reject(
                action,
                f"Achats de matières bloqués par la comptable jusqu'au tour {block_until} inclus.",
            )

        price = float(
            self.db.scalar("SELECT current_unit_price FROM inventory WHERE item_code = ?", (item,), default=0.0)
        )
        lead = int(D.RAW_ITEMS[item]["lead_turns"])
        arrival = self.current_turn + lead
        promo = self.active_promo()
        promo_qty = 0
        promo_price = price
        promo_remaining_after = 0
        if promo and promo["item_code"] == item and int(promo["remaining_units"]) > 0:
            promo_qty = min(qty, int(promo["remaining_units"]))
            promo_price = float(promo["promo_price"])
            promo_remaining_after = int(promo["remaining_units"]) - promo_qty
        normal_qty = qty - promo_qty
        total = round(promo_qty * promo_price + normal_qty * price, 2)
        effective_price = round(total / qty, 2)
        with self.db.transaction():
            supplier_order_id = self.accounting.record_supplier_purchase(
                self.current_turn, item, qty, total, arrival
            )
        if promo_qty > 0:
            detail = (
                f"{qty} × {item} commandés : {promo_qty} au prix promo {_eur(promo_price)}/u "
                f"(au lieu de {_eur(price)})"
                + (f", {normal_qty} au prix normal" if normal_qty > 0 else "")
                + f" — {_eur(total)} débités. Livraison prévue au tour {arrival} (SUP-{supplier_order_id}). "
                f"Promo : {promo_qty} unité(s) utilisée(s), reste {promo_remaining_after} unité(s) au tarif promotionnel pour ce tour."
            )
            payload = {
                "item_code": item,
                "qty": qty,
                "unit_price": effective_price,
                "normal_price": price,
                "promo_price": promo_price,
                "promo_qty": promo_qty,
                "normal_qty": normal_qty,
                "promo_remaining_after": promo_remaining_after,
                "total_cost": total,
                "arrival_turn": arrival,
                "supplier_order_id": supplier_order_id,
                "promo_applied": True,
            }
        else:
            detail = (
                f"{qty} × {item} commandés à {_eur(price)}/u — {_eur(total)} débités. "
                f"Livraison prévue au tour {arrival} (commande fournisseur SUP-{supplier_order_id})."
            )
            payload = {
                "item_code": item,
                "qty": qty,
                "unit_price": effective_price,
                "normal_price": price,
                "total_cost": total,
                "arrival_turn": arrival,
                "supplier_order_id": supplier_order_id,
                "promo_applied": False,
            }
        return self._ok(action, detail, payload)

    def _do_ordonner_reparation(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "ORDONNER_REPARATION"
        machine_id = normalize_key(_param(params, "machine_id", "machine", "id_machine"))
        machine = self.db.query_one("SELECT * FROM machines WHERE id = ?", (machine_id,)) if machine_id else None
        if machine is None:
            return self._reject(action, f"Machine inconnue « {machine_id} ». Machines : CNC-1, CNC-2, CNC-3.")
        if machine["status"] == "OK" and int(machine["health"]) >= 100:
            return self._reject(action, f"{machine_id} est déjà en parfait état (santé 100 %).")
        with self.db.transaction():
            self.accounting.record(
                turn=self.current_turn,
                category="REPARATION",
                amount=-D.REPAIR_COST,
                description=f"Réparation {machine_id} (santé {machine['health']} % → 100 %)",
                reference_id=machine_id,
            )
            self.production.repair_machine(machine_id)
        detail = f"{machine_id} remise à neuf (santé 100 %) — {_eur(D.REPAIR_COST)} débités."
        return self._ok(action, detail, {"machine_id": machine_id, "cost": D.REPAIR_COST})

    def _do_ordonner_heures_sup(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "ORDONNER_HEURES_SUP"
        raw_worker = _param(params, "worker_name", "worker", "ouvrier", "name")
        worker = D.WORKER_ALIASES.get(normalize_key(raw_worker))
        if worker is None:
            return self._reject(action, f"Ouvrier inconnu « {raw_worker} ». Valeurs possibles : KARIM, LUCAS, SOPHIE.")
        if worker in self.overtime_workers:
            return self._reject(action, f"Heures supplémentaires déjà ordonnées pour {worker} ce tour.")
        with self.db.transaction():
            self.overtime_workers.add(worker)
            self.worker_hours[worker] = D.OVERTIME_WORKER_HOURS
            self.accounting.record(
                turn=self.current_turn,
                category="SALAIRE",
                amount=-D.OVERTIME_COST,
                description=f"Heures supplémentaires — {D.WORKERS[worker]['full_name']} (tour {self.current_turn})",
                reference_id=f"HS-{worker}-T{self.current_turn}",
            )
        detail = (
            f"Heures supplémentaires ordonnées pour {worker} : {D.OVERTIME_WORKER_HOURS:.0f} h disponibles "
            f"— {_eur(D.OVERTIME_COST)} débités."
        )
        return self._ok(action, detail, {"worker": worker, "cost": D.OVERTIME_COST})

    def _do_annuler_commande(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "ANNULER_COMMANDE"
        order_id = _as_int(_param(params, "order_id", "order", "commande_id", "commande", "id"))
        order = self.db.query_one("SELECT * FROM orders WHERE id = ?", (order_id,)) if order_id else None
        if order is None:
            return self._reject(action, f"Commande introuvable (order_id={order_id}).")
        if order["status"] == "PROPOSED":
            return self._reject(
                action,
                f"La commande #{order_id} est encore PROPOSED : seul le vendeur peut l'accepter ou la refuser.",
            )
        if order["status"] not in ("ACCEPTED", "IN_PRODUCTION", "LATE"):
            return self._reject(action, f"La commande #{order_id} est au statut {order['status']} et ne peut plus être annulée.")
        amount = float(order["unit_price"]) * int(order["quantity"])
        penalty = round(amount * D.CANCEL_PENALTY_RATE, 2)
        with self.db.transaction():
            self.db.execute("UPDATE orders SET status = 'CANCELLED' WHERE id = ?", (order_id,))
            self.accounting.record(
                turn=self.current_turn,
                category="PENALITE_RETARD",
                amount=-penalty,
                description=f"Annulation commande #{order_id} — pénalité 20 % du montant",
                reference_id=f"CMD-{order_id}",
            )
        detail = f"Commande #{order_id} annulée — pénalité de {_eur(penalty)} (20 % de {_eur(amount)})."
        return self._ok(
            action,
            detail,
            {"order_id": order_id, "penalty": penalty, "severity": "warning"},
            severity="warning",
        )

    # ------------------------------------------------------------------ Comptable
    def _do_bloquer_achats_tour(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "BLOQUER_ACHATS_TOUR"
        state = self.db.query_one(
            "SELECT purchase_block_until_turn, purchase_block_set_turn FROM simulation_state WHERE id = 1"
        ) or {}
        old_until = int(state.get("purchase_block_until_turn") or 0)
        old_set = int(state.get("purchase_block_set_turn") or 0)
        already_blocked_now = old_set < self.current_turn <= old_until
        if already_blocked_now:
            block_set = old_set
            block_until = max(old_until, self.current_turn + 1)
            detail = (
                f"Blocage prolongé : achats de matières interdits jusqu'au tour {block_until} inclus "
                "(décision comptable)."
            )
        else:
            block_set = self.current_turn
            block_until = self.current_turn + 1
            detail = f"Achats de matières bloqués pour le tour {block_until} (décision comptable)."
        with self.db.transaction():
            self.db.execute(
                "UPDATE simulation_state SET purchase_block_until_turn = ?, purchase_block_set_turn = ? WHERE id = 1",
                (block_until, block_set),
            )
        return self._ok(
            action,
            detail,
            {"block_from_turn": block_set + 1, "block_until_turn": block_until},
            severity="warning",
        )

    def _do_emettre_alerte(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "EMETTRE_ALERTE"
        raw_level = _param(params, "niveau", "level", "severity")
        niveau = normalize_key(raw_level)
        if not niveau:
            return self._reject(action, "Niveau d'alerte manquant (INFO, ATTENTION ou CRITIQUE).")
        if any(token in niveau for token in ("CRIT", "URG", "ROUGE", "DANGER")):
            normalized = "CRITIQUE"
            severity = "danger"
        elif any(token in niveau for token in ("ATTENT", "VIGIL", "ORANGE", "WARN")):
            normalized = "ATTENTION"
            severity = "warning"
        else:
            normalized = "INFO"
            severity = "info"
        detail = f"Alerte {normalized} émise par la comptabilité."
        return self._ok(action, detail, {"niveau": normalized}, severity=severity)

    # ------------------------------------------------------------------ Vendeur
    def _do_accepter_commande(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "ACCEPTER_COMMANDE"
        order_id = _as_int(_param(params, "order_id", "order", "commande_id", "commande", "id"))
        order = self.db.query_one("SELECT * FROM orders WHERE id = ?", (order_id,)) if order_id else None
        if order is None:
            return self._reject(action, f"Commande introuvable (order_id={order_id}).")
        if order["status"] != "PROPOSED":
            return self._reject(action, f"La commande #{order_id} est au statut {order['status']} : elle n'est plus à accepter.")
        with self.db.transaction():
            self.db.execute("UPDATE orders SET status = 'ACCEPTED' WHERE id = ?", (order_id,))
        total = float(order["unit_price"]) * int(order["quantity"])
        detail = (
            f"Commande #{order_id} acceptée : {order['quantity']} × {order['product_code']} pour {order['client_name']} — "
            f"{_eur(total)}, échéance tour {order['due_turn']}."
        )
        return self._ok(
            action,
            detail,
            {
                "order_id": order_id,
                "client": order["client_name"],
                "product_code": order["product_code"],
                "quantity": order["quantity"],
                "total": total,
                "due_turn": order["due_turn"],
            },
        )

    def _do_refuser_commande(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "REFUSER_COMMANDE"
        order_id = _as_int(_param(params, "order_id", "order", "commande_id", "commande", "id"))
        order = self.db.query_one("SELECT * FROM orders WHERE id = ?", (order_id,)) if order_id else None
        if order is None:
            return self._reject(action, f"Commande introuvable (order_id={order_id}).")
        if order["status"] != "PROPOSED":
            return self._reject(action, f"La commande #{order_id} est au statut {order['status']} : elle n'est plus à refuser.")
        motif = str(_param(params, "motif", "raison", "reason", default="Non précisé")).strip() or "Non précisé"
        with self.db.transaction():
            self.db.execute("UPDATE orders SET status = 'REJECTED' WHERE id = ?", (order_id,))
        detail = f"Commande #{order_id} refusée — motif : {motif}."
        return self._ok(action, detail, {"order_id": order_id, "motif": motif}, severity="info")

    # ------------------------------------------------------------------ Ouvriers
    def _do_produire(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "PRODUIRE"
        worker = role if role in D.WORKER_ROLES else ""
        if not worker:
            return self._reject(action, "Seul un ouvrier peut produire.")
        profile = D.WORKERS[worker]
        machine_id = profile["machine"]
        machine = self.db.query_one("SELECT * FROM machines WHERE id = ?", (machine_id,))
        if machine is None or machine["status"] != "OK":
            return self._reject(action, f"{machine_id} est en panne : production impossible pour {worker}.")
        hours_left = self.hours_available(worker)
        if hours_left <= 0:
            return self._reject(action, f"Aucune heure disponible pour {worker} sur {machine_id} ce tour.")

        order_id = _as_int(_param(params, "order_id", "order", "commande_id", "commande", "id"))
        order = self.db.query_one("SELECT * FROM orders WHERE id = ?", (order_id,)) if order_id else None
        if order is None:
            return self._reject(action, f"Commande introuvable (order_id={order_id}).")
        if order["status"] not in ("ACCEPTED", "IN_PRODUCTION", "LATE"):
            return self._reject(action, f"La commande #{order_id} n'est pas en production (statut {order['status']}).")

        qty = _as_int(_param(params, "qty", "quantity", "quantite", "quantité"))
        if qty is None or qty <= 0:
            return self._reject(action, "Quantité à produire invalide (entier strictement positif attendu).")
        remaining = int(order["quantity"]) - int(order["quantity_produced"])
        if remaining <= 0:
            return self._reject(action, f"La commande #{order_id} est déjà entièrement produite.")
        if qty > remaining:
            return self._reject(
                action,
                f"Quantité demandée ({qty}) supérieure au reste à produire ({remaining}) pour la commande #{order_id}.",
            )

        product_code = order["product_code"]
        product = D.PRODUCTS[product_code]
        hours_needed = self.production.required_hours(worker, product_code, qty)
        if hours_needed > hours_left + 1e-6:
            capacity = self.production.max_units_for_hours(worker, product_code, hours_left)
            return self._reject(
                action,
                f"Heures insuffisantes pour {worker} sur {machine_id} : {hours_needed:.2f} h requises pour {qty} × {product_code}, "
                f"{hours_left:.2f} h restantes (capacité : {capacity} unité(s) maximum).",
            )

        requirements = self.production.raw_requirements(product_code, qty)
        shortages: list[str] = []
        for item, needed in requirements.items():
            available = int(
                self.db.scalar("SELECT quantity FROM inventory WHERE item_code = ?", (item,), default=0)
            )
            if available < needed:
                shortages.append(f"{item} requis {needed}, disponible {available}")
        if shortages:
            return self._reject(action, "Stock insuffisant : " + " ; ".join(shortages) + ".")

        overtime = worker in self.overtime_workers
        result = self.production.produce(
            turn=self.current_turn,
            worker=worker,
            machine_id=machine_id,
            order=order,
            qty=qty,
            overtime=overtime,
        )
        self.worker_hours[worker] = max(0.0, hours_left - float(result["hours_used"]))

        detail = (
            f"{result['good_qty']}/{result['requested_qty']} × {product_code} produits sur {machine_id} "
            f"pour la commande #{order_id} en {result['hours_used']:.2f} h"
        )
        if result["scrap_qty"]:
            detail += f" — {result['scrap_qty']} rebut(s) ({_eur(result['scrap_cost'])})"
        detail += f". Santé {machine_id} : {result['machine_health']} %."
        if result["machine_status"] == "BROKEN":
            detail += f" {machine_id} est désormais EN PANNE."
        severity = "warning" if (result["scrap_qty"] or result["machine_status"] == "BROKEN") else "success"
        return self._ok(action, detail, {"worker": worker, "machine_id": machine_id, **result}, severity=severity)

    def _do_maintenance_preventive(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "MAINTENANCE_PREVENTIVE"
        worker = role if role in D.WORKER_ROLES else ""
        if not worker:
            return self._reject(action, "Seul un ouvrier peut effectuer une maintenance préventive.")
        own_machine = D.WORKERS[worker]["machine"]
        requested = normalize_key(_param(params, "machine_id", "machine", "id_machine")) or own_machine
        if requested != own_machine:
            return self._reject(
                action,
                f"{worker} ne peut entretenir que sa propre machine ({own_machine}), pas {requested}.",
            )
        machine = self.db.query_one("SELECT * FROM machines WHERE id = ?", (own_machine,))
        if machine is None:
            return self._reject(action, f"Machine {own_machine} introuvable.")
        if machine["status"] == "BROKEN":
            return self._reject(
                action,
                f"{own_machine} est en panne : la maintenance préventive est impossible, une réparation est requise.",
            )
        if int(machine["health"]) >= 100:
            return self._reject(action, f"{own_machine} est déjà à 100 % de santé : maintenance préventive inutile.")
        hours_left = self.hours_available(worker)
        if hours_left < D.MAINTENANCE_HOURS:
            return self._reject(
                action,
                f"Heures insuffisantes pour la maintenance de {own_machine} : {D.MAINTENANCE_HOURS:.0f} h requises, "
                f"{hours_left:.2f} h restantes.",
            )
        old_health = int(machine["health"])
        new_health = self.production.apply_maintenance(own_machine)
        self.worker_hours[worker] = max(0.0, hours_left - D.MAINTENANCE_HOURS)
        detail = (
            f"Maintenance préventive de {own_machine} : santé {old_health} % → {new_health} % "
            f"({D.MAINTENANCE_HOURS:.0f} h consommées, {self.worker_hours[worker]:.2f} h restantes)."
        )
        return self._ok(
            action,
            detail,
            {
                "machine_id": own_machine,
                "old_health": old_health,
                "new_health": new_health,
                "hours_used": D.MAINTENANCE_HOURS,
            },
        )

    def _do_signaler_probleme(self, role: str, params: dict[str, Any]) -> ActionResult:
        action = "SIGNALER_PROBLEME"
        description = str(_param(params, "description", "probleme", "problème", "message", default="")).strip()
        if not description:
            return self._reject(action, "Description du problème manquante.")
        detail = f"Problème signalé : {description}"
        return self._ok(action, detail, {"description": description}, severity="info")
