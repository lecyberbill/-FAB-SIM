# Graph RAG FAB-SIM — V1 (push) et V2 (pull)

Deux protocoles sont disponibles :

| Protocole | Principe |
| :--- | :--- |
| `event_driven_rag` | **Push** : le moteur injecte automatiquement les extraits documentaires avant chaque activation employé. |
| `event_driven_rag_pull` | **Pull** : aucune injection automatique ; l'agent demande lui-même une recherche, le moteur l'exécute puis le rappelle une seule fois pour décider. |

## Vue d'ensemble

```mermaid
flowchart LR
    subgraph MOTEUR["Moteur déterministe FAB-SIM"]
        DB[("SQLite<br/>commandes · stocks · machines")]
        SIM["Simulateur<br/>DES / phases"]
        VAL["Validateur d'actions"]
    end
    subgraph KNOW["Base de connaissances (statique)"]
        GRAPH["Graphe métier<br/>nœuds + relations"]
        DOCS["Documents / chunks<br/>rôles ACL + entités"]
    end
    subgraph RAG["Graph RAG déterministe"]
        RET["Retriever<br/>seed → 1-2 sauts → score → ACL → budget"]
        CTX["ContextBuilder"]
    end
    LLM["Agent LLM<br/>(mêmes prompts système)"]

    DB -->|"faits situationnels"| CTX
    GRAPH --> RET
    DOCS --> RET
    CTX -->|"contexte utilisateur"| LLM
    RET -->|"V1 push : extraits injectés"| CTX
    LLM -->|"V2 pull : recherches"| RET
    RET -.->|"V2 pull : extraits + rappel unique"| LLM
    LLM -->|"actions / messages JSON"| VAL
    VAL -->|"VALIDATED / REJECTED"| DB
    SIM -->|"déclenche activations"| CTX
    RET -->|"journal"| DB
```

## Principe

Le mode **`event_driven_rag`** (« Événementiel + Graph RAG ») reprend exactement la boucle
événementielle (DES, Oracle régisseur, mêmes rôles, mêmes prompts système) et ajoute, avant chaque
activation d'un rôle employé, un bloc de **faits documentaires sourcés** :

```text
=== EXTRAITS DOCUMENTAIRES (faits sourcés — base de connaissances FAB) ===
[PROC-ACHATS-01 §1] Achats de matières et délais fournisseurs : ...
```

La récupération est **déterministe**, sans appel LLM supplémentaire et sans accès direct des agents
à SQLite. Les documents ne contiennent que des faits vrais du domaine FAB (recettes, délais, coûts,
règles comptables, usure machines, etc.) ; la difficulté vient de la dispersion de l'information,
des ACL par rôle et du budget de récupération, jamais de fausses données.

## Architecture

| Élément | Rôle |
| :--- | :--- |
| `knowledge/data/fab_graph.json` | Graphe métier (nœuds, relations typées) + documents et chunks sourcés. |
| `knowledge/graph.py` | Retriever : chargement, traversée 1–2 sauts, recherche lexicale de repli, ACL par rôle, budget tokens, formatage contexte. |
| `agents/prompts.py` | `ContextBuilder` injecte le bloc documentaire pour `event_driven_rag` (rôles employés uniquement ; l'Oracle MJ n'est pas injecté). |
| `engine/simulator.py` | Protocole `event_driven_rag` routé comme `event_driven`, journalisation des récupérations. |
| `db/schema.sql` | Table `rag_retrievals` (tour, phase, rôle, mode, seeds, nœuds, docs, tokens, hit). |
| `analytics/autopsy_report.py` | Ligne de synthèse Graph RAG dans l'autopsie (nombre de récupérations, hits, tokens injectés). |

### Données du graphe

- **Nœuds** : machines (`machine:CNC-1..3`), produits (`product:V1/G2/T3`), matières
  (`raw:ACIER/CUIVRE/TITANE`), fournisseurs, procédures.
- **Relations** : `requiert` (produit → matière), `fournit` (fournisseur → matière), `applique_a`.
- **Documents** : chunks courts avec `roles` (ACL) et `entities` (ancrage graphe).
  Les faits sont alignés sur `engine/domain.py` et les règles du moteur.

```mermaid
flowchart LR
    P1["product:V1<br/>Vanne Thermique"] -->|"requiert ×2"| AC["raw:ACIER"]
    P1 -->|"requiert ×1"| CU["raw:CUIVRE"]
    P2["product:G2<br/>Capteur Gyroscopique"] -->|"requiert ×1"| AC
    P2 -->|"requiert ×3"| CU
    P3["product:T3<br/>Actionneur Titane"] -->|"requiert ×2"| AC
    P3 -->|"requiert ×2"| TI["raw:TITANE"]
    SA["supplier:ACIER_FOURN<br/>délai 1 tour"] -->|"fournit"| AC
    SC["supplier:CUIVRE_FOURN<br/>délai 1 tour"] -->|"fournit"| CU
    ST["supplier:TITANE_FOURN<br/>délai 2 tours"] -->|"fournit"| TI

    M1["machine:CNC-1 · KARIM"] --- PR_AT["PROC-ATELIER / PROC-MAINT"]
    M2["machine:CNC-2 · LUCAS"] --- PR_AT
    M3["machine:CNC-3 · SOPHIE"] --- PR_AT
    PR_AT --- D1["PROC-ATELIER-01/02<br/>recettes, heures, rebuts"]
    PR_AT --- D2["PROC-MAINT-01<br/>usure, pannes, réparation"]
    PR_ACH["PROC-ACHATS-01/02<br/>délais, blocage"] --- SA
    PR_ACH --- SC
    PR_ACH --- ST
    PR_VTE["PROC-VENTE-01 · PROC-EXPEDITION-01"] --- P1
    PR_VTE --- P2
    PR_VTE --- P3
```

Chaque chunk porte une **ACL de rôles** : par exemple un contrat fournisseur n'est visible que par
`DIRECTEUR` / `COMPTABLE`, tandis que les recettes et l'atelier sont visibles par les ouvriers,
le Directeur et la Comptable.

### Récupération push (V1)

1. Le moteur choisit des nœuds d'entrée selon le rôle et la situation (produits des commandes
   actives/en retard, matières en stock faible, machine de l'ouvrier).
2. Traversée du graphe sur 1–2 sauts.
3. Score des chunks = proximité graphe + recouvrement lexical éventuel ; filtrage ACL du rôle.
4. Sélection bornée : **3 chunks / 500 tokens max** par défaut.
5. Injection dans le contexte utilisateur de l'agent, sans modifier le prompt système.

```mermaid
sequenceDiagram
    autonumber
    participant DES as Simulateur DES
    participant CTX as ContextBuilder
    participant RET as Retriever (graphe + docs)
    participant LLM as Agent LLM
    participant VAL as Validateur moteur

    DES->>CTX: activation rôle (tour, phase, skill)
    CTX->>CTX: construit les faits situationnels du rôle
    CTX->>RET: retrieve_push(role, db, tour)
    RET->>RET: seeds rôle/situation → 1-2 sauts → score → ACL
    RET-->>CTX: jusqu'à 3 chunks / 500 tokens
    CTX->>LLM: contexte + extraits sourcés
    LLM-->>CTX: JSON actions + messages
    CTX->>VAL: exécute actions une par une
    VAL-->>CTX: VALIDATED / REJECTED + motif
    CTX->>CTX: journalise agent_calls + rag_retrievals
```

Ici, aucun appel LLM supplémentaire : la récupération est entièrement déterministe et s'insère dans
le contexte avant l'appel à l'agent.

### Budget et configuration

À placer dans `config.yaml` sous `simulation.rag` (valeurs par défaut) :

```yaml
simulation:
  rag:
    max_chunks: 3
    max_tokens: 500
    max_hops: 2
    max_pull_requests: 2
    adaptive_push: true      # seeds dérivés de la situation réelle (commandes, stocks, machines)
    push_repeat: compact     # full | compact | omit — si la même sélection est déjà injectée au rôle
```

### Push adaptatif et déduplication (V1)

- **`adaptive_push: true`** : les nœuds d'entrée ne sont plus une liste statique par rôle.
  Ils sont dérivés de la situation : produits des commandes actives/en retard, matières en manque
  net, commandes fournisseurs en transit, machines usées ou en panne, procédures concernées
  (annulation, achats, maintenance, heures sup).
  Avec `adaptive_push: false`, l'ancien comportement (seeds de rôle + seeds dynamiques) reste
  disponible pour comparaison/ablation.
- **`push_repeat`** : lorsqu'une activation retrouve exactement les mêmes chunks que l'activation
  précédente pour le même rôle :
  - `full` : réinjecte tout le texte (comportement d'origine) ;
  - `compact` (défaut) : n'injecte qu'un rappel avec source + titre, sans répéter le corps ;
  - `omit` : ne réinjecte plus les extraits, seulement la mention qu'aucun nouvel extrait n'est
    pertinent.
  `rag_retrievals` distingue `delivery` (`full` / `compact` / `omit`), `tokens_estimated`
  (tokens réellement injectés) et `retrieved_tokens` (ce que la récupération aurait coûté).
  À noter : chaque appel LLM étant stateless, `compact`/`omit` retirent le texte des règles du
  contexte ; c'est une variable expérimentale à évaluer (coût vs rappel des règles), pas un
  correctif neutre.

Pour lancer un mode : choisir **Événementiel + Graph RAG (push)** ou
**Événementiel + Graph RAG (pull)** dans le sélecteur Mode, ou `protocol: event_driven_rag` /
`protocol: event_driven_rag_pull` dans la configuration. Les trois modes historiques restent
inchangés.

## V2 — pull (outil à la demande)

Le protocole `event_driven_rag_pull` ne fait aucune injection automatique. Le contexte rappelle
uniquement l'interface de l'outil :

```text
=== OUTIL DE RECHERCHE DOCUMENTAIRE (pull — base de connaissances FAB) ===
```

L'agent qui souhaite vérifier une règle répond avec un champ `recherches` :

```json
{
  "reflexion_interne": "Je vérifie le délai titane avant de commander.",
  "recherches": [
    {"entite": "raw:TITANE", "requete": "délai titane contrat"}
  ],
  "actions": [],
  "messages": []
}
```

Le moteur :

1. journalise l'appel de recherche (`agent_calls.call_type = 'rag_query'`) ;
2. exécute `retrieve_pull_requests` (mêmes ACL/budgets, max `max_pull_requests` requêtes) ;
3. journalise la récupération dans `rag_retrievals` avec `mode = 'pull'` ;
4. renvoie les extraits sourcés à l'agent et le **rappelle une seule fois** pour décider ;
5. exécute ensuite la réponse finale normalement (actions/messages).

Si l'agent répond directement sans `recherches`, il agit sans vérification : c'est cet arbitrage
« vérifier ou faire confiance » que la V2 permet de mesurer (taux de consultation par rôle, requêtes
utiles, excès de confiance, coût en appels/tokens supplémentaires).

```mermaid
sequenceDiagram
    autonumber
    participant DES as Simulateur DES
    participant AG as Agent LLM
    participant RET as Retriever (graphe + docs)
    participant VAL as Validateur moteur

    DES->>AG: contexte + interface outil pull
    AG-->>DES: JSON avec recherches (0 à 2 requêtes)
    alt recherches présentes
        DES->>DES: journalise agent_calls.call_type = rag_query
        DES->>RET: retrieve_pull_requests(role, requêtes)
        RET->>RET: seeds entités/requête → 1-2 sauts → score → ACL
        RET-->>DES: extraits sourcés + budget
        DES->>DES: journalise rag_retrievals (mode = pull)
        DES->>AG: rappel unique : contexte + extraits sourcés
        AG-->>DES: réponse finale (actions / messages)
    else aucune recherche
        DES->>DES: aucune requête : l'agent agit sans vérifier
        AG-->>DES: réponse directe (actions / messages)
    end
    DES->>VAL: exécute la réponse finale
    VAL-->>DES: VALIDATED / REJECTED
```

Deux coûts sont à suivre : les **tokens d'extraits** (`rag_retrievals.tokens_estimated`) et le
**coût du rappel complet** (`agent_calls.call_type = rag_query`). Le second est en pratique bien
supérieur au premier.

## Tests

- `tests/test_graph_rag.py` : chargement du graphe, push déterministe borné, ACL par rôle, pull et
  fusion de requêtes pull.
- `tests/test_engine.py::test_event_driven_rag_injects_excerpts_and_logs_retrievals` (push).
- `tests/test_engine.py::test_event_driven_rag_pull_queries_then_decides` (pull : recherche,
  rappel unique, journalisation `rag_query` / `rag_retrievals`, absence de recherche si l'agent
  n'en demande pas).
