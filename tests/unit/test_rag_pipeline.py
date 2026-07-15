"""
Unit tests for the RAG pipeline — ingestion, chunking, and retrieval.
"""
from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.rag.ingestion import Chunk, DocumentIngester, RawDocument


# ---------------------------------------------------------------------------
# DocumentIngester tests
# ---------------------------------------------------------------------------


def test_load_documents_from_directory():
    """Should load all .md files and infer corpus_type from parent directory."""
    ingester = DocumentIngester()

    with tempfile.TemporaryDirectory() as tmp:
        corpus_dir = Path(tmp) / "market_reports"
        corpus_dir.mkdir()
        (corpus_dir / "test.md").write_text("# Test\n\nSaaS market is growing.", encoding="utf-8")

        docs = ingester.load_documents(tmp)

    assert len(docs) == 1
    assert docs[0].corpus_type == "market_reports"
    assert "SaaS market is growing" in docs[0].text


def test_chunk_documents_basic_split():
    """chunk_documents should split long text into overlapping chunks."""
    ingester = DocumentIngester()

    long_text = "word " * 300  # ~1500 chars
    doc = RawDocument(
        text=long_text,
        source="test/doc.md",
        corpus_type="startup_playbooks",
        document_title="Test Doc",
    )
    chunks = ingester.chunk_documents([doc], chunk_size=512, overlap=64)

    assert len(chunks) > 1
    for chunk in chunks:
        assert isinstance(chunk, Chunk)
        assert len(chunk.text) <= 512 + 64  # allow a bit of overlap
        assert chunk.corpus_type == "startup_playbooks"


def test_chunk_documents_preserves_short_text():
    """Short documents should produce exactly one chunk."""
    ingester = DocumentIngester()
    doc = RawDocument(
        text="Short document under chunk size.",
        source="test.md",
        corpus_type="legal_regulatory",
        document_title="Short",
    )
    chunks = ingester.chunk_documents([doc])
    assert len(chunks) == 1
    assert chunks[0].text == "Short document under chunk size."


def test_infer_industry_tags():
    """Tags should be inferred from document content."""
    ingester = DocumentIngester()
    tags = ingester._infer_industry_tags("SaaS subscription MRR ARR churn", "market_reports")
    assert "saas" in tags


# ---------------------------------------------------------------------------
# Retriever MMR tests
# ---------------------------------------------------------------------------


def test_mmr_selects_diverse_chunks():
    """MMR should prefer diverse chunks over redundant ones."""
    from backend.rag.retriever import Retriever, RetrievedChunk

    retriever = Retriever.__new__(Retriever)  # skip __init__

    candidates = [
        RetrievedChunk("c1", "SaaS market India text 1", "s1", "market_reports", "Doc A", 0.95),
        RetrievedChunk("c2", "SaaS market India text 2", "s1", "market_reports", "Doc A", 0.90),  # same doc = redundant
        RetrievedChunk("c3", "Legal entity types startup", "s2", "legal_regulatory", "Doc B", 0.80),
        RetrievedChunk("c4", "Financial benchmarks unit economics", "s3", "financial_benchmarks", "Doc C", 0.75),
        RetrievedChunk("c5", "Pitch deck structure investor", "s4", "pitch_examples", "Doc D", 0.70),
    ]

    selected = retriever._mmr_select(
        query_vector=[0.1] * 10,
        candidates=candidates,
        top_k=3,
        mmr_lambda=0.6,
    )

    # Should have selected 3 chunks
    assert len(selected) == 3
    # First selected should be highest relevance
    assert selected[0].chunk_id == "c1"
    # Should not select both c1 and c2 (same document — redundant)
    selected_ids = {c.chunk_id for c in selected}
    assert not ({"c1", "c2"}.issubset(selected_ids)), "MMR should avoid selecting two chunks from same document"


# ---------------------------------------------------------------------------
# RAG Tool tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_rag_retrieve_returns_result_on_empty_db():
    """rag_retrieve should gracefully return empty result when no chunks found."""
    from backend.tools.rag_tool import rag_retrieve

    with patch("backend.tools.rag_tool._get_retriever") as mock_get:
        mock_retriever = MagicMock()
        mock_retriever.retrieve = AsyncMock(return_value=[])
        mock_get.return_value = mock_retriever

        result = await rag_retrieve("test query")

    assert result.chunks_retrieved == 0
    assert "No relevant" in result.context_text
    assert result.citations == []
