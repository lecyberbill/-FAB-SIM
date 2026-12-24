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
