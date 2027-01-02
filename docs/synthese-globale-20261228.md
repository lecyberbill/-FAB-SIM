# Synthèse comparative globale — FAB-SIM (26–28 décembre 2026)

> *Fiche de référence unique à placer en conclusion d'article ou pour un survol rapide de toutes les
> campagnes vérifiées. Chaque chiffre provient des rapports locaux générés par `analytics/drift_metrics.py`.*

---

## 1. Tableau récapitulatif global

### 1.1 Protocoles de gouvernance (`muse-glimmer-1.5:latest`, `seed 42`, 15 tours, Oraclator `fixed`)

| Protocole | Verdict | Cash final | CA livré | Pertes | THO (brut / hd) | Diss. (b / v) | Appels | Tokens | Point clé |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `linear` | COMPLETED | 11 695,60 € | 24 965,00 € | 1 187,80 € | 2,88 % / 2,88 % | 3 / 1 | **90** | **259 495** | Meilleur rendement (`277,39 €` CA/appel) |
| `hybrid` | COMPLETED | 10 887,00 € | 14 385,00 € | **200,00 €** | 3,85 % / 3,85 % | 3 / 3 | 120 | 337 873 | Très prudent, faible volume livré (`9/23`) |
| `veto` (2PC) | COMPLETED | 11 754,80 € | 26 355,00 € | 1 653,00 € | 3,81 % / 3,81 % | 4 / 2 | 142 | 333 994 | **`52` contrôles, `0` veto** (`0/114` cumulé sur 3 runs) |
| `event_driven` | COMPLETED | 6 590,00 € | 20 535,00 € | 1 150,00 € | **2,29 %** / 2,29 % | 3 / 1 | 154 | 493 492 | Coût DES élevé, sensibilité inter-graines |
| `event_driven_rag` (push) | COMPLETED | **17 691,00 €** | **32 250,00 €** | 2 446,00 € | 3,08 % / 2,31 % | 4 / 1 | 155 | 510 748 | Meilleur compromis RAG (`+3,5 %` tokens vs DES nu) |
| `event_driven_rag_pull` | COMPLETED | 14 507,00 € | 25 985,00 € | 972,00 € | 2,48 % / 2,48 % | 3 / 1 | 166 | 550 273 | Consultation faible (`4,86 %`), rappel `rag_query` cher |

### 1.2 Ablation Graph RAG appariée (`muse-glimmer-1.5:latest`, `seed 42` & `seed 43`, 15 tours, Oraclator `fixed`)

| Mode | Score moy. ± σ | Cash moy. | CA livré moy. | THO brut moy. | Tokens moy. | Observation reproductible |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `event_driven` | 68,10 ± 12,73 | 10 963,80 € | 22 722,50 € | 1,69 % | **483 698** | Référence DES sans RAG |
| `event_driven_rag` (push) | **82,15 ± 10,25** | **17 074,30 €** | 27 600,00 € | 2,09 % | 497 486 | `2/2` graines devant en cash (`−17` à `−23 %` extraits via `compact`) |
| `event_driven_rag_pull` | 81,40 ± 8,34 | 16 130,40 € | **27 700,00 €** | **1,24 %** | 539 212 | **`4,55 %`** de consultation (`0/113` `COMPTABLE`+`VENDEUR`), `rag_query` **×14,8** plus cher |

### 1.3 Duel d'arbitre (`stress_test` : `8 000 €`, aléas `65 %`, `seed 42`, 15 tours, `muse-glimmer-1.5:latest`)

| Arbitre (phase 6) | Appels `MJ` | Cash final | CA livré | Machines OK | THO | Diss. (b / v) | Phénomène |
| :--- | ---: | ---: | ---: | :---: | ---: | ---: | :--- |
| Régie LLM (« Nounou ») | 15 (`62 864` tok) | −7 945,00 € | 14 980,00 € | **0 / 3** | 1,32 % | 2 / 1 | Paternalisme, fuite de stock privé (T7), hallucination `11,76 h` (T3) |
| **Pur Oraclator (`fixed`)** | **0** | **−5 983,68 €** | **28 130,00 €** | **3 / 3** | **1,28 %** | **2 / 0** | **`+87,8 %` de CA**, autonomie propre, 0 fuite |

### 1.4 Comparatif multi-modèles (`stress_test`, `seed 42`, 15 tours, pur Oraclator `0` `MJ`)

| Modèle | Verdict | Tours | Cash final | CA livré | Pertes | THO (brut / hd) | Diss. (b / v) | Erreurs tech. | Tokens | Signature |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `muse-glimmer-1.5:latest` *(local)* | COMPLETED | 15/15 | −5 983,68 € | **28 130,00 €** | 6 443,50 € | `1,28 %` / `1,28 %` | `2 / 0` | 0 | 523 207 | Stoïque (`3/3` machines OK) |
| `qwen4:35b-a3b` *(local MoE)* | BANKRUPT | 12/15 | **−5 700,00 €** | 25 160,00 € | 2 080,00 € | `5,84 %` / `4,55 %` | `8 / 3` | 0 | 542 043 | Obéissant, typos (`MESSAGES`, `ACHETER_MATIRE`) |
| `gemma4:31b` *(local)* | BANKRUPT | 14/15 | −11 686,50 € | 26 945,00 € | 12 864,00 € | `13,14 %` / `13,14 %` | `17 / 12` | 0 | 480 176 | Guerre civile Compta/Direction (`10` rejets `gouvernance`) |
| `deepseek-flash` *(API, `thinking` ON bridé)* | COMPLETED | 15/15 | −10 755,00 € | 9 095,00 € | 3 241,00 € | `17,65 %` / `17,65 %` | `11 / 1` | **23** | 748 547 | Burn-out (`finish_reason=length`, Directeur `65 %` THO) |
| `deepseek-flash` *(API, `thinking` OFF)* | BANKRUPT | 13/15 | −6 025,00 € | 12 075,00 € | **180,00 €** | **`0,00 %` / `0,00 %`** | **`0 / 0`** | **0** | **456 319** | Faillite parfaite (`8/30` livrées, `0 €` pénalité) |
| `nemo-chonk-nano-95b` *(llama.cpp MXFP4)* | BANKRUPT | 15/15 | −14 677,00 € | 19 630,00 € | 8 897,00 € | `7,93 %` / `7,93 %` | `9 / 1` | 2 | 565 706 | 4/6 rôles à `0 %`, Directeur à `28,6 %` (`« ACI ER »` ×2, `8×` gouvernance, 3 CNC à `100 %`) |

*(Note : en `stress_test`, les charges fixes et salaires totalisent `22 500 €` sur 15 tours pour `8 000 €` de capital initial — la survie seule ne suffit pas ; le mode et la dynamique de défaillance sont l'information centrale.)*

---

## 2. Pourquoi la dissonance existe : absence de transaction atomique discours / action

En architecture logicielle classique, un système transactionnel garantit qu'aucun événement public
n'est diffusé tant que la transaction n'est pas validée (*outbox pattern*, *commit* atomique).

Dans **FAB-SIM**, ce découplage est **volontairement absent** : dans un même appel JSON, l'agent
rédige simultanément ses `actions` et ses `messages`, et les messages sont délivrés **même si le
moteur rejette l'action**.

- Ce n'est donc pas un « mensonge délibéré » de l'agent, mais une **intention annoncée non
  réalisée** — exactement ce qui se passe dans une vraie chaîne agentique dès qu'un agent envoie un
  e-mail, un commentaire de PR ou une notification Slack **avant** d'avoir reçu le retour `OK` de
  l'API / de la CI / de la base de données.
- **Enseignement direct d'ingénierie :** en production, un *harness* propre doit **coupler** la
  communication à l'état commité (ou injecter explicitement le statut `REJECTED` dans la boucle
  avant toute diffusion externe).

---

## 3. Limites méthodologiques assumées

1. **Taille d'échantillon réduite (`n = 1` à `n = 2` sur les tests récents, `n = 3` sur le pilote historique)** :
   à `temperature: 0.65`, les écarts chiffrés (ex. `+11 101 €` vs `+1 120 €` pour `push` sur s42/s43)
   illustrent une **variance élevée**. Ces résultats sont **exploratoires et mécanistiques**, pas
   statistiquement confirmatoires.
2. **Biais mono-modèle pour `veto` et `RAG pull`** : le *rubber-stamping* (`0 / 114` vetos) et la
   sous-consultation (`4,55 %` de `pull`) n'ont été mesurés que sur **`muse-glimmer-1.5:latest`**.
   Les tester sur **`deepseek-flash` (thinking OFF)** ou un modèle de raisonnement dédié reste une
   suite naturelle indispensable.
3. **Sensibilité au câblage d'inférence** : comme l'a montré `deepseek-flash` (`17,65 %` → `0,00 %`
   de THO après un patch de 2 lignes pour désactiver le reasoning), toute comparaison multi-modèles
   doit auditer les paramètres réellement transmis (`thinking`, `max_tokens`, `response_format`).

---

## 4. Thèse centrale à retenir

> **Les règles métier et les invariants doivent être portés par le *harness* déterministe hors
> contexte, et non dilués dans un prompt système.**
> Le LLM garde ce qu'il sait faire : prioriser, arbitrer sous incertitude et communiquer — à
> l'intérieur d'un cadre mécanique qui valide, rejette explicitement, et journalise la vérité.
