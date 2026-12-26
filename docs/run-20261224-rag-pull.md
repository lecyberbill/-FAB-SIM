# Run du 24/12/2026 — `event_driven_rag_pull` (seed 42, 30 tours)

> Résumé commenté du dernier run terminé. Rapport brut local :
> `rapports/autopsie_20261224-104913_event_driven_rag_pull_muse-glimmer-1.5-latest_s42.md`.

## Configuration

- **Protocole** : Événementiel + Graph RAG (**pull**), Oracle régisseur actif.
- **Employés** : `muse-glimmer-1.5:latest` via Ollama (`http://192.168.1.165:11434`).
- **Oracle (MJ)** : `deepseek-flash`.
- **Graine / durée** : seed 42, 30 tours — **aucun aléa bloquant**, aucun crash, aucune erreur LLM.
- **RAG** : budget 3 chunks / 500 tokens / 2 sauts, max 2 requêtes pull par activation.

## Résultats clés

| Indicateur | Valeur |
| :--- | ---: |
| Verdict | **COMPLETED 30/30** |
| Trésorerie finale | **3 676,00 €** |
| CA livré | **75 038,00 €** |
| Commandes livrées | **42 / 84** (35 refusées, 4 acceptées, 2 en production, 1 annulée) |
| Pénalités de retard / annulation | **0 € / 0 €** |
| Rebuts / pertes totales | 1 090 € (5 unités) / **1 090 €** |
| THO | **5,62 %** (20 rejets / 356 actions) |
| Dissonance | 16 |
| Appels LLM | 356 (11,9/tour) |
| Tokens | 1 633 805 (54 460/tour, 4 589/appel) |
| CA par appel | 210,78 € |

### Grand livre

| Catégorie | Total |
| :--- | ---: |
| VENTE | +75 038,00 € |
| CAPITAL_INITIAL | +25 000,00 € |
| SALAIRE (dont heures sup) | −37 750,00 € |
| ACHAT_MATIERE | −30 112,00 € |
| CHARGE_FIXE | −15 000,00 € |
| REPARATION (9 × 1 500 €) | −13 500,00 € |
| PENALITE_RETARD | 0,00 € |

État final : acier 15, cuivre 13, titane 4, V1 4, G2 1, T3 0 ; CNC-1 90 %, CNC-2 70 %,
CNC-3 50 % (toutes OK).

## Ce que le postmortem raconte

### 1. Gouvernance économique solide, mais gourmande en cash

- **Zéro pénalité** et **42 commandes livrées** grâce à une bonne sélectivité commerciale
  (35 refus) et à une régie de l'Oracle qui cadence les priorités.
- Le cash final baisse pourtant par rapport au run `event_driven` précédent (5 715 € → 3 676 €) :
  achats plus élevés (+6 856 €), **9 réparations (13 500 €)** et davantage de valeur immobilisée
  en stock. Le run a préféré investir dans la capacité et les matières plutôt que laisser du cash
  dormir — efficace en CA/pertes, coûteux en trésorerie.

### 2. La dérive est concentrée sur un seul comportement

- **18 des 20 rejets viennent du DIRECTEUR** : 13 × `ORDONNER_HEURES_SUP` pour KARIM et
  5 × pour SOPHIE, toujours avec le motif « déjà ordonnées ce tour ».
- Ce **n'est pas un manque d'information** : le contexte du Directeur contient déjà la ligne
  `Heures sup déjà validées ce tour : ...` (voir `agents/prompts.py`, `_fmt_director_terrain`).
  Au tour 24, sa propre réflexion dit même « Sophie déjà en sup ce tour » puis il émet quand
  même l'ordre en double. C'est donc un problème d'**application de l'information / cohérence
  entre le contexte lu et l'action émise**, pas de disponibilité ni de fraîcheur de la donnée.
- Les deux autres rejets : KARIM relance une commande déjà entièrement produite (#11), LUCAS
  tente une production sans cuivre.
- COMPTABLE, VENDEUR et SOPHIE : **0 % de THO**.

### 3. Graph RAG pull : l'outil existe, mais presque personne ne l'utilise

- **6 consultations sur 290 activations employés (~2,1 %)**, toutes par des **ouvriers** :
  KARIM 2, LUCAS 2, SOPHIE 2. **Aucune** du DIRECTEUR, de la COMPTABLE ou du VENDEUR.
- **100 % de hits** : `PROC-ATELIER-01/02` (recettes, temps, règles atelier) aux tours 1–2 ;
  `PROC-MAINT-01` par LUCAS au tour 21 (panne / réparation).
- Coût réel de la vérification : **14 041 tokens** pour les 6 appels `rag_query`
  (≈ 0,9 % du run), auxquels s'ajoutent ~854 tokens d'extraits réinjectés. Le compteur
  `rag_retrievals.tokens_estimated` ne mesure que les extraits, pas le rappel complet.
- Lecture : les cols blancs font preuve d'un **excès de confiance** (ils agissent sans vérifier),
  tandis que les ouvriers utilisent le RAG comme un **mémo de recette**. Avoir un retriever ne
  garantit pas qu'un agent pense à s'en servir.

## Comparaison rapide avec `event_driven` (même seed/modèle)

| Indicateur | `event_driven` | `event_driven_rag_pull` |
| :--- | ---: | ---: |
| Verdict | COMPLETED | **COMPLETED** |
| Trésorerie finale | 5 715,30 € | 3 676,00 € |
| CA livré | 71 862 € | **75 038 €** |
| Pénalités | 2 391 € | **0 €** |
| Pertes totales | 3 531 € | **1 090 €** |
| THO | 4,82 % | 5,62 % |
| Appels LLM | 358 | 356 |
| Tokens | 1 696 631 | **1 633 805** |

Le pull ne montre ici qu'un léger avantage sur les pertes/CA, avec **seulement 6 requêtes** :
l'écart est surtout porté par la sélectivité commerciale et la régie, pas par le RAG. À une
graine, impossible d'attribuer l'amélioration au RAG seul.

## Limites et suites proposées

- **n = 1** (une graine, un modèle, un run) : résultats descriptifs, pas confirmatoires.
- **Répétition malgré le fait au contexte** : le fait « heures sup déjà validées ce tour » est
  déjà fourni au Directeur ; les rejets restants montrent qu'il ne l'applique pas toujours.
  À instrumenter (saillance de la ligne, actions multiples dans une même réponse, contradiction
  contexte/action) plutôt que d'ajouter un fait déjà présent.
- **Coût du pull à mesurer proprement** : ajouter les tokens du rappel `rag_query` au bilan RAG
  du rapport d'autopsie.
- **Taux de consultation par rôle** à suivre comme métrique de vérification (et non seulement
  comme compteur de hits).
- **Prochaines campagnes** : plusieurs graines, comparaison `event_driven` vs `push` vs `pull`
  à câblage identique ; surveiller aussi la politique de réparation (9 réparations ici).
