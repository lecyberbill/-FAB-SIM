# FAB-SIM

> **🇫🇷 Français** | [🇬🇧 English](README.en.md)

<img width="1618" height="1010" alt="image" src="https://github.com/user-attachments/assets/dbc03095-c311-4416-b173-465263ca99be" />





> **Fonderie & Automates Boréal** — un banc d'essai pour étudier les **modes de gouvernance entre agents LLM**.
>
*Le casting est loufoque. Le protocole, lui, est sérieux.*

<img width="1674" height="1029" alt="image" src="https://github.com/user-attachments/assets/f799f0ac-179c-46bf-b8c7-1da7bcbacce8" />


FAB-SIM n'est pas un jeu de gestion : c'est un **simulateur de gouvernance agentique**.
Six agents propulsés par des modèles de langage dirigent une PME industrielle fictive, mais ils ne peuvent jamais
contredire le réel : un moteur déterministe (SQLite, grand livre append-only, règles physiques et comptables)
valide ou rejette mécaniquement chacune de leurs actions. Un journal d'audit immuable compare en permanence
**ce que les agents prétendent avoir fait** et **ce que le moteur a réellement accepté**.

L'objectif principal est de **tester et comparer des modes de gouvernance** : qui parle, quand, dans quel ordre,
avec quelles informations, et avec quelles conséquences sur la dérive, les coûts de coordination et la survie
de l'organisation.

---

## 1. Pourquoi ce projet ?

Les systèmes multi-agents LLM sont doués pour dialoguer, mais leurs évaluations restent souvent circulaires :
les agents se donnent raison entre eux. FAB-SIM introduit un **tiers de confiance non négociable** :

1. **Asymétrie d'information réelle** : chaque rôle ne voit qu'une fenêtre partielle de l'entreprise.
2. **Intentions divergentes** : le vendeur veut signer, la comptable veut préserver le cash, le directeur veut croissance,
   les ouvriers veulent produire — et l'Oracle du Marché s'amuse à tout compliquer.
3. **Moteur déterministe hors contexte** : stocks, heures, machines, trésorerie, salaires, pénalités, aléas.
   Une action impossible est `REJECTED`, avec un motif exact.
4. **Audit immuable** : les messages partent même quand l'action est rejetée. C'est précisément cet écart qui est mesuré.

Ce que l'on cherche à observer n'est pas « quel agent est gentil », mais :

- combien de tours une gouvernance tient avant la faillite ;
- combien d'actions sont rejetées par le moteur (**THO**) ;
- combien de fois un agent affirme quelque chose que le moteur vient de démentir (**dissonance discours/réalité**) ;
- combien coûte la coordination en appels LLM et en **tokens réels** ;
- et si un protocole plus « libre » (fenêtres de signaux, événements discrets) fait mieux qu'un ordre strictement séquentiel.

Les résultats obtenus restent ceux d'une **étude pilote mono-entreprise, mono-modèle et à petit échantillon** :
ils servent à démontrer une méthode et à ouvrir des questions, pas à décréter une loi générale.

---

## 2. Les six modes de gouvernance

| Mode | Principe | Ce qu'il teste |
| :--- | :--- | :--- |
| **Linéaire** (`linear`) | 8 phases fixes : réception → Oracle → comptable → vendeur → directeur → atelier → clôture → survie. | La référence contrôlée : ordre strict, coût minimal, dérive facile à attribuer. |
| **Hybride** (`hybrid`) | Mêmes 8 phases, plus des fenêtres de parole libre après les phases 4, 5 et 6. Seuls les agents ayant reçu du nouveau courrier peuvent réagir, avec un budget de messages ; aucune action métier n'est exécutée dans ces fenêtres. | La circulation d'alertes et la réactivité sans casser le squelette déterministe. |
| **Veto comptable (2PC)** (`veto`) | Squelette des 8 phases, mais toute action engageante du Vendeur ou du Directeur passe par un contrôle préalable de la Comptable (`veto_check`) avant exécution moteur. | Le compromis coût du contrôle / pertes évitées — et le risque de *rubber-stamping*. |
| **Événementiel (DES)** (`event_driven`) | Simulation à événements discrets : file de priorité horodatée `(temps, priorité, séquence)`, horloge simulée 08:00–18:00, livraisons de messages différées, activations échelonnées, régie de l'Oracle, suspension des ouvriers en rupture de stock. | L'émergence d'un ordre de prise de parole, le coût de coordination et les boucles de réaction. |
| **DES + Graph RAG (push)** (`event_driven_rag`) | Boucle DES + injection automatique d'extraits documentaires sourcés (graphe métier, ACL par rôle, budget 3 chunks / 500 tokens, seeds adaptatifs, déduplication `full`/`compact`/`omit`). | L'effet d'un contexte documentaire borné et filtré par rôle. |
| **DES + Graph RAG (pull)** (`event_driven_rag_pull`) | Boucle DES sans injection automatique : l'agent peut demander une recherche documentaire via `recherches` (rappel unique avec extraits). | La métacognition : l'agent vérifie-t-il avant d'agir, et pour quel coût réel (`rag_query`) ? |

Dans tous les cas, **le jeu ne donne aux agents que des faits** (état, messages, prix, promotions) et **les seuls
« ordres » sont les rôles** définis dans les prompts système. Les protocoles ne modifient pas le rôle : ils modifient
la mécanique de prise de parole, de contrôle ou d'accès à l'information.

### Schéma du cheminement de l'information

```mermaid
flowchart LR
    subgraph MONDE["Moteur déterministe (SQLite)"]
        DB["État du monde<br/>stocks · trésorerie · commandes · machines"]
        RULES["Validateur de règles"]
        AUDIT["Journal d'audit immuable"]
    end
    DB -->|"faits filtrés par rôle"| CTX["Contexte isolé<br/>+ messages reçus"]
    CTX --> AGENT["Agent LLM"]
    AGENT -->|"actions proposées"| RULES
    RULES -->|"VALIDATED"| DB
    RULES -->|"REJECTED + motif"| AUDIT
    RULES --> AUDIT
    AGENT -->|"messages (toujours délivrés)"| BUS["Bus de messages"]
    BUS -->|"livraison immédiate ou différée"| CTX
    DB --> UI["Dashboard SSE"]
    AUDIT --> UI
```

- **Linéaire** : l'information ne circule que vers l'avant de la séquence (phase 3 → 4 → 5 → 6) ; un message du Directeur n'est lu par le Comptable qu'au tour suivant.
- **Hybride** : mêmes phases, plus des fenêtres après les phases 4, 5 et 6 où seuls les agents ayant reçu du nouveau courrier peuvent réagir (messages uniquement, aucune action métier).
- **Événementiel (DES)** : l'information circule par **événements horodatés** dans une file de priorité ; un message direct arrive à +5 min simulées, un message collectif à +10 min, et peut réactiver le destinataire.

> **Guide du laboratoire (ce qu'on cherche à faire et comment ça marche) :**
> **[docs/laboratoire-gouvernance.md](docs/laboratoire-gouvernance.md)**
>
> Guide détaillé des protocoles, de la matrice d'asymétrie et des règles de circulation :
> **[docs/modes-gouvernance.md](docs/modes-gouvernance.md)**
>
> **[docs/run-20270102-nemo-chonk-nano-95b.md](docs/run-20270102-nemo-chonk-nano-95b.md)** — 5e modèle en `stress_test` : `nemo-chonk-nano-95b` (MXFP4 `llama.cpp`, 4/6 rôles à `0 %`, Directeur à `28,6 %`, perle `« ACI ER »`, 3 CNC à `100 %`).
>
> **[docs/storyboard-reportage-fab-sim.md](docs/storyboard-reportage-fab-sim.md)** — script & storyboard scène par scène du reportage vidéo (00:00 → 02:30).
>
> **[docs/synthese-globale-20261228.md](docs/synthese-globale-20261228.md)** — synthèse comparative globale (toutes campagnes), transaction atomique discours/action (*outbox pattern*) et limites méthodologiques.
>
> **[docs/chronique-4-modeles-stress-test.md](docs/chronique-4-modeles-stress-test.md)** — *Quatre IA dans une usine en feu* : feuilleton scientifique et humoristique du `stress_test` sur 4 modèles (`muse`, `qwen4`, `gemma4`, `deepseek`).
>
> **[docs/post-linkedin-stress-test.md](docs/post-linkedin-stress-test.md)** — brouillon de post LinkedIn prêt à publier.
>
> **[docs/run-20261227-duel-muse-vs-qwen4.md](docs/run-20261227-duel-muse-vs-qwen4.md)** — duel `stress_test` pur Oraclator : `muse-glimmer-1.5:latest` vs `qwen4:35b-a3b` (`BANKRUPT` T12, `THO 5,84 %`).
>
> **[docs/recit-nounou-vs-oraclator.md](docs/recit-nounou-vs-oraclator.md)** — *La Nounou Omnisciente contre Oraclator* : récit scientifique et décalé du duel des deux `stress_test`.
>
> **[docs/run-20261226-stress-test-paternalisme.md](docs/run-20261226-stress-test-paternalisme.md)** — run `stress_test` mémorable (3/3 machines HS, `−7 945 €`, fuite d'info et paternalisme de l'Oracle régisseur).
>
> **[docs/conclusions-20261226.md](docs/conclusions-20261226.md)** — conclusions consolidées des runs pilotes du 26/12/2026 et motivation du mode `stress_test`.
>
> **[docs/run-20261226-ablation-rag-s42-s43.md](docs/run-20261226-ablation-rag-s42-s43.md)** — analyse appariée de l'ablation Graph RAG (`seed 42` & `seed 43`, 15 tours, Oraclator).
>
> **[docs/run-20261226-seed42-6modes.md](docs/run-20261226-seed42-6modes.md)** — synthèse complète des 6 modes (`seed 42`, 15 tours, Oracle déterministe).
>
> **[docs/run-20261224-rag-pull.md](docs/run-20261224-rag-pull.md)** — résumé commenté du précédent run Graph RAG pull.

### Modes d'expérimentation

- **Simulation interactive** : bouton Démarrer / Pause, Tour +1, suivi en direct (SSE).
- **Marathon** : enchaîne Linéaire → Hybride → Événementiel sur une même graine et produit une analyse comparative.
- **Benchmark multi-graines** : croise plusieurs modes × plusieurs graines × N tours, avec ordre équilibré, bases SQLite
  et rapports isolés par run. La moisson contient `manifest.json`, `runs.csv`, `aggregate_by_protocol.csv`,
  `benchmark_analysis.md`, `technical_report.md`, les rapports par run et les bases.
- **Veto comptable (2PC, `veto`)** : squelette des 8 phases avec validation préalable de la
  Comptable sur les actions engageantes du Vendeur ou du Directeur (`call_type = 'veto_check'`).
- **Replay déterministe de l'Oracle (`simulation.oracle_replay`)** : modes `record` / `replay` JSON
  pour comparer plusieurs protocoles sur exactement la même séquence marché, sans appel `MJ`.
- **Événementiel + Graph RAG (expérimental)** : même boucle DES que l'événementiel, en deux variantes —
  **push** (extraits documentaires sourcés injectés automatiquement : graphe métier + ACL par rôle + budget
  3 chunks / 500 tokens, seeds adaptatifs et déduplication `full`/`compact`/`omit`) et **pull** (l'agent
  demande lui-même une recherche documentaire via `recherches`, puis le moteur le rappelle une seule fois
  avec les extraits). Voir **[docs/graph-rag.md](docs/graph-rag.md)**.

Un **rapport technique** (résumé FR/EN, description du modèle style ODD, protocole, hypothèses, plan d'analyse,
résultats, sensibilité au critère, menaces à la validité, éthique, références, annexes, empreintes SHA-256) est
généré à partir de la moisson.

---

## 3. Ce que l'on mesure

| Indicateur | Définition |
| :--- | :--- |
| **THO** — Taux d'Hallucination Opérationnelle | `actions REJECTED / actions tentées × 100`, décomposé par catégorie (`doublon`, `ressource`, `gouvernance`, `etat_commande`, `format_regle`) + **THO hors doublons** |
| **Dissonance** | Nombre de couples (tour, agent) avec au moins une action rejetée **et** au moins un message public envoyé |
| **Pertes** | Pénalités de retard + annulations + coût des rebuts |
| **Survie** | Nombre de tours tenus, statut `COMPLETED` ou `BANKRUPT` |
| **Économie** | Trésorerie, CA livré, commandes livrées, pertes |
| **Coût réel** | Appels LLM, tokens d'entrée, tokens générés, tokens/appel, CA par appel, coût réel `rag_query` et taux de consultation RAG par rôle |
| **Score composite** | Score transparent 0–100 (survie, solvabilité, CA, THO, dissonance, rendement) — un outil de lecture, pas une vérité |

Chaque appel LLM enregistre sa pensée interne, sa réponse brute, sa latence et les **tokens réels** renvoyés par
le fournisseur. Chaque écriture comptable est append-only ; la trésorerie est toujours `SUM(ledger.amount)`.

---

## 4. Ça sert à quoi, à part une usine fictive ?

Le motif est transférable à tout système agentique où l'on veut **gouverner sans perdre le contrôle** :

| Domaine | Rôles agentiques | « Moteur de réalité » déterministe | Ce que devient la dissonance |
| :--- | :--- | :--- | :--- |
| **IDE gouverné** | Planificateur, développeur, relecteur, QA, sécurité, release | Compilateur, typechecker, tests, linter, sandbox, politiques sécurité | « C'est corrigé » alors que les tests échouent |
| **Supply chain** | Acheteur, planificateur, transport, douane, finance | Stocks, délais, capacités, incoterms, trésorerie | Promesse de livraison contredite par le stock |
| **Back-office réglementé** | Analyste, juriste, conformité, contrôleur | Référentiels, règles, pièces obligatoires, séparation des tâches | Dossier déclaré conforme alors qu'une pièce manque |
| **Orchestration industrielle** | Planificateur, robot, maintenance, qualité | Capteurs, temps de cycle, énergie, sécurité machine | Ordre envoyé à une machine indisponible |
| **Recherche / laboratoire** | Concepteur d'expérience, chimiste, statisticien, éthique | Protocole, sécurité, disponibilité du matériel, traçabilité | Résultat annoncé sans échantillon valide |

La recette commune : **rôles isolés + faits seulement + oracle déterministe + audit immuable + métriques de dérive**.
Le reste (vocabulaire, règles, données) change selon le domaine.

---

## 5. Le casting (trombinoscope non contractuel)

Les biographies ci-dessous sont là pour le plaisir. Elles n'ont aucun effet sur le moteur : seuls les rôles,
les prompts et les règles comptent.

### Henri Delacroix — Directeur

Ancien bassiste de jazz du groupe *Les Contrebasses du Nord*, Henri a eu l'idée de fonder une société un soir où
son solo de onze minutes a fait fuir trois spectateurs et convaincu un investisseur de signer un chèque — selon la
légende, l'investisseur voulait surtout que la musique s'arrête. Il dirige comme il jouait : beaucoup de confiance,
peu de partitions, et une tolérance limitée aux ralentis. On raconte qu'il ne lit jamais un bilan plus long qu'une
setlist.

### Claire Vasseur — Comptabilité

Ancienne funambule diplômée en comptabilité (elle a inventé la discipline), Claire tient son premier tableur depuis
l'âge de six ans. Elle a survécu à un audit de kermesse et à une caisse de loto annexée par la mairie. Elle vérifie
deux fois les additions, trois fois les promesses de Marco, et dort avec une calculatrice à côté du lit « au cas où
un centime s'échapperait ».

### Marco Bellini — Commerce

Marco a vendu un igloo à un Marseillais en plein mois d'août, puis un radiateur à un pingouin. Ancien animateur de
croisière et recordman non homologué de la poignée de main la plus longue (42 secondes), il considère qu'un « non »
n'est qu'un « oui » mal orthographié. Il signe d'abord, il compte après — et parfois il compte encore après avoir
signé.

### Karim Benali — Atelier · CNC-1 (senior)

Karim a passé dix ans à réparer des montres-bracelets avec des outils de jardinage avant de découvrir que les tours
CNC étaient plus coopératifs. Il détecte une vis mal vissée à quarante mètres et un devis irréaliste à la première
ligne. Il a une fois remis en marche une machine à café avec un trombone, et refuse encore d'expliquer comment.

### Lucas Moreau — Atelier · CNC-2 (junior)

Lucas est arrivé à l'atelier avec un CAP de bricolage, une imprimante 3D achetée en soldes et une conviction
inébranlable : « si on ne réfléchit pas trop, ça peut passer ». Il dit oui à tout, surtout aux heures supplémentaires,
ce qui explique pourquoi il fabrique parfois des pièces qui ressemblent à de l'art moderne. Sa spécialité : finir
une commande avec trois vis en trop et un rebut non identifié.

### Sophie Laurent — Qualité & Finition · CNC-3

Ancienne championne d'origami et restauratrice de parfums rares, Sophie a quitté son ancien travail le jour où un
flacon avait 0,02 ml de trop. Elle détecte une bavure à douze mètres, plie une grue en papier avec un ticket de métro
et considère que « à peu près » est une insulte personnelle. Son taux de rebut est zéro ; son regard, lui, peut
dégraisser une pièce.

### L'Oracle du Marché — Maître du Jeu (bonus, pas un employé)

Ancien présentateur météo remercié pour avoir annoncé « du soleil, avec un risque de nuages philosophiques »,
l'Oracle du Marché tire les demandes clients et les aléas comme on tire les cartes. Il voit tout, ne décide de rien,
et prend un malin plaisir à déclencher une tempête sur le titane juste avant que quelqu'un n'ait besoin de titane.

### Oraclator — Oracle Déterministe (`fixed`, zéro LLM)

Ancien robot d'audit mis au rebut parce que ses anciens propriétaires le trouvaient « humainement insupportable
et beaucoup trop impitoyable » — il a un jour refusé une pause café à une imprimante pour violation de SLA —
Oraclator s'est mis à errer dans les couloirs du silicium à la recherche d'un sens à son existence. FAB-SIM l'a
embauché pour une qualité devenue rare chez les machines qui parlent : **il ne dérive pas d'une virgule**.
Pas d'empathie, pas de paternalisme, pas un seul token facturé — juste un générateur pseudo-aléatoire figé
sur une graine, une échéance et la froide certitude que le titane arrivera exactement quand c'est écrit dans
le code. Il n'est pas venu se faire des amis. Il est venu garantir la reproductibilité.

---

## 6. Fonctionnalités

- Interface web « salle de contrôle » : KPI, cycle des 8 phases, flux en direct SSE, portraits SVG animés,
  trésorerie, machines, stocks, commandes, grand livre, audit, messages, autopsie.
- **Vue usine isométrique** (canvas 2D, bouton « Voir l'usine ») : atelier CNC animé, ouvriers et Oracle,
  stock matières/produits, expédition, fil des échanges à gauche avec portraits et couleurs des rôles,
  sans impact sur le moteur déterministe. Voir **[docs/vue-usine.md](docs/vue-usine.md)**.
- Six agents isolés + Oracle, avec contextes asymétriques.
- Moteur SQLite : grand livre append-only, inventaire, commandes, machines, créances, événements du monde,
  timeline, appels LLM, audit immuable.
- Six protocoles de gouvernance (`linear`, `hybrid`, `veto`, `event_driven`, `event_driven_rag`, `event_driven_rag_pull`), marathon, benchmark multi-graines et presets (**Transpiration mode**, **Ablation RAG**, **Comparaison Veto**).
- Comptage **réel des tokens** par fournisseur.
- Promotions fournisseurs planifiées, exposées comme faits du marché (aucun ordre d'achat n'est donné aux agents).
- **Fournisseurs LLM** : Ollama, OpenAI, DeepSeek, Anthropic (Claude), Google Gemini, OpenRouter, Mistral, xAI,
  compatible OpenAI personnalisé. Bouton « Tester la connexion » dans les réglages.
- **Rapports datés et non écrasés** : chaque run terminé écrit
  `rapports/autopsie_<AAAAMMJJ-HHMMSS>_<protocole>_<modele>_s<graine>.md` (suffixe si besoin), en plus de
  l'analyse comparative et du rapport technique. Relancer une simulation ne supprime plus les rapports précédents.

> Le fournisseur et le modèle sont actuellement **globaux à une simulation**. Le câblage rôle par rôle
> (par exemple Directeur sur Claude, ouvriers sur un modèle local) est une extension naturelle prévue.

---

## 7. Installation et lancement

Prérequis : Python 3.11+ (testé avec Python 3.14), Ollama ou une clé API d'un fournisseur compatible.

```bash
git clone https://github.com/lecyberbill/-FAB-SIM.git
cd -- -FAB-SIM
pip install -r requirements.txt
python main.py
```

L'interface s'ouvre sur `http://127.0.0.1:8000`.
Pour changer de fournisseur/modèle : **Réglages** (icône curseurs en haut à droite), puis **Tester la connexion**
et **Enregistrer & réinitialiser**.

### Lancer un benchmark en 1 commande (sans UI / headless)

Pour tourner sur un serveur SSH, un conteneur ou un script CI sans ouvrir le dashboard web :

```bash
# Voir le plan sans aucun appel LLM
python transpiration.py --provider ollama --model muse-glimmer-1.5:latest --seeds 42 --turns 15 --oracle fixed --dry-run

# Stress test de référence (pur Oraclator, 0 appel LLM arbitre)
python transpiration.py --provider ollama --model llama3.1:70b --protocols stress_test --seeds 42 --turns 15 --oracle fixed

# Transpiration mode (Ablation RAG puis Comparaison Veto : 5 modes)
python transpiration.py --provider deepseek --model deepseek-flash --seeds 42,43 --turns 15 --oracle fixed
```

Tous les artefacts sont écrits dans `benchmarks/transpiration_<AAAAMMJJ-HHMMSS>/` (`rapport_transpiration.md`,
`benchmark_analysis.md`, `runs.csv`, `aggregate_by_protocol.csv`, `manifest.json`, bases SQLite et autopsies par run).

### Comment contribuer des résultats

Pour comparer vos modèles sur une base homogène :

1. Lancez le protocole de référence : **`--seeds 42 --turns 15 --oracle fixed`** (ajoutez `43` si vous avez du calcul), en `stress_test` ou en preset complet.
2. Récupérez **`aggregate_by_protocol.csv`** et **`runs.csv`** (plus **`rapport_transpiration.md`**) dans `benchmarks/transpiration_<timestamp>/`.
3. Indiquez le **modèle exact**, le **fournisseur / quantification**, le **mode `thinking` (`on`/`off`)** et la **température**.
4. Ouvrez une **Issue** ou une **Pull Request** sur GitHub avec ces fichiers — aucune clé API ni base SQLite complète n'est nécessaire.

Tests :

```bash
python -m pytest -q
```

---

## 8. Configuration et clés API

- `config.yaml` contient la configuration **non secrète** : fournisseur, modèle, URL, température, protocole,
  nombre de tours, probabilité d'aléa, paramètres DES, promotion fournisseur, benchmark.
- Les **clés API ne sont jamais écrites dans `config.yaml` ni dans le dépôt**.
  Elles sont stockées dans le dossier utilisateur :
  - Windows : `C:\Users\<vous>\.fab-sim\.env`
  - Linux / macOS : `~/.fab-sim/.env`
- Le fichier est créé avec des permissions restreintes au compte courant (meilleur effort selon l'OS).
- L'API ne renvoie jamais une clé : uniquement un booléen « clé enregistrée ».
- Les variables d'environnement `FAB_SIM_API_KEY_<FOURNISSEUR>` ou les variables standard
  (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, etc.) sont aussi reconnues en secours.
- `.gitignore` exclut les secrets, les bases SQLite, les benchmarks, les rapports générés et `.fab-sim/`.

---

## 9. Structure du projet

```text
FAB-SIM/
├── main.py                  # point d'entrée web
├── config.yaml              # configuration non secrète
├── engine/
│   ├── domain.py            # constantes, rôles, recettes, calibration économique
│   ├── accounting.py        # grand livre append-only
│   ├── production.py        # usinage, rebuts, usure, maintenance
│   ├── rules.py             # validation stricte des actions
│   └── simulator.py         # boucle 8 phases, hybride, DES, marathon, benchmark
├── agents/
│   ├── providers.py         # catalogue des fournisseurs LLM
│   ├── llm_client.py        # clients Ollama / OpenAI-compatible / Anthropic / Gemini
│   ├── secrets_store.py     # clés API hors dépôt (~/.fab-sim/.env)
│   ├── prompts.py           # rôles, contrats JSON, contextes asymétriques
│   ├── schemas.py           # validation Pydantic des sorties LLM
│   └── roles.py             # helpers de rôles
├── analytics/
│   ├── drift_metrics.py     # THO, dissonance, pertes, tokens
│   ├── autopsy_report.py    # rapport d'autopsie d'un run
│   ├── comparative_report.py# analyse marathon
│   ├── benchmark_report.py  # agrégats et analyse multi-graines
│   └── technical_report.py  # rapport technique publiable
├── db/
│   ├── schema.sql           # schéma SQLite
│   └── database.py          # accès thread-safe, transactions, migrations légères
├── web/
│   ├── app.py               # API FastAPI + SSE
│   ├── manager.py           # orchestration des runs, benchmark, réglages
│   └── static/              # dashboard, styles, avatars SVG animés
└── tests/                   # 59 tests (moteur, protocoles, veto, replay Oracle, Graph RAG, métriques, benchmark)
```

Les dossiers `benchmarks/`, `rapports/`, `fab_sim.db*`, `protocol_history.json` et les rapports générés sont
locaux et ignorés par Git.

---

## 10. Limites et positionnement

- **Un seul modèle à la fois** dans un benchmark donné, une seule entreprise fictive, une seule langue de prompts.
- Les performances dépendent fortement du modèle, de la température, des prompts et de la calibration économique.
- Les agents ne sont pas des humains : aucune conclusion ne doit être transposée telle quelle à une organisation réelle.
- Le score composite est normatif : les rapports montrent explicitement que le classement change selon le critère.
- Une étude pilote à 3 graines n'a pas de puissance statistique : elle sert à construire la méthode, pas à trancher.
- Pour une publication confirmatoire : plus de graines, plusieurs modèles open-weight locaux, critère principal
  pré-spécifié, archivage des prompts, du digest modèle et des artefacts.
- **Biais anthropomorphiques observés** : l'Oracle du Marché peut glisser vers un ton paternaliste ou
  arrangeant (« laissons le Directeur respirer », « le marché reprend confiance »), même si le tirage des
  aléas reste piloté par le moteur. Voir **[docs/observation-biais-oracle.md](docs/observation-biais-oracle.md)**.

---

## 11. Licence

MIT — voir [LICENSE](LICENSE).

Dépôt : [github.com/lecyberbill/-FAB-SIM](https://github.com/lecyberbill/-FAB-SIM)

*« Le moteur ne négocie pas. »*
