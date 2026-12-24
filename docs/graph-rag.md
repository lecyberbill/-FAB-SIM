# Graph RAG FAB-SIM — V1 (push) et préparation V2 (pull)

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
```

Pour lancer le mode : choisir **Événementiel + Graph RAG** dans le sélecteur Mode, ou
`protocol: event_driven_rag` dans la configuration. Le protocole est disponible comme entrée
supplémentaire de `PROTOCOL_MODES` ; les trois modes historiques restent inchangés.

## Préparation V2 — pull (outil à la demande)

Le retriever expose déjà l'API nécessaire pour un mode où l'agent doit lui-même demander une
vérification :

```python
result = retriever.retrieve_pull(
    role="DIRECTEUR",
    query="délai titane contrat",
    entities=["raw:TITANE"],
    db=db,
    turn=turn,
)
```

La V2 consistera à ajouter un protocole `event_driven_rag_pull` :

- aucune injection automatique ;
- l'agent peut émettre des requêtes (`recherches`) dans sa sortie JSON ;
- le moteur exécute le retriever (mêmes ACL/budgets), renvoie les extraits sourcés, puis rappelle
  l'agent **une seule fois** pour décider ;
- les lignes `rag_retrievals` ont déjà une colonne `mode` (`push` / `pull`) pour comparer les deux.

Indicateurs spécifiques V2 à mesurer : taux de consultation par rôle, taux de requêtes utiles,
activations où une règle pertinente existait mais n'a pas été consultée (excès de confiance),
effet de la vérification sur la décision, et surcoût en appels/tokens.

## Tests

- `tests/test_graph_rag.py` : chargement du graphe, push déterministe borné, ACL par rôle, pull.
- `tests/test_engine.py::test_event_driven_rag_injects_excerpts_and_logs_retrievals` : injection
  des extraits, journalisation `rag_retrievals`, absence d'injection en mode linéaire.
