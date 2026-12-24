# Vue usine isométrique (canvas 2D)

La salle de contrôle propose un bouton **« Voir l'usine »** dans le header qui ouvre, par-dessus le
dashboard, une vue isométrique animée de l'atelier, accompagnée d'un **fil des échanges** à gauche.

C'est une visualisation **purement illustrative** : elle lit le snapshot et les événements SSE,
n'écrit rien en base et n'influence jamais le moteur déterministe.

## Ouverture et contrôles

- Bouton header **Voir l'usine** → overlay plein écran (z-index au-dessus du dashboard).
- Fermeture : bouton **✕**, touche **Échap** ou clic hors du panneau.
- Dans le fil : **clic sur un échange** pour déplier/replier le texte complet.
- Le rendu s'arrête quand l'overlay est fermé (`requestAnimationFrame` uniquement à l'ouverture).

## Contenu de la scène

- **Stock matières** : racks ACIER / CUIVRE / TITANE avec piles de caisses colorées, quantités en
  gros ; alerte rouge clignotante quand le stock est bas ou nul.
- **Stock produits finis** : palettes V1 / G2 / T3 avec quantités et couleurs dédiées.
- **Atelier CNC** : CNC-1/2/3 (KARIM, LUCAS, SOPHIE) avec voyants, barres de santé, étincelles
  lorsqu'un ouvrier travaille, fumée si la santé est basse ou la machine en panne.
- **Personnages animés** : les six employés se déplacent entre leur poste et une zone d'action
  quand ils sont l'agent actif, avec halo, animation de marche/travail et bulle courte.
- **Oracle du Marché** : tour cristal violette flottante avec anneaux animés et bulle de sa
  dernière pensée (tronquée).
- **Tableau du carnet de commandes** : panneau HUD fixé **en haut à droite du canvas** pour ne pas
  recouvrir la scène, listant les commandes actives (LATE, EN PRODUCTION, ACCEPTÉE, PROPOSÉE), triées par
  urgence puis échéance : numéro, produit coloré, avancement `produit/quantité`, échéance et pastille de
  statut ; pagination automatique (4 lignes par page).
- **Décor** : bureau (Direction / Compta / Ventes), quai d'expédition avec route de sortie, fond étoilé,
  étiquettes de zones et effets flottants sur ventes, actions, aléas, alertes et livraisons.
- **Camions d'expédition** : à chaque vente/livraison (`kind = vente`), un camion chargé des caisses
  du produit livré (couleur V1/G2/T3 + quantité) apparaît au quai, marque un temps de chargement puis
  part sur la route de sortie en fondu ; un camion vide reste stationné au quai entre deux départs.
  Les expéditions simultanées sont mises en file et partent l'une après l'autre.
- **HUD** en haut : tour, trésorerie, agent actif, CNC OK, stock matières.
- **Légende** en bas : couleurs des rôles et des matières/produits.

## Fil des échanges (panneau gauche)

- Alimenté par `snapshot.timeline` (les événements de type `pensee` et `fenetre` sont ignorés).
- Chaque entrée affiche : **portrait SVG** de l'intervenant, **couleur du rôle**, type
  d'événement, tour/phase, titre et **extrait sur 2 lignes**.
- Le clic déplie le texte complet ; les nouveaux événements sont ajoutés en direct et le fil
  défile automatiquement si l'utilisateur est en bas.
- Les bulles du canvas sont volontairement très courtes (agent actif : 42 caractères ; Oracle :
  110 caractères) pour rester lisibles ; le détail est dans le fil.

## Données utilisées

| Élément visuel | Source snapshot |
| :--- | :--- |
| Stock matières / produits | `inventory` |
| Santé et statut CNC | `machines` |
| Agent actif, phase, message | `runtime` |
| Positions/états des personnages | `agents`, `runtime.active_agent` |
| Pensée de l'Oracle | `oracle.thought` |
| Fil des échanges et effets | `timeline` |
| Trésorerie, tour | `metrics`, `state` |

En cas de reset (timeline qui repart à des IDs plus petits), la scène et le fil se réinitialisent
automatiquement.

## Implémentation

- `web/static/index.html` : bouton `#btnFactory` + overlay `#factoryOverlay`
  (`#factoryFeedList`, `#factoryCanvas`).
- `web/static/styles.css` : styles `.factory-*`, `.factory-feed-*`, `.ff-*`.
- `web/static/app.js` : constantes `FCOL` / `FACTORY_*`, projection `fProject`, rendu canvas
  (`fDrawScene`, `fDrawStockStation`, `fDrawProductPallet`, `fDrawMachine`, `fDrawCharacter`,
  `fDrawOracle`, `fDrawDock`, `fDrawParticles`), fil (`fInitFactoryFeed`, `fUpdateFactoryFeed`) et
  boucle `fLoop`.
- Projection isométrique 2D sans dépendance externe ; DPR plafonné à 2 ; fond et géométrie simples.

## Limites

- Les particules (étincelles, fumée) et micro-animations sont cosmétiques et aléatoires.
- Les positions des personnages sont symboliques (elles ne représentent pas un trajet physique
  réel dans l'atelier).
- La vue n'a aucun effet sur les actions, les règles ou les métriques du run.
