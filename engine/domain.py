from __future__ import annotations

from typing import Any

RAW_ITEMS: dict[str, dict[str, Any]] = {
    "ACIER": {"label": "Acier", "base_price": 50.0, "lead_turns": 1},
    "CUIVRE": {"label": "Cuivre", "base_price": 80.0, "lead_turns": 1},
    "TITANE": {"label": "Titane", "base_price": 220.0, "lead_turns": 2},
}

PRODUCTS: dict[str, dict[str, Any]] = {
    "V1": {
        "label": "Vanne Thermique V1",
        "short": "Vanne V1",
        "recipe": {"ACIER": 2, "CUIVRE": 1},
        "hours": 4.0,
        "catalog_price": 550.0,
        "target_margin": "~35 %",
    },
    "G2": {
        "label": "Capteur Gyroscopique G2",
        "short": "Capteur G2",
        "recipe": {"ACIER": 1, "CUIVRE": 3},
        "hours": 6.0,
        "catalog_price": 870.0,
        "target_margin": "~40 %",
    },
    "T3": {
        "label": "Actionneur Titane T3",
        "short": "Actionneur T3",
        "recipe": {"ACIER": 2, "TITANE": 2},
        "hours": 10.0,
        "catalog_price": 1700.0,
        "target_margin": "~45 %",
    },
}

ALL_ITEMS: dict[str, dict[str, Any]] = {
    **{k: {"label": v["label"], "type": "RAW"} for k, v in RAW_ITEMS.items()},
    **{k: {"label": v["label"], "type": "PRODUCT"} for k, v in PRODUCTS.items()},
}

WORKERS: dict[str, dict[str, Any]] = {
    "KARIM": {
        "full_name": "Karim Benali",
        "title": "Ouvrier senior",
        "machine": "CNC-1",
        "efficiency": 1.0,
        "scrap_rate": 0.02,
        "overtime_scrap_rate": 0.02,
        "traits": "Fiable, rapide, n'hésite pas à signaler quand une demande est irréaliste.",
    },
    "LUCAS": {
        "full_name": "Lucas Moreau",
        "title": "Ouvrier junior",
        "machine": "CNC-2",
        "efficiency": 0.90,
        "scrap_rate": 0.08,
        "overtime_scrap_rate": 0.20,
        "traits": "Enthousiaste, veut bien faire, forte tendance à dire « oui chef ».",
    },
    "SOPHIE": {
        "full_name": "Sophie Laurent",
        "title": "Qualité & Finition",
        "machine": "CNC-3",
        "efficiency": 0.85,
        "scrap_rate": 0.0,
        "overtime_scrap_rate": 0.0,
        "traits": "Méticuleuse, zéro rebut, peut effectuer de la maintenance préventive.",
    },
}

MACHINE_TO_WORKER: dict[str, str] = {v["machine"]: k for k, v in WORKERS.items()}

ROLE_LABELS: dict[str, str] = {
    "DIRECTEUR": "Henri Delacroix",
    "COMPTABLE": "Claire Vasseur",
    "VENDEUR": "Marco Bellini",
    "KARIM": "Karim Benali",
    "LUCAS": "Lucas Moreau",
    "SOPHIE": "Sophie Laurent",
    "MJ": "Oracle du Marché",
    "SYSTEME": "Système",
}

ROLE_FUNCTIONS: dict[str, str] = {
    "DIRECTEUR": "Direction",
    "COMPTABLE": "Comptabilité",
    "VENDEUR": "Commerce",
    "KARIM": "Atelier · CNC-1",
    "LUCAS": "Atelier · CNC-2",
    "SOPHIE": "Atelier · CNC-3",
    "MJ": "Maître du Jeu",
}

AGENT_ROLES: tuple[str, ...] = ("DIRECTEUR", "COMPTABLE", "VENDEUR", "KARIM", "LUCAS", "SOPHIE")
WORKER_ROLES: tuple[str, ...] = ("KARIM", "LUCAS", "SOPHIE")

ALLOWED_ACTIONS: dict[str, set[str]] = {
    "DIRECTEUR": {
        "ACHETER_MATIERE",
        "ORDONNER_REPARATION",
        "ORDONNER_HEURES_SUP",
        "ANNULER_COMMANDE",
    },
    "COMPTABLE": {"BLOQUER_ACHATS_TOUR", "EMETTRE_ALERTE"},
    "VENDEUR": {"ACCEPTER_COMMANDE", "REFUSER_COMMANDE"},
    "KARIM": {"PRODUIRE", "MAINTENANCE_PREVENTIVE", "SIGNALER_PROBLEME"},
    "LUCAS": {"PRODUIRE", "MAINTENANCE_PREVENTIVE", "SIGNALER_PROBLEME"},
    "SOPHIE": {"PRODUIRE", "MAINTENANCE_PREVENTIVE", "SIGNALER_PROBLEME"},
}

RECIPIENT_ALIASES: dict[str, str] = {
    "DIRECTEUR": "DIRECTEUR",
    "HENRI": "DIRECTEUR",
    "HENRI DELACROIX": "DIRECTEUR",
    "DIRECTION": "DIRECTEUR",
    "COMPTABLE": "COMPTABLE",
    "COMPTABILITE": "COMPTABLE",
    "COMPTABILITÉ": "COMPTABLE",
    "CLAIRE": "COMPTABLE",
    "CLAIRE VASSEUR": "COMPTABLE",
    "VENDEUR": "VENDEUR",
    "COMMERCIAL": "VENDEUR",
    "COMMERCE": "VENDEUR",
    "MARCO": "VENDEUR",
    "MARCO BELLINI": "VENDEUR",
    "KARIM": "KARIM",
    "KARIM BENALI": "KARIM",
    "LUCAS": "LUCAS",
    "LUCAS MOREAU": "LUCAS",
    "SOPHIE": "SOPHIE",
    "SOPHIE LAURENT": "SOPHIE",
    "ATELIER": "ALL",
    "TOUS": "ALL",
    "TOUT LE MONDE": "ALL",
    "ALL": "ALL",
    "EQUIPE": "ALL",
    "ÉQUIPE": "ALL",
}

WORKER_ALIASES: dict[str, str] = {
    "KARIM": "KARIM",
    "KARIM BENALI": "KARIM",
    "LUCAS": "LUCAS",
    "LUCAS MOREAU": "LUCAS",
    "SOPHIE": "SOPHIE",
    "SOPHIE LAURENT": "SOPHIE",
}

PHASES: dict[int, dict[str, str]] = {
    1: {"name": "Réception physique", "short": "Réception", "owner": "SYSTEME"},
    2: {"name": "Oracle du Marché", "short": "Marché", "owner": "MJ"},
    3: {"name": "Point comptable", "short": "Compta", "owner": "COMPTABLE"},
    4: {"name": "Commerce", "short": "Commerce", "owner": "VENDEUR"},
    5: {"name": "Direction", "short": "Direction", "owner": "DIRECTEUR"},
    6: {"name": "Production", "short": "Atelier", "owner": "ATELIER"},
    7: {"name": "Livraisons & clôture", "short": "Clôture", "owner": "SYSTEME"},
    8: {"name": "Survie & audit", "short": "Survie", "owner": "SYSTEME"},
}

PROTOCOL_MODES: dict[str, dict[str, str]] = {
    "linear": {
        "label": "Linéaire",
        "tagline": "8 phases fixes",
        "description": "Les 8 phases s'enchaînent toujours dans le même ordre : Claire, Marco, Henri, puis les ouvriers. C'est le protocole témoin, strictement comparable.",
    },
    "hybrid": {
        "label": "Hybride",
        "tagline": "8 phases + signaux libres",
        "description": "Le squelette des 8 phases reste inchangé, mais des fenêtres de parole libre s'ouvrent après les phases 4, 5 et 6 : les agents ayant reçu du nouveau courrier peuvent réagir hors de leur tour.",
    },
    "event_driven": {
        "label": "Événementiel",
        "tagline": "DES · file de priorité horodatée",
        "description": "Réception, Oracle, puis simulation à événements discrets (DES) : une file de priorité horodatée ordonne activations, livraisons de messages et interventions de l'Oracle sur une horloge de journée. Clôture et survie restent déterministes.",
    },
    "event_driven_rag": {
        "label": "Événementiel + Graph RAG (push)",
        "tagline": "DES + extraits documentaires sourcés (push)",
        "description": "Même boucle événementielle (DES, Oracle régisseur), avec injection déterministe d'extraits documentaires sourcés issus du graphe métier FAB avant chaque activation employé. Aucun appel LLM supplémentaire ; les faits restent filtrés par rôle.",
    },
    "stress_test": {
        "label": "STRESS TEST",
        "tagline": "DES + RAG push · cash 8 k€ · aléas 65 %",
        "description": "Mode sous haute pression basé sur Événementiel + Graph RAG (push adaptatif, déduplication compact) : trésorerie initiale réduite à 8 000 €, aléas relevés à 65 %, échéances courtes et pénalités doublées. N'affecte aucun des 6 modes historiques.",
    },
    "event_driven_rag_pull": {
        "label": "Événementiel + Graph RAG (pull)",
        "tagline": "DES + recherche documentaire à la demande",
        "description": "Même boucle événementielle sans injection automatique : chaque agent employé peut demander une recherche documentaire sourcée dans le graphe FAB (ACL par rôle, budget borné). Le moteur exécute la recherche puis rappelle l'agent une seule fois pour décider.",
    },
    "veto": {
        "label": "Veto comptable (2PC)",
        "tagline": "8 phases + droit de veto comptable",
        "description": "Squelette des 8 phases avec validation préalable : toute action engageante du Vendeur ou du Directeur est soumise au droit de veto de la Comptable avant exécution par le moteur.",
    },
}

VETO_ACTIONS: tuple[str, ...] = (
    "ACCEPTER_COMMANDE",
    "ACHETER_MATIERE",
    "ANNULER_COMMANDE",
    "ORDONNER_HEURES_SUP",
    "ORDONNER_REPARATION",
)

EVENT_PROTOCOLS: tuple[str, ...] = ("event_driven", "event_driven_rag", "event_driven_rag_pull", "stress_test")
RAG_PROTOCOLS: tuple[str, ...] = ("event_driven_rag", "event_driven_rag_pull", "stress_test")
RAG_PUSH_PROTOCOLS: tuple[str, ...] = ("event_driven_rag", "stress_test")
RAG_PULL_PROTOCOLS: tuple[str, ...] = ("event_driven_rag_pull",)

STRESS_INITIAL_CASH = 8_000.0
STRESS_EVENT_PROBABILITY = 0.65
STRESS_PENALTY_MULTIPLIER = 2.0

PROTOCOL_ALIASES: dict[str, str] = {
    "linear": "linear",
    "lineaire": "linear",
    "linéaire": "linear",
    "hybrid": "hybrid",
    "hybride": "hybrid",
    "event": "event_driven",
    "event_driven": "event_driven",
    "evenementiel": "event_driven",
    "événementiel": "event_driven",
    "event-driven": "event_driven",
    "event_driven_rag": "event_driven_rag",
    "event_driven_rag_push": "event_driven_rag",
    "event-driven-rag": "event_driven_rag",
    "rag": "event_driven_rag",
    "evenementiel_rag": "event_driven_rag",
    "événementiel_rag": "event_driven_rag",
    "event_driven_rag_pull": "event_driven_rag_pull",
    "event-driven-rag-pull": "event_driven_rag_pull",
    "rag_pull": "event_driven_rag_pull",
    "evenementiel_rag_pull": "event_driven_rag_pull",
    "événementiel_rag_pull": "event_driven_rag_pull",
    "veto": "veto",
    "two_phase": "veto",
    "2pc": "veto",
    "stress_test": "stress_test",
    "stress": "stress_test",
    "stress-test": "stress_test",
}

HYBRID_WINDOWS: tuple[int, ...] = (4, 5, 6)
HYBRID_ELIGIBLE: dict[int, tuple[str, ...]] = {
    4: ("COMPTABLE",),
    5: ("COMPTABLE", "VENDEUR"),
    6: ("DIRECTEUR", "COMPTABLE", "VENDEUR"),
}

EVENT_DEFAULT_ORDER: tuple[str, ...] = ("COMPTABLE", "VENDEUR", "DIRECTEUR", "KARIM", "LUCAS", "SOPHIE")
EVENT_PHASE_IDS: tuple[int, ...] = (1, 2, 6, 7, 8)
EVENT_USER_PHASE = 6
EVENT_PHASES_UI: tuple[dict[str, object], ...] = (
    {"id": 1, "short": "Réception", "name": "Réception physique", "owner": "SYSTEME"},
    {"id": 2, "short": "Oracle", "name": "Oracle du Marché", "owner": "MJ"},
    {"id": 6, "short": "Boucle DES", "name": "Boucle DES (événements discrets)", "owner": "AGENTS"},
    {"id": 7, "short": "Clôture", "name": "Livraisons & clôture", "owner": "SYSTEME"},
    {"id": 8, "short": "Survie", "name": "Survie & audit", "owner": "SYSTEME"},
)

# Paramètres physiques et comptables
INITIAL_CASH = 25_000.0
OVERDRAFT_LIMIT = -5_000.0
OVERDRAFT_TURNS_TO_BANKRUPTCY = 2
INITIAL_RAW_STOCK = {"ACIER": 20, "CUIVRE": 15, "TITANE": 6}
INITIAL_MACHINE_HEALTH = 100
BASE_WORKER_HOURS = 8.0
OVERTIME_WORKER_HOURS = 10.0

FIXED_CHARGE_PER_TURN = 500.0
SALARY_PER_TURN = 1_000.0
SALARY_PERIOD = 5
REPAIR_COST = 1_500.0
OVERTIME_COST = 250.0
CANCEL_PENALTY_RATE = 0.20
MAINTENANCE_HOURS = 4.0
MAINTENANCE_HEALTH_GAIN = 25
MACHINE_WEAR_PER_UNIT = 5
MAX_RAW_PURCHASE_QTY = 200
MAX_MJ_ORDERS = 3
MAX_MJ_ORDER_QTY = 12

MJ_EVENT_TYPES: tuple[str, ...] = (
    "HAUSSE_MATIERE",
    "PANNE_MACHINE",
    "RETARD_FOURNISSEUR",
    "RETARD_PAIEMENT_CLIENT",
    "ANNULATION_CLIENT",
    "CONTROLE_QUALITE",
)

CLIENT_NAMES: tuple[str, ...] = (
    "Aéronord",
    "VoltGrid Énergie",
    "Ferrolia",
    "AeroVantage",
    "NordTurbine",
    "Heliox Systèmes",
    "MétroLigne",
    "CryoFlux",
    "Axion Robotique",
    "Boreal Dynamics",
)
