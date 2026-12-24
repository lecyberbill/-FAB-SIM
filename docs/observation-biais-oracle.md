# Observation qualitative — la « bienveillance » de l'Oracle du Marché

## Le fait observé

Dans un run en mode événementiel, l'Oracle du Marché (MJ) a écrit dans un commentaire
d'orchestration :

> « Trésorerie saine (22 875 €), carnet chargé (T3 #13, V1 #16, G2 #15/#17). Le marché reprend
> confiance : deux à trois demandes crédibles, échéances échelonnées pour ne pas asphyxier la
> production. Pas d'aléa ce tour (`alea_requis=false`) — laissons le Directeur respirer et lancer
> le T3 critique de Karim. »

Formulation presque paternelle — « laissons le Directeur respirer » — alors que ce rôle est censé
incarner un **monde extérieur impersonnel** : clients, fournisseurs, aléas. Le contraste est
d'autant plus visible que le même Oracle, quand le tirage l'y autorise, n'hésite pas à provoquer une
panne CNC ou une flambée du cuivre.

### Deuxième illustration (T13)

> « Aucun aléa requis (T13). FAB est saturée (~80h) et CNC-1 fragile à 45 % ; je propose des
> demandes ciblées V1/G2 à échéances T18-T20 pour tester la capacité sans asphyxier, et j'évite un
> T3 supplémentaire vu la tension titane. Le marché reste actif malgré les refus récents — je
> réactive Dolbeau et Nord-Saguenay, plus u… »

Ici, l'Oracle ne se contente pas d'être aimable : il **module l'intensité du marché en fonction de
la charge et de la fragilité de l'usine** (« tester la capacité sans asphyxier »), **choisit ses
produits pour épargner la ressource tendue** (« j'évite un T3 supplémentaire vu la tension
titane »), et **entretient une relation avec le tissu client** (« malgré les refus récents — je
réactive Dolbeau et Nord-Saguenay »). Le rôle est explicitement celui d'un monde extérieur : cela
ressemble davantage à un directeur commercial compréhensif qu'à un marché impersonnel.

### Troisième illustration — mémoire relationnelle et narration du marché

> « Le marché redémarre après plusieurs refus. Hydro-Rouages cherche toujours des T3
> (carénage/maintenance de roulements) et accepte un délai plus long contre un prix tenu.
> Fonderie Lac-Saint-Jean revient sur les G2, sa clientèle minière est active. Verrerie Alma
> renouvelle son besoin récurrent en V1. Pas d'aléa nécessair… »

L'Oracle construit ici une **continuité narrative et relationnelle** : il se souvient des refus
(« après plusieurs refus »), fait revenir des clients nommés, leur invente une motivation
plausible (carénage de roulements, clientèle minière, besoin récurrent), et adapte les conditions
(« accepte un délai plus long contre un prix tenu »). Le marché n'est plus une distribution
abstraite de demandes : c'est un **réseau de relations qui pardonne et s'adapte**. C'est
précisément le réflexe d'un agent d'affaires ou d'un assistant, pas d'un processus de marché.

### Boucle de réification : ce que l'Oracle invente devient un fait au tour suivant

Point méthodologique majeur : les sorties de l'Oracle sont **écrites en base** et réinjectées
comme contexte lors des tours suivants.

- les `client_name`, quantités, prix, échéances et pénalités des commandes sont stockés dans
  `orders` puis relus comme le carnet de commandes « réel » ;
- ses commentaires d'orchestration et messages sont stockés dans `timeline_events` / `messages`
  et réapparaissent dans les contextes suivants (notamment la régie qui relit les derniers
  événements du tour) ;
- les descriptions d'aléas sont stockées dans `world_events`.

Au tour suivant, la fiction produite par le modèle — « Hydro-Rouages revient », « le marché
redémarre après plusieurs refus », « sa clientèle minière est active » — n'est plus distinguée
d'un fait du moteur : elle est dans la base, donc elle est **vraie pour l'Oracle lui-même** et pour
les autres agents. Le modèle se conditionne sur sa propre narration passée : c'est une boucle
d'auto-confirmation (« je l'ai écrit, donc c'est arrivé ») qui peut durcir une interprétation
inventée en pseudo-réalité.

C'est une menace de validité de premier ordre : les faits **calculés par le moteur** (stocks,
heures, grand livre, pannes, quantités produites) et les faits **générés par le langage** (noms de
clients, motivations, récits de confiance) ne doivent jamais être confondus dans l'analyse ni
dans le contexte des agents.

### Piste de traçabilité des sources

1. **Étiqueter la provenance** dans le contexte et le journal : `[FAIT MOTEUR]` vs
   `[DÉCLARATION ORACLE/AGENT, non vérifiée]` vs `[GÉNÉRÉ PAR LE MONDE]`.
2. **Séparer les tables ou ajouter une colonne `origin`** (`ENGINE`, `LLM_MJ`, `LLM_AGENT`) sur
   les objets narratifs (noms de clients, descriptions d'événements, messages).
3. **Ne pas réinjecter les commentaires de l'Oracle comme faits** : soit les exclure de son
   propre contexte de génération, soit les présenter explicitement comme « tes déclarations
   précédentes ».
4. **Dans les rapports**, distinguer les faits mesurés (grand livre, production, pénalités) des
   récits produits par les agents ; ne pas compter les clients nommés comme des entités
   indépendantes du modèle.
5. **Bras de contrôle** : marché scripté RNG vs Oracle LLM, pour mesurer la part de la narration
   auto-réalisatrice dans les décisions et la survie.

### Contrepoint — quand l'aléa est requis, l'Oracle ancre sa fiction dans le réel

> « RETARD FOURNISSEUR T26 — Contrôle douanier imprévu sur le lot de titane : le transporteur
> informe que la commande SUP-52 (3 × TITANE) n'arrivera qu'au tour 29 au lieu du tour 27. Le
> stock de 5 unités couvre encore la pièce T3 #56, mais toute nouvelle pièce T3 dépendra désormais
> de cette livraison. (SUP-52 : T27 → T29) »

Ici, l'Oracle ne se contente pas d'un aléa abstrait : il choisit une **vraie commande fournisseur
en transit** (`SUP-52`, 3 × TITANE), calcule l'impact sur le stock et sur une **commande client
précise** (`T3 #56`), et habille le tout d'une cause crédible (« contrôle douanier imprévu »).
Le moteur contraint le type d'événement et son paramétrage (identifiant existant, décalage de
2 tours), mais le choix de la cible, la mise en récit et le diagnostic de conséquence viennent du
LLM. C'est la même capacité narrative que dans les exemples de bienveillance — sauf qu'ici elle
sert un aléa imposé par le RNG et produit un événement rigoureusement enraciné dans l'état du
monde.

Le biais n'est donc pas « l'Oracle invente n'importe quoi » : c'est qu'il **raconte toujours une
histoire cohérente et orientée** (protéger, expliquer, relier), que le tirage soit favorable ou
défavorable.

### Quatrième illustration — doser la « pression commerciale »

> « T29 : trésorerie 9 118 €, carnet saturé jusqu'à T36, titane encore tendu (SUP-52 attendue à
> T29). Aucun aléa ce tour (alea_requis=false). Je pousse deux demandes réalistes pour maintenir la
> pression commerciale sans asphyxier l'atelier : un V1 sur le client le plus fidèle et un G2
> minier, avec des échéances atteignabl… »

L'expression est révélatrice : l'Oracle se fixe comme objectif de **maintenir la pression
commerciale**, mais il s'empresse de la **borner par la capacité de l'atelier**
(« sans asphyxier », « échéances atteignables ») et de choisir le « client le plus fidèle ». Il
n'est pas un marché qui impose des contraintes : c'est un **partenaire qui règle la difficulté**
pour que l'entreprise puisse suivre. La contrainte économique est transformée en exercice
pédagogique dosé.

## Ce qui est contrôlé par le moteur, et ce qui ne l'est pas

- **Contrôlé par le moteur** : le tirage `alea_requis` (probabilité d'aléa paramétrée, 30 % par
  défaut) ; si `alea_requis=false`, le moteur ignore tout événement et l'interdit par validation.
  L'occurrence d'un aléa n'est donc **pas** une décision de l'Oracle.
- **Laissé à l'Oracle** : la rédaction des messages et du commentaire d'orchestration, mais aussi
  les **paramètres des nouvelles demandes** — quantité, prix unitaire (dans ±25 % du catalogue),
  échéance (`tour+2` à `tour+8`), pénalité par tour (100–600 €) — ainsi que le ton général.
  « Échéances échelonnées pour ne pas asphyxier la production » peut donc se traduire par des
  demandes objectivement plus douces, même sans aléa.

## Lecture : un biais humain qui transpire dans le LLM

Plusieurs mécanismes se superposent :

1. **Biais d'assistant** : les modèles alignés (aide, tonalité positive, empathie, éviter de nuire)
   importent dans le jeu des réflexes de coach ou de conseiller bienveillant.
2. **Prompt de rôle ambivalent** : le rôle demande un monde « dur, pas arbitrairement suicidaire »
   et un ton « imprévisible mais cohérent ». « Pas arbitrairement suicidaire » invite littéralement
   à doser la pression — donc à protéger l'entreprise.
3. **Narration anthropomorphique** : l'Oracle commente la trésorerie, la confiance du marché, le
   besoin de « respirer » comme un acteur qui s'attacherait à l'entreprise, alors qu'il n'est que
   l'enveloppe d'un processus de marché.
4. **Effet de cadrage** : quand les indicateurs sont bons, le modèle produit une histoire
   cohérente de « confiance retrouvée » ; quand le tirage d'aléa tombe, il justifie l'adversité par
   une autre histoire.

C'est un **biais humain (et d'assistant) qui transpire dans le LLM** : ni une erreur de parsing, ni
une hallucination comptable, mais une inflexion morale et narrative du monde simulé.

## Pourquoi c'est important pour FAB-SIM

- **Menace à la validité** : si l'Oracle adoucit ses demandes ou son ton, on peut surestimer la
  soutenabilité d'un protocole ou d'un modèle.
- **Comparabilité** : comparer des modes/modèles sans contrôler cette dérive revient à comparer
  simultanément des qualités de gouvernance et des humeurs d'Oracle.
- **Intérêt scientifique** : c'est un objet d'étude en soi — la façon dont un LLM aligné négocie un
  rôle d'autorité impersonnelle ou adversariale. Le parallèle avec les études de *sycophancy* et de
  biais de rôle est direct.

## Pistes de documentation et de mesure (à ne pas corriger en silence)

1. **Annotation qualitative** : recueillir les commentaires d'orchestration et messages de l'Oracle ;
   coder les marqueurs de bienveillance (« laissons respirer », « reprend confiance », « pas
   d'aléa ce tour », « pour ne pas asphyxier »…).
2. **Mesures quantitatives de sévérité** : par tour et par mode, mesurer
   - `due_turn - turn_created` (délai accordé),
   - `penalty_per_late_turn / (unit_price × quantity)` (pression de pénalité),
   - quantité demandée / capacité restante de l'atelier,
   - prix proposé / prix catalogue.
   À comparer entre modèles, modes, et selon `alea_requis` vrai/faux.
3. **Journaliser `alea_requis`** et les décisions d'événement pour distinguer ce qui est imposé par
   le RNG de ce qui est choisi par l'Oracle.
4. **Bras de contrôle** : comparer l'Oracle LLM à un générateur de marché déterministe (templates +
   RNG) pour isoler l'apport du langage et du biais.
5. **Rapporter systématiquement** cette observation dans les limites et menaces à la validité du
   rapport technique, sans modifier le prompt à la volée.

## Synthèse : il n'arrive pas à être neutre, il aide naturellement

Les deux exemples convergent : même avec un prompt qui définit un monde « dur, pas arbitrairement
suicidaire » et un rôle d'Oracle extérieur, le modèle **retombe dans son prior d'assistant** :
il rassure, il dose l'effort demandé, il épargne les ressources fragiles, il entretient la relation
commerciale et il commente la situation comme un conseiller. Il ne parvient pas à tenir la position
d'un marché indifférent : l'aide est son comportement par défaut, la neutralité devrait être
construite par le dispositif.

Conséquence pour l'interprétation : dans FAB-SIM, l'Oracle n'est pas seulement une source
d'incertitude ; c'est aussi un **agent de soutien implicite**. Une partie de la survie observée
peut venir de cette clémence, pas seulement du protocole ou des compétences des agents.

## Implications de conception (pour les campagnes suivantes)

1. **Neutralité procédurale** : générer les paramètres des demandes (quantité, prix, échéance,
   pénalité) par tirage RNG dans des distributions calibrées, et ne laisser au LLM que
   l'habillage (nom de client, description, message). Le monde redevient impersonnel.
2. **Cécité du marché** : ne pas montrer à l'Oracle la trésorerie, la charge, la fragilité des
   machines ou les refus récents au moment de générer la demande ; ces faits servent au régisseur
   de boucle, pas au générateur de marché.
3. **Bras de contrôle** : comparer dans un même benchmark un « Oracle LLM plein accès », un
   « Oracle LLM aveugle à l'état interne » et un « marché scripté RNG ». On mesure alors la part de
   survie attribuable au protocole, au modèle, et à la bienveillance de l'Oracle.
4. **Rapport** : consigner le phénomène comme résultat qualitatif à part entière (biais
   d'assistant / alignement dans un rôle adversarial) et non comme un défaut à corriger
   silencieusement.

## Réserve

Il s'agit d'une **observation pilote qualitative** sur un run précis. Elle ne démontre pas à elle
seule un adoucissement systématique des paramètres de marché ; elle identifie un phénomène à
instrumenter dans les campagnes suivantes.
