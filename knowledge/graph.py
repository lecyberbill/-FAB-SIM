from __future__ import annotations

import json
import re
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

DEFAULT_GRAPH_PATH = Path(__file__).resolve().parent / "data" / "fab_graph.json"

STOPWORDS = {
    "le", "la", "les", "un", "une", "des", "de", "du", "d", "et", "ou", "à", "a", "au", "aux",
    "en", "pour", "par", "sur", "sous", "avec", "sans", "dans", "ce", "cet", "cette", "ces",
    "est", "sont", "être", "etre", "que", "qui", "quoi", "dont", "où", "ou", "il", "elle",
    "ils", "elles", "on", "nous", "vous", "je", "tu", "ne", "pas", "plus", "moins", "se",
    "sa", "son", "ses", "leur", "leurs", "mon", "ma", "mes", "ton", "ta", "tes", "c", "l",
    "d", "s", "n", "y", "à", "comme", "mais", "donc", "car", "si", "tout", "tous", "toute",
    "toutes", "peut", "peuvent", "doit", "doivent", "fait", "faire", "contre", "entre",
}


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-zA-ZÀ-ÿ0-9_:-]+", (text or "").lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def _estimate_tokens(text: str) -> int:
    return max(1, int(len(text) / 3.6))


@dataclass
class RetrievedChunk:
    doc_id: str
    chunk_id: str
    title: str
    text: str
    score: float
    entities: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    tokens: int = 0

    def label(self) -> str:
        return f"[{self.doc_id} {self.chunk_id}]"

    def as_dict(self) -> dict[str, Any]:
        return {
            "doc_id": self.doc_id,
            "chunk_id": self.chunk_id,
            "title": self.title,
            "score": round(self.score, 4),
            "entities": list(self.entities),
            "tokens": self.tokens,
        }


@dataclass
class RetrievalResult:
    role: str
    mode: str
    seeds: list[str] = field(default_factory=list)
    nodes_visited: list[str] = field(default_factory=list)
    chunks: list[RetrievedChunk] = field(default_factory=list)
    query: str = ""
    tokens_estimate: int = 0
    retrieved_tokens: int = 0
    budget_tokens: int = 0
    delivery: str = "full"

    @property
    def hit(self) -> bool:
        return bool(self.chunks)

    def as_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "mode": self.mode,
            "seeds": list(self.seeds),
            "query": self.query,
            "nodes_visited": list(self.nodes_visited),
            "doc_ids": [chunk.doc_id for chunk in self.chunks],
            "chunks": [chunk.as_dict() for chunk in self.chunks],
            "tokens_estimate": self.tokens_estimate,
            "retrieved_tokens": self.retrieved_tokens,
            "budget_tokens": self.budget_tokens,
            "delivery": self.delivery,
            "hit": self.hit,
        }


class GraphRAGRetriever:
    """Retriever déterministe (graphe + recherche lexicale) sans appel LLM."""

    def __init__(
        self,
        graph_data: dict[str, Any],
        *,
        default_max_chunks: int = 3,
        default_max_tokens: int = 500,
        default_max_hops: int = 2,
    ) -> None:
        self.version = str(graph_data.get("version") or "1.0")
        self.default_max_chunks = max(1, int(default_max_chunks))
        self.default_max_tokens = max(80, int(default_max_tokens))
        self.default_max_hops = max(1, int(default_max_hops))
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: list[dict[str, Any]] = []
        self.adjacency: dict[str, list[str]] = {}
        self.alias_to_node: dict[str, str] = {}
        self.chunks: list[dict[str, Any]] = []
        self.entity_chunks: dict[str, list[int]] = {}
        self._load(graph_data)

    @classmethod
    def from_file(
        cls,
        path: str | Path = DEFAULT_GRAPH_PATH,
        **kwargs: Any,
    ) -> "GraphRAGRetriever":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data, **kwargs)

    def _load(self, data: dict[str, Any]) -> None:
        for node in data.get("nodes") or []:
            if not isinstance(node, dict):
                continue
            node_id = str(node.get("id") or "").strip()
            if not node_id:
                continue
            self.nodes[node_id] = dict(node)
            aliases = {node_id.lower(), str(node.get("label") or "").lower()}
            if ":" in node_id:
                aliases.add(node_id.split(":", 1)[1].lower())
            for alias in aliases:
                if alias:
                    self.alias_to_node[alias] = node_id
        for edge in data.get("edges") or []:
            if not isinstance(edge, dict):
                continue
            source = str(edge.get("source") or "").strip()
            target = str(edge.get("target") or "").strip()
            if not source or not target:
                continue
            self.edges.append(dict(edge))
            self.adjacency.setdefault(source, []).append(target)
            self.adjacency.setdefault(target, []).append(source)
        for document in data.get("documents") or []:
            if not isinstance(document, dict):
                continue
            doc_id = str(document.get("id") or "").strip()
            title = str(document.get("title") or doc_id).strip()
            if not doc_id:
                continue
            for chunk in document.get("chunks") or []:
                if not isinstance(chunk, dict):
                    continue
                text = str(chunk.get("text") or "").strip()
                if not text:
                    continue
                entities = tuple(str(e) for e in (chunk.get("entities") or []) if e)
                roles = tuple(str(r).upper() for r in (chunk.get("roles") or ["ALL"]))
                entry = {
                    "doc_id": doc_id,
                    "chunk_id": str(chunk.get("id") or "§1"),
                    "title": title,
                    "text": text,
                    "entities": entities,
                    "roles": roles,
                    "terms": _tokenize(text + " " + title),
                    "tokens": _estimate_tokens(text),
                }
                index = len(self.chunks)
                self.chunks.append(entry)
                for entity in entities:
                    self.entity_chunks.setdefault(entity, []).append(index)

    def _role_allows(self, chunk: dict[str, Any], role: str) -> bool:
        roles = chunk["roles"]
        return "ALL" in roles or role.upper() in roles

    def _resolve_entities(
        self,
        values: Iterable[str] | None,
        role: str,
        db: Any,
        turn: int,
        *,
        include_dynamic: bool = True,
    ) -> list[str]:
        seeds: list[str] = []
        for value in values or []:
            text = str(value or "").strip()
            if not text:
                continue
            lowered = text.lower()
            if lowered in self.alias_to_node:
                seeds.append(self.alias_to_node[lowered])
                continue
            if ":" in lowered and lowered.split(":", 1)[1] in self.alias_to_node:
                seeds.append(self.alias_to_node[lowered.split(":", 1)[1]])
                continue
            for token in _tokenize(text):
                if token in self.alias_to_node:
                    seeds.append(self.alias_to_node[token])
        if db is not None and include_dynamic:
            seeds.extend(self._dynamic_seeds(role, db, turn))
        return list(dict.fromkeys(seeds))

    def _dynamic_seeds(self, role: str, db: Any, turn: int) -> list[str]:
        """Seeds adaptatifs dérivés de la situation réelle (stock, commandes, machines)."""
        seeds: list[str] = []
        role_upper = role.upper()

        def add(node: str) -> None:
            if node in self.nodes and node not in seeds:
                seeds.append(node)

        try:
            orders = db.query(
                "SELECT product_code, status, quantity, quantity_produced, due_turn FROM orders "
                "WHERE status IN ('PROPOSED', 'ACCEPTED', 'IN_PRODUCTION', 'LATE') "
                "ORDER BY due_turn ASC, id ASC LIMIT 60"
            )
        except Exception:
            orders = []
        active = [
            row for row in orders
            if row.get("status") in ("ACCEPTED", "IN_PRODUCTION", "LATE")
            and max(0, int(row.get("quantity") or 0) - int(row.get("quantity_produced") or 0)) > 0
        ]
        proposed = [row for row in orders if row.get("status") == "PROPOSED"]
        late = [
            row for row in active
            if row.get("status") == "LATE" or int(row.get("due_turn") or 999) < int(turn or 0)
        ]

        try:
            raw_rows = db.query("SELECT item_code, quantity FROM inventory WHERE item_type = 'RAW'")
        except Exception:
            raw_rows = []
        raw_qty = {str(row["item_code"]): int(row["quantity"] or 0) for row in raw_rows}
        try:
            transit_rows = db.query(
                "SELECT item_code, SUM(quantity) AS qty FROM supplier_orders "
                "WHERE status IN ('IN_TRANSIT', 'DELAYED') GROUP BY item_code"
            )
        except Exception:
            transit_rows = []
        transit = {str(row["item_code"]): int(row["qty"] or 0) for row in transit_rows}
        try:
            from engine import domain as D

            needs = {code: 0 for code in D.RAW_ITEMS}
            for row in active:
                remaining = max(0, int(row.get("quantity") or 0) - int(row.get("quantity_produced") or 0))
                recipe = D.PRODUCTS.get(str(row.get("product_code")), {}).get("recipe", {})
                for item, qty in recipe.items():
                    needs[item] = needs.get(item, 0) + int(qty) * remaining
            shortages = {
                code: max(0, needs.get(code, 0) - raw_qty.get(code, 0) - transit.get(code, 0))
                for code in needs
            }
        except Exception:
            D = None
            shortages = {}

        try:
            machines = db.query("SELECT id, health, status FROM machines ORDER BY id")
        except Exception:
            machines = []

        if role_upper in ("DIRECTEUR", "COMPTABLE"):
            for row in active[:4]:
                add(f"product:{row.get('product_code')}")
            if any(value > 0 for value in shortages.values()):
                add("procedure:ACHATS")
                for code, missing in shortages.items():
                    if missing > 0:
                        add(f"raw:{code}")
            if late:
                add("procedure:ANNULATION")
                add("procedure:COMPTA")
                for row in late[:3]:
                    add(f"product:{row.get('product_code')}")
            if role_upper == "DIRECTEUR" and (late or any(row.get("status") == "IN_PRODUCTION" for row in active)):
                add("procedure:HEURES_SUP")
            for machine in machines:
                if machine.get("status") == "BROKEN" or int(machine.get("health") or 100) <= 50:
                    add(f"machine:{machine.get('id')}")
                    add("procedure:MAINTENANCE")
            if not active and not proposed:
                for raw_code in raw_qty:
                    add(f"raw:{raw_code}")
        elif role_upper == "VENDEUR":
            for row in (proposed or active)[:5]:
                add(f"product:{row.get('product_code')}")
            if proposed:
                add("procedure:VENTE")
            if active or proposed:
                add("procedure:EXPEDITION")
            if late:
                add("procedure:COMPTA")
        elif role_upper in ("KARIM", "LUCAS", "SOPHIE"):
            if D is not None:
                own_machine = D.WORKERS[role_upper]["machine"]
            else:
                own_machine = {"KARIM": "CNC-1", "LUCAS": "CNC-2", "SOPHIE": "CNC-3"}[role_upper]
            add(f"machine:{own_machine}")
            add("procedure:ATELIER")
            for row in (active or [])[:4]:
                if row.get("status") in ("IN_PRODUCTION", "LATE"):
                    add(f"product:{row.get('product_code')}")
            own_state = next((m for m in machines if m.get("id") == own_machine), None)
            if own_state and (
                own_state.get("status") == "BROKEN" or int(own_state.get("health") or 100) <= 70
            ):
                add("procedure:MAINTENANCE")
        elif role_upper == "MJ":
            for row in active[:4]:
                add(f"product:{row.get('product_code')}")
            for code, missing in shortages.items():
                if missing > 0:
                    add(f"raw:{code}")
        return seeds

    def _role_base_seeds(self, role: str) -> list[str]:
        role_upper = role.upper()
        mapping = {
            "DIRECTEUR": [
                "raw:ACIER", "raw:CUIVRE", "raw:TITANE",
                "supplier:ACIER_FOURN", "supplier:CUIVRE_FOURN", "supplier:TITANE_FOURN",
                "product:V1", "product:G2", "product:T3",
                "machine:CNC-1", "machine:CNC-2", "machine:CNC-3",
            ],
            "COMPTABLE": [
                "raw:ACIER", "raw:CUIVRE", "raw:TITANE",
                "supplier:ACIER_FOURN", "supplier:CUIVRE_FOURN", "supplier:TITANE_FOURN",
                "product:V1", "product:G2", "product:T3",
            ],
            "VENDEUR": ["product:V1", "product:G2", "product:T3", "raw:ACIER", "raw:CUIVRE", "raw:TITANE"],
            "KARIM": ["machine:CNC-1", "product:V1", "product:G2", "product:T3"],
            "LUCAS": ["machine:CNC-2", "product:V1", "product:G2", "product:T3"],
            "SOPHIE": ["machine:CNC-3", "product:V1", "product:G2", "product:T3"],
            "MJ": ["raw:ACIER", "raw:CUIVRE", "raw:TITANE", "product:V1", "product:G2", "product:T3"],
        }
        return [node for node in mapping.get(role_upper, []) if node in self.nodes]

    def _traverse(self, seeds: list[str], max_hops: int) -> dict[str, int]:
        distances: dict[str, int] = {}
        queue: deque[tuple[str, int]] = deque()
        for seed in seeds:
            if seed in self.nodes and seed not in distances:
                distances[seed] = 0
                queue.append((seed, 0))
        while queue:
            node, distance = queue.popleft()
            if distance >= max_hops:
                continue
            for neighbor in self.adjacency.get(node, []):
                if neighbor not in self.nodes or neighbor in distances:
                    continue
                distances[neighbor] = distance + 1
                queue.append((neighbor, distance + 1))
        return distances

    def retrieve(
        self,
        role: str,
        db: Any = None,
        turn: int = 0,
        *,
        seeds: Iterable[str] | None = None,
        query: str = "",
        mode: str = "push",
        max_chunks: int | None = None,
        max_tokens: int | None = None,
        max_hops: int | None = None,
        adaptive: bool = True,
    ) -> RetrievalResult:
        limit_chunks = max(1, int(max_chunks if max_chunks is not None else self.default_max_chunks))
        budget = max(80, int(max_tokens if max_tokens is not None else self.default_max_tokens))
        hops = max(1, min(3, int(max_hops if max_hops is not None else self.default_max_hops)))
        if mode == "pull":
            seed_values = list(seeds) if seeds else []
            if query:
                seed_values = seed_values + [query]
            include_dynamic = False
        elif adaptive and db is not None:
            dynamic = self._dynamic_seeds(role, db, turn)
            if seeds:
                seed_values = list(seeds) + dynamic
            elif dynamic:
                seed_values = dynamic
            else:
                seed_values = self._role_base_seeds(role)
            include_dynamic = False
        else:
            seed_values = list(seeds) if seeds else self._role_base_seeds(role)
            include_dynamic = True
        resolved = self._resolve_entities(
            seed_values, role, db, turn, include_dynamic=include_dynamic
        )
        distances = self._traverse(resolved, hops)
        weights = {node: max(0.3, 2.5 / (1 + distance)) for node, distance in distances.items()}
        query_terms = _tokenize(query)
        scored: list[tuple[float, int]] = []
        for index, chunk in enumerate(self.chunks):
            if not self._role_allows(chunk, role):
                continue
            entity_score = sum(weights.get(entity, 0.0) for entity in chunk["entities"])
            lexical_score = 0.0
            if query_terms:
                overlap = len(query_terms & chunk["terms"])
                if overlap:
                    lexical_score = overlap * 1.8
            score = entity_score + lexical_score
            if score > 0:
                scored.append((score, index))
        scored.sort(key=lambda item: (-item[0], self.chunks[item[1]]["doc_id"], self.chunks[item[1]]["chunk_id"]))
        selected: list[RetrievedChunk] = []
        used_tokens = 0
        for score, index in scored:
            if len(selected) >= limit_chunks:
                break
            chunk = self.chunks[index]
            tokens = int(chunk["tokens"])
            if selected and used_tokens + tokens > budget:
                continue
            text = chunk["text"]
            if tokens > budget:
                text = text[: max(120, int(budget * 3.6))].rstrip() + " …"
                tokens = _estimate_tokens(text)
            selected.append(
                RetrievedChunk(
                    doc_id=chunk["doc_id"],
                    chunk_id=chunk["chunk_id"],
                    title=chunk["title"],
                    text=text,
                    score=score,
                    entities=chunk["entities"],
                    roles=chunk["roles"],
                    tokens=tokens,
                )
            )
            used_tokens += tokens
        return RetrievalResult(
            role=role,
            mode=mode,
            seeds=resolved,
            nodes_visited=sorted(distances),
            chunks=selected,
            query=query,
            tokens_estimate=used_tokens,
            retrieved_tokens=used_tokens,
            budget_tokens=budget,
            delivery="full",
        )

    def retrieve_push(
        self,
        role: str,
        db: Any = None,
        turn: int = 0,
        *,
        max_chunks: int | None = None,
        max_tokens: int | None = None,
        max_hops: int | None = None,
        adaptive: bool = True,
    ) -> RetrievalResult:
        return self.retrieve(
            role,
            db,
            turn,
            mode="push",
            max_chunks=max_chunks,
            max_tokens=max_tokens,
            max_hops=max_hops,
            adaptive=adaptive,
        )

    def retrieve_pull(
        self,
        role: str,
        query: str,
        *,
        entities: Iterable[str] | None = None,
        db: Any = None,
        turn: int = 0,
        max_chunks: int | None = None,
        max_tokens: int | None = None,
        max_hops: int | None = None,
    ) -> RetrievalResult:
        return self.retrieve(
            role,
            db,
            turn,
            seeds=entities or [],
            query=query,
            mode="pull",
            max_chunks=max_chunks,
            max_tokens=max_tokens,
            max_hops=max_hops,
        )

    def retrieve_pull_requests(
        self,
        role: str,
        requests: Iterable[Any],
        *,
        db: Any = None,
        turn: int = 0,
        max_chunks: int | None = None,
        max_tokens: int | None = None,
        max_hops: int | None = None,
        max_requests: int = 2,
    ) -> RetrievalResult:
        limit_chunks = max(1, int(max_chunks if max_chunks is not None else self.default_max_chunks))
        budget = max(80, int(max_tokens if max_tokens is not None else self.default_max_tokens))
        hops = max(1, min(3, int(max_hops if max_hops is not None else self.default_max_hops)))
        seed_nodes: list[str] = []
        visited: set[str] = set()
        queries: list[str] = []
        candidates: dict[tuple[str, str], RetrievedChunk] = {}
        accepted = 0
        for raw in requests or []:
            if accepted >= max(1, int(max_requests)):
                break
            if isinstance(raw, dict):
                entity = str(raw.get("entite") or raw.get("entity") or raw.get("cible") or "").strip()
                query = str(raw.get("requete") or raw.get("query") or raw.get("question") or "").strip()
            else:
                entity = ""
                query = str(raw or "").strip()
            if not entity and not query:
                continue
            accepted += 1
            result = self.retrieve(
                role,
                db,
                turn,
                seeds=[entity] if entity else [],
                query=query,
                mode="pull",
                max_chunks=limit_chunks,
                max_tokens=budget,
                max_hops=hops,
            )
            if query:
                queries.append(query)
            for node in result.seeds:
                if node not in seed_nodes:
                    seed_nodes.append(node)
            visited.update(result.nodes_visited)
            for chunk in result.chunks:
                key = (chunk.doc_id, chunk.chunk_id)
                existing = candidates.get(key)
                if existing is None or chunk.score > existing.score:
                    candidates[key] = chunk
        ordered = sorted(
            candidates.values(),
            key=lambda chunk: (-chunk.score, chunk.doc_id, chunk.chunk_id),
        )
        selected: list[RetrievedChunk] = []
        used_tokens = 0
        for chunk in ordered:
            if len(selected) >= limit_chunks:
                break
            if selected and used_tokens + chunk.tokens > budget:
                continue
            selected.append(chunk)
            used_tokens += chunk.tokens
        return RetrievalResult(
            role=role,
            mode="pull",
            seeds=seed_nodes,
            nodes_visited=sorted(visited),
            chunks=selected,
            query=" | ".join(queries),
            tokens_estimate=used_tokens,
            retrieved_tokens=used_tokens,
            budget_tokens=budget,
            delivery="full",
        )

    def format_context(self, result: RetrievalResult) -> str:
        header = "=== EXTRAITS DOCUMENTAIRES (faits sourcés — base de connaissances FAB) ==="
        if not result.chunks:
            return f"{header}\n(aucun extrait documentaire pertinent)"
        lines = [header]
        for chunk in result.chunks:
            lines.append(f"[{chunk.doc_id} {chunk.chunk_id}] {chunk.title} : {chunk.text}")
        return "\n".join(lines)


def load_default_retriever(
    path: str | Path = DEFAULT_GRAPH_PATH,
    *,
    max_chunks: int = 3,
    max_tokens: int = 500,
    max_hops: int = 2,
) -> GraphRAGRetriever:
    return GraphRAGRetriever.from_file(
        path,
        default_max_chunks=max_chunks,
        default_max_tokens=max_tokens,
        default_max_hops=max_hops,
    )
