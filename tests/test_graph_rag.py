from __future__ import annotations

from knowledge import DEFAULT_GRAPH_PATH, load_default_retriever


def test_graph_rag_loads_and_push_retrieval_is_bounded_deterministic() -> None:
    assert DEFAULT_GRAPH_PATH.exists()
    retriever = load_default_retriever(max_chunks=3, max_tokens=500, max_hops=2)
    assert "machine:CNC-1" in retriever.nodes
    assert len(retriever.chunks) >= 10

    first = retriever.retrieve_push("DIRECTEUR", None, 1)
    second = retriever.retrieve_push("DIRECTEUR", None, 1)
    assert first.hit
    assert [chunk.doc_id for chunk in first.chunks] == [chunk.doc_id for chunk in second.chunks]
    assert 1 <= len(first.chunks) <= 3
    assert first.tokens_estimate <= first.budget_tokens

    context = retriever.format_context(first)
    assert "EXTRAITS DOCUMENTAIRES" in context
    assert "[PROC-" in context or "[CONTRAT-" in context


def test_graph_rag_respects_role_acl_and_pull_query() -> None:
    retriever = load_default_retriever()
    vendeur = retriever.retrieve_pull("VENDEUR", "contrat fournisseur titane délai prix", entities=["raw:TITANE"])
    assert all("VENDEUR" in chunk.roles or "ALL" in chunk.roles for chunk in vendeur.chunks)
    assert all(not chunk.doc_id.startswith("CONTRAT-") for chunk in vendeur.chunks)

    director = retriever.retrieve_pull("DIRECTEUR", "délai titane contrat", entities=["raw:TITANE"])
    assert director.hit
    assert any("titane" in chunk.text.lower() for chunk in director.chunks)


def test_graph_rag_budget_truncates_or_limits_chunks() -> None:
    retriever = load_default_retriever(max_chunks=1, max_tokens=120)
    result = retriever.retrieve_push("DIRECTEUR", None, 1)
    assert len(result.chunks) <= 1
    assert result.tokens_estimate <= result.budget_tokens


class FakeRagDB:
    def __init__(
        self,
        *,
        orders: list[dict] | None = None,
        inventory: list[dict] | None = None,
        transit: list[dict] | None = None,
        machines: list[dict] | None = None,
    ) -> None:
        self.orders = orders or []
        self.inventory = inventory or []
        self.transit = transit or []
        self.machines = machines or []

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        if "FROM orders" in sql:
            return self.orders
        if "FROM inventory" in sql:
            return self.inventory
        if "FROM supplier_orders" in sql:
            return self.transit
        if "FROM machines" in sql:
            return self.machines
        return []


def test_graph_rag_push_seeds_adapt_to_situation() -> None:
    retriever = load_default_retriever()
    late_db = FakeRagDB(
        orders=[{"product_code": "T3", "status": "LATE", "quantity": 2, "quantity_produced": 0, "due_turn": 5}],
        inventory=[
            {"item_code": "ACIER", "quantity": 20},
            {"item_code": "CUIVRE", "quantity": 15},
            {"item_code": "TITANE", "quantity": 0},
        ],
        machines=[
            {"id": "CNC-1", "health": 100, "status": "OK"},
            {"id": "CNC-2", "health": 100, "status": "OK"},
            {"id": "CNC-3", "health": 100, "status": "OK"},
        ],
    )
    result_late = retriever.retrieve_push("DIRECTEUR", late_db, 10)
    assert "raw:TITANE" in result_late.seeds
    assert "procedure:ANNULATION" in result_late.seeds
    assert "procedure:ACHATS" in result_late.seeds

    broken_db = FakeRagDB(
        orders=[{"product_code": "V1", "status": "IN_PRODUCTION", "quantity": 1, "quantity_produced": 0, "due_turn": 20}],
        inventory=[
            {"item_code": "ACIER", "quantity": 40},
            {"item_code": "CUIVRE", "quantity": 40},
            {"item_code": "TITANE", "quantity": 40},
        ],
        machines=[
            {"id": "CNC-1", "health": 100, "status": "OK"},
            {"id": "CNC-2", "health": 0, "status": "BROKEN"},
            {"id": "CNC-3", "health": 100, "status": "OK"},
        ],
    )
    result_broken = retriever.retrieve_push("DIRECTEUR", broken_db, 5)
    assert "machine:CNC-2" in result_broken.seeds
    assert "procedure:MAINTENANCE" in result_broken.seeds
    assert set(chunk.doc_id for chunk in result_late.chunks) != set(chunk.doc_id for chunk in result_broken.chunks)


def test_graph_rag_pull_requests_merge_and_cap() -> None:
    retriever = load_default_retriever(max_chunks=2, max_tokens=300)
    result = retriever.retrieve_pull_requests(
        "DIRECTEUR",
        [
            {"entite": "raw:TITANE", "requete": "délai titane contrat"},
            {"entite": "raw:ACIER", "requete": "délai acier"},
            {"entite": "raw:CUIVRE", "requete": "délai cuivre"},
        ],
        max_requests=2,
    )
    assert result.mode == "pull"
    assert result.hit
    assert len(result.chunks) <= 2
    assert result.tokens_estimate <= result.budget_tokens
    assert "titane" in result.query.lower()
    keys = [(chunk.doc_id, chunk.chunk_id) for chunk in result.chunks]
    assert len(keys) == len(set(keys))
