# Conclusions de la campagne pilote — 26 décembre 2026

Ce document synthétise, avec du recul et sans sur-interpréter la taille d'échantillon, les
conclusions tirées des expériences menées le 26 décembre 2026 sur **FAB-SIM** (`muse-glimmer-1.5:latest`,
Ollama, `think: false`, Oracle déterministe **Oraclator**).

> **Sources détaillées :**
> - [run-20261226-seed42-6modes.md](run-20261226-seed42-6modes.md) — les 6 modes sur `seed 42` (15 tours)
> - [run-20261226-ablation-rag-s42-s43.md](run-20261226-ablation-rag-s42-s43.md) — ablation Graph RAG appariée `seed 42` / `seed 43`

---

## 1. Ce qui est solide (signaux reproductibles)

### 1.1 Le `RAG pull` souffre d'une sous-consultation structurelle

Sur deux graines indépendantes, le taux d'appel spontané à l'outil documentaire reste scotché
autour de **4–5 %** :
- `seed 42` : `7 / 144` activations (**`4,86 %`**)
- `seed 43` : `6 / 142` activations (**`4,23 %`**)
- Cumul : `13 / 286` (**`4,55 %`**)

Surtout, la répartition par rôle est frappante : **`COMPTABLE` (`0 / 57`) et `VENDEUR` (`0 / 56`)
n'ont jamais interrogé le graphe une seule fois**. À cela s'ajoute un coût réel caché : les rappels
complets `rag_query` ont consommé **`31 202` tokens** contre **`2 111` tokens** d'extraits injectés
(**×14,8**).

**À retenir :** dans un système multi-agents en production, on ne peut pas compter sur un LLM pour
savoir *quand* il a besoin d'aller vérifier un fait. La métacognition spontanée est trop faible par défaut.

### 1.2 Un contrôleur LLM (`veto`) tend vers le *rubber-stamping*

Sur 3 runs cumulés (`10` tours LLM + `10` tours `fixed` + `15` tours `fixed`), la Comptable a
exécuté **`114` contrôles `veto_check`** (`35 + 27 + 52`) et posé **`0` veto**.
- Coût mesuré sur `seed 42` (15 tours) : **+58 % d'appels** (`142` vs `90`) et **+28,7 % de tokens**
  (`333 994` vs `259 495`) par rapport à `linear`.
- Résultat économique quasi identique (`11 754,80 €` vs `11 695,60 €`).

**À retenir :** placer un second LLM avec un rôle de validation devant un premier LLM ne crée pas
automatiquement un garde-fou fiable. Sans pression réelle ou règle déterministe dure, le modèle
contrôleur a tendance à tout approuver par complaisance.

### 1.3 Le `RAG push` adaptatif + déduplication `compact` est le meilleur compromis RAG

- Il bat `event_driven` nu en trésorerie sur **2 graines sur 2** (**+6 110,50 €** en moyenne :
  `+11 101 €` sur s42, `+1 120 €` sur s43).
- Surcoût très faible : **+2,85 % de tokens** (`497 486` vs `483 698`) et **0 appel LLM en plus**
  en moyenne.
- La déduplication `compact` réduit efficacement le volume d'extraits réinjectés (**−22,6 %** sur
  s42, **−17,3 %** sur s43).

---

## 2. Ce qui reste incertain (à ne pas sur-interpréter)

1. **L'ampleur du gain économique du RAG** varie fortement entre graines (`+11 101 €` sur s42 vs
   `+1 120 €` sur s43, `σ = 22,98` sur le delta de score `event_driven − push`). La direction est
   positive, la magnitude n'est pas stabilisée à `n = 2`.
2. **Le plafond de verre de la difficulté :** sur `seed 43`, les 3 modes DES terminent à **`0,00 %`
   de THO hors doublons**. Avec `25 000 €` de trésorerie initiale et `30 %` d'aléas, l'entreprise
   survit trop confortablement pour réellement différencier les modes de gouvernance sous crise.

---

## 3. Recommandation d'architecture

Pour concevoir un système multi-agents robuste inspiré de ces observations :

1. **Un moteur déterministe hors contexte** pour toutes les règles non négociables (plutôt qu'un
   agent LLM « contrôleur » susceptible de valider par complaisance).
2. **Du `push` contextuel ciblé et dédupliqué** (`adaptive_push + compact`) plutôt qu'un outil
   `pull` libre que certains rôles n'appelleront jamais.
3. **Un protocole `linear` en ligne de base obligatoire** : à **`277,39 €` de CA/appel** et **2× moins
   de tokens** que les boucles DES, toute gouvernance plus complexe doit prouver son surcoût.

---

## 4. Prochaine étape : le mode `stress_test`

Pour sortir du plafond de verre (`THO ≈ 0 %`, `0` veto, cash confortable) **sans toucher aux 6 modes
existants**, un nouveau mode **`stress_test`** est ajouté sur la base du meilleur compromis
(`event_driven_rag` push adaptatif + déduplication `compact`), avec :
- trésorerie initiale fortement réduite (**`8 000 €`** au lieu de `25 000 €`),
- probabilité d'aléa relevée (**`65 %`** minimum),
- commandes et pénalités durcies (échéances plus courtes, pénalités doublées),
- horizon recommandé de **15 tours**.
