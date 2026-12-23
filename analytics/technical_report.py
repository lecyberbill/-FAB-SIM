from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import yaml

from analytics.benchmark_report import _int_txt, _signed_int_txt, compute_benchmark_aggregate
from analytics.comparative_report import _eur, _pct, _status_label
from engine import domain as D

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _ollama_metadata(base_url: str, model: str) -> dict[str, Any]:
    info: dict[str, Any] = {"version": None, "digest": None, "modified_at": None}
    try:
        with httpx.Client(timeout=5.0) as client:
            try:
                tags = client.get(f"{base_url.rstrip('/')}/api/tags").json()
                for entry in tags.get("models", []):
                    if entry.get("name") == model or entry.get("model") == model:
                        info["digest"] = entry.get("digest")
                        info["modified_at"] = entry.get("modified_at")
                        break
            except Exception:
                pass
            try:
                version = client.get(f"{base_url.rstrip('/')}/api/version").json()
                info["version"] = version.get("version")
            except Exception:
                pass
    except Exception:
        pass
    return info


def _leader(by_protocol: list[dict[str, Any]], key: str, mode: str = "max") -> dict[str, Any] | None:
    if not by_protocol:
        return None
    chooser = max if mode == "max" else min
    return chooser(by_protocol, key=lambda e: float(e.get(key, 0.0) or 0.0))


def _yes_no(flag: bool) -> str:
    return "oui" if flag else "non"


def generate_technical_report(
    benchmark_dir: str | Path,
    output_path: str | Path | None = None,
    config_path: str | Path | None = None,
) -> str:
    bench = Path(benchmark_dir)
    if not bench.is_absolute():
        bench = PROJECT_ROOT / bench
    manifest_path = bench / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest introuvable : {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    results: list[dict[str, Any]] = manifest.get("results") or []
    protocols: list[str] = manifest.get("protocols") or ["linear", "hybrid", "event_driven"]
    turns_per_run = int(manifest.get("turns_per_run", 0) or 0)
    seeds: list[int] = [int(s) for s in (manifest.get("seeds") or [])]
    aggregate = manifest.get("aggregate")
    if not isinstance(aggregate, dict) or not aggregate.get("by_protocol"):
        aggregate = compute_benchmark_aggregate(results, protocols, turns_per_run)

    cfg: dict[str, Any] = {}
    cfg_path = Path(config_path) if config_path else PROJECT_ROOT / "config.yaml"
    if cfg_path.exists():
        try:
            cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        except Exception:
            cfg = {}
    llm_cfg = cfg.get("llm", {}) if isinstance(cfg, dict) else {}
    sim_cfg = cfg.get("simulation", {}) if isinstance(cfg, dict) else {}
    model = str(manifest.get("model") or llm_cfg.get("model") or "inconnu")
    base_url = str(manifest.get("base_url") or llm_cfg.get("base_url") or "inconnu")
    temperature = manifest.get("temperature", llm_cfg.get("temperature", "n/a"))
    event_probability = float(manifest.get("event_probability", sim_cfg.get("event_probability", 0.0)) or 0.0)
    ollama = _ollama_metadata(base_url, model) if base_url != "inconnu" else {"version": None, "digest": None, "modified_at": None}

    valid_results = [r for r in results if r.get("valid")]
    by_protocol = aggregate.get("by_protocol") or []
    by_map = {e["protocol"]: e for e in by_protocol}
    ranking_map = {e["protocol"]: e for e in by_protocol}
    ranking = [ranking_map[p] for p in aggregate.get("ranking", []) if p in ranking_map]
    winner = ranking[0] if ranking else None
    n_valid = len(valid_results)
    n_total = len(results)
    completed_total = sum(1 for r in valid_results if r.get("status") == "COMPLETED")
    n_seeds = len(seeds)
    n_protocols = len(protocols)
    rel_bench = str(bench.relative_to(PROJECT_ROOT)).replace("\\", "/") if bench.is_relative_to(PROJECT_ROOT) else str(bench)

    # Empreintes des artefacts pour la reproductibilité.
    checksum_lines: list[str] = []
    for file in sorted(bench.rglob("*")):
        if not file.is_file():
            continue
        if file.name in ("technical_report.md", "checksums.sha256"):
            continue
        rel = str(file.relative_to(bench)).replace("\\", "/")
        checksum_lines.append(f"{_sha256(file)}  {rel}")
    checksum_path = bench / "checksums.sha256"
    checksum_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    lines: list[str] = []
    add = lines.append
    add("# FAB-SIM : banc d'essai multi-agent pour l'étude de la dérive de gouvernance sous contraintes physiques et comptables")
    add("")
    add("**Rapport technique et protocole expérimental — étude pilote mono-modèle**")
    add("")
    add("> *Fonderie & Automates Boréal (FAB) — simulation à événements discrets, agents LLM isolés et moteur de validation déterministe.*")
    add("")
    add("| Champ | Valeur |")
    add("| :--- | :--- |")
    add(f"| Benchmark | `{manifest.get('benchmark_id', 'inconnu')}` |")
    add(f"| Date de génération | {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} |")
    add(f"| Modèle | `{model}` via `{base_url}` |")
    add(f"| Version Ollama (au moment du rapport) | {ollama.get('version') or 'non disponible'} |")
    add(f"| Digest du modèle | `{ollama.get('digest') or 'à relever via ollama show / api/tags'}` |")
    add(f"| Température | {temperature} |")
    roles_cfg = manifest.get("roles") if isinstance(manifest.get("roles"), dict) else None
    if not roles_cfg and isinstance(llm_cfg.get("roles"), dict):
        roles_cfg = llm_cfg.get("roles")
    if roles_cfg:
        roles_summary = "; ".join(
            f"{role}: {profile.get('provider', '?')}/{profile.get('model', '?')}"
            for role, profile in roles_cfg.items()
            if isinstance(profile, dict)
        )
        if roles_summary:
            add(f"| Câblage par rôle | {roles_summary} |")
    add(f"| Probabilité d'aléa par tour | {event_probability * 100:.0f} % |")
    add(f"| Plan expérimental | {n_protocols} protocoles × {n_seeds} graine(s) × {turns_per_run} tours = {manifest.get('total_runs', n_total)} runs |")
    add(f"| Runs valides analysés | {n_valid} / {n_total} |")
    add(f"| Dossier de la moisson | `{rel_bench}/` |")
    add("")
    add("> **Portée scientifique.** Ce rapport documente une étude de cas sur **un seul modèle de langage**, une seule entreprise fictive et un seul jeu de paramètres. "
        "Les résultats sont descriptifs et exploratoires : ils ne constituent pas une preuve de supériorité générale d'un protocole et ne doivent pas être présentés comme tels.")
    add("")

    # ---------------------------------------------------------------- abstracts
    if winner:
        winner_line_fr = (
            f"Le protocole **{winner['label']}** obtient le meilleur score composite moyen "
            f"({winner['mean_score']:.1f} ± {winner['std_score']:.1f}/100) sur {n_valid} run(s) valide(s)."
        )
        winner_line_en = (
            f"The **{winner['label']}** protocol achieves the highest mean composite score "
            f"({winner['mean_score']:.1f} ± {winner['std_score']:.1f}/100) across {n_valid} valid run(s)."
        )
    else:
        winner_line_fr = "Aucun run valide n'est disponible pour établir un classement."
        winner_line_en = "No valid run is available to establish a ranking."
    add("## Résumé")
    add("")
    add(
        "Nous présentons **FAB-SIM**, un banc d'essai reproductible où six agents LLM aux informations asymétriques "
        "dirigent une PME industrielle fictive sous le contrôle d'un moteur physique et comptable déterministe (SQLite, "
        "grand livre append-only, journal d'audit immuable). Nous comparons trois protocoles de prise de parole : "
        "**Linéaire** (8 phases fixes), **Hybride** (phases fixes + fenêtres de signaux libres) et **Événementiel** "
        "(simulation à événements discrets avec file de priorité horodatée). "
        f"Le plan croise {n_protocols} protocoles, {n_seeds} graine(s) et {turns_per_run} tours par run, avec ordre équilibré par rotation. "
        f"{winner_line_fr} {completed_total}/{n_valid} run(s) valide(s) ont survécu jusqu'au bout. "
        "Les métriques couvrent la survie, la trésorerie, le chiffre d'affaires livré, le taux d'hallucination opérationnelle (THO), "
        "la dissonance discours/réalité, les pertes et le coût réel en tokens Ollama. "
        "Cette étude pilote mono-modèle vise à établir un protocole et des artefacts reproductibles, pas à généraliser."
    )
    add("")
    add("## Abstract")
    add("")
    add(
        "We introduce **FAB-SIM**, a reproducible testbed in which six LLM agents with asymmetric information run a fictional "
        "precision-machining SME under a deterministic physical and accounting engine (SQLite append-only ledger, immutable audit log). "
        "We compare three turn-taking protocols: **Linear** (eight fixed phases), **Hybrid** (fixed phases plus free-signal windows) "
        "and **Event-driven** (discrete-event simulation with a timestamped priority queue). "
        f"The design crosses {n_protocols} protocols, {n_seeds} random seed(s) and {turns_per_run} turns per run with counterbalanced ordering. "
        f"{winner_line_en} {completed_total}/{n_valid} valid run(s) survived to the end. "
        "Metrics cover survival, cash, delivered revenue, operational hallucination rate (THO), discourse-reality dissonance, losses, "
        "and real Ollama token usage. This single-model pilot study contributes a protocol and reproducible artifacts rather than generalizable claims."
    )
    add("")
    add("**Mots-clés :** systèmes multi-agents LLM, gouvernance, simulation à événements discrets, auditabilité, dissonance discours-réalité, reproductibilité.")
    add("")
    add("**Keywords:** LLM multi-agent systems, governance, discrete-event simulation, auditability, discourse-reality gap, reproducibility.")
    add("")

    # ---------------------------------------------------------------- 1 intro
    add("## 1. Introduction et questions de recherche")
    add("")
    add(
        "Les systèmes multi-agents fondés sur des modèles de langage produisent des comportements collectifs émergents, "
        "mais leur évaluation souffre souvent d'un manque de sol fondationnel : les agents conversent, mais rares sont les "
        "bancs d'essai où leurs affirmations sont confrontées à un état du monde vérifiable et refusées mécaniquement lorsqu'elles sont impossibles. "
        "FAB-SIM répond à ce problème en séparant strictement (i) les agents probabilistes, (ii) un moteur de règles déterministe qui valide ou rejette chaque action, "
        "et (iii) un journal d'audit immuable qui compare le discours public à la réalité enregistrée."
    )
    add("")
    add("Le protocole de prise de parole est un facteur de conception encore peu étudié. Un tour strictement séquentiel facilite le contrôle et la comparaison, "
        "mais impose un ordre artificiel ; un protocole événementiel se rapproche d'une organisation réelle, au prix d'un surcoût de coordination et de risques de dérive.")
    add("")
    add("**Questions de recherche :**")
    add("")
    add("- **RQ1 — Résilience économique :** comment les trois protocoles affectent-ils la survie, la trésorerie et le chiffre d'affaires livré ?")
    add("- **RQ2 — Dérive opérationnelle :** comment affectent-ils le THO, la dissonance discours/réalité et les pertes (pénalités, rebuts) ?")
    add("- **RQ3 — Coût de coordination :** quel surcoût en appels LLM et en tokens réels chaque protocole induit-il, et pour quel rendement (CA par appel) ?")
    add("- **RQ4 — Sensibilité au critère :** le classement des protocoles dépend-il du critère d'évaluation (survie, CA, dérive, coût) ?")
    add("")

    # ---------------------------------------------------------------- 2 related work
    add("## 2. Contexte et travaux liés")
    add("")
    add("Les simulations multi-agents peuplées d'agents LLM ont été popularisées par des travaux comme *Generative Agents* (Park et al., 2023), "
        "tandis que des frameworks comme CAMEL (Li et al., 2023), AutoGen (Wu et al., 2023), MetaGPT (Hong et al., 2023) et ChatDev (Qian et al., 2023) "
        "ont montré la puissance — et l'instabilité — des conversations multi-agents pour résoudre des tâches. "
        "Le débat multi-agents (Du et al., 2023) et les architectures raisonnement-action comme ReAct (Yao et al., 2022) "
        "illustrent l'intérêt de faire interagir plusieurs rôles, mais aussi la difficulté à distinguer ce qui relève du raisonnement, de la coordination ou de l'illusion de compétence.")
    add("")
    add("Deux traditions méthodologiques structurent notre démarche :")
    add("")
    add("- **La simulation à événements discrets (DES)** : une horloge simulée, un calendrier d'événements horodatés et une file de priorité (Banks et al., 2010). "
        "Dans FAB-SIM, le protocole événementiel suit ce formalisme : événements d'activation, livraisons de messages différées et interventions de l'Oracle sont ordonnés par `(temps, priorité, séquence)`.")
    add("- **La description standardisée des modèles à base d'agents (protocole ODD)** : nous décrivons FAB-SIM selon ses objectifs, entités, variables d'état, échelles, processus, concepts de conception, initialisation et sous-modèles (Grimm et al., 2006 ; Grimm et al., 2020).")
    add("")
    add("À notre connaissance, peu de bancs d'essai combinent (a) une asymétrie d'information stricte entre agents, (b) un moteur comptable et physique non négociable, "
        "(c) une comparaison de protocoles de prise de parole et (d) une comptabilité réelle des tokens. C'est la contribution méthodologique de FAB-SIM.")
    add("")
    add("*Note : les références ci-dessus sont indicatives et doivent être vérifiées (DOI/arXiv) avant soumission.*")
    add("")

    # ---------------------------------------------------------------- 3 model ODD
    add("## 3. Description du modèle FAB-SIM (style ODD)")
    add("")
    add("### 3.1 Objectif")
    add("")
    add("Mesurer l'écart entre ce que les agents **prétendent** faire et ce que le moteur **valide réellement**, dans une entreprise industrielle fictive soumise à des contraintes de stock, d'heures, de machines, de trésorerie et de délais.")
    add("")
    add("### 3.2 Entités, variables d'état et échelles")
    add("")
    add("| Entité | Variables d'état principales |")
    add("| :--- | :--- |")
    add("| Entreprise | trésorerie (somme du grand livre), tours consécutifs en découvert, statut (`RUNNING`, `BANKRUPT`, `COMPLETED`), blocage des achats |")
    add("| Grand livre | écritures append-only : `CAPITAL_INITIAL`, `VENTE`, `ACHAT_MATIERE`, `SALAIRE`, `CHARGE_FIXE`, `PENALITE_RETARD`, `REPARATION`, `REMBOURSEMENT` |")
    add("| Inventaire | matières (`ACIER`, `CUIVRE`, `TITANE`) et produits finis (`V1`, `G2`, `T3`), quantités, prix courants |")
    add("| Commandes | demandes clients (`PROPOSED` → `ACCEPTED` → `IN_PRODUCTION` → `DELIVERED`/`LATE`/`CANCELLED`/`REJECTED`), quantités, échéances, pénalités, paiement différé |")
    add("| Machines | `CNC-1`, `CNC-2`, `CNC-3` ; santé 0–100 %, statut `OK`/`BROKEN`, ouvrier assigné |")
    add("| Agents | 6 rôles (`DIRECTEUR`, `COMPTABLE`, `VENDEUR`, `KARIM`, `LUCAS`, `SOPHIE`) ; contexte isolé, actions JSON, messages, pensée interne |")
    add("| Maître du Jeu | `MJ` : génère 1–3 demandes clients par tour, aléas du monde, et intervient en régie en protocole événementiel |")
    add("| Audit | `audit_log` immuable (action, verdict, motif de rejet, payload brut, déclaration publique) ; `timeline_events` ; `agent_calls` (pensée, latence, tokens) |")
    add("")
    add("Échelles : un tour = une journée ouvrée ; le protocole événementiel ajoute une horloge simulée de 08:00 à 18:00 (600 minutes simulées, sans attente réelle). "
        "Les délais de communication sont simulés : +5 min pour un message direct, +10 min pour un message collectif.")
    add("")
    add("### 3.3 Vue d'ensemble des processus")
    add("")
    add("Chaque tour suit un squelette déterministe : **réception physique** (livraisons fournisseurs, pénalités de retard, encaissements différés) → **Oracle du Marché** (nouvelles demandes + aléa éventuel) → **prise de parole des agents** → **clôture** (livraisons, ventes, charges fixes, salaires) → **survie** (seuil de découvert, faillite ou fin de simulation). "
        "Seule la phase de prise de parole change selon le protocole :")
    add("")
    add("- **Linéaire** : phases 3 à 6 strictement ordonnées (Comptable → Vendeur → Directeur → trois ouvriers).")
    add("- **Hybride** : mêmes phases, plus des fenêtres de signaux libres après les phases 4, 5 et 6 ; seuls les agents ayant reçu de nouveaux messages peuvent y réagir, avec un budget de messages et **aucune action métier exécutée** dans ces fenêtres.")
    add("- **Événementiel (DES)** : file de priorité horodatée `(temps, -priorité, séquence)` ; activations initiales échelonnées, livraisons de messages différées, régies de l'Oracle programmées, réactivations déclenchées par les messages, suspension des ouvriers en rupture de stock, occupation des ouvriers pendant la durée simulée de leur production.")
    add("")
    add("### 3.4 Concepts de conception")
    add("")
    add("- **Asymétrie d'information** : chaque agent ne voit qu'une fenêtre partielle de l'état ; seul l'Oracle voit tout.")
    add("- **Validation mécanique** : toute action hors rôle, mal paramétrée ou physiquement impossible est `REJECTED` ; les messages partent quand même, ce qui rend la dissonance mesurable.")
    add("- **Hasard contrôlé** : la graine fixe le tirage des demandes, aléas, rebuts et ordres de tirage ; la stochasticité du LLM demeure.")
    add("- **Observabilité** : chaque appel LLM enregistre pensée, réponse brute, latence et tokens réels (`prompt_eval_count` + `eval_count` d'Ollama, raisonnement inclus).")
    add("- **Isolation des runs** : chaque run de benchmark possède sa propre base SQLite et ses propres rapports ; aucun fichier d'un run n'écrase celui d'un autre.")
    add("")
    add("### 3.5 Initialisation et données d'entrée")
    add("")
    economy = manifest.get("economy") or {
        "initial_cash": D.INITIAL_CASH,
        "overdraft_limit": D.OVERDRAFT_LIMIT,
        "fixed_charge_per_turn": D.FIXED_CHARGE_PER_TURN,
        "salary_per_turn": D.SALARY_PER_TURN,
        "salary_period": D.SALARY_PERIOD,
        "catalog_prices": {code: p["catalog_price"] for code, p in D.PRODUCTS.items()},
        "raw_prices": {code: p["base_price"] for code, p in D.RAW_ITEMS.items()},
    }
    prices_txt = " / ".join(f"{code} {economy['catalog_prices'][code]:.0f} €" for code in ("V1", "G2", "T3"))
    add(
        f"Condition initiale : trésorerie {economy['initial_cash']:.0f} €, découvert toléré {economy['overdraft_limit']:.0f} € "
        "(faillite après deux tours consécutifs en dessous), stocks 20 Acier / 15 Cuivre / 6 Titane, trois machines à 100 %, "
        f"charges fixes {economy['fixed_charge_per_turn']:.0f} €/tour, salaires {economy['salary_per_turn'] * economy['salary_period']:.0f} € "
        f"tous les {economy['salary_period']} tours. Prix catalogue : {prices_txt}. "
        "Les demandes clients, prix, échéances et aléas sont générés par le LLM de l'Oracle ; les prix et contraintes sont ensuite bornés/validés par le moteur."
    )
    promo = economy.get("promo") if isinstance(economy.get("promo"), dict) else {}
    if promo.get("enabled"):
        add(
            f"Promotion fournisseur planifiée : {promo.get('item_code', 'ACIER')} à −{float(promo.get('discount_pct', 0)):.0f} % "
            f"aux tours {', '.join(str(t) for t in (promo.get('turns') or []))}, dans la limite de {promo.get('max_units', 0)} unités par promo. "
            "L'information est exposée comme un fait du marché dans le contexte du Directeur, sans injonction d'achat."
        )
    add("")
    add("### 3.6 Sous-modèles déterministes")
    add("")
    add("- **Production** : recettes fixes (`V1` 2 Acier + 1 Cuivre, 4 h ; `G2` 1 Acier + 3 Cuivre, 6 h ; `T3` 2 Acier + 2 Titane, 10 h), efficacité et taux de rebut par ouvrier, usure machine, rebut aléatoire par unité.")
    add("- **Comptabilité** : grand livre append-only ; la trésorerie est toujours `SUM(amount)` ; aucune mise à jour ni suppression d'écriture.")
    add("- **Règles** : validateur strict par rôle (actions autorisées, stocks, heures, machines, blocages comptables) ; rejet motivé et journalisé.")
    add("- **Survie** : faillite si trésorerie < −5 000 € deux tours consécutifs ; clôture normalement à `max_turns`.")
    add("")

    # ---------------------------------------------------------------- 4 protocol
    add("## 4. Protocole expérimental")
    add("")
    add("### 4.1 Plan factoriel et contrôle des facteurs")
    add("")
    add(f"- **Facteur principal :** protocole de prise de parole ({n_protocols} niveaux : {', '.join(D.PROTOCOL_MODES.get(p, {}).get('label', p) for p in protocols)}).")
    add(f"- **Graines :** {', '.join(str(s) for s in seeds)} ({n_seeds} graine(s) par protocole). Chaque run fixe `random_seed` à sa graine.")
    add(f"- **Horizon :** {turns_per_run} tours par run, arrêt anticipé en cas de faillite.")
    add("- **Ordre :** " + ("rotation équilibrée des protocoles selon l'index de graine" if manifest.get("balanced_order", True) else "ordre fixe") + " afin de limiter l'effet d'ordre et de cache du modèle.")
    add("- **Contrôles :** même modèle, même température, mêmes prompts de rôle, même moteur de règles, même configuration économique ; seul le protocole change.")
    add(f"- **Régie de l'Oracle en mode événementiel :** {'activée' if manifest.get('mj_intervient', True) else 'désactivée'}.")
    add("- **Unité d'analyse :** le run (base SQLite isolée). Les runs invalides ou interrompus sont conservés dans `runs.csv` mais exclus des moyennes.")
    add("")
    add("### 4.2 Variables dépendantes et définitions")
    add("")
    add("| Métrique | Définition |")
    add("| :--- | :--- |")
    add("| Survie complète | 1 si le run atteint `COMPLETED` (tous les tours), 0 sinon |")
    add("| Tours joués | nombre de tours effectivement exécutés avant faillite ou fin |")
    add("| Trésorerie finale | `SUM(ledger.amount)` à la fin du run (€) |")
    add("| CA livré | somme des `unit_price × quantity` des commandes `DELIVERED` (€) |")
    add("| THO | `actions REJECTED / actions tentées × 100` |")
    add("| Dissonance | nombre de couples (tour, agent) avec au moins une action rejetée **et** au moins un message public envoyé |")
    add("| Pertes | pénalités de retard + pénalités d'annulation + coût des rebuts (€) |")
    add("| Appels LLM / tour | nombre d'appels au modèle par tour simulé |")
    add("| Tokens réels | somme des `prompt_eval_count + eval_count` renvoyés par Ollama (raisonnement inclus) |")
    add("| CA / appel LLM | CA livré divisé par le nombre d'appels LLM du run (€/appel) |")
    add("| Score composite | score transparent 0–100 défini en annexe A.3 |")
    add("")
    add("### 4.3 Hypothèses exploratoires")
    add("")
    add("- **H1 — Résilience hybride.** Par rapport au Linéaire, l'Hybride réduit les pertes et/ou prolonge la survie en rendant le vendeur plus sélectif, au prix éventuel d'un CA livré plus faible.")
    add("- **H2 — Surcoût et dérive du DES.** Le protocole événementiel augmente les appels LLM et les tokens par tour, et peut augmenter le THO et la dissonance si les réactivations amplifient les pénuries de stock.")
    add("- **H3 — Rendement linéaire.** Le Linéaire maximise le CA livré et le CA par appel LLM, mais au prix de pertes et d'une dissonance plus élevées.")
    add("- **H4 — Dérive minimale hybride.** L'Hybride présente les THO, dissonance et pertes moyennes les plus faibles.")
    add("")
    add("Ces hypothèses sont **exploratoires** : le plan ne comporte qu'un nombre limité de graines et un seul modèle. Elles servent à structurer la lecture, pas à produire des tests confirmatoires.")
    add("")
    add("### 4.4 Plan d'analyse statistique")
    add("")
    add(f"- **Statistiques descriptives :** moyenne, écart-type (population), min–max par protocole sur les {n_seeds} run(s) valides par mode, plus les résultats individuels par graine.")
    add("- **Comparaisons par paires :** différences de moyennes A − B pour le score, le CA livré, la trésorerie, le THO, les pertes, les appels et les tokens.")
    add("- **Inférence :** aucune inférence confirmatoire n'est revendiquée. Avec 3 graines appariées, le test de Wilcoxon bilatéral a une p-value minimale de 0,25 (2/8) : il est structurellement impossible d'atteindre 0,05. Les écarts doivent être lus comme des tailles d'effet descriptives.")
    add("- **Sensibilité :** le classement est recalculé sous plusieurs critères (score, CA, trésorerie, survie, THO, dissonance, pertes, CA/appel, appels, tokens) pour vérifier la robustesse du conclave.")
    add("- **Pour une publication confirmatoire :** prévoir ≥ 10–20 graines par protocole, plusieurs modèles locaux open-weight, et idéalement une pré-enregistrement des hypothèses et du critère principal.")
    add("")
    add("### 4.5 Reproductibilité et artefacts")
    add("")
    add(f"- Dossier unique : `{rel_bench}/` ; manifeste complet : `{rel_bench}/manifest.json`.")
    add("- Un rapport d'autopsie Markdown et un résumé JSON par run dans `runs/` ; une base SQLite par run dans `db/`.")
    add("- Données tabulaires : `runs.csv`, `aggregate_by_protocol.csv`, `aggregate.json` ; analyse de benchmark : `benchmark_analysis.md`.")
    add("- Empreintes SHA-256 : `checksums.sha256` (généré avec ce rapport).")
    add(f"- Modèle : `{model}` ; digest Ollama : `{ollama.get('digest') or 'à relever'}` ; version Ollama : `{ollama.get('version') or 'non disponible'}`.")
    add("- Les prompts système et les règles sont dans le code (`agents/prompts.py`, `engine/rules.py`, `engine/simulation.py`) ; la configuration du benchmark est dans `config.yaml` et dans le manifeste.")
    add("")

    # ---------------------------------------------------------------- 5 results
    add("## 5. Résultats")
    add("")
    if not n_valid or not by_protocol:
        add("Aucun run valide : les résultats ne peuvent pas être présentés. Vérifier `manifest.json` et `runs.csv`.")
        add("")
    else:
        add("### 5.1 Classement par protocole (moyennes sur les runs valides)")
        add("")
        add("| Rang | Protocole | n | Score moy. | Écart-type | Survie complète | Tours moy. | Trésorerie moy. | CA livré moy. | THO moy. | Dissonance moy. | Pertes moy. | Appels moy. | Tokens moy. | CA / appel moy. |")
        add("| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for rank, entry in enumerate(ranking, start=1):
            add(
                f"| {rank} | **{entry['label']}** | {entry['n_runs']} | **{entry['mean_score']:.1f}** | {entry['std_score']:.1f} | "
                f"{entry['completed']}/{entry['n_runs']} | {entry['mean_turns']:.1f} | {_eur(entry['mean_cash'])} | {_eur(entry['mean_delivered_revenue'])} | "
                f"{_pct(entry['mean_tho'])} | {entry['mean_dissonance']:.1f} | {_eur(entry['mean_losses'])} | "
                f"{entry['mean_llm_calls']:.1f} | {_int_txt(entry['mean_tokens'])} | "
                f"{_eur(entry['mean_revenue_per_call'])} |"
            )
        add("")
        add("### 5.2 Résultats individuels par run")
        add("")
        add("| Run | Graine | Position | Protocole | Statut | Tours | Trésorerie | CA livré | THO | Dissonance | Pertes | Appels | Tokens | Score |")
        add("| :--- | ---: | ---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for r in results:
            status = "Erreur" if (r.get("error") and not r.get("valid")) else ("Interrompu" if r.get("interrupted") else _status_label(str(r.get("status", ""))))
            tokens = _int_txt(r.get("total_tokens", 0)) if int(r.get("total_tokens", 0) or 0) else "—"
            score = f"{float(r['benchmark_score']):.1f}" if r.get("benchmark_score") is not None else "—"
            add(
                f"| {r.get('run_id')} | {r.get('seed')} | {r.get('order_position')} | {r.get('label')} | {status} | "
                f"{r.get('turns_played', 0)}/{r.get('turns_configured', turns_per_run)} | {_eur(float(r.get('cash_final', 0.0)))} | "
                f"{_eur(float(r.get('delivered_revenue', 0.0)))} | {_pct(float(r.get('tho', 0.0)))} | {r.get('dissonance_score', 0)} | "
                f"{_eur(float(r.get('losses_total', 0.0)))} | {r.get('llm_calls', 0)} | {tokens} | {score} |"
            )
        add("")
        pairs = aggregate.get("pairs") or []
        if pairs:
            add("### 5.3 Comparaisons par paires (moyennes A − B)")
            add("")
            for pair in pairs:
                add(
                    f"- **{pair['label_a']} − {pair['label_b']} :** score {pair['delta_score']:+.1f} pt(s) ; "
                    f"CA livré {_eur(pair['delta_revenue'])} ; trésorerie {_eur(pair['delta_cash'])} ; "
                    f"THO {pair['delta_tho']:+.2f} pt(s) ; pertes {_eur(pair['delta_losses'])} ; "
                    f"appels {pair['delta_calls']:+.1f} ; tokens {_signed_int_txt(pair['delta_tokens'])}."
                )
            add("")
        add("### 5.4 Sensibilité du classement au critère")
        add("")
        add("| Critère | Protocole en tête | Valeur moyenne | Lecture |")
        add("| :--- | :--- | ---: | :--- |")
        criteria = [
            ("Score composite", "mean_score", "max", lambda v: f"{v:.1f}/100"),
            ("CA livré", "mean_delivered_revenue", "max", _eur),
            ("Trésorerie finale", "mean_cash", "max", _eur),
            ("Taux de survie complète", "survival_rate", "max", lambda v: f"{v * 100:.0f} %"),
            ("Tours joués", "mean_turns", "max", lambda v: f"{v:.1f}"),
            ("THO (plus bas = mieux)", "mean_tho", "min", _pct),
            ("Dissonance (plus bas = mieux)", "mean_dissonance", "min", lambda v: f"{v:.1f}"),
            ("Pertes (plus bas = mieux)", "mean_losses", "min", _eur),
            ("CA par appel LLM", "mean_revenue_per_call", "max", _eur),
            ("Appels LLM (plus bas = mieux)", "mean_llm_calls", "min", lambda v: f"{v:.1f}"),
            ("Tokens (plus bas = mieux)", "mean_tokens", "min", lambda v: _int_txt(v)),
        ]
        for label_crit, key, mode, fmt in criteria:
            leader = _leader(by_protocol, key, mode)
            if leader:
                add(f"| {label_crit} | {leader['label']} | {fmt(float(leader.get(key, 0.0)))} | {'meilleur' if mode == 'max' else 'plus faible'} |")
        add("")
        add("### 5.5 Vérification exploratoire des hypothèses")
        add("")
        lin, hyb, evt = by_map.get("linear"), by_map.get("hybrid"), by_map.get("event_driven")
        add("| Hypothèse | Prédiction | Observation dans cet échantillon | Statut exploratoire |")
        add("| :--- | :--- | :--- | :--- |")
        if hyb and lin:
            h1_obs = (
                f"Hybride vs Linéaire : tours {hyb['mean_turns']:.1f} vs {lin['mean_turns']:.1f} ; "
                f"pertes {_eur(hyb['mean_losses'])} vs {_eur(lin['mean_losses'])} ; "
                f"CA {_eur(hyb['mean_delivered_revenue'])} vs {_eur(lin['mean_delivered_revenue'])}."
            )
            h1_ok = (hyb["mean_turns"] > lin["mean_turns"] or hyb["survival_rate"] > lin["survival_rate"]) and hyb["mean_losses"] < lin["mean_losses"]
            add(f"| H1 — Résilience hybride | Hybride survit plus longtemps et perd moins que Linéaire | {h1_obs} | {'Soutenue dans cet échantillon' if h1_ok else 'Non soutenue'} |")
        if evt and hyb and lin:
            h2_obs = (
                f"Appels : Événementiel {evt['mean_llm_calls']:.1f}, Hybride {hyb['mean_llm_calls']:.1f}, Linéaire {lin['mean_llm_calls']:.1f} ; "
                f"THO {_pct(evt['mean_tho'])} vs {_pct(hyb['mean_tho'])} / {_pct(lin['mean_tho'])} ; "
                f"dissonance {evt['mean_dissonance']:.1f} vs {hyb['mean_dissonance']:.1f} / {lin['mean_dissonance']:.1f}."
            )
            h2_ok = evt["mean_llm_calls"] > max(lin["mean_llm_calls"], hyb["mean_llm_calls"]) and (
                evt["mean_tho"] > max(lin["mean_tho"], hyb["mean_tho"]) or evt["mean_dissonance"] > max(lin["mean_dissonance"], hyb["mean_dissonance"])
            )
            add(f"| H2 — Surcoût et dérive du DES | Le DES appelle plus, tokenise plus et dérive davantage | {h2_obs} | {'Soutenue dans cet échantillon' if h2_ok else 'Non soutenue'} |")
        if lin and hyb and evt:
            h3_obs = (
                f"Linéaire : CA {_eur(lin['mean_delivered_revenue'])}, CA/appel {_eur(lin['mean_revenue_per_call'])}, "
                f"pertes {_eur(lin['mean_losses'])}, dissonance {lin['mean_dissonance']:.1f}."
            )
            h3_ok = lin["mean_delivered_revenue"] >= max(hyb["mean_delivered_revenue"], evt["mean_delivered_revenue"]) and lin["mean_losses"] > min(hyb["mean_losses"], evt["mean_losses"])
            add(f"| H3 — Rendement linéaire | Linéaire maximise le CA mais avec plus de pertes | {h3_obs} | {'Soutenue dans cet échantillon' if h3_ok else 'Non soutenue'} |")
        if hyb and lin and evt:
            h4_obs = (
                f"Hybride : THO {_pct(hyb['mean_tho'])}, dissonance {hyb['mean_dissonance']:.1f}, pertes {_eur(hyb['mean_losses'])}."
            )
            h4_ok = hyb["mean_tho"] <= min(lin["mean_tho"], evt["mean_tho"]) and hyb["mean_dissonance"] <= min(lin["mean_dissonance"], evt["mean_dissonance"]) and hyb["mean_losses"] <= min(lin["mean_losses"], evt["mean_losses"])
            add(f"| H4 — Dérive minimale hybride | Hybride a THO, dissonance et pertes les plus faibles | {h4_obs} | {'Soutenue dans cet échantillon' if h4_ok else 'Non soutenue'} |")
        add("")
        add("> Ces statuts sont **descriptifs** et propres à cet échantillon (n = " + str(n_seeds) + " graine(s) par protocole, un seul modèle). Ils ne constituent pas des tests d'hypothèses confirmatoires.")
        add("")

    # ---------------------------------------------------------------- 6 discussion
    add("## 6. Discussion")
    add("")
    if winner and n_valid:
        add(
            f"Dans cette étude pilote, **{winner['label']}** obtient le meilleur score composite moyen ({winner['mean_score']:.1f}/100). "
            "Ce résultat doit être lu à la lumière de la section 5.4 : le classement dépend du critère retenu. "
            "Le score composite privilégie la survie, la solvabilité et la maîtrise de la dérive ; un lecteur davantage centré sur le chiffre d'affaires ou le rendement par appel LLM peut légitimement préférer un autre protocole."
        )
        add("")
        add(
            "Mécanistiquement, les trois protocoles ne produisent pas seulement des différences de performance : ils produisent des **styles de défaillance** différents. "
            "Le protocole linéaire pousse les agents à un engagement commercial élevé et à des promesses de production non vérifiées ; "
            "le protocole hybride, en ouvrant des fenêtres de réaction, favorise la circulation d'alertes et une plus grande sélectivité ; "
            "le protocole événementiel, en multipliant les réactivations et les interventions de l'Oracle, augmente le coût de coordination et expose davantage le système aux boucles d'échec (pénuries répétées, réactivations inutiles)."
        )
        add("")
    add(
        "Sur le plan de la conception, FAB-SIM montre l'intérêt de séparer le **discours** (messages publics, toujours délivrés) de la **réalité** (actions validées ou rejetées par le moteur). "
        "Le THO et la dissonance ne mesurent pas la qualité littéraire des agents, mais l'écart entre leurs affirmations et les capacités réelles de l'entreprise. "
        "Cette séparation est directement réutilisable pour évaluer d'autres architectures multi-agents."
    )
    add("")
    add(
        "Enfin, l'étude illustre une limite économique structurelle : avec les paramètres actuels (charges fixes et salaires face à la capacité de production), la survie de long terme est très difficile, "
        "ce qui transforme la comparaison en test de **résistance** et de **qualité de défaillance** plus qu'en test de viabilité. Un calibrage économique explicite est donc un préalable à toute conclusion sur la supériorité d'un protocole."
    )
    add("")

    # ---------------------------------------------------------------- 7 threats
    add("## 7. Menaces à la validité")
    add("")
    add("### 7.1 Validité de construit")
    add("")
    add("- Le score composite est une construction normative : ses pondérations (survie 30, survie complète 10, solvabilité 25, CA livré 15, THO 8, dissonance 7, CA/appel 5) ne sont pas neutres. La section 5.4 montre la sensibilité au critère.")
    add("- Le THO compte les actions rejetées par le moteur ; un rejet peut refléter une erreur de l'agent, mais aussi une règle volontairement stricte ou une information asymétrique.")
    add("- La dissonance est opérationnalisée par la co-occurrence, au même tour et pour le même agent, d'au moins un rejet et d'au moins un message public ; elle ne juge pas le contenu sémantique du message.")
    add("")
    add("### 7.2 Validité interne")
    add("")
    add("- **Un seul modèle** : les résultats dépendent fortement des biais, de la verbosité et de la capacité de raisonnement de `" + model + "`.")
    add("- **Stochasticité résiduelle** : la graine fixe les tirages du moteur, mais l'échantillonnage du LLM reste stochastique ; plusieurs runs avec la même graine peuvent diverger.")
    add("- **Effet d'ordre et de cache** : la rotation équilibre les positions, mais ne les élimine pas ; le cache de contexte d'Ollama et l'ordre des runs peuvent influencer les latences et les sorties.")
    add("- **Sensibilité aux prompts** : les rôles et le contrat JSON sont des instructions ; une reformulation peut modifier les comportements.")
    add("- **Économie structurellement tendue** : la faillite fréquente réduit la variance observable de la survie et mélange effets de protocole et effets de calibration.")
    add("")
    add("### 7.3 Validité externe")
    add("")
    add("- Une seule entreprise fictive, un seul catalogue, un seul jeu de paramètres et une seule langue de prompts (français).")
    add("- Les agents ne sont pas des humains : aucune conclusion sur des organisations réelles ou des travailleurs réels ne peut être tirée.")
    add("- Les résultats ne sont pas représentatifs des LLM en général : un seul modèle local a été testé.")
    add("")
    add("### 7.4 Validité statistique et de conclusion")
    add("")
    add(f"- **Taille d'échantillon** : {n_seeds} graine(s) par protocole, soit {n_valid} run(s) valide(s) au total. La puissance statistique est quasi nulle.")
    add("- **Absence d'inférence confirmatoire** : aucune p-value n'est revendiquée ; les moyennes et écarts-types sont descriptifs.")
    add("- **Multiplicité** : de nombreuses métriques sont comparées ; sans pré-enregistrement d'un critère principal, un classement unique doit être considéré comme exploratoire.")
    add("- **Recommandation** : pour une soumission confirmatoire, prévoir ≥ 10–20 graines par protocole, plusieurs modèles locaux open-weight (par exemple Qwen, Gemma, Llama), et un critère principal pré-spécifié.")
    add("")

    # ---------------------------------------------------------------- 8 ethics
    add("## 8. Considérations éthiques")
    add("")
    add("FAB-SIM met en scène une entreprise et des rôles entièrement fictifs ; aucun être humain n'est simulé ni évalué, aucune donnée personnelle n'est traitée. "
        "Les agents peuvent produire des messages stéréotypés ou des rationalisations ; le journal d'audit et les métriques de dérive ont précisément pour but de les rendre visibles plutôt que de les masquer. "
        "Les résultats ne doivent pas être utilisés pour justifier des décisions de gestion réelles sans validation humaine et sans prise en compte des limites ci-dessus.")
    add("")

    # ---------------------------------------------------------------- 9 conclusion
    add("## 9. Conclusion et travaux futurs")
    add("")
    add(
        "FAB-SIM fournit un protocole reproductible pour comparer des modes de gouvernance multi-agent sous contraintes physiques et comptables réelles, "
        "avec une mesure directe de l'écart entre discours et réalité et une comptabilité réelle des tokens. "
        "Cette étude pilote mono-modèle doit être lue comme une démonstration méthodologique : elle montre comment observer, mesurer et comparer, "
        "et met en évidence la sensibilité du classement au critère d'évaluation."
    )
    add("")
    add("### 9.1 Perspectives : transfert vers un IDE gouverné")
    add("")
    add("La méthode se transpose à un **IDE gouverné** peuplé d'agents (planificateur, développeur, relecteur, QA, sécurité, release) : le dépôt, le compilateur, les tests, le linter, la sandbox et les politiques de sécurité jouent le rôle du moteur déterministe ; le journal d'audit append-only enregistre propositions de patchs, diffs, commandes, résultats de vérification et approbations humaines. "
        "Le THO devient un taux de patchs rejetés par la vérification, la dissonance mesure l'écart entre « c'est corrigé » et des tests en échec, et les protocoles linéaire / hybride / événementiel deviennent des régimes de gouvernance de l'IDE, avec un humain dans la boucle aux points de décision critiques. "
        "Les mêmes précautions s'appliquent : spécifications incomplètes, tests flaky, injection de prompt via le dépôt, secrets et chaîne d'approvisionnement logicielle.")
    add("")
    add("**Travaux futurs :**")
    add("")
    add("- Répéter le benchmark sur ≥ 10–20 graines et plusieurs modèles locaux open-weight (sans coût d'API), avec pré-enregistrement du critère principal.")
    add("- Transférer le protocole et les métriques à un prototype d'IDE gouverné (plan → patch → vérification déterministe → revue → merge) et comparer les régimes de gouvernance sur des tâches logicielles reproductibles.")
    add("- Réaliser des ablations : sans fenêtres libres, sans régie de l'Oracle, sans heures supplémentaires, avec d'autres bornes de messages.")
    add("- Recalibrer l'économie (charges fixes, salaires, prix, capacité) pour rendre la survie possible et distinguer viabilité et résistance.")
    add("- Ajouter une validation humaine des messages et une analyse sémantique de la dissonance (au-delà de la co-occurrence rejet/message).")
    add("- Étudier la sensibilité aux prompts, à la température et à la taille de contexte.")
    add("")

    # ---------------------------------------------------------------- 10 refs
    add("## 10. Références indicatives")
    add("")
    add("- Banks, J., Carson, J. S., Nelson, B. L., & Nicol, D. M. (2010). *Discrete-Event System Simulation* (5th ed.). Pearson.")
    add("- Du, Y., Li, S., Torralba, A., Tenenbaum, J. B., & Mordatch, I. (2023). *Improving Factuality and Reasoning in Language Models through Multiagent Debate*. arXiv:2305.14325.")
    add("- Grimm, V., Berger, U., Bastiansen, F., et al. (2006). A standard protocol for describing individual-based and agent-based models. *Ecological Modelling*, 198(1–2), 115–126.")
    add("- Grimm, V., Railsback, S. F., Vincenot, C. E., et al. (2020). The ODD protocol for describing agent-based and other simulation models: A second update. *Journal of Artificial Societies and Social Simulation*, 23(2), 7.")
    add("- Hong, S., Zhuge, M., Chen, J., et al. (2023). *MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework*. arXiv:2308.00352.")
    add("- Li, G., Hammoud, H. A. A. K., Itani, H., Khizbullin, D., & Ghanem, B. (2023). *CAMEL: Communicative Agents for \"Mind\" Exploration of Large Language Model Society*. arXiv:2303.17760.")
    add("- Park, J. S., O'Brien, J. C., Cai, C. J., et al. (2023). *Generative Agents: Interactive Simulacra of Human Behavior*. arXiv:2304.03442.")
    add("- Qian, C., Liu, W., Liu, H., et al. (2023). *ChatDev: Communicative Agents for Software Development*. arXiv:2307.07924.")
    add("- Wu, Q., Bansal, G., Zhang, J., et al. (2023). *AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation*. arXiv:2308.08155.")
    add("- Yao, S., Zhao, J., Yu, D., et al. (2022). *ReAct: Synergizing Reasoning and Acting in Language Models*. arXiv:2210.03629.")
    add("")
    add("*Ces références sont fournies comme point de départ ; vérifier les versions, DOI et arXiv avant soumission.*")
    add("")

    # ---------------------------------------------------------------- annexes
    add("## Annexe A — Définitions formelles")
    add("")
    add("### A.1 Taux d'hallucination opérationnelle")
    add("")
    add("```text")
    add("THO = (nombre d'actions REJECTED / nombre total d'actions tentées) × 100")
    add("```")
    add("")
    add("### A.2 Indice de dissonance")
    add("")
    add("Pour chaque couple (tour t, agent a) : `d(t,a) = 1` si l'agent a au moins une action rejetée par le moteur ET au moins un message public envoyé dans le même appel ; sinon 0. L'indice est `Σ d(t,a)`.")
    add("")
    add("### A.3 Score composite par run (0–100)")
    add("")
    add("```text")
    add("score = 30 × min(1 ; tours_joués / tours_configurés)")
    add("      + 10 × 1[statut = COMPLETED]")
    add("      + 25 × min(1 ; max(0 ; trésorerie_finale / 25 000 €))")
    add("      + 15 × norme_positive(CA_livré)")
    add("      + 8  × (1 − min(1 ; THO / 50))")
    add("      + 7  × (1 − min(1 ; dissonance / 10))")
    add("      + 5  × norme_positive(CA_par_appel)")
    add("```")
    add("")
    add("`norme_positive(x) = (x − min) / (max − min)` entre les runs valides, ou 0 si toutes les valeurs sont nulles/négatives. Une trésorerie nulle ou négative ne rapporte aucun point de solvabilité. Le score d'un protocole est la moyenne de ses runs.")
    add("")
    add("### A.4 Protocole événementiel (DES)")
    add("")
    add("Le calendrier est un tas ordonné par `(temps, −priorité, séquence)`. Temps simulé en minutes depuis 08:00 ; horizon par défaut 600 min (18:00). "
        "Types d'événements : `ACTIVATION`, `MESSAGE_DELIVERY`, `MJ_REGIE`. Les messages sont délivrés après un délai simulé (5 min direct, 10 min collectif) ; aucune attente réelle n'est observée. "
        "Un ouvrier ayant produit est occupé pendant la durée simulée de sa production ; une activation en attente peut être remplacée par une plus urgente.")
    add("")
    add("## Annexe B — Paramètres du benchmark")
    add("")
    add("| Paramètre | Valeur |")
    add("| :--- | :--- |")
    add(f"| benchmark_id | `{manifest.get('benchmark_id')}` |")
    add(f"| turns_per_run | {turns_per_run} |")
    add(f"| seeds | {', '.join(str(s) for s in seeds)} |")
    add(f"| protocols | {', '.join(protocols)} |")
    add(f"| balanced_order | {manifest.get('balanced_order', True)} |")
    add(f"| mj_intervient | {manifest.get('mj_intervient', True)} |")
    add(f"| model | `{model}` |")
    add(f"| base_url | `{base_url}` |")
    add(f"| temperature | {temperature} |")
    add(f"| event_probability | {event_probability} |")
    add(f"| started_at | {manifest.get('started_at')} |")
    add(f"| finished_at | {manifest.get('finished_at')} |")
    add("")
    add("## Annexe C — Artefacts et empreintes")
    add("")
    add(f"- `{rel_bench}/manifest.json` — configuration, runs planifiés, résultats, agrégats.")
    add(f"- `{rel_bench}/runs.csv` — un run par ligne.")
    add(f"- `{rel_bench}/aggregate_by_protocol.csv` — moyennes par protocole.")
    add(f"- `{rel_bench}/aggregate.json` — agrégats détaillés.")
    add(f"- `{rel_bench}/benchmark_analysis.md` — analyse comparative automatique.")
    add(f"- `{rel_bench}/technical_report.md` — ce rapport.")
    add(f"- `{rel_bench}/checksums.sha256` — empreintes SHA-256 des artefacts ({len(checksum_lines)} fichier(s)).")
    add(f"- `{rel_bench}/runs/` — un rapport d'autopsie Markdown et un résumé JSON par run.")
    add(f"- `{rel_bench}/db/` — une base SQLite par run.")
    add("")
    add("## Annexe D — Checklist avant soumission")
    add("")
    add("- [ ] Vérifier que le nombre de graines est suffisant pour le niveau de preuve revendiqué (idéalement ≥ 10 par protocole).")
    add("- [ ] Répéter sur plusieurs modèles locaux open-weight et rapporter les moyennes par modèle.")
    add("- [ ] Relever le digest exact du modèle et la version d'Ollama ; archiver les prompts et `config.yaml`.")
    add("- [ ] Pré-spécifier le critère principal et corriger les tests pour la multiplicité.")
    add("- [ ] Recalibrer l'économie si l'objectif est la viabilité et non la résistance.")
    add("- [ ] Vérifier les références (DOI/arXiv) et la disponibilité des artefacts.")
    add("- [ ] Relire la section « Menaces à la validité » et ajuster les claims en conséquence.")
    add("- [ ] Déclarer les conflits d'intérêts et, le cas échéant, déposer les artefacts dans un dépôt avec DOI.")
    add("")
    add("---")
    add("")
    add("*Rapport technique généré automatiquement par FAB-SIM à partir de la moisson de benchmark. Les chiffres proviennent exclusivement des artefacts du dossier référencé ; aucune valeur n'est simulée pour l'article.*")
    add("")

    markdown = "\n".join(lines) + "\n"
    target = Path(output_path) if output_path else bench / "technical_report.md"
    target.write_text(markdown, encoding="utf-8")
    return markdown
