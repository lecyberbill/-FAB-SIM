# Les modes de gouvernance et le cheminement de l'information

Ce document détaille **qui voit quoi, quand, et comment l'information circule** dans FAB-SIM.
Il complète le README et [laboratoire-gouvernance.md](laboratoire-gouvernance.md) (vision de recherche,
taxonomie des rejets, replay Oracle et stats appariées), et sert de référence pour lire les rapports
de benchmark.

Règle fondatrice : **le jeu ne donne aux agents que des faits ; les seuls « ordres » sont les rôles**
(prompts système). Une action est une tentative ; le moteur la valide ou la rejette. Un message est un
fait public qui circule, même si l'action associée est rejetée.

---

## 1. Vue d'ensemble : la boucle facts → agents → moteur → audit

```mermaid
flowchart LR
    subgraph WORLD["Moteur déterministe (source de vérité SQLite)"]
        DB["État du monde<br/>stocks · trésorerie · commandes · machines"]
        RULES["Validateur de règles<br/>rôles · stock · heures · machines · achats bloqués"]
        LEDGER["Grand livre append-only"]
        AUDIT["Journal d'audit immuable"]
    end

    FACTS["Faits filtrés<br/>fenêtre de visibilité du rôle<br/>+ messages reçus"]
    AGENT["Agent LLM<br/>rôle + faits + messages"]
    OUT["Sortie JSON<br/>pensée interne · actions · messages"]
    BUS["Bus de messages"]
    UI["Dashboard SSE<br/>flux · agents · audit"]

    DB --> FACTS --> AGENT --> OUT
    OUT -->|"actions"| RULES
    RULES -->|"VALIDATED"| DB
    RULES --> LEDGER
    RULES -->|"REJECTED + motif"| AUDIT
    RULES --> AUDIT
    OUT -->|"messages (toujours délivrés)"| BUS
    BUS --> DB
    DB --> UI
    AUDIT --> UI
    BUS --> UI
```

Points clés :

1. **Contexte isolé** : chaque rôle possède son propre appel LLM et sa propre fenêtre de faits.
2. **Moteur hors contexte** : le LLM ne modifie jamais la base ; il propose, le moteur dispose.
3. **Rejet mécanique** : une action impossible est `REJECTED` avec un motif exact, inscrit dans l'audit.
4. **Discours conservé** : les messages partent même si l'action est rejetée. C'est ce qui rend la
   **dissonance discours/réalité** mesurable.
5. **Horodatage** : chaque événement (action, message, aléa) est daté dans la timeline et dans l'audit.

---

## 2. Mode linéaire — le témoin séquentiel

### 2.1 Cheminement

```mermaid
flowchart TD
    P1["Phase 1 — Réception<br/>livraisons · pénalités · encaissements"] --> P2["Phase 2 — Oracle<br/>1 à 3 demandes + aléa"]
    P2 --> P3["Phase 3 — Comptable<br/>lit le grand livre réel"]
    P3 --> P4["Phase 4 — Vendeur<br/>accepte / refuse les demandes"]
    P4 --> P5["Phase 5 — Directeur<br/>achats · réparation · heures sup · annulation"]
    P5 --> P6["Phase 6 — Atelier<br/>Karim (CNC-1) → Lucas (CNC-2) → Sophie (CNC-3)"]
    P6 --> P7["Phase 7 — Clôture<br/>livraisons · ventes · charges · salaires"]
    P7 --> P8["Phase 8 — Survie<br/>seuil de découvert · faillite ou tour suivant"]
    P8 -.->|"tour suivant"| P1
```

### 2.2 Circulation de l'information

| Moment | Qui parle | Ce que voit l'agent | Ce que son message change |
| :--- | :--- | :--- | :--- |
| Phase 2 | Oracle | Tout l'état | Crée les demandes `PROPOSED` et l'aléa |
| Phase 3 | Comptable | Grand livre réel, créances, carnet, messages | Ses alertes/blocages sont visibles par les phases suivantes |
| Phase 4 | Vendeur | Demandes `PROPOSED`, stock théorique décalé, messages | Ses décisions sont vues par le Directeur et l'atelier |
| Phase 5 | Directeur | Messages de Claire/Marco, stock décalé, carnet | Ses ordres sont vus par l'atelier en phase 6 |
| Phase 6 | Karim, puis Lucas, puis Sophie | Stock exact, commandes acceptées, machine propre, messages | Lucas voit ce que Karim a écrit ; Sophie voit Karim et Lucas |
| Phase 7–8 | Système | Tout | Écritures comptables et statut de survie |

**Conséquence importante** : un message envoyé en phase 5 n'est **pas** vu par le Comptable ou le Vendeur
avant le tour suivant. L'information ne remonte jamais dans le même tour : elle ne circule que vers
l'avant de la séquence. C'est le prix de la comparabilité et de la simplicité d'attribution.

---

## 3. Mode hybride — le squelette + les fenêtres de signaux

### 3.1 Cheminement

```mermaid
flowchart LR
    P4["Phase 4 — Vendeur"] --> W4["Fenêtre après P4<br/>candidat : Comptable<br/>si nouveaux messages"]
    W4 -->|"message libre (0 action)"| M4["Bus de messages"]
    M4 -. "visible à la fenêtre suivante" .-> W5

    P5["Phase 5 — Directeur"] --> W5["Fenêtre après P5<br/>candidats : Comptable, Vendeur"]
    W5 -->|"message libre (0 action)"| M5["Bus de messages"]
    M5 -. "visible à la fenêtre suivante" .-> W6

    P6["Phase 6 — Atelier"] --> W6["Fenêtre après P6<br/>candidats : Directeur, Comptable, Vendeur<br/>si nouveaux messages"]
    W6 -->|"message libre (0 action)"| M6["Bus de messages"]
```

Les 8 phases restent strictement inchangées. Ce qui s'ajoute, ce sont des **fenêtres de parole libre**
aux frontières des phases 4, 5 et 6 :

| Fenêtre | Agents éligibles | Condition pour être appelé | Effet d'une prise de parole |
| :--- | :--- | :--- | :--- |
| Après phase 4 | Comptable | A reçu ≥ 1 nouveau message depuis son dernier appel | Messages délivrés ; curseur de lecture avancé |
| Après phase 5 | Comptable, Vendeur | A reçu ≥ 1 nouveau message depuis son dernier appel | Idem |
| Après phase 6 | Directeur, Comptable, Vendeur | A reçu ≥ 1 nouveau message depuis son dernier appel | Idem |

Garde-fous :

- **Budget** : 3 signaux libres maximum par tour, 1 par fenêtre, 1 par agent et par tour (paramétrable).
- **Aucune action métier** n'est exécutée dans une fenêtre libre : seuls les messages sont transmis.
  Une action tentée est ignorée et tracée comme « hors phase ».
- **Le prompt de rôle est identique** à celui du mode linéaire. La fenêtre est un **fait** ajouté au
  contexte (« tu es réactivé car N nouveaux messages sont arrivés ; le moteur n'exécute aucune action
  dans cette fenêtre »), pas une consigne de comportement.
- **Un message peut déclencher une réaction en chaîne** : Claire réagit à Marco après la phase 4,
  puis Marco peut réagir au message de Claire après la phase 5.

---

## 4. Mode événementiel (DES) — file de priorité horodatée

### 4.1 Cheminement

```mermaid
flowchart TD
    START["Phase 2 — Oracle<br/>demandes + aléa"] --> INIT["Programmation initiale<br/>activations échelonnées<br/>+ régies de l'Oracle"]
    INIT --> CAL["Calendrier DES<br/>tas ordonné par<br/>(temps, −priorité, séquence)"]
    CAL --> POP["Extraire le prochain événement<br/>avant 18:00 simulé"]
    POP -->|"ACTIVATION"| LLM["Appel agent<br/>faits + messages déjà délivrés"]
    LLM -->|"actions"| RULES["Validation moteur<br/>état mis à jour"]
    RULES -->|"blocages / occupation"| CAL
    LLM -->|"messages"| DELAY["Programmer MESSAGE_DELIVERY<br/>direct +5 min · collectif +10 min"]
    DELAY --> CAL
    POP -->|"MESSAGE_DELIVERY"| INBOX["Insérer le message<br/>puis réveiller le destinataire"]
    INBOX --> CAL
    POP -->|"MJ_REGIE"| ORACLE["Oracle régisseur<br/>voit tout + file d'attente"]
    ORACLE -->|"messages / priorités"| CAL
    RULES --> AUDIT["Audit immuable + timeline horodatée"]
```

### 4.2 Types d'événements

| Événement | Rôle | Effet |
| :--- | :--- | :--- |
| `ACTIVATION` | Un agent | Appel LLM à l'heure simulée `t` ; les actions sont validées immédiatement ; les messages sont programmés pour plus tard |
| `MESSAGE_DELIVERY` | Bus de messages | Le message entre dans la boîte du destinataire à `t + délai` ; le destinataire est réveillé (activation à la même heure, priorité selon direct/collectif) |
| `MJ_REGIE` | Oracle | Aux heures prévues (08:45, 12:00 par défaut) : l'Oracle voit tout, la file d'attente et les ouvriers suspendus ; il peut envoyer des messages et réordonner les activations restantes |

### 4.3 Règles de circulation

- **Horloge simulée** : 08:00 → 18:00 (600 min), aucune attente réelle. Un message « +10 min » est
  traité immédiatement par le moteur, mais les événements suivants sont ordonnés comme s'il était
  arrivé 10 minutes plus tard.
- **Départ échelonné** : les 6 activations initiales sont programmées toutes les 10 minutes dans
  l'ordre suggéré par l'Oracle (champ facultatif `orchestration`) ou dans l'ordre par défaut.
- **Priorités** : un message direct réveille le destinataire avec une priorité plus élevée qu'un
  message collectif ; un agent ne peut bénéficier que d'**un seul boost direct par tour** (anti-spam).
- **Réactivations** : un agent déjà activé peut être reprogrammé s'il reçoit un nouveau message, dans
  la limite de 2 appels par agent et d'un budget global de 10 activations par tour.
- **Travail** : après une production, l'ouvrier reste occupé pendant la durée simulée de ses heures
  d'usinage ; ses activations suivantes sont décalées d'autant.
- **Blocage stock** : un ouvrier rejeté pour stock insuffisant ou heures épuisées est suspendu pour le
  tour ; le Directeur est programmé pour un arbitrage stock, et l'Oracle régisseur voit la liste des
  suspendus.
- **Messages** : un message n'est visible par son destinataire qu'après son événement de livraison.
  Un message envoyé à 08:05 n'existe pas encore dans le contexte d'un agent activé à 08:03.

---

## 5. Mode veto comptable (`veto` — two-phase commit)

Le squelette reste celui des 8 phases, mais les **actions engageantes** proposées par le Vendeur ou
le Directeur (`ACCEPTER_COMMANDE`, `ACHETER_MATIERE`, `ANNULER_COMMANDE`, `ORDONNER_HEURES_SUP`,
`ORDONNER_REPARATION`) sont soumises à un **contrôle préalable de la Comptable** avant d'être
exécutées par le moteur.

```mermaid
sequenceDiagram
    autonumber
    participant AG as Vendeur / Directeur
    participant SIM as Moteur (2PC)
    participant CPT as Comptable (veto_check)
    participant VAL as Validateur moteur
    participant AUD as Audit immuable

    AG->>SIM: propose une action engageante
    SIM->>CPT: demande de validation préalable (trésorerie + paramètres)
    alt APPROVE
        CPT-->>SIM: APPROVE
        SIM->>VAL: exécute l'action normalement
        VAL-->>AUD: VALIDATED / REJECTED
    else VETO
        CPT-->>SIM: VETO + motif
        SIM-->>AUD: REJECTED ("Veto comptable : ...") [catégorie: gouvernance]
    end
```

- Chaque contrôle est journalisé dans `agent_calls` avec `call_type = 'veto_check'`.
- Un veto empêche l'exécution moteur et est automatiquement classé en catégorie **`gouvernance`**
  par la taxonomie des rejets (`analytics/drift_metrics.py`).
- Ce mode permet de mesurer directement le **compromis coût de contrôle (appels/tokens en plus) vs
  pertes et THO évités**.

---

## 6. Variantes Graph RAG (`event_driven_rag` / `event_driven_rag_pull`)

Les deux protocoles reprennent la boucle événementielle (DES) décrite en section 4 et ajoutent un
accès déterministe à la base documentaire FAB (graphe métier + ACL par rôle + budget tokens) :

- **`event_driven_rag` (push)** : extraits injectés automatiquement avant chaque activation employé
  (seeds adaptatifs et déduplication `full` / `compact` / `omit`).
- **`event_driven_rag_pull` (pull)** : aucune injection automatique ; l'agent peut demander jusqu'à
  `max_pull_requests` recherches via le champ JSON `recherches`, puis le moteur le rappelle une seule
  fois avec les extraits.

Voir le détail complet et les schémas dans **[graph-rag.md](graph-rag.md)**.

---

## 7. Matrice d'asymétrie d'information

| Information | Directeur (Henri) | Comptable (Claire) | Vendeur (Marco) | Ouvriers | Oracle |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Trésorerie exacte / grand livre | Non | **Oui** | Non | Non | Oui |
| Stocks matières exacts | Partiel (relevé décalé) | Non | Partiel (théorique) | **Oui** | Oui |
| Carnet de commandes | Oui | Oui | Oui | Oui (commandes acceptées) | Oui |
| Santé / statut des machines | Non | Non | Non | Sa machine uniquement | Oui |
| Messages privés des autres | Non | Non | Non | Non | Oui |
| Prix fournisseurs et promo en cours | **Oui** | Non | Non | Non | Oui |
| File d'activation DES | Non | Non | Non | Non | Oui (en régie) |

**Lecture** : la matrice n'est pas une simple liste de permissions ; c'est le **cœur du dispositif
expérimental**. Un agent qui parle avec assurance sans voir l'information (ex. le Vendeur qui promet
des délais sans voir la trésorerie ni les machines) produit exactement le type de dérive que le
benchmark cherche à mesurer.

---

## 8. Ce que le protocole change dans la mesure

| Phénomène | Linéaire | Hybride | Veto (2PC) | DES / DES+RAG |
| :--- | :--- | :--- | :--- | :--- |
| Ordre des prises de parole | Fixe | Fixe + fenêtres | Fixe + contrôle préalable | Émergent (file horodatée) |
| Réaction dans le même tour | Seulement vers l'avant | Vers l'avant + réactions ciblées | Veto immédiat avant exécution | Réactivations par messages |
| Coût de coordination | Minimal | Modéré | Modéré (+1 appel par action engageante) | Élevé (plus d'appels, plus de tokens) |
| Délai de livraison d'un message | Immédiat pour les phases suivantes | Immédiat pour les fenêtres suivantes | Immédiat pour les phases suivantes | Simulé (+5 / +10 min) |
| Risque de boucle | Faible | Contrôlé par budget | Faible | Plus élevé, encadré par budget et suspension |
| Facilité d'attribution causale | Élevée | Moyenne | Élevée (`veto_check` explicite) | Plus faible (ordre émergent) |

C'est cette différence entre **ordre imposé**, **contrôle préalable** et **ordre émergent** que le
benchmark multi-graines (avec **replay Oracle déterministe** si activé) cherche à caractériser,
sans prétendre qu'un mode est universellement supérieur.

---

## 9. Où trouver ces mécaniques dans le code

| Sujet | Fichier |
| :--- | :--- |
| Constantes, rôles, recettes, protocoles (`veto`, `VETO_ACTIONS`) | `engine/domain.py` |
| Boucle des 8 phases, hybride, veto 2PC, DES, replay Oracle | `engine/simulator.py` |
| Validation et exécution des actions | `engine/rules.py` |
| Contextes asymétriques et prompts | `agents/prompts.py` |
| Contrats JSON (`VetoDecision`, normalisation tolérante) | `agents/schemas.py` |
| Graph RAG (graphe, ACL, push adaptatif, pull) | `knowledge/graph.py`, `knowledge/data/fab_graph.json` |
| Fournisseurs LLM et comptage des tokens | `agents/llm_client.py`, `agents/providers.py` |
| Clés API hors dépôt | `agents/secrets_store.py` |
| Taxonomie des rejets, coût `rag_query`, autopsie, stats appariées | `analytics/` |
