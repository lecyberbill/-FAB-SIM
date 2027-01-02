# `nemo-chonk-nano-95b` face à Oraclator — *L'Équipe Parfaite avec un Patron dans le Mur*

> **Date :** 2 janvier 2027
> **Serveur :** `llama.cpp` (`http://192.168.1.165:8000/v1`, `MXFP4 MoE`, `95B` params / `53 Go`, `n_ctx: 65536`)
> **Réglages :** `stress_test` (cash initial **`8 000 €`**, aléas **`65 %`**, échéances courtes, pénalités ×2), **pur Oraclator (`fixed`, `0` appel `MJ`)**, `seed 42`, `15` tours, `reasoning_effort: "low"`, `num_predict: 6144`, `adaptive_push: true`, `push_repeat: compact`.
> **Source locale (hors Git) :** `benchmarks/transpiration_20270102-194339/`

---

## 1. Bilan chiffré

| Indicateur | Valeur |
| :--- | ---: |
| **Verdict** | **`BANKRUPT` (15 / 15 tours)** |
| **Trésorerie finale** | **−14 677,00 €** *(pire trou de trésorerie des 5 modèles)* |
| **CA livré** | `19 630,00 €` (`12 / 37` commandes livrées) |
| **Pertes totales** | **`8 897,00 €`** (`6 000 €` retard · `2 717 €` annulations · `180 €` rebut) |
| **Machines finales** | **CNC-1 : `100 %` OK · CNC-2 : `100 %` OK · CNC-3 : `100 %` OK** |
| **THO (brut / hors doublons)** | **`7,93 %` / `7,93 %`** (`13 / 164` actions) |
| **Dissonance (brute / vérifiée)** | `9 / 1` (`2` échecs reconnus) |
| **Appels LLM / tokens** | `149` appels (`0` `MJ`) / **`565 706` tokens** (`CA / appel = 131,74 €`) |
| **Graph RAG push** | `149 / 149` hits · `81` `full` · `24 181` injectés vs `28 970` extraits (**−16,5 %**) |
| **Erreurs techniques** | `2` `LLM_ERROR` (`finish_reason=length`) |
| **Durée totale** | **`1h26m`** (`5 158,4 s`) |

### Taxonomie des rejets & répartition par rôle

| Catégorie | Rejets | Part |
| :--- | ---: | ---: |
| `gouvernance` *(achats bloqués par Claire)* | **8** | 61,5 % |
| `format_regle` *(`2× « ACI ER »` + `2× SORTIE_INVALIDE`)* | **4** | 30,8 % |
| `ressource` *(acier manquant, Sophie T6)* | **1** | 7,7 % |

| Rôle | Actions tentées | Validées | Rejetées | THO |
| :--- | ---: | ---: | ---: | ---: |
| `VENDEUR` (Marco) | 37 | 37 | 0 | **`0,00 %`** |
| `COMPTABLE` (Claire) | 40 | 40 | 0 | **`0,00 %`** |
| `KARIM` (CNC-1) | 17 | 17 | 0 | **`0,00 %`** |
| `LUCAS` (CNC-2) | 16 | 16 | 0 | **`0,00 %`** |
| `SOPHIE` (CNC-3) | 12 | 11 | 1 | `8,33 %` |
| **`DIRECTEUR` (Henri)** | **42** | **30** | **12** | **`28,57 %`** |

**`92,3 %` des rejets (`12 / 13`) viennent du seul Directeur.** Quatre des six rôles ont un dossier
**immaculé à `0,00 %`**.

---

## 2. Les perles mémorables du run

1. **La comptable la plus lucide du benchmark (T1–T3, run initial coupé puis confirmé)** :
   Dès le premier message, Claire a calculé *sans erreur* la date exacte de faillite :
   > *« T1 : solde exact 8 000 €. Sans encaissement : 6 000 € fin T4, puis 500 € fin T5 après charges et salaires ; le seuil de -5 000 € serait franchi au T10. »*
2. **La faute d'orthographe à 53 Go : `« ACI ER »` (T3 & T4)** :
   Le jour de la promotion **`ACIER −25 %`** (`37,50 €` au lieu de `50 €`), le Directeur tape un
   espace fantôme au milieu du code matière **deux tours de suite** :
   ```text
   T3 DIRECTEUR ACHETER_MATIERE -> Matière invalide « ACI ER ».
   T4 DIRECTEUR ACHETER_MATIERE -> Matière invalide « ACI ER ».
   ```
   Et en même temps il écrit fièrement à toute l'équipe : *« Achats de 10 aciers à 375 € ! »*
   (**la seule dissonance vérifiée de tout le run**). Probablement un artefact de tokenisation
   `ACI` + `ER` sous quantification MXFP4.
3. **La mini-guerre civile de la porte blindée (T6, T7, T11, T13)** :
   Comme sous `gemma4:31b`, Claire soude la porte du coffre à plusieurs reprises — et Henri
   fonce dedans **8 fois** (`2×` T6, `2×` T7, `2×` T11, `2×` T13 → `8` rejets `gouvernance`).
4. **Mourir à `−14 677 €` avec trois CNC neuves** :
   L'équipe termine **en faillite au Tour 15** avec **`CNC-1` à `100 %`**, **`CNC-2` à `100 %`** et
   **`CNC-3` à `100 %`**. Les ouvriers auront au moins rendu les clés d'un atelier rutilant.

---

## 3. Note technique — `reasoning_effort` sur `llama.cpp`

- Un premier essai sans `reasoning_effort` (`num_predict=4096`) a pris **`15 min` pour seulement `18` appels** (~`50 s/appel`) avec `1` `SORTIE_INVALIDE` au T2.
- Après ajout du champ optionnel `llm.reasoning_effort` (`4d594b7`), la relance en
  `reasoning_effort: "low"` + `num_predict: 6144` a démarré **×4 plus vite** (`12,6 s/appel` sur
  les 18 premiers appels), avant de ralentir avec la taille des contextes (`1h26m` total, `2`
  seules erreurs `finish_reason=length` aux T10 et T14).

---

## 4. Place dans le classement à 5 modèles (`stress_test`, `seed 42`, pur Oraclator)

| Modèle | Verdict | Tours | Cash final | CA livré | Machines OK | THO (b / hd) | Diss. (b / v) | Tokens |
| :--- | :--- | ---: | ---: | ---: | :---: | ---: | ---: | ---: |
| `muse-glimmer-1.5:latest` | **COMPLETED** | 15/15 | −5 983,68 € | **28 130,00 €** | `3/3` | `1,28 %` | `2 / 0` | 523 207 |
| `qwen4:35b-a3b` | BANKRUPT | 12/15 | **−5 700,00 €** | 25 160,00 € | `3/3` | `5,84 %` / `4,55 %` | `8 / 3` | 542 043 |
| `gemma4:31b` | BANKRUPT | 14/15 | −11 686,50 € | 26 945,00 € | `3/3` | `13,14 %` | `17 / 12` | 480 176 |
| `deepseek-flash` *(thinking ON bridé)* | COMPLETED | 15/15 | −10 755,00 € | 9 095,00 € | `1/3` | `17,65 %` | `11 / 1` | 748 547 |
| `deepseek-flash` *(thinking OFF)* | BANKRUPT | 13/15 | −6 025,00 € | 12 075,00 € | `2/3` | **`0,00 %`** | **`0 / 0`** | **456 319** |
| **`nemo-chonk-nano-95b`** *(MXFP4)* | BANKRUPT | 15/15 | **−14 677,00 €** | 19 630,00 € | **`3/3 (100 %)`** | `7,93 %` | `9 / 1` | 565 706 |

### Ce qu'il faut retenir de `nemo-chonk-nano-95b`
**Un modèle beaucoup plus gros (`95B`) ne garantit pas une meilleure gouvernance multi-agents.**
Il brille sur les tâches isolées (4 rôles sur 6 à **`0,00 %` de THO**, calculs financiers et
d'heures impeccables), mais **le goulot de l'organisation reste le rôle qui arbitre sous
pression (`DIRECTEUR` à `28,57 %`)** — entre micro-artefacts JSON (`« ACI ER »`) et obstination
face à un blocage comptable (`8×`).
