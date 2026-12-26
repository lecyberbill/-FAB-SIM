# Ablation Graph RAG — `seed 42` & `seed 43` appariées (15 tours, Oracle déterministe)

> **Date :** 26 décembre 2026
> **Sources locales (hors Git) :**
> - `benchmarks/bench_20261226-181933/` (`seed 42` — `event_driven`, `event_driven_rag`, `event_driven_rag_pull`)
> - `benchmarks/transpiration_20261226-200312/` (`seed 43` — `event_driven`, `event_driven_rag`, `event_driven_rag_pull`)

---

## 1. Protocole expérimental

- **Modèle employés :** `muse-glimmer-1.5:latest` via Ollama (`http://192.168.1.165:11434`, `think: false`, `num_ctx: 8192`, `num_predict: 2400`, `temp: 0.65`).
- **Oracle (phase 2) :** `oracle_replay.mode = "fixed"` (**Oraclator — déterministe procédural, 0 appel LLM `MJ`**).
- **Plan apparié :** 3 modes DES × 2 graines (`42`, `43`) × **15 tours** = **6 runs `COMPLETED`**, **0 erreur LLM**.
- **Configuration RAG push :** `adaptive_push: true`, `push_repeat: compact`, budget 3 chunks / 500 tokens / 2 sauts.
- **Statut scientifique :** étude pilote appariée (`n = 2` graines, 1 modèle, 1 entreprise). Permet d'identifier des mécanismes et des ordres de grandeur cohérents, **pas** de revendiquer une significativité statistique générale.

---

## 2. Résultats run par run

| Mode | Graine | Trésorerie | CA livré | Livrées | Pertes | THO (brut / hd) | Diss. (brute / vérif.) | Appels | Tokens | CA / appel |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Événementiel** | 42 | 6 590,00 € | 20 535,00 € | 12/21 | 1 150,00 € | 2,29 % / 2,29 % | 3 / 1 | 154 | 493 492 | 133,34 € |
| **DES + RAG (push)** | 42 | **17 691,00 €** | **32 250,00 €** | **15/20** | 2 446,00 € | 3,08 % / 2,31 % | 4 / 1 | 155 | 510 748 | **208,06 €** |
| **DES + RAG (pull)** | 42 | 14 507,00 € | 25 985,00 € | **15/21** | **972,00 €** | 2,48 % / 2,48 % | 3 / 1 | 166 | 550 273 | 156,54 € |
| **Événementiel** | 43 | 15 337,60 € | 24 910,00 € | 14/21 | 150,00 € | 1,09 % / **0,00 %** | 1 / 0 | 152 | 473 905 | 163,88 € |
| **DES + RAG (push)** | 43 | 16 457,60 € | 22 950,00 € | 13/21 | **0,00 €** | 1,10 % / **0,00 %** | 1 / 1 | **151** | 484 225 | 151,99 € |
| **DES + RAG (pull)** | 43 | **17 753,80 €** | **29 415,00 €** | **15/23** | 665,00 € | **0,00 % / 0,00 %** | **0 / 0** | 163 | 528 150 | **180,46 €** |

*(hd = THO hors doublons. Sur `seed 43`, **0 rejet de règle ou de ressource** sur les 3 modes — les seuls rejets sont `1` doublon sur `event_driven` et `1` doublon sur `push`.)*

---

## 3. Agrégats & deltas appariés par graine (`stdev` échantillon)

| Mode | Score moy. ± σ | Cash moy. | CA livré moy. | Pertes moy. | THO brut moy. | Tokens moy. |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Événementiel** | 68,10 ± 12,73 | 10 963,80 € | 22 722,50 € | **650,00 €** | 1,69 % | **483 698** |
| **DES + RAG (push)** | **82,15 ± 10,25** | **17 074,30 €** | 27 600,00 € | 1 223,00 € | 2,09 % | 497 486 |
| **DES + RAG (pull)** | 81,40 ± 8,34 | 16 130,40 € | **27 700,00 €** | 818,50 € | **1,24 %** | 539 212 |

| Paire (`A − B`) | ΔScore moy. ± σ | Victoires A–B | ΔCash moy. | ΔCA moy. | ΔTHO moy. | ΔAppels | ΔTokens |
| :--- | ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| `event_driven − push` | −14,05 ± 22,98 | 1–1 | **−6 110,50 €** | −4 877,50 € | −0,40 pt | 0,0 | −13 788 |
| `event_driven − pull` | −13,30 ± 4,38 | **0–2** | **−5 166,60 €** | −4 977,50 € | +0,45 pt | −11,5 | −55 513 |
| `push − pull` | +0,75 ± 18,60 | 1–1 | +943,90 € | −100,00 € | +0,85 pt | −11,5 | **−41 725** |

---

## 4. Détail Graph RAG (push vs pull)

### Déduplication `compact` en mode `push`

| Graine | Récupérations | Livraisons `full` | Tokens injectés | Tokens extraits | Économie d'extraits |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 42 | 140 | 34 | 19 064 | 24 628 | **−22,6 %** |
| 43 | 136 | 80 | 22 794 | 27 568 | **−17,3 %** |

### Consultation par rôle en mode `pull` (phénomène très reproductible)

| Rôle | `seed 42` | `seed 43` | Cumul (`s42 + s43`) |
| :--- | ---: | ---: | ---: |
| `DIRECTEUR` | 3 / 30 (10,0 %, `8 262` tok) | 2 / 30 (6,7 %, `5 500` tok) | **5 / 60 (8,3 %)** |
| `KARIM` | 3 / 17 (17,7 %, `6 842` tok) | 2 / 21 (9,5 %, `4 232` tok) | **5 / 38 (13,2 %)** |
| `SOPHIE` | 0 / 19 (0,0 %) | 2 / 18 (11,1 %, `4 400` tok) | **2 / 37 (5,4 %)** |
| `LUCAS` | 1 / 20 (5,0 %, `1 966` tok) | 0 / 18 (0,0 %) | **1 / 38 (2,6 %)** |
| `COMPTABLE` | 0 / 28 (0,0 %) | 0 / 29 (0,0 %) | **0 / 57 (0,0 %)** |
| `VENDEUR` | 0 / 30 (0,0 %) | 0 / 26 (0,0 %) | **0 / 56 (0,0 %)** |
| **Total** | **7 / 144 (4,86 %)** · `17 070` tok `rag_query` | **6 / 142 (4,23 %)** · `14 132` tok `rag_query` | **13 / 286 (4,55 %)** · `31 202` tok |

Le coût réel des rappels `rag_query` (**`31 202` tokens**) est **14,8× supérieur** à celui des extraits documentaires injectés (**`2 111` tokens**).

---

## 5. Analyse commentée

1. **Le Graph RAG améliore la trésorerie sur les deux graines (`2/2` vs `event_driven` nu).**
   - `push` gagne en moyenne **+6 110 €** de cash (`+11 101 €` sur s42, `+1 120 €` sur s43) pour seulement **+2,85 % de tokens** et **aucun appel LLM supplémentaire** (`153` vs `153`).
   - `pull` gagne **2–0** sur le score composite (`+13,3 ± 4,4 pts`) et **+5 167 €** de cash moyen — mais au prix de **+11,5 % de tokens** et **+11,5 appels/run**.
   - **Prudence :** sur `seed 42`, l'écart est massif (`+11 101 €`), sur `seed 43` il est beaucoup plus modéré (`+1 120 €`). La dispersion (`σ = 22,98` sur `event_driven − push`) rappelle qu'à `n = 2`, l'effet exact reste incertain même si la direction est encourageante.

2. **`push` vs `pull` : un compromis net *coût / fiabilité*.**
   - Score composite quasi égal (`82,15` vs `81,40`, `1–1`).
   - **`push`** est nettement plus économe (**−41 725 tokens/run**, **−11,5 appels/run**) et plus simple à exploiter.
   - **`pull`** produit le meilleur `THO` moyen (**`1,24 %`**, et **`0,00 %` / `0/0` dissonance** sur `seed 43`).

3. **Le signal le plus stable de toute l'étude : la sous-consultation structurelle du `pull`.**
   - `4,86 %` sur s42, `4,23 %` sur s43 → **`4,55 %` global**.
   - **`COMPTABLE` et `VENDEUR` n'ont jamais interrogé le graphe une seule fois (`0 / 113` activations)**.
   - Ce n'est donc pas un accident de graine : sur ce modèle, les rôles commerciaux/comptables agissent avec **confiance non calibrée** tant que l'information ne leur est pas poussée.

4. **Suite recommandée**
   - Pour aller plus loin sans exploser le GPU : tester **`event_driven` vs `push` vs `pull`** sur un **scénario économiquement plus tendu** (cash initial plus bas ou aléa à `0.45`) pour forcer des arbitrages critiques et sortir du plafond `THO ≈ 0 %` observé sur `seed 43`.
