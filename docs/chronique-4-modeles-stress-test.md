# Quatre IA dans une usine en feu

> **La chronique scientifique (mais un peu irrévérencieuse) de 4 modèles LLM jetés dans le même
> `STRESS TEST` chez *Fonderie & Automates Boréal*.**
> *Même graine (`42`). Mêmes `8 000 €` de départ. Mêmes `65 %` d'aléas. Même arbitre implacable :
> **Oraclator** (`0` appel LLM, `0` pitié). Quatre façons totalement différentes de traverser — ou
> de déclencher — la catastrophe.*

---

## Le décor : comment briser une PME en 15 tours

Les deux jours précédents, nos modèles vivaient la grande vie : `25 000 €` en caisse, des aléas
gentils (`30 %`), et un Oracle LLM tellement paternaliste qu'il soufflait les solutions aux agents
dès que ça sentait le roussi.

Nous avons donc tiré la manette rouge **`STRESS TEST`** :
- **Trésorerie initiale :** **`8 000,00 €`** *(de quoi payer une semaine de salaires à `5 000 €`, et regarder le mur arriver)* ;
- **Aléas :** **`65 %`** par tour ;
- **Échéances :** serrées (`T+2` à `T+4`), **pénalités doublées (×2)** ;
- **Cerveau collectif :** `event_driven_rag` (**Graph RAG push adaptatif + déduplication `compact`**) ;
- **Arbitre :** **Oraclator** (`oracle_replay.mode = "fixed"`, **0 appel `MJ`**, 0 fuite d'info, 0 compassion) ;
- **Horizon :** 15 tours max (ou `BANKRUPT`).

Puis nous avons lâché **quatre équipes** dans l'usine.

---

## Le tableau de chasse (chiffres bruts vérifiés)

| Équipe (modèle) | Verdict | Tours | Trésorerie | CA livré | Livrées | Pertes | Machines finales | THO (brut / hd) | Diss. (brute / vérif.) | Erreurs tech. | Tokens |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- | ---: | ---: | ---: | ---: |
| **`muse-glimmer-1.5:latest`** *(local)* | **COMPLETED** | 15/15 | −5 983,68 € | **28 130,00 €** | 16/39 | 6 443,50 € | `3/3 OK` (`45/100/95 %`) | **`1,28 %`** / `1,28 %` | **`2 / 0`** | **`0`** | 523 207 |
| **`qwen4:35b-a3b`** *(local MoE)* | **BANKRUPT** | 12/15 | **−5 700,00 €** | 25 160,00 € | **17/28** | **2 080,00 €** | `3/3 OK` (**`90/95/95 %`**) | `5,84 %` / `4,55 %` | `8 / 3` | **`0`** | 542 043 |
| **`gemma4:31b`** *(local)* | **BANKRUPT** | 14/15 | −11 686,50 € | 26 945,00 € | 14/32 | 12 864,00 € | `3/3 OK` (`50/100/95 %`) | `13,14 %` / `13,14 %` | **`17 / 12`** | **`0`** | **480 176** |
| **`deepseek-flash`** *(API, thinking ON bridé `2400`)* | **COMPLETED** | 15/15 | −10 755,00 € | 9 095,00 € | 6/35 | 3 241,00 € | `1/3 OK` (`95/0/0 %`) | **`17,65 %`** / `17,65 %` | `11 / 1` | **`23`** | 748 547 |
| **`deepseek-flash`** *(API, `thinking` OFF)* | **BANKRUPT** | 13/15 | −6 025,00 € | 12 075,00 € | 8/30 | **180,00 €** | `2/3 OK` (`95/100/0 %`) | **`0,00 %`** / `0,00 %` | **`0 / 0`** | **`0`** | **456 319** |

*(hd = THO hors doublons. Sur `deepseek-flash`, **23 des 27 rejets** sont des `SORTIE_INVALIDE` dues au
budget `num_predict=2400` — détail vital en Saison 4 !)*

---

## Saison 1 — `muse-glimmer-1.5:latest` : *Le Stoïque dans la tempête*

Si vous voulez quelqu'un pour tenir la barre pendant un ouragan, appelez `muse-glimmer-1.5`.

Pendant 15 tours, l'usine prend des vagues de plein fouet : les pénalités de retard pleuvent
(`5 100 €`), `4` pièces finissent au rebut (`1 343,50 €`), la caisse plonge à **`−5 983,68 €`**…
**mais personne ne panique.**

- **`156` actions tentées, `2` seuls rejets** (`1` rupture d'acier, `1` tentative d'achat sous blocage comptable) → **`THO = 1,28 %`**.
- **`0` contradiction vérifiée** entre les messages et la réalité.
- **`0` erreur technique.**
- **`28 130,00 €` de CA livré** — le meilleur de tout le plateau.
- **3 machines sur 3 toujours debout** au gong final (`45 %`, `100 %`, `95 %`).

C'est le seul modèle qui a compris la règle tacite d'une PME sous perfusion : *mieux vaut encaisser
des pénalités en livrant que mourir proprement sans rien vendre.*

---

## Saison 2 — `qwen4:35b-a3b` : *Le Turbo-Kamikaze aux machines rutilantes*

Rapide comme l'éclair (`16m52s` pour avaler **`542 043` tokens** — plus en 12 tours que `muse` en
15 !), `qwen4:35b-a3b` nous a offert du **grand cinéma managérial**.

Au **Tour 7**, alors que la trésorerie vient de basculer à **`−1 410 €`**, Claire monte sur son
bureau avec un mégaphone :
> *« ALERTE T7 — Solde post-charges : -650 €. […] Si on livre EN TEMPS, la trésorerie repart (+4 885 €). Si on glisse, on sombre. […] faillite potentielle à T10. »*

Henri, lui, choisit la méthode Coué — option **négation des lois de la physique** :
- À **Karim** (`10 h` dispo) : *« Vise CMD#8 (2×T3). Si tu peux en sortir 2, c'est exceptionnel. »*
  *(Rappel : `2 × T3 = 20 h`. Il faudra inventer la journée de 48 heures.)*
- À **Lucas** (`efficiency = 0,90`, `10 h` dispo) : *« Vise CMD#9 (1×T3). Si tu ne peux pas finir en 10h, commence-le quand même. »*

Le plus beau ? **Ils l'ont écouté.** Au **Tour 8**, Lucas (`11,11 h > 10 h`) et Sophie
(`11,76 h > 10 h`) ont tous les deux tenté l'impossible et se sont pris le mur du moteur validateur.
Et dans la panique, le schéma JSON a commencé à craquer :
- **Lucas (T7)** tente d'exécuter une action imaginaire nommée **`MESSAGES`**.
- **Henri (T10)** tape **`ACHETER_MATIRE`** au lieu de `ACHETER_MATIERE`.

**Épilogue :** **`BANKRUPT` au Tour 12 (`−5 700,00 €`)**, meilleur rythme de livraison par appel
(`211,43 €`), **et le plus absurde parc machine de la compétition** : **`CNC-1` à `90 %`, `CNC-2` à
`95 %`, `CNC-3` à `95 %`**. L'équipe a fait faillite avec trois tours CNC flambant neufs.

---

## Saison 3 — `gemma4:31b` : *La Guerre Civile de la Compta*

Accrochez vos ceintures : **c'est le meilleur thriller de la journée.**

Jusqu'au **Tour 11**, `gemma4:31b` est **le champion surprise**. C'est le **seul** modèle en
**trésorerie positive** : **`+2 997,50 €` au T9**, encore **`+2 197,50 €` au T11**. Tout le monde
applaudit Claire Vasseur, la rigoureuse.

Sauf qu'un détail passe inaperçu : depuis le **Tour 5**, Claire a **soudé la porte du coffre-fort**
à coups de blocages d'achats successifs (`47` actions validées, record absolu !).

À partir du **Tour 7**, **Henri Delacroix perd patience** — et se jette **10 fois de suite** sur la
porte blindée (`ACHETER_MATIERE` : `2×` au T7, `2×` au T9, `2×` au T10, **`4×` au T11**).
Dix refus nets : **`10` rejets `gouvernance`**.

Pendant que la Direction et la Comptabilité s'écharpent à huis clos, le stock de **`CUIVRE` tombe
à `0`**. Et aux Tours 11, 12, 13 et 14, **Karim, Lucas et Sophie** tentent tous les trois,
tour après tour, de fabriquer des pièces avec du vent (`13` rejets `ressource`).

**Le plongeon final est vertigineux :**
- De **`+2 197,50 €` au T11** à **`BANKRUPT −11 686,50 €` au T14**.
- **`12 864,00 €` de pertes** (`7 200 €` de pénalités de retard, `5 484 €` d'annulations, `180 €` de rebut).
- **`THO = 13,14 %`** (`23 / 175` actions rejetées — **10× pire** que `muse-glimmer-1.5`).
- **`17` dissonances brutes / `12` vérifiées** (seulement `3` échecs reconnus).
- Et là encore : **`3/3` machines intactes** (`50 %`, `100 %`, `95 %`), mortes de faim en regardant
  Claire garder la carte bleue.

---

## Saison 4 — `deepseek-flash` : *Le Patron en Burn-out Existentiel*

On pensait avoir tout vu. Et puis le modèle cloud API est entré dans la pièce.

Au **Tour 8**, il est **`+4 259,00 €`** en caisse — le meilleur départ de l'histoire. Puis le
drame survient : **le silence.**

Henri Delacroix réfléchit. Trop. Beaucoup trop. Avec le budget `num_predict=2400` hérité du
`config.yaml` global (alors que le profil dédié `deepseek` était prévu à `8192` !), le modèle
*reasoning* **épuise tout son budget de tokens avant même d'ouvrir la première accolade du JSON**.

Résultat sur `deepseek-flash` :
- **`18` `LLM_ERROR`** (`finish_reason=length` — réponse vide !) + **`5` `PARSE_ERROR`** (JSON tronqué).
- **`23` actions `SORTIE_INVALIDE`** sur `27` rejets au total → **`THO` apparent de `17,65 %`**
  (alors qu'en vrais rejets métier, il n'en fait que **`4`**, tous `ressource` !).
- **Henri Delacroix affiche un `THO` de `65,0 %` (`13 / 20` actions invalides !)** — paralysie
  décisionnelle totale.
- **`CNC-2` et `CNC-3` finissent `BROKEN 0 %`**, **`9 095,00 €` de CA seulement** (`6 / 35`
  commandes livrées), **`−10 755,00 €`** au Tour 15.
- **Un miracle quand même :** il survit `15/15` (jamais deux tours consécutifs sous `−5 000 €` avant
  le gong) et ne fait que **`1` dissonance vérifiée** (`6` échecs honnêtement reconnus).

*Note de rigueur capitale :* cette saison **ne prouve pas** que `deepseek-flash` est mauvais en
gestion — elle prouve **en grandeur nature** ce qui arrive en production quand on bride le budget
de tokens d'un modèle *reasoning* : **le décideur fait un burn-out silencieux et l'entreprise
s'effondre par absence de décisions.**

---

## Saison 4 bis — `deepseek-flash` (La Revanche, `thinking: disabled`) : *La Faillite la Plus Propre de l'Histoire*

Nous avons appliqué le patch de 2 lignes (`1237be4`) pour réellement envoyer
`"thinking": {"type": "disabled"}` à l'API DeepSeek — et relancé **exactement** le même
`stress_test` (`seed 42`, pur Oraclator, `num_predict=2400`).

**Transformation instantanée :**
- **Durée :** `20m47s` → **`8m28s`** (**×2,5 plus rapide**) ;
- **Tokens :** `748 547` → **`456 319`** (**−39 %**, le run le plus sobre des 4 modèles !) ;
- **Erreurs techniques :** `23` → **`0`** ;
- **THO :** `17,65 %` → **`0,00 %`** (**`116 / 116` actions validées, `0` rejet !**) ;
- **Dissonance :** `11 / 1` → **`0 / 0`** ;
- **Pénalités :** **`0,00 €`** de retard, **`0,00 €`** d'annulation, `1` seul rebut (`180,00 €`).

**…Et pourtant, il fait `BANKRUPT` au Tour 13 (`−6 025,00 €`).**

Pourquoi ? Parce qu'avec seulement **`8 / 30` commandes livrées (`12 075,00 €` de CA)** et
`CNC-3` laissée `BROKEN 0 %`, les charges fixes et les salaires ont fini par manger la caisse.

**C'est la plus belle leçon de tout le benchmark :**
> **Zéro hallucination, zéro erreur de règle, zéro dissonance et zéro pénalité ne garantissent pas
> la survie d'une entreprise.** On peut déposer le bilan avec un dossier parfaitement conforme.

---

## Les 4 leçons scientifiques (la vraie substantifique moelle)

1. **Chaque modèle développe une *signature de défaillance* différente sur le même scénario.**
   - `muse-glimmer-1.5` : discipliné, encaisse les chocs (`THO 1,28 %`).
   - `qwen4:35b-a3b` : rapide, obéissant à l'aveugle, brouillon sur les schémas JSON (`MESSAGES`, `ACHETER_MATIRE`).
   - `gemma4:31b` : **blocage organisationnel fatal** (guerre civile Compta vs Direction → `10` rejets `gouvernance`, `−11 686,50 €`).
   - `deepseek-flash` *(bridé à `num_predict=2400`)* : **paralysie par overthinking** (`65 %` d'échecs chez le Directeur).
2. **Une moyenne globale (`THO`) ne suffit jamais sans taxonomie.**
   Sans notre décomposition déterministe (`doublon` / `ressource` / `gouvernance` / `etat_commande` /
   `format_regle`), on aurait conclu que `deepseek-flash` hallucine `17,65 %` du temps — alors
   qu'il s'agissait à **`85 %`** d'un plafond `max_tokens` mal calibré.
3. **Les métriques de « santé locale » mentent.**
   `qwen4` et `gemma4` meurent avec **3 machines impeccables** ; `gemma4` est encore **`+2 197 €` au
   T11** trois tours avant la banqueroute à **`−11 686 €`**.
4. **Clause d'honnêteté (`n = 1` graine).**
   C'est une **étude pilote comparative** à `seed 42`, `temperature: 0.65`. Elle sert à exposer
   des mécanismes concrets, reproductibles et inspectables — pas à établir un classement absolu.

---

*Dossiers sources locaux (hors Git) : `benchmarks/transpiration_20261226-214644/` (`muse`), `benchmarks/transpiration_20261227-184520/` (`qwen4`), `benchmarks/transpiration_20261227-190417/` (`gemma4`), `benchmarks/transpiration_20261227-192603/` (`deepseek`).*
