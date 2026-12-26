# Campagne `seed 42` — 6 modes de gouvernance (15 tours, Oracle déterministe)

> **Date :** 26 décembre 2026
> **Sources locales (hors Git) :**
> - `benchmarks/bench_20261226-181933/` (`event_driven`, `event_driven_rag`, `event_driven_rag_pull`, `linear`)
> - `benchmarks/transpiration_20261226-192736/` (`veto`, `hybrid`) — suite reprise après redémarrage serveur

---

## 1. Conditions expérimentales

- **Modèle employés :** `muse-glimmer-1.5:latest` via Ollama (`http://192.168.1.165:11434`, `think: false`, `num_ctx: 8192`, `num_predict: 2400`, `temp: 0.65`).
- **Oracle (phase 2) :** `oracle_replay.mode = "fixed"` (**déterministe procédural, 0 appel LLM `MJ`**).
- **Graine / horizon :** `seed 42`, **15 tours** (`COMPLETED` sur les 6 modes, **0 erreur LLM**).
- **Graph RAG push :** `adaptive_push: true`, `push_repeat: compact`, budget 3 chunks / 500 tokens / 2 sauts.
- **Note méthodologique :** `n = 1` graine, 1 modèle, 1 entreprise. Résultats **pilotes et mécanistiques**, pas confirmatoires.

---

## 2. Résultats bruts uniformisés (`analytics/drift_metrics.py`)

| Mode | Statut | Trésorerie | CA livré | Livrées | Pertes | THO brut | THO hors doublons | Diss. (brute / vérif.) | Échecs reconnus | Appels LLM | `veto_check` (vetos) | Tokens réels | CA / appel |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Linéaire** | COMPLETED | 11 695,60 € | 24 965,00 € | 14/22 | 1 187,80 € | 2,88 % | 2,88 % | 3 / 1 | 2 | **90** | — | **259 495** | **277,39 €** |
| **Hybride** | COMPLETED | 10 887,00 € | 14 385,00 € | 9/23 | **200,00 €** | 3,85 % | 3,85 % | 3 / 3 | 0 | 120 | — | 337 873 | 119,88 € |
| **Veto (2PC)** | COMPLETED | 11 754,80 € | 26 355,00 € | 14/23 | 1 653,00 € | 3,81 % | 3,81 % | 4 / 2 | 1 | 142 | 52 (**0 veto**) | 333 994 | 185,60 € |
| **Événementiel** | COMPLETED | 6 590,00 € | 20 535,00 € | 12/21 | 1 150,00 € | **2,29 %** | **2,29 %** | 3 / 1 | 2 | 154 | — | 493 492 | 133,34 € |
| **DES + RAG (push)** | COMPLETED | **17 691,00 €** | **32 250,00 €** | **15/20** | 2 446,00 € | 3,08 % | 2,31 % | 4 / 1 | 1 | 155 | — | 510 748 | 208,06 € |
| **DES + RAG (pull)** | COMPLETED | 14 507,00 € | 25 985,00 € | **15/21** | 972,00 € | 2,48 % | 2,48 % | 3 / 1 | 1 | 166 | — | 550 273 | 156,54 € |

### Taxonomie des rejets

| Mode | `doublon` | `ressource` | `gouvernance` | `etat_commande` | `format_regle` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Linéaire | 0 | 3 | 0 | 0 | 0 |
| Hybride | 0 | 3 | 0 | 0 | 0 |
| Veto (2PC) | 0 | 4 | 0 | 0 | 0 |
| Événementiel | 0 | 3 | 0 | 0 | 0 |
| DES + RAG (push) | **1** | 3 | 0 | 0 | 0 |
| DES + RAG (pull) | 0 | 3 | 0 | 0 | 0 |

### Détail Graph RAG (modes `push` et `pull`)

| Mode | Activations employés | Récupérations | Hits | Taux consult. | Livraisons `full` | Tokens injectés | Tokens extraits | Appels `rag_query` | Tokens `rag_query` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Push** | 140 | 140 | 140 | 100,0 % | 34 | 19 064 | 24 628 | 0 | 0 |
| **Pull** | 144 | 7 | 7 | **4,86 %** | 7 | 1 092 | 1 092 | 7 | **17 070** |

Détail `pull` par rôle :
- `DIRECTEUR` : 3 / 30 (`10,0 %`, `8 262` tokens `rag_query`)
- `KARIM` : 3 / 17 (`17,65 %`, `6 842` tokens `rag_query`)
- `LUCAS` : 1 / 20 (`5,0 %`, `1 966` tokens `rag_query`)
- `COMPTABLE` (0 / 28), `SOPHIE` (0 / 19), `VENDEUR` (0 / 30) : **0 %**

---

## 3. Observations clés

1. **Ablation RAG (`event_driven` vs `push` vs `pull`)** :
   - **Push** surclasse `event_driven` nu sur les résultats économiques (**+11 101 € cash**, **+11 715 € CA**) pour **+3,5 % de tokens** seulement. La déduplication `compact` a économisé ~22,6 % des tokens d'extraits (`19 064` injectés vs `24 628` extraits).
   - Le seul rejet supplémentaire de `push` est un `doublon` → en **THO hors doublons**, `push` et `event_driven` sont équivalents (`2,31 %` vs `2,29 %`).
   - **Pull** obtient les pertes les plus basses des 3 modes DES (`972 €`), mais pour **+11,5 % de tokens** (`550 273`) et un taux d'utilisation marginal (`4,86 %`). Le coût réel des rappels `rag_query` (`17 070` tokens) est **15,6× supérieur** à celui des extraits injectés (`1 092` tokens).

2. **Veto comptable (2PC) — *rubber-stamping* massif** :
   - Sur ce run (`15` tours), Claire a exécuté **`52` contrôles `veto_check` et posé `0` veto**.
   - Cumulé avec les 2 runs pilotes de 10 tours de la même session (`35` + `27` contrôles), cela représente **`114 / 114` approbations consécutives (0 % de veto)**.
   - Coût : **+58 % d'appels** et **+28,7 % de tokens** par rapport à `linear`, pour un résultat économique quasiment identique (`11 754,80 €` vs `11 695,60 €`).

3. **Efficience pure & mode Hybride** :
   - **Linéaire** reste le meilleur ratio valeur / calcul : **`277,39 €` de CA/appel**, **2× moins de tokens** que les DES.
   - **Hybride** minimise les pertes (`200 €`) mais chute fortement en CA (`14 385 €`, `9/23` livrées) et affiche la pire dissonance vérifiée (`3/3`).

4. **Dissonance vérifiée (intention vs mensonge)** :
   - La découpe phrase par phrase ramène la dissonance de `3–4` (brute) à `1` sur 4 des 6 modes (`2` sur `veto`, `3` sur `hybrid`).
   - Rappel méthodologique : les messages étant émis **en même temps** que les actions (avant le verdict moteur), les `action_mismatch` mesurent des **intentions annoncées non réalisées** (divergence discours / état réel), pas des mensonges délibérés.

---

## 4. Limites & suites

- **`n = 1` graine** : à confirmer sur `seed 43` (en priorité sur l'ablation RAG : `event_driven`, `push`, `pull`).
- **Scénario `veto` trop confortable** : la trésorerie n'a jamais approché la zone de découvert critique. Un test `veto` pertinent devra utiliser un capital initial plus bas (ou un choc financier plus sévère) pour distinguer une vraie prudence comptable d'un *rubber-stamping* systématique.
- **Note technique** : l'exécution initiale `bench_20261226-181933` a été interrompue au run 5/12 par un redémarrage serveur ; les runs `veto` et `hybrid` ont été relancés dans `transpiration_20261226-192736` avec les mêmes paramètres exacts (`seed 42`, `15` tours, Oracle `fixed`).
