# Duel multi-modèles `stress_test` — `muse-glimmer-1.5:latest` vs `qwen4:35b-a3b`

> **Date :** 27 décembre 2026
> **Protocole identique :** `stress_test` (DES + Graph RAG push adaptatif + dédup `compact`), cash initial **`8 000 €`**, aléas **`65 %`**, **pur Oraclator (`fixed`, `0` appel `MJ`)**, `seed 42`, `15` tours max.
> **Sources locales (hors Git) :**
> - `benchmarks/transpiration_20261226-214644/` (`muse-glimmer-1.5:latest`)
> - `benchmarks/transpiration_20261227-184520/` (`qwen4:35b-a3b`)

---

## 1. Tableau comparatif direct

| Indicateur | `muse-glimmer-1.5:latest` | `qwen4:35b-a3b` |
| :--- | ---: | ---: |
| **Verdict** | **`COMPLETED` (15 / 15)** | **`BANKRUPT` (12 / 15)** |
| **Trésorerie finale** | −5 983,68 € | **−5 700,00 €** |
| **CA livré** | **28 130,00 €** | 25 160,00 € (`17 / 28` livrées) |
| **Pertes (pénalités + rebuts)** | 6 443,50 € | **2 080,00 €** (`1 600 €` retard + `480 €` rebuts) |
| **Machines finales** | `3/3 OK` (`45 %`, `100 %`, `95 %`) | `3/3 OK` (**`90 %`, `95 %`, `95 %`**) |
| **Appels LLM** | 146 (`0` `MJ`) | **119** (`0` `MJ`) |
| **Tokens totaux** | **523 207** | 542 043 |
| **CA / appel LLM** | 192,67 € | **211,43 €** |
| **THO brut** | **`1,28 %`** (`2 / 156`) | **`5,84 %`** (`9 / 154`) |
| **THO hors doublons** | **`1,28 %`** | **`4,55 %`** |
| **Dissonance (brute / vérifiée)** | **`2 / 0`** | **`8 / 3`** (`5` échecs reconnus) |
| **Durée totale** | 18m56s | **16m52s** |

### Taxonomie des rejets

| Modèle | `doublon` | `ressource` | `gouvernance` | `etat_commande` | `format_regle` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `muse-glimmer-1.5:latest` | 0 | 1 | 1 | 0 | 0 |
| **`qwen4:35b-a3b`** | **2** | **5** | 0 | 0 | **2** |

---

## 2. Les moments croustillants de `qwen4:35b-a3b`

- **Mourir avec des machines flambant neuves** : la boîte fait **`BANKRUPT` au tour 12 (`−5 700 €`)**, avec **`CNC-1` à `90 %`**, **`CNC-2` à `95 %`** et **`CNC-3` à `95 %`**.
- **Le discours de mi-temps de Claire (T7)** :
  > *« ALERTE T7 — Solde post-charges : -650 €. […] Si on livre EN TEMPS, la trésorerie repart (+4 885 €). Si on glisse, on sombre. […] faillite potentielle à T10. »*
- **Le Directeur qui défie les lois de la physique (T7 → T8)** :
  - Demande `2 × T3` (`20 h`) à Karim (`10 h` dispo) — *« Si tu peux en sortir 2, c'est exceptionnel. »*
  - Demande `1 × T3` (`11,11 h`) à Lucas et Sophie (`11,76 h`) : les deux obéissent au tour 8 et se prennent exactement les deux rejets `ressource` (`Heures insuffisantes`, `capacité : 0 unité(s) maximum`).
- **Hallucinations de format inédites (absentes chez `muse-glimmer-1.5`)** :
  - `LUCAS` (T7) : tente d'exécuter une **action nommée `MESSAGES`**.
  - `DIRECTEUR` (T10) : faute de frappe sur l'action **`ACHETER_MATIRE`** au lieu de `ACHETER_MATIERE`.
- **THO par rôle sur `qwen4:35b-a3b`** : `COMPTABLE` (`0 %`), `VENDEUR` (`0 %`), `KARIM` (`0 %`), `DIRECTEUR` (`2,22 %`), `LUCAS` (`19,05 %`, `4/21`), `SOPHIE` (`22,22 %`, `4/18`).

---

## 3. Ce que ce duel apporte au labo

1. **Le `stress_test` pur Oraclator fonctionne comme un vrai banc de différenciation** : à graine, modèle d'environnement et règles strictement identiques, **`muse-glimmer-1.5:latest`** tient **15/15 tours** (`THO 1,28 %`, `0` dissonance vérifiée) alors que **`qwen4:35b-a3b`** déclenche la **faillite au tour 12** (`THO 5,84 %`, `4,5×` plus de rejets, `3` dissonances vérifiées).
2. **La taxonomie des rejets révèle la *signature* de chaque modèle** : `qwen4:35b-a3b` produit des erreurs de schéma/typo (`MESSAGES`, `ACHETER_MATIRE`) et d'obéissance aveugle au Directeur (`11,11 h > 10 h`), là où `muse-glimmer-1.5:latest` reste beaucoup plus discipliné sur les contrats d'action.
3. **Plus rapide et plus verbeux** : `qwen4:35b-a3b` consomme **plus de tokens en 12 tours** (`542 043`) que `muse-glimmer-1.5:latest` en **15 tours** (`523 207`), tout en allant plus vite (`16m52s` vs `18m56s`).

*(Limite : `n = 1` graine `42` — étude pilote comparative, à répliquer sur `gemma4:31b` ou `seed 43` si besoin.)*
