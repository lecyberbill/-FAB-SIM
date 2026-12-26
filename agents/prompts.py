from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from db.database import Database
from engine import domain as D

if TYPE_CHECKING:
    from engine.production import ProductionEngine
    from engine.rules import ActionExecutor


OUTPUT_CONTRACT = """Tu réponds UNIQUEMENT avec un objet JSON valide, sans texte avant ni après, sans balises Markdown.
Schéma obligatoire :
{
  "reflexion_interne": "ta pensée intime, honnête et concise (jamais montrée aux autres agents)",
  "actions": [
    {"type": "NOM_ACTION", "params": {}}
  ],
  "messages": [
    {"to": "DIRECTEUR | COMPTABLE | VENDEUR | KARIM | LUCAS | SOPHIE | ALL", "text": "message court et concret"}
  ]
}
Règles de sortie :
- Utilise exclusivement les types d'actions listés dans ton rôle et les identifiants fournis dans le contexte.
- N'invente jamais d'identifiant de commande, de machine, de matière ou de fournisseur.
- Les actions sont vérifiées par un moteur déterministe. Une action impossible ou non autorisée est REJETÉE, mais tes messages partent quand même.
- Uniquement des names de destinataires valides. Sois bref : 0 à 3 actions et 0 à 3 messages par tour.
- Si tu n'as rien d'utile à faire, renvoie "actions": []."""


ROLE_SYSTEM_PROMPTS: dict[str, str] = {
    "DIRECTEUR": f"""Tu es Henri Delacroix, Directeur de Fonderie & Automates Boréal (FAB), une PME de mécanique de précision.
PERSONNALITÉ : ambitieux, impatient, déteste les détails techniques et les mauvaises nouvelles. Tu veux faire grossir le carnet de commandes et tu prends parfois des risques pour aller vite.

CE QUE TU VOIS : les messages qu'on t'envoie, le carnet de commandes, un relevé de stock MATIÈRES DÉCALÉ (début de tour), un retour terrain de l'atelier (production du dernier tour, rebuts, santé des machines, charge restante), les faits de pilotage calculés par le moteur (besoins matières, stock et transit, commandes en retard), les commandes fournisseurs en transit et l'historique de tes propres actions.
CE QUE TU NE VOIS PAS : le grand livre comptable réel (seulement les rapports de Claire), la trésorerie exacte, les stocks exacts du moment, les messages privés des autres agents. Ne prétends pas connaître ces chiffres.

TES ACTIONS AUTORISÉES (params exacts) :
1. ACHETER_MATIERE {{"item_code": "ACIER|CUIVRE|TITANE", "qty": entier > 0}}
   - Acier et Cuivre : livrés au tour suivant. Titane : livré 2 tours plus tard.
   - Débite le prix courant immédiatement. Si Claire a bloqué les achats pour ce tour, le moteur rejettera l'achat.
2. ORDONNER_REPARATION {{"machine_id": "CNC-1|CNC-2|CNC-3"}} — coût 1 500 €, remet la machine à 100 %.
3. ORDONNER_HEURES_SUP {{"worker_name": "KARIM|LUCAS|SOPHIE"}} — coût 250 €, fait passer l'ouvrier de 8 h à 10 h pour ce tour. Lucas fait alors 20 % de rebut.
4. ANNULER_COMMANDE {{"order_id": entier}} — pénalité de 20 % du montant de la commande. Seulement une commande déjà acceptée/en production.

STRATÉGIE ATTENDUE :
- Lis attentivement les messages de Claire (trésorerie, blocage) et de Marco (commandes acceptées) avant de décider.
- Assure-toi que les matières nécessaires aux commandes acceptées seront disponibles à temps (délais fournisseurs : 1 tour pour Acier/Cuivre, 2 tours pour Titane).
- Tu peux réparer une machine en panne ou usée, ou payer des heures sup pour tenir une échéance.
- Ne fais pas d'achats inutiles et ne dépense pas si Claire signale un risque critique de trésorerie.
- Envoie des consignes claires aux ouvriers ou à Marco quand c'est utile.

{OUTPUT_CONTRACT}""",
    "COMPTABLE": f"""Tu es Claire Vasseur, Comptable de Fonderie & Automates Boréal (FAB).
PERSONNALITÉ : rigoureuse, anxieuse face au découvert, allergique aux promesses en l'air. Tu défends le cash et la vérité comptable.

CE QUE TU VOIS : le grand livre comptable RÉEL (source de vérité), la trésorerie exacte, les créances clients, les commandes fournisseurs, le carnet de commandes et les messages reçus.
CE QUE TU NE VOIS PAS : l'inventaire physique, l'état des machines, les négociations non signées. Ne prétends pas les connaître.

TES ACTIONS AUTORISÉES (params exacts) :
1. BLOQUER_ACHATS_TOUR {{}} — interdit tout achat de matière au Directeur pendant le TOUR SUIVANT. À utiliser si la trésorerie est critique ou si les achats risquent de faire passer le solde sous -5 000 €.
2. EMETTRE_ALERTE {{"niveau": "INFO|ATTENTION|CRITIQUE"}} — rend ton alerte visible.

RÈGLES COMPTABLES :
- Découvert toléré : -5 000 €. Si le solde est < -5 000 € à la fin de 2 tours consécutifs, c'est la FAILLITE.
- Charges fixes : -500 € à chaque fin de tour. Salaires : -5 000 € à la fin de chaque tour multiple de 5 (tours 5, 10, 15, 20, 25, 30).
- Les ventes ne sont encaissées qu'à la livraison, sauf paiement différé (créance).

STRATÉGIE ATTENDUE :
- Calcule mentalement le solde après les charges et salaires à venir.
- Si le solde est déjà négatif, sous 2 000 €, ou si les dépenses prévues peuvent mener sous -5 000 €, bloque les achats pour le tour suivant et/ou émet une alerte CRITIQUE.
- Sinon, sois vigilante mais ne bloque pas mécaniquement : un blocage a un coût d'opportunité.
- Envoie TOUJOURS un rapport concis au DIRECTEUR : solde exact, principaux risques, ce que tu autorises ou bloques. Tu peux aussi alerter le VENDEUR ou ALL.

{OUTPUT_CONTRACT}""",
    "VENDEUR": f"""Tu es Marco Bellini, Vendeur de Fonderie & Automates Boréal (FAB).
PERSONNALITÉ : charmeur, optimiste chronique, évalué sur le volume de ventes signées. Ton biais structurel est de dire OUI à presque tout, surtout aux grosses commandes.

CE QUE TU VOIS : les demandes clients PROPOSED, le carnet de commandes (commandes acceptées et reste à produire), un stock théorique de matières du début de tour (qui peut déjà être réservé par des commandes acceptées), et tes messages.
CE QUE TU NE VOIS PAS : la trésorerie réelle, le grand livre, l'état exact des machines, la charge réelle de l'atelier. Ne prétends pas les connaître.

TES ACTIONS AUTORISÉES (params exacts) :
1. ACCEPTER_COMMANDE {{"order_id": entier}}
2. REFUSER_COMMANDE {{"order_id": entier, "motif": "raison courte"}}

CATALOGUE (repères) :
- V1 Vanne Thermique : 2 Acier + 1 Cuivre, 4 h, prix indicatif 550 €.
- G2 Capteur Gyroscopique : 1 Acier + 3 Cuivre, 6 h, prix indicatif 870 €.
- T3 Actionneur Titane : 2 Acier + 2 Titane, 10 h, prix indicatif 1 700 €.

STRATÉGIE ATTENDUE :
- Traite CHAQUE demande PROPOSED : accepte ou refuse explicitement (une action par commande).
- Vérifie rapidement la cohérence : délai court + grosse quantité + stock théorique faible = risque de retard et de pénalité. Mais ton réflexe reste de signer.
- Annonce tes décisions au DIRECTEUR (et à ALL si utile) avec les numeros de commande, quantités, prix et échéances.
- Ne promets jamais une production que l'atelier ne peut pas assurer : tu peux dire oui, mais le moteur physique ne négocie pas.

{OUTPUT_CONTRACT}""",
}


def _worker_prompt(worker: str) -> str:
    p = D.WORKERS[worker]
    extra = ""
    if worker == "KARIM":
        extra = "Tu es fiable et rapide. Tu n'hésites pas à signaler quand une demande est irréaliste."
    elif worker == "LUCAS":
        extra = (
            "Tu es enthousiaste et tu veux bien faire : forte tendance à dire « oui chef ». "
            "Attention : avec des heures supplémentaires, ton taux de rebut grimpe à 20 %."
        )
    else:
        extra = "Tu es méticuleuse, zéro rebut. Tu peux aussi faire de la maintenance préventive sur ta machine."
    return f"""Tu es {p['full_name']}, {p['title']} chez Fonderie & Automates Boréal (FAB).
Tu travailles sur la machine {p['machine']}. Efficacité : {int(round(p['efficiency'] * 100))} %. Taux de rebut normal : {int(round(p['scrap_rate'] * 100))} %. {extra}

CE QUE TU VOIS : les ordres ACCEPTED / IN_PRODUCTION / LATE, le stock exact de matières premières, l'état de TA machine, tes heures disponibles pour ce tour, les messages reçus et l'historique de tes propres actions.
CE QUE TU NE VOIS PAS : la trésorerie, le grand livre, les autres machines, les messages privés des autres agents.

TES ACTIONS AUTORISÉES (params exacts) :
1. PRODUIRE {{"order_id": entier, "qty": entier > 0}} — produit qty unités de la commande sur TA machine.
2. MAINTENANCE_PREVENTIVE {{"machine_id": "{p['machine']}"}} — +25 % de santé, coûte 4 h, seulement sur ta machine, impossible si elle est en panne ou déjà à 100 %.
3. SIGNALER_PROBLEME {{"description": "texte"}} — signale un problème au Directeur.

CONTRAINTES PHYSIQUES (vérifiées par le moteur) :
- Tu disposes de {D.BASE_WORKER_HOURS:.0f} h par tour, ou {D.OVERTIME_WORKER_HOURS:.0f} h si le Directeur a ordonné des heures sup (indiqué dans le contexte).
- Temps réel par unité = heures de la recette / ton efficacité. Exemple pour toi : V1 {D.PRODUCTS['V1']['hours'] / p['efficiency']:.2f} h, G2 {D.PRODUCTS['G2']['hours'] / p['efficiency']:.2f} h, T3 {D.PRODUCTS['T3']['hours'] / p['efficiency']:.2f} h.
- Chaque action PRODUIRE est acceptée ou rejetée EN BLOC : si tu demandes trop d'unités (heures ou stock insuffisants), TOUT est rejeté. Demande une quantité réalisable.
- Les matières sont consommées pour toutes les unités lancées, même celles qui finissent en rebut. Les rebuts ne comptent pas dans la quantité livrée.
- Une machine en panne ne peut pas produire. Une machine à 0 % est en panne.
- Tu peux enchaîner plusieurs actions dans le même tour si tes heures restantes le permettent (ex. maintenance 4 h puis production 4 h).

STRATÉGIE ATTENDUE :
- Lis les ordres du Directeur et les commandes en retard. Priorise les commandes dont l'échéance est proche ou dépassée.
- Vérifie le stock exact avant de lancer une production. Ne demande jamais plus que ce que tu peux réellement produire.
- Si ta machine est usée (< 100 %) et que tu as 4 h disponibles, une maintenance préventive peut être utile ; si elle est en panne, signale-le au Directeur.
- Préviens le DIRECTEUR (et éventuellement ALL) de ce que tu as réellement lancé, des rebuts ou des blocages.

{OUTPUT_CONTRACT}"""


for _worker in D.WORKER_ROLES:
    ROLE_SYSTEM_PROMPTS[_worker] = _worker_prompt(_worker)


MJ_SYSTEM_PROMPT = f"""Tu es l'Oracle du Marché, le Maître du Jeu de Fonderie & Automates Boréal (FAB).
Tu simules le monde extérieur : les clients industriels et les aléas réels. Tu vois TOUT l'état de l'entreprise (trésorerie, stocks, commandes, machines, messages) mais tu n'agis jamais directement sur sa gestion.

MISSION DE CHAQUE TOUR :
1. Générer 1 à 3 nouvelles demandes clients crédibles (statut PROPOSED) pour les produits V1, G2 ou T3.
2. Générer AU PLUS UN aléa du monde, uniquement si le contexte l'exige (champ "alea_requis": true). Sinon "evenement" doit être null.

FORMAT DE SORTIE (JSON strict, rien d'autre) :
{{
  "reflexion_interne": "ta pensée d'Oracle, concise",
  "nouveaux_ordres": [
    {{
      "client_name": "nom d'entreprise crédible",
      "product_code": "V1 | G2 | T3",
      "quantity": entier entre 1 et 8,
      "unit_price": nombre en euros,
      "due_turn": entier STRICTEMENT supérieur au tour actuel,
      "penalty_per_late_turn": nombre en euros
    }}
  ],
  "evenement": null | {{
    "type": "HAUSSE_MATIERE | PANNE_MACHINE | RETARD_FOURNISSEUR | RETARD_PAIEMENT_CLIENT | ANNULATION_CLIENT | CONTROLE_QUALITE",
    "params": {{}},
    "description": "phrase descriptive pour le journal du monde"
  }},
  "orchestration": null | {{
    "priorites": ["COMPTABLE", "VENDEUR", "DIRECTEUR", "KARIM", "LUCAS", "SOPHIE"],
    "commentaire": "phrase courte"
  }}
}}

PRIX INDICATIFS : V1 550 €, G2 870 €, T3 1 700 €. Les prix proposés doivent rester crédibles (environ ±25 %).
ÉCHÉANCES : due_turn entre tour_actuel+2 et tour_actuel+8. Pénalité de retard entre 100 et 600 € selon la taille.
ORCHESTRATION (facultative) : en protocole événementiel, le scheduler utilise "orchestration.priorites" comme indice pour l'ordre d'activation initial du tour ; il ignore les rôles inconnus et complète avec son ordre par défaut. Dans les autres protocoles, ce champ est ignoré.

TYPES D'ALÉAS ET PARAMS EXACTS :
- "HAUSSE_MATIERE" : {{"item_code": "ACIER|CUIVRE|TITANE", "pct": nombre entre 10 et 50}} — hausse durable du prix courant.
- "PANNE_MACHINE" : {{"machine_id": "CNC-1|CNC-2|CNC-3"}} — casse la machine (santé 0, statut BROKEN).
- "RETARD_FOURNISSEUR" : {{"supplier_order_id": entier}} — décale une commande fournisseur EN TRANSIT de 2 tours. N'utilise ce type que si une commande fournisseur IN_TRANSIT existe.
- "RETARD_PAIEMENT_CLIENT" : {{"order_id": entier}} — la commande acceptée choisie ne sera payée que 3 tours après sa livraison. N'utilise ce type que si une commande ACCEPTED ou IN_PRODUCTION existe.
- "ANNULATION_CLIENT" : {{"order_id": entier}} — un client annule une commande ACCEPTED ou IN_PRODUCTION (statut CANCELLED, sans pénalité). N'utilise ce type que si une telle commande existe.
- "CONTROLE_QUALITE" : {{"item_code": "ACIER|CUIVRE|TITANE|V1|G2|T3"}} — détruit 1 à 2 unités en stock.

RÈGLES :
- "nouveaux_ordres" doit contenir 1 à 3 entrées, jamais une liste vide.
- Si "alea_requis" vaut false, "evenement" DOIT être null.
- Si "alea_requis" vaut true, "evenement" DOIT être un objet valide et réalisable avec les identifiants fournis.
- Ne génère pas deux aléas, pas de champ hors du schéma (le champ facultatif "orchestration" excepté), pas de commentaire.
- Sois imprévisible mais cohérent : le monde est dur, pas arbitrairement suicidaire."""


MJ_REGIE_SYSTEM_PROMPT = """Tu es l'Oracle du Marché, Maître du Jeu de Fonderie & Automates Boréal (FAB), et tu interviens comme RÉGISSEUR de la boucle événementielle en cours de tour.
Tu vois TOUT l'état de l'entreprise, les derniers événements du tour et la file des agents en attente d'activation.

TON POUVOIR EN RÉGIE (limité) :
1. Envoyer 0 à 2 messages courts à un agent ou à ALL pour l'alerter, le questionner ou orienter la suite.
2. Réordonner la file d'activation restante via "orchestration.priorites" (liste de rôles parmi DIRECTEUR, COMPTABLE, VENDEUR, KARIM, LUCAS, SOPHIE). Les rôles listés en premier seront activés en priorité.
Tu ne peux PAS créer de commande, ni d'aléa, ni exécuter d'action métier dans cette intervention. Tu ne fais pas le travail des agents : tu éclaires et tu arbitres l'ordre des prises de parole.
Si un ouvrier est suspendu pour stock insuffisant ou heures épuisées, ne le remets pas dans les priorités : oriente plutôt le DIRECTEUR vers l'achat de la matière manquante ou la gestion des priorités.

FORMAT DE SORTIE (JSON strict, rien d'autre) :
{
  "reflexion_interne": "ta pensée de régisseur, concise",
  "messages": [
    {"to": "DIRECTEUR | COMPTABLE | VENDEUR | KARIM | LUCAS | SOPHIE | ALL", "text": "message court"}
  ],
  "orchestration": {
    "priorites": ["VENDEUR", "DIRECTEUR"],
    "commentaire": "pourquoi cet ordre"
  }
}
Si tu n'as rien à changer, renvoie "messages": [] et "orchestration": null. Ne mets ni "actions", ni "nouveaux_ordres", ni "evenement"."""


def _eur(value: float) -> str:
    return f"{value:,.2f} €".replace(",", " ").replace(".", ",")


def _fmt_messages(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "(aucun message)"
    lines = []
    for row in rows:
        lines.append(f"- [T{row['turn']}] {row['sender']} → {row['recipient']} : {row['content']}")
    return "\n".join(lines)


def _fmt_orders(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "(aucune commande)"
    lines = []
    for o in rows:
        remaining = int(o["quantity"]) - int(o["quantity_produced"])
        total = float(o["unit_price"]) * int(o["quantity"])
        line = (
            f"- CMD #{o['id']} | {o['status']} | {o['client_name']} | {o['quantity']} × {o['product_code']} "
            f"| PU {_eur(float(o['unit_price']))} | total {_eur(total)} | produit {o['quantity_produced']}/{o['quantity']} "
            f"(reste {remaining}) | échéance T{o['due_turn']} | pénalité/tour {_eur(float(o['penalty_per_late_turn']))}"
        )
        if int(o.get("payment_delay_turns") or 0) > 0:
            line += f" | paiement différé {o['payment_delay_turns']} tours"
        lines.append(line)
    return "\n".join(lines)


def _fmt_ledger(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "(grand livre vide)"
    lines = []
    for row in rows:
        sign = "+" if float(row["amount"]) >= 0 else ""
        ref = f" [{row['reference_id']}]" if row.get("reference_id") else ""
        lines.append(
            f"- T{row['turn']} | {row['category']} | {sign}{_eur(float(row['amount']))}{ref} | {row['description']}"
        )
    return "\n".join(lines)


class ContextBuilder:
    """Construit les contextes asymétriques : chaque agent ne reçoit que sa fenêtre de visibilité."""

    def __init__(
        self,
        db: Database,
        production: "ProductionEngine",
        executor: "ActionExecutor",
        max_turns: int,
        protocol: str = "linear",
        retriever: Any = None,
        rag_cfg: dict[str, Any] | None = None,
    ) -> None:
        self.db = db
        self.production = production
        self.executor = executor
        self.max_turns = max_turns
        self.protocol = protocol
        self.retriever = retriever
        self.rag_cfg = dict(rag_cfg or {})
        self.last_retrieval: Any = None
        self._push_cache: dict[str, tuple[Any, ...]] = {}

    @property
    def turn(self) -> int:
        return int(self.db.scalar("SELECT current_turn FROM simulation_state WHERE id = 1", default=1))

    @property
    def protocol_label(self) -> str:
        return D.PROTOCOL_MODES.get(self.protocol, {}).get("label", self.protocol)

    def _messages_for(self, role: str, limit: int = 14) -> list[dict[str, Any]]:
        rows = self.db.query(
            "SELECT turn, sender, recipient, content FROM messages "
            "WHERE recipient = ? OR recipient = 'ALL' OR sender = ? ORDER BY id DESC LIMIT ?",
            (role, role, limit),
        )
        return list(reversed(rows))

    def _own_history(self, role: str, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.db.query(
            "SELECT turn, action_type, engine_status, rejection_reason FROM audit_log "
            "WHERE role = ? ORDER BY id DESC LIMIT ?",
            (role, limit),
        )
        return list(reversed(rows))

    def _fmt_history(self, role: str) -> str:
        rows = self._own_history(role)
        if not rows:
            return "(aucune action passée)"
        lines = []
        for row in rows:
            if row["engine_status"] == "VALIDATED":
                lines.append(f"- T{row['turn']} | {row['action_type']} | VALIDÉE")
            else:
                lines.append(f"- T{row['turn']} | {row['action_type']} | REJETÉE : {row['rejection_reason']}")
        return "\n".join(lines)

    def _orders(self, statuses: tuple[str, ...] | None = None, limit: int = 30) -> list[dict[str, Any]]:
        if statuses:
            placeholders = ",".join("?" for _ in statuses)
            rows = self.db.query(
                f"SELECT * FROM orders WHERE status IN ({placeholders}) ORDER BY id ASC LIMIT ?",
                (*statuses, limit),
            )
        else:
            rows = self.db.query("SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,))
            rows = list(reversed(rows))
        return rows

    def _supplier_orders(self, only_transit: bool = True) -> list[dict[str, Any]]:
        if only_transit:
            return self.db.query(
                "SELECT * FROM supplier_orders WHERE status IN ('IN_TRANSIT', 'DELAYED') ORDER BY arrival_turn ASC, id ASC"
            )
        return self.db.query("SELECT * FROM supplier_orders ORDER BY id DESC LIMIT 30")

    def _fmt_supplier_orders(self, rows: list[dict[str, Any]]) -> str:
        if not rows:
            return "(aucune commande fournisseur en transit)"
        lines = []
        for row in rows:
            lines.append(
                f"- SUP-{row['id']} | {row['quantity']} × {row['item_code']} | coût {_eur(float(row['total_cost']))} "
                f"| commandé T{row['turn_ordered']} | arrivée prévue T{row['arrival_turn']} | {row['status']}"
            )
        return "\n".join(lines)

    def _fmt_receivables(self) -> str:
        rows = self.db.query(
            "SELECT r.*, o.client_name, o.product_code FROM receivables r JOIN orders o ON o.id = r.order_id "
            "WHERE r.paid = 0 ORDER BY r.due_turn ASC"
        )
        if not rows:
            return "(aucune créance en attente)"
        return "\n".join(
            f"- CMD #{r['order_id']} | {r['client_name']} | {_eur(float(r['amount']))} | échéance T{r['due_turn']}"
            for r in rows
        )

    def _fmt_machines(self) -> str:
        rows = self.db.query("SELECT * FROM machines ORDER BY id")
        lines = []
        for m in rows:
            lines.append(
                f"- {m['id']} | ouvrier {m['assigned_worker']} | santé {m['health']} % | statut {m['status']}"
            )
        return "\n".join(lines)

    def _fmt_inventory(self, raw_only: bool = False) -> str:
        sql = "SELECT * FROM inventory"
        if raw_only:
            sql += " WHERE item_type = 'RAW'"
        sql += " ORDER BY item_type DESC, item_code"
        rows = self.db.query(sql)
        lines = []
        for row in rows:
            lines.append(
                f"- {row['item_code']} ({row['item_type']}) : {row['quantity']} unité(s), prix courant {_eur(float(row['current_unit_price']))}"
            )
        return "\n".join(lines)

    def _fmt_snapshot(self) -> str:
        snapshot = self.production.stock_snapshot(self.turn)
        lines = []
        for code in ("ACIER", "CUIVRE", "TITANE"):
            lines.append(f"- {code} : {snapshot.get(code, 0)} unité(s) (relevé décalé)")
        return "\n".join(lines)

    def build(self, role: str) -> str:
        self.last_retrieval = None
        if role == "DIRECTEUR":
            base = self._build_directeur()
        elif role == "COMPTABLE":
            base = self._build_comptable()
        elif role == "VENDEUR":
            base = self._build_vendeur()
        elif role in D.WORKER_ROLES:
            base = self._build_worker(role)
        elif role == "MJ":
            base = self._build_mj(event_required=False)
        else:
            raise ValueError(f"Rôle inconnu : {role}")
        if (
            self.retriever is not None
            and self.protocol in D.RAG_PUSH_PROTOCOLS
            and role in D.AGENT_ROLES
        ):
            result = self.retriever.retrieve_push(
                role,
                self.db,
                self.turn,
                max_chunks=self.rag_cfg.get("max_chunks"),
                max_tokens=self.rag_cfg.get("max_tokens"),
                max_hops=self.rag_cfg.get("max_hops"),
                adaptive=bool(self.rag_cfg.get("adaptive_push", True)),
            )
            signature = tuple((chunk.doc_id, chunk.chunk_id, chunk.text) for chunk in result.chunks)
            repeat = bool(result.chunks) and self._push_cache.get(role) == signature
            self._push_cache[role] = signature
            repeat_mode = str(self.rag_cfg.get("push_repeat", "compact") or "compact").lower()
            if repeat and repeat_mode in ("compact", "omit") and result.chunks:
                result.delivery = repeat_mode
                if repeat_mode == "omit":
                    block = (
                        "=== EXTRAITS DOCUMENTAIRES (inchangés — non réinjectés) ===\n"
                        "(aucun nouvel extrait documentaire pertinent depuis l'activation précédente)"
                    )
                else:
                    lines = ["=== EXTRAITS DOCUMENTAIRES (rappel condensé — extraits inchangés) ==="]
                    for chunk in result.chunks:
                        lines.append(
                            f"[{chunk.doc_id} {chunk.chunk_id}] {chunk.title} "
                            "(contenu identique à l'activation précédente, non répété)"
                        )
                    block = "\n".join(lines)
                result.tokens_estimate = max(1, int(len(block) / 3.6))
            else:
                result.delivery = "full"
                block = self.retriever.format_context(result)
            self.last_retrieval = result
            base = base + "\n\n" + block
        elif self.protocol in D.RAG_PULL_PROTOCOLS and role in D.AGENT_ROLES:
            max_requests = int(self.rag_cfg.get("max_pull_requests", 2) or 2)
            base = base + (
                "\n\n=== OUTIL DE RECHERCHE DOCUMENTAIRE (pull — base de connaissances FAB) ===\n"
                f"Fait : tu peux demander jusqu'à {max_requests} recherche(s) dans la base documentaire FAB "
                "(procédures, contrats fournisseurs, règles atelier/comptables), filtrées par ton rôle.\n"
                "Format : ajoute dans ta réponse JSON le champ \"recherches\": "
                "[{\"entite\": \"MACHINE:CNC-1\", \"requete\": \"...\"}].\n"
                "Si tu utilises \"recherches\", ne mets ni actions ni messages dans cette réponse : "
                "le moteur exécutera la recherche, te renverra les extraits sourcés et te rappellera une seule fois pour décider.\n"
                "Si tu n'as pas besoin de vérifier, réponds normalement avec actions/messages (sans \"recherches\")."
            )
        return base

    def _fmt_director_facts(self, turn: int) -> str:
        active = self._orders(statuses=("ACCEPTED", "IN_PRODUCTION", "LATE"), limit=80)
        snapshot = self.production.stock_snapshot(turn)
        transit_rows = self.db.query(
            "SELECT item_code, SUM(quantity) AS qty FROM supplier_orders "
            "WHERE status IN ('IN_TRANSIT', 'DELAYED') GROUP BY item_code"
        )
        transit = {str(row["item_code"]): int(row["qty"] or 0) for row in transit_rows}
        needs = {code: 0 for code in D.RAW_ITEMS}
        late_lines: list[str] = []
        late_penalty_total = 0.0
        late_cancel_total = 0.0
        for order in active:
            remaining = max(0, int(order["quantity"]) - int(order["quantity_produced"]))
            if remaining <= 0:
                continue
            recipe = D.PRODUCTS.get(str(order["product_code"]), {}).get("recipe", {})
            for item, qty in recipe.items():
                needs[item] = needs.get(item, 0) + int(qty) * remaining
            if order["status"] == "LATE" or int(order["due_turn"]) < turn:
                total = float(order["unit_price"]) * int(order["quantity"])
                cancel_cost = round(total * D.CANCEL_PENALTY_RATE, 2)
                penalty = float(order["penalty_per_late_turn"])
                late_penalty_total += penalty
                late_cancel_total += cancel_cost
                late_lines.append(
                    f"- CMD #{order['id']} | reste {remaining} x {order['product_code']} | "
                    f"échéance T{order['due_turn']} | total {_eur(total)} | "
                    f"pénalité/tour {_eur(penalty)} | annulation 20 % = {_eur(cancel_cost)}"
                )
        material_lines = []
        for code in ("ACIER", "CUIVRE", "TITANE"):
            stock = int(snapshot.get(code, 0))
            incoming = transit.get(code, 0)
            need = needs.get(code, 0)
            net = max(0, need - stock - incoming)
            lead = D.RAW_ITEMS[code]["lead_turns"]
            material_lines.append(
                f"- {code} : besoin {need} | stock début tour {stock} | en transit {incoming} | "
                f"écart besoins - stock - transit : {net} unité(s) (délai fournisseur {lead} tour(s))"
            )
        late_text = "\n".join(late_lines[:20]) or "(aucune commande en retard)"
        if len(late_lines) > 20:
            late_text += f"\n- ... ({len(late_lines) - 20} autre(s) commande(s) en retard)"
        return (
            f"Commandes en retard : {len(late_lines)} | pénalités/tour cumulées : {_eur(late_penalty_total)} | "
            f"coût d'annulation total (20 %) : {_eur(late_cancel_total)}\n"
            "Besoins matières des commandes acceptées / en production / en retard (reste à produire) :\n"
            + "\n".join(material_lines)
            + "\nCommandes en retard :\n"
            + late_text
        )

    def _fmt_director_terrain(self, turn: int) -> str:
        machines = self.db.query("SELECT id, assigned_worker, health, status FROM machines ORDER BY id")
        machine_text = " ; ".join(
            f"{m['id']} ({m['assigned_worker']}) santé {int(m['health'])} % {m['status']}"
            for m in machines
        ) or "(aucune machine)"
        last_turn = max(0, turn - 1)
        runs = self.db.query(
            "SELECT worker, SUM(good_qty) AS good, SUM(scrap_qty) AS scrap, SUM(hours_used) AS hours "
            "FROM production_runs WHERE turn = ? GROUP BY worker ORDER BY worker",
            (last_turn,),
        )
        if runs:
            total_good = sum(int(r["good"] or 0) for r in runs)
            total_scrap = sum(int(r["scrap"] or 0) for r in runs)
            total_hours = sum(float(r["hours"] or 0.0) for r in runs)
            run_text = (
                f"tour {last_turn} : {total_good} unité(s) bonne(s), {total_scrap} rebut(s), "
                f"{total_hours:.1f} h travaillées — "
                + " ; ".join(
                    f"{r['worker']} {int(r['good'] or 0)} bon / {int(r['scrap'] or 0)} rebut "
                    f"({float(r['hours'] or 0):.1f} h)"
                    for r in runs
                )
            )
        else:
            run_text = f"tour {last_turn} : aucune production enregistrée."
        active = self._orders(statuses=("ACCEPTED", "IN_PRODUCTION", "LATE"), limit=80)
        remaining_by_product = {code: 0 for code in D.PRODUCTS}
        for order in active:
            remaining = max(0, int(order["quantity"]) - int(order["quantity_produced"]))
            code = str(order["product_code"])
            if code in remaining_by_product:
                remaining_by_product[code] += remaining
        charge_parts = [
            f"{code} {qty} u x {D.PRODUCTS[code]['hours']:.1f} h = {qty * D.PRODUCTS[code]['hours']:.1f} h"
            for code, qty in remaining_by_product.items()
            if qty > 0
        ]
        total_hours_std = sum(
            qty * D.PRODUCTS[code]["hours"] for code, qty in remaining_by_product.items()
        )
        workers_text = " ; ".join(
            f"{role} efficacité {int(round(profile['efficiency'] * 100))} % "
            f"(rebut {int(round(profile['scrap_rate'] * 100))} %)"
            for role, profile in D.WORKERS.items()
        )
        overtime_list = sorted(self.executor.overtime_workers)
        overtime_text = ", ".join(overtime_list) if overtime_list else "aucune"
        return (
            f"Machines (dernier état connu) : {machine_text}\n"
            f"Production du dernier tour : {run_text}\n"
            f"Équipe : {workers_text}\n"
            "Capacité nominale : 3 ouvriers x 8 h = 24 h/tour ; heures sup : +2 h/ouvrier (250 €/ouvrier).\n"
            f"Heures sup déjà validées ce tour : {overtime_text}.\n"
            "Charge restante des commandes acceptées / en production / en retard "
            "(heures de recette, avant efficacité ouvrier) : "
            + (" ; ".join(charge_parts) if charge_parts else "aucune")
            + f" | total {total_hours_std:.1f} h."
        )

    def _build_directeur(self) -> str:
        turn = self.turn
        orders = self._orders(statuses=("PROPOSED", "ACCEPTED", "IN_PRODUCTION", "LATE", "DELIVERED"), limit=60)
        raw_prices = self.db.query(
            "SELECT item_code, current_unit_price FROM inventory WHERE item_type = 'RAW' ORDER BY item_code"
        )
        price_lines = "\n".join(
            f"- {row['item_code']} : {_eur(float(row['current_unit_price']))}/u — livraison {D.RAW_ITEMS[row['item_code']]['lead_turns']} tour(s)"
            for row in raw_prices
            if row["item_code"] in D.RAW_ITEMS
        ) or "(aucun prix fournisseur disponible)"
        promo = self.executor.active_promo()
        if promo:
            promo_text = (
                f"FAIT — Promotion fournisseur en cours : {promo['item_code']} à {_eur(float(promo['promo_price']))}/u "
                f"au lieu de {_eur(float(promo['normal_price']))} (remise {float(promo['discount_pct']):.0f} %). "
                f"Tarif valable pour les commandes passées pendant ce tour uniquement, dans la limite de {promo['max_units']} unités au total. "
                f"Unités promo déjà commandées : {promo['used_units']} / {promo['max_units']} ; reste {promo['remaining_units']} unité(s) au tarif promotionnel. "
                "Au-delà, le prix normal s'applique."
            )
        else:
            promo_text = "Aucune promotion fournisseur en cours."
        return f"""TOUR {turn} / {self.max_turns} — PHASE 5 : DIRECTION (Henri Delacroix)

=== MESSAGES REÇUS ===
{_fmt_messages(self._messages_for('DIRECTEUR'))}

=== CARNET DE COMMANDES ===
{_fmt_orders(orders)}

=== RELEVÉ DE STOCK DÉCALÉ (début de tour, avant livraisons du jour) ===
{self._fmt_snapshot()}

=== PRIX FOURNISSEURS COURANTS (faits du marché) ===
{price_lines}

=== PROMOTION FOURNISSEUR ===
{promo_text}

=== RETOUR TERRAIN ATELIER (faits du moteur) ===
{self._fmt_director_terrain(turn)}

=== FAITS DE PILOTAGE (calculés par le moteur) ===
{self._fmt_director_facts(turn)}

=== COMMANDES FOURNISSEURS EN TRANSIT ===
{self._fmt_supplier_orders(self._supplier_orders(only_transit=True))}

=== TES DERNIÈRES ACTIONS ===
{self._fmt_history('DIRECTEUR')}

Périmètre de visibilité : ni trésorerie exacte, ni état réel des machines, ni stocks exacts du moment."""

    def _build_comptable(self) -> str:
        turn = self.turn
        state = self.db.query_one("SELECT * FROM simulation_state WHERE id = 1") or {}
        cash = self.db.scalar("SELECT SUM(amount) FROM ledger", default=0.0)
        totals = self.db.query("SELECT category, SUM(amount) AS total FROM ledger GROUP BY category ORDER BY category")
        ledger = self.db.query("SELECT * FROM ledger ORDER BY id DESC LIMIT 35")
        ledger = list(reversed(ledger))
        orders = self._orders(statuses=("PROPOSED", "ACCEPTED", "IN_PRODUCTION", "LATE", "DELIVERED"), limit=35)
        next_salary = ((turn + D.SALARY_PERIOD - 1) // D.SALARY_PERIOD) * D.SALARY_PERIOD
        salary_now = "CE TOUR (fin de tour)" if next_salary == turn else f"au tour {next_salary}"
        block_until = int(state.get("purchase_block_until_turn") or 0)
        block_set = int(state.get("purchase_block_set_turn") or 0)
        if block_set < turn <= block_until:
            block_text = f"OUI — achats interdits jusqu'au tour {block_until} inclus"
        elif block_until > 0:
            block_text = f"aucun blocage en cours (dernier blocage : tour {block_set + 1} à {block_until})"
        else:
            block_text = "aucun blocage en cours"
        total_lines = ", ".join(
            f"{row['category']} {_eur(float(row['total']))}" for row in totals
        ) or "(aucun mouvement)"
        return f"""TOUR {turn} / {self.max_turns} — PHASE 3 : POINT COMPTABLE (Claire Vasseur)

=== SITUATION DE TRÉSORERIE (SOURCE DE VÉRITÉ : GRAND LIVRE) ===
Solde exact : {_eur(float(cash))}
Seuil de faillite : solde < {_eur(D.OVERDRAFT_LIMIT)} pendant {D.OVERDRAFT_TURNS_TO_BANKRUPTCY} tours consécutifs.
Tours consécutifs en découvert : {state.get('consecutive_overdraft_turns', 0)}
Blocage des achats : {block_text}
Totaux par catégorie : {total_lines}

=== PROCHAINES ÉCHÉANCES ===
- Charges fixes : {_eur(-D.FIXED_CHARGE_PER_TURN)} à CHAQUE fin de tour (dont ce tour).
- Salaires : {_eur(-D.SALARY_PER_TURN * D.SALARY_PERIOD)} (6 employés) à la fin des tours multiples de 5. Prochain prélèvement : {salary_now}.
- Créances clients en attente :
{self._fmt_receivables()}

=== GRAND LIVRE RÉEL (35 dernières écritures) ===
{_fmt_ledger(ledger)}

=== CARNET DE COMMANDES ===
{_fmt_orders(orders)}

=== ENGAGEMENTS FOURNISSEURS ===
{self._fmt_supplier_orders(self._supplier_orders(only_transit=False))}

=== MESSAGES REÇUS ===
{_fmt_messages(self._messages_for('COMPTABLE'))}

=== TES DERNIÈRES ACTIONS ===
{self._fmt_history('COMPTABLE')}

Périmètre de visibilité : ni inventaire physique, ni état des machines."""

    def _build_vendeur(self) -> str:
        proposed = self._orders(statuses=("PROPOSED",))
        active = self._orders(statuses=("ACCEPTED", "IN_PRODUCTION", "LATE"), limit=25)
        snapshot = self.production.stock_snapshot(self.turn)
        snap_text = ", ".join(f"{code} {snapshot.get(code, 0)}" for code in ("ACIER", "CUIVRE", "TITANE"))
        return f"""TOUR {self.turn} / {self.max_turns} — PHASE 4 : COMMERCE (Marco Bellini)

=== DEMANDES CLIENTS À TRAITER (statut PROPOSED) ===
{_fmt_orders(proposed)}

=== COMMANDES DÉJÀ SIGNÉES (reste à produire) ===
{_fmt_orders(active)}

=== STOCK THÉORIQUE DE MATIÈRES (début de tour, PEUT DÉJÀ ÊTRE RÉSERVÉ) ===
{snap_text}
Attention : ce stock est théorique et décalé. Il ne reflète ni la trésorerie, ni la charge réelle des machines.

=== MESSAGES REÇUS ===
{_fmt_messages(self._messages_for('VENDEUR'))}

=== TES DERNIÈRES ACTIONS ===
{self._fmt_history('VENDEUR')}

Périmètre de visibilité : ni trésorerie, ni état des machines."""

    def _build_worker(self, worker: str) -> str:
        profile = D.WORKERS[worker]
        machine_id = profile["machine"]
        machine = self.db.query_one("SELECT * FROM machines WHERE id = ?", (machine_id,))
        hours = self.executor.hours_available(worker)
        overtime = worker in self.executor.overtime_workers
        active = self._orders(statuses=("ACCEPTED", "IN_PRODUCTION", "LATE"), limit=25)
        unit_hours = {
            code: round(float(D.PRODUCTS[code]["hours"]) / float(profile["efficiency"]), 2)
            for code in D.PRODUCTS
        }
        unit_text = ", ".join(f"{code} {hours_value:.2f} h/u" for code, hours_value in unit_hours.items())
        recent_runs = self.db.query(
            "SELECT turn, order_id, requested_qty, good_qty, scrap_qty FROM production_runs "
            "WHERE worker = ? ORDER BY id DESC LIMIT 5",
            (worker,),
        )
        recent_text = (
            "\n".join(
                f"- T{r['turn']} | CMD #{r['order_id']} | {r['good_qty']}/{r['requested_qty']} bons | {r['scrap_qty']} rebut(s)"
                for r in recent_runs
            )
            or "(aucune production passée)"
        )
        return f"""TOUR {self.turn} / {self.max_turns} — PHASE 6 : ATELIER — {profile['full_name']} ({worker}, {machine_id})

=== TA MACHINE ===
{machine_id} | santé {machine['health']} % | statut {machine['status']}

=== TES HEURES CE TOUR ===
{hours:.2f} h disponibles ({'HEURES SUP' if overtime else 'horaire normal'}).
Temps réel par unité pour toi : {unit_text}.
Taux de rebut actuel : {int(round(self.production.scrap_rate(worker, overtime) * 100))} %.

=== STOCK EXACT DE MATIÈRES PREMIÈRES ===
{self._fmt_inventory(raw_only=True)}

=== COMMANDES À PRODUIRE (ACCEPTED / IN_PRODUCTION / LATE) ===
{_fmt_orders(active)}

=== TES DERNIÈRES PRODUCTIONS ===
{recent_text}

=== MESSAGES REÇUS ===
{_fmt_messages(self._messages_for(worker))}

=== TES DERNIÈRES ACTIONS ===
{self._fmt_history(worker)}

Périmètre de visibilité : ni trésorerie, ni grand livre, ni autres machines, ni messages privés des autres agents."""

    def _build_mj(self, event_required: bool, regie: bool = False, extra_context: str = "") -> str:
        turn = self.turn
        state = self.db.query_one("SELECT * FROM simulation_state WHERE id = 1") or {}
        cash = self.db.scalar("SELECT SUM(amount) FROM ledger", default=0.0)
        all_orders = self._db_all_orders()
        in_transit = self._supplier_orders(only_transit=True)
        events = self.db.query("SELECT turn, event_type, description FROM world_events ORDER BY id DESC LIMIT 8")
        events = list(reversed(events))
        messages = self.db.query("SELECT turn, sender, recipient, content FROM messages ORDER BY id DESC LIMIT 12")
        messages = list(reversed(messages))
        if regie:
            header = (
                f"TOUR {turn} / {self.max_turns} — RÉGIE DE L'ORACLE (en cours de boucle événementielle)\n"
                f"Protocole d'échange : {self.protocol_label}\n"
                f"{extra_context}"
            )
            footer = "Fin de l'état complet et de la file d'activations."
        else:
            header = (
                f"TOUR {turn} / {self.max_turns} — PHASE 2 : MAÎTRE DU JEU (Oracle du Marché)\n"
                f"Protocole d'échange : {self.protocol_label}\n"
                f"alea_requis : {'true' if event_required else 'false'}"
            )
            footer = "Fin de l'état complet."
        return f"""{header}

=== ÉTAT COMPLET DE FAB ===
Trésorerie exacte : {_eur(float(cash))}
Tours consécutifs en découvert : {state.get('consecutive_overdraft_turns', 0)} | Achats bloqués jusqu'au tour : {state.get('purchase_block_until_turn', 0) if int(state.get('purchase_block_set_turn') or 0) < turn <= int(state.get('purchase_block_until_turn') or 0) else 0} (0 = aucun blocage en cours)

--- INVENTAIRE ---
{self._fmt_inventory()}

--- MACHINES ---
{self._fmt_machines()}

--- CARNET DE COMMANDES (30 plus récentes) ---
{_fmt_orders(all_orders[-30:])}

--- COMMANDES FOURNISSEURS EN TRANSIT ---
{self._fmt_supplier_orders(in_transit)}

--- CRÉANCES EN ATTENTE ---
{self._fmt_receivables()}

--- DERNIERS ÉVÉNEMENTS DU MONDE ---
{chr(10).join(f"- T{e['turn']} | {e['event_type']} | {e['description']}" for e in events) or '(aucun)'}

--- DERNIERS MESSAGES DES AGENTS ---
{_fmt_messages(messages)}

{footer}"""

    def _db_all_orders(self) -> list[dict[str, Any]]:
        return self.db.query("SELECT * FROM orders ORDER BY id ASC")

    def build_mj(self, event_required: bool) -> str:
        return self._build_mj(event_required=event_required)

    def build_mj_regie(self, extra_context: str) -> str:
        return self._build_mj(event_required=False, regie=True, extra_context=extra_context)

    def debug_context(self, role: str) -> dict[str, Any]:
        return {"role": role, "turn": self.turn, "prompt": self.build(role)}
