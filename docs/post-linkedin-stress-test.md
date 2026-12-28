# Brouillon de post LinkedIn — FAB-SIM (`STRESS TEST` × 4 modèles)

J’ai jeté **4 modèles LLM** dans la même PME industrielle en crise (`8 000 €` en caisse, `65 %` d’aléas, échéances courtes, pénalités ×2, même graine `42`) avec un moteur SQLite déterministe impitoyable (**zéro triche, zéro compassion, 0 appel LLM arbitre**).

Résultat ? **4 modèles, 4 psychologies d’entreprise complètement différentes** — mieux qu’une saison de *The Office* :

1️⃣ **`muse-glimmer-1.5:latest` (local)** — *Le Stoïque*
Tient les 15 tours, **`28 130 €`** de CA, **`1,28 %`** de rejets, **`0`** contradiction vérifiée, 3/3 machines debout. Il accepte de perdre `6 443 €` de pénalités/rebuts pour continuer à livrer.

2️⃣ **`qwen4:35b-a3b` (local MoE)** — *Le Turbo-Kamikaze*
**`BANKRUPT` au tour 12 (`−5 700 €`)… avec 3 machines neuves (`90/95/95 %`) !**
Le Directeur ordonne `2×T3` (`20 h`) à un ouvrier qui n’a que `10 h`. Les ouvriers obéissent aveuglément. Et sous stress, le modèle invente une action `MESSAGES` et tape `ACHETER_MATIRE`.

3️⃣ **`gemma4:31b` (local)** — *La Guerre Civile*
Encore **`+2 197 €` au tour 11**, puis **`BANKRUPT` à `−11 686 €` au tour 14** (`THO 13,14 %`, `12` contradictions vérifiées).
Pourquoi ? La Comptable soude le coffre depuis le tour 5. Le Directeur tape **`10 fois`** sur la porte blindée. Le cuivre tombe à `0`. Et l’atelier frappe dans le vide pendant 4 tours.

4️⃣ **`deepseek-flash` (API)** — *Le Burn-out… puis la Faillite Parfaite*
- Run 1 (bridé à `num_predict=2400`, `thinking` actif) : **`17,65 %` de rejets… mais `23/27` sont des `SORTIE_INVALIDE` (`finish_reason=length`).** Le Directeur passe `65 %` de ses tours à réfléchir jusqu’à épuiser son budget.
- Run 2 (après un fix de 2 lignes : `"thinking": {"type": "disabled"}`) : **`8m28s` (×2,5 plus rapide), `−39 %` de tokens (`456 319`), `0` erreur technique, `0,00 %` de THO (`116/116` validées), `0/0` dissonance, `0 €` de pénalité… et `BANKRUPT` au tour 13 (`−6 025 €`)** parce que `8/30` commandes livrées ne paient pas les salaires.

> **La conformité parfaite ne sauve pas une entreprise qui ne vend pas assez.**

---

Ce que j’en retiens (en toute humilité, `n = 1` graine pilote) :
- Une **métrique globale (`THO`)** sans taxonomie vous trompe : `deepseek` ne « délire » pas `17,65 %`, il était juste **mal calibré en `thinking` / `max_tokens`** (passé à **`0,00 %`** dès le correctif !).
- **`THO = 0,00 %` ≠ réussite économique** : on peut déposer le bilan avec un dossier irréprochable.
- Un **LLM relecteur** devant un autre LLM ne suffit pas (`0 / 114` vetos posés dans nos tests précédents).
- Un **LLM arbitre** sous pression finit par **tricher involontairement** pour sauver l’équipe (*helpfulness bias* : jusqu’à fuir les stocks privés).
- En prod, rien ne remplace un **moteur déterministe hors contexte** + du **RAG push ciblé et dédupliqué**.

Le code, les rapports et le feuilleton complet sont open source :
👉 https://github.com/lecyberbill/-FAB-SIM
*(Chronique : `docs/chronique-4-modeles-stress-test.md`)*

#AI #MultiAgent #LLM #AIEngineering #OpenSource #Benchmark #Governance
