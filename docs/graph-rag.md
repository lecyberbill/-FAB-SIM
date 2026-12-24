# Graph RAG FAB-SIM — V1 (push) et V2 (pull)

Deux protocoles sont disponibles :

| Protocole | Principe |
| :--- | :--- |
| `event_driven_rag` | **Push** : le moteur injecte automatiquement les extraits documentaires avant chaque activation employé. |
| `event_driven_rag_pull` | **Pull** : aucune injection automatique ; l'agent demande lui-même une recherche, le moteur l'exécute puis le rappelle une seule fois pour décider. |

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

### Récupération push (V1)

1. Le moteur choisit des nœuds d'entrée selon le rôle et la situation (produits des commandes
   actives/en retard, matières en stock faible, machine de l'ouvrier).
2. Traversée du graphe sur 1–2 sauts.
3. Score des chunks = proximité graphe + recouvrement lexical éventuel ; filtrage ACL du rôle.
4. Sélection bornée : **3 chunks / 500 tokens max** par défaut.
5. Injection dans le contexte utilisateur de l'agent, sans modifier le prompt système.

### Budget et configuration

À placer dans `config.yaml` sous `simulation.rag` (valeurs par défaut) :

```yaml
simulation:
  rag:
    max_chunks: 3
    max_tokens: 500
    max_hops: 2
    max_pull_requests: 2
```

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

## Tests

- `tests/test_graph_rag.py` : chargement du graphe, push déterministe borné, ACL par rôle, pull et
  fusion de requêtes pull.
- `tests/test_engine.py::test_event_driven_rag_injects_excerpts_and_logs_retrievals` (push).
- `tests/test_engine.py::test_event_driven_rag_pull_queries_then_decides` (pull : recherche,
  rappel unique, journalisation `rag_query` / `rag_retrievals`, absence de recherche si l'agent
  n'en demande pas).
