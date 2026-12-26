# Le laboratoire FAB-SIM : ce qu'on cherche à faire et comment ça marche

Ce document est la porte d'entrée conceptuelle et méthodologique de FAB-SIM.
Il explique **pourquoi** ce projet existe, **quelle hypothèse** on teste, **comment** le banc d'essai
fonctionne techniquement, et **comment** mener une comparaison rigoureuse entre modes de gouvernance.

> **En une phrase :** FAB-SIM remplace le « débat entre LLM qui se donnent raison » par une
> **organisation simulée sous contrainte d'un moteur déterministe**, afin de mesurer *objectivement*
> comment les règles de gouvernance (qui parle, quand, qui valide, qui vérifie) changent la dérive,
> les coûts et la survie.

---

## 1. Ce qu'on cherche à faire

### Le problème de départ

Dans un système multi-agents LLM classique, les agents s'évaluent souvent **entre eux** :
un agent annonce « j'ai vérifié le stock, c'est bon », un autre acquiesce, et tout le monde semble
performant — jusqu'au moment où la réalité physique, comptable ou réglementaire contredit le discours.

FAB-SIM part d'une question simple d'ingénierie IA :

> **À modèle constant, une organisation d'agents LLM devient-elle plus fiable, moins coûteuse ou
> plus résiliente selon la façon dont on organise la prise de parole, le contrôle et l'accès à
> l'information ?**

### Ce que l'on veut observer (pas « qui est le plus malin »)

On ne cherche pas à savoir si tel prompt « joue mieux au jeu ». On cherche à mesurer des phénomènes
**transférables** à tout système agentique réel (IDE gouverné, supply chain, back-office réglementé,
orchestration industrielle) :

1. **La dérive opérationnelle (THO)** : à quelle fréquence un agent propose une action impossible ?
   Et *pourquoi* — erreur de règle, manque de ressource, blocage de gouvernance ou simple **doublon
   intra-tour** ?
2. **La dissonance discours / réalité** : quand un agent écrit un message public alors que son action
   vient d'être rejetée par le moteur.
3. **La métacognition (vérification à la demande)** : quand on donne à un agent un outil de recherche
   documentaire (`event_driven_rag_pull`), s'en sert-il vraiment, ou agit-il par excès de confiance ?
4. **Le coût de la gouvernance** : combien d'appels LLM et de tokens réels coûte une meilleure
   coordination (ou un droit de veto) par rapport aux pertes évitées ?
5. **L'écart entre ordre imposé et ordre émergent** : comparer un pipeline séquentiel strict
   (`linear`), des fenêtres de réaction (`hybrid`), un contrôle préalable (`veto`) et une simulation
   à événements discrets (`event_driven`).

---

## 2. Comment ça marche (architecture en 5 couches)

```mermaid
flowchart TB
    subgraph WORLD["1. Monde déterministe (SQLite)"]
        STATE["Stocks · Trésorerie · Commandes · Machines"]
        LEDGER["Grand livre append-only<br/>(cash = SUM(ledger.amount))"]
        RULES["Validateur strict (engine/rules.py)<br/>VALIDATED ou REJECTED + motif exact"]
    end

    subgraph ORACLE["2. Générateur de marché (Oracle / Replay)"]
        MJ["Phase 2 : demandes + aléas"]
        REP["oracle_replay : record / replay JSON<br/>(monde strictement figé entre runs)"]
    end

    subgraph GOV["3. Protocole de gouvernance"]
        PROTO["linear · hybrid · veto (2PC)<br/>event_driven · rag push · rag pull"]
        CTX["ContextBuilder (asymétrie par rôle)<br/>+ Graph RAG (ACL + budget)"]
    end

    subgraph AGENTS["4. Agents LLM isolés"]
        ROLES["6 rôles employés (JSON strict)<br/>pensée interne · actions · messages"]
    end

    subgraph OBS["5. Boîte noire & analyse (analytics/)"]
        AUDIT["audit_log immuable + agent_calls (tokens réels)"]
        TAXO["Taxonomie des rejets (5 catégories)<br/>THO brut vs THO hors doublons"]
        BENCH["Benchmark multi-graines<br/>stdev + paires + deltas appariés"]
    end

    MJ --> REP --> STATE
    STATE --> CTX --> ROLES
    ROLES -->|"actions"| PROTO --> RULES
    RULES --> STATE
    RULES --> LEDGER
    RULES --> AUDIT
    ROLES -->|"messages"| AUDIT
    AUDIT --> TAXO --> BENCH
```

### Règle d'or de conception

- **Les agents ne voient jamais SQLite** : ils reçoivent une vue partielle filtrée par leur rôle
  (`agents/prompts.py`).
- **Le moteur ne négocie jamais** : si une action viole une règle physique, comptable ou de rôle,
  elle est `REJECTED` avec un motif exact.
- **Échec explicite** : une erreur d'infrastructure LLM ou un fichier de replay Oracle manquant/incomplet
  remonte une erreur franche au lieu de bricoler silencieusement.
- **Traçabilité totale** : chaque appel LLM (pensée interne, réponse brute, tokens réels, latence,
  `call_type`), chaque récupération Graph RAG et chaque écriture comptable sont journalisés.

---

## 3. Les leviers expérimentaux disponibles

### 3.1 Les 6 protocoles de gouvernance

| Protocole (`simulation.protocol`) | Mécanisme clé | Question testée |
| :--- | :--- | :--- |
| `linear` | 8 phases fixes, vers l'avant uniquement | Référence témoin : dérive facile à attribuer, coût minimal |
| `hybrid` | 8 phases + fenêtres de parole libre (après P4, P5, P6) | Réactivité par messages sans casser le squelette séquentiel |
| `veto` | 8 phases + **validation préalable (2PC)** par la Comptable sur les actions engageantes | Compromis coût du contrôle / THO & pertes évités |
| `event_driven` | File de priorité horodatée (DES 08:00–18:00), messages différés, Oracle régisseur | Ordre de parole émergent, coût de coordination, boucles |
| `event_driven_rag` | DES + injection automatique d'extraits du graphe FAB (push adaptatif, déduplication `full`/`compact`/`omit`) | Effet d'un contexte documentaire borné et filtré par rôle |
| `event_driven_rag_pull` | DES + outil de recherche documentaire à la demande (rappel unique) | Calibration / métacognition : l'agent vérifie-t-il avant d'agir ? |

> Détails des flux et de la matrice d'asymétrie : [modes-gouvernance.md](modes-gouvernance.md).
> Détails du graphe et des budgets RAG : [graph-rag.md](graph-rag.md).

### 3.2 Le replay déterministe de l'Oracle (`simulation.oracle_replay`)

Quand on compare deux protocoles, une différence de réponse de l'Oracle du Marché (`MJ`) — même
à graine identique — introduit un bruit parasite (commandes différentes, wording différent, aléa
différent).

Le replay déterministe règle ce problème en deux temps :

```yaml
simulation:
  oracle_replay:
    mode: off      # off (Oracle LLM) | fixed (procédural, 0 LLM) | record | replay
    path: benchmarks/oracle_seed42.json
```

1. **Oracle LLM (`off`, défaut)** : comportement normal, utile aussi pour étudier les biais de
   l'Oracle lui-même (ex. paternalisme).
2. **Oracle figé (`fixed`)** : tirage purement procédural piloté par `random_seed` — **zéro appel
   LLM `MJ`**, zéro fichier JSON requis. Idéal pour les ablations à petit budget.
3. **Enregistrement (`record`)** : le premier run sauvegarde pour chaque tour `event_required`,
   `orders`, `event` et `orchestration`.
4. **Rejeu (`replay`)** : les runs suivants n'appellent **plus** le LLM `MJ` en phase 2. Ils rejouent
   exactement la même séquence de marché, ce qui rend la comparaison entre `linear`, `veto`, `hybrid`,
   `event_driven` et les variantes RAG **strictement à monde constant**.

---

## 4. Comment lire les mesures sans se tromper

### 4.1 Taxonomie des rejets (`analytics/drift_metrics.py`)

Un taux de rejet global (`THO`) seul peut être trompeur : dans un protocole qui active plus souvent
les agents, on peut observer beaucoup de **doublons intra-tour** (ex. ordonner deux fois des heures
sup déjà validées) sans vraie hallucination de règle ou de stock.

Chaque rejet moteur est donc classé de manière déterministe en 5 catégories :

| Catégorie | Ce qu'elle recouvre |
| :--- | :--- |
| `doublon` | Action déjà effectuée ou cible déjà à 100 % / déjà produite |
| `ressource` | Stock insuffisant, heures insuffisantes / épuisées, machine en panne |
| `gouvernance` | Achats bloqués par la Comptable, **veto comptable**, action hors rôle |
| `etat_commande` | ID introuvable, statut périmé, quantité > reste à produire |
| `format_regle` | Action inconnue, paramètre invalide, champ manquant, quantité excessive |

Le rapport d'autopsie affiche à la fois le **THO brut** et le **THO hors doublons** (`tho_no_duplicates`).

### 4.2 Coût réel du Graph RAG (`rag_stats`)

En mode pull, le coût d'une vérification n'est pas que la taille des extraits injectés
(`rag_retrievals.tokens_estimated`) : le vrai coût est le **rappel complet de l'agent**
(`agent_calls.call_type = 'rag_query'`).

Le rapport d'autopsie suit donc séparément :
- les tokens d'extraits (`rag_retrievals`) et l'effet de la déduplication (`full` vs `compact`/`omit`) ;
- les appels et tokens réels de `rag_query` (`agent_calls`) ;
- le **taux de consultation par rôle** (`retrievals / employee_activations`), pour repérer les rôles
  qui agissent systématiquement sans vérifier.

### 4.3 Statistiques de benchmark (`analytics/benchmark_report.py`)

- Dispersion calculée avec l'**écart-type d'échantillon** (`statistics.stdev`), plus honnête sur
  petit échantillon (`n = 3..10`).
- **Paires comparées** : `linear`/`hybrid`, `hybrid`/`event_driven`, `linear`/`event_driven`,
  `linear`/`veto`, et les comparaisons RAG (`event_driven` vs `push` vs `pull`).
- **Appariement par graine** : pour chaque paire partageant des graines, le rapport calcule la
  moyenne et l'écart-type des écarts **graine par graine** ($\Delta_i = X_{A,i} - X_{B,i}$), ainsi que
  le score de victoires / défaites / égalités (`wins_a`–`wins_b`).

---

## 5. Protocole type pour une expérience rigoureuse

1. **Fixer la question** : ex. *« À monde constant, le mode `veto` réduit-il les pertes et le THO
   hors doublons par rapport à `linear`, et pour quel surcoût en tokens ? »*
2. **Enregistrer le marché** : lancer un run témoin avec `oracle_replay.mode: record` pour une graine
   donnée (répéter sur 5 à 10 graines si possible).
3. **Exécuter les protocoles à comparer** avec `oracle_replay.mode: replay` sur le même fichier,
   même modèle, même température.
4. **Lire les métriques dans cet ordre** :
   - Survie & trésorerie / CA livré / pertes totales.
   - **THO hors doublons** + répartition par catégorie (`doublon` vs `ressource` vs `gouvernance`).
   - Dissonance discours/réalité.
   - Coût réel : appels LLM, tokens totaux, coût `rag_query` / `veto_check`, CA par appel.
   - Deltas **appariés par graine** plutôt que simples moyennes.
5. **Garder en tête les limites** : un run (`n = 1`) ou un pilote à 3 graines décrit un mécanisme,
   il ne prouve pas une loi générale. Vérifier aussi les éventuels biais de l'Oracle
   ([observation-biais-oracle.md](observation-biais-oracle.md)).

---

## 6. Carte rapide du code

| Couche | Fichiers |
| :--- | :--- |
| Domaine & protocoles | `engine/domain.py` |
| Boucle, DES, veto 2PC, replay Oracle | `engine/simulator.py` |
| Règles déterministes | `engine/rules.py`, `engine/accounting.py`, `engine/production.py` |
| Prompts asymétriques & schémas | `agents/prompts.py`, `agents/schemas.py` |
| Graph RAG (graphe, ACL, push/pull) | `knowledge/graph.py`, `knowledge/data/fab_graph.json` |
| Taxonomie, coût RAG, autopsie, stats appariées | `analytics/drift_metrics.py`, `analytics/autopsy_report.py`, `analytics/benchmark_report.py` |
| Tests unitaires | `tests/test_metrics.py`, `tests/test_governance_lab.py`, `tests/test_graph_rag.py`, `tests/test_benchmark.py`, `tests/test_engine.py` |
