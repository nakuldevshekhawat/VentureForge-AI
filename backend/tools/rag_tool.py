"""
VentureForge AI — RAG Tool
The tool interface used by all sub-agents for knowledge-base retrieval.
Returns assembled context text + structured citations for XAI.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from backend.rag.retriever import Retriever, RetrievedChunk

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class Citation:
    chunk_id: str
    document: str
    corpus_type: str
    relevance_score: float
    excerpt: str
    source: str = ""


@dataclass
class RagResult:
    context_text: str                    # assembled context injected into prompt
    citations: list[Citation]            # structured citations for XAI
    chunks_retrieved: int = 0
    query: str = ""


# ---------------------------------------------------------------------------
# Module-level retriever (singleton)
# ---------------------------------------------------------------------------

_retriever: Retriever | None = None


def _get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever


# ---------------------------------------------------------------------------
# RAG Tool function
# ---------------------------------------------------------------------------


async def rag_retrieve(
    query: str,
    corpus_type: str | None = None,
    top_k: int = 5,
    mmr_lambda: float = 0.6,
) -> RagResult:
    """
    Semantic retrieval tool used by all sub-agents.

    Args:
        query: Natural-language search query.
        corpus_type: One of "startup_playbooks", "market_reports",
                     "financial_benchmarks", "legal_regulatory",
                     "pitch_examples", "competitor_profiles".
                     Pass None to search across all corpora.
        top_k: Number of chunks to return after MMR re-ranking.
        mmr_lambda: Diversity-relevance tradeoff (0=diverse, 1=relevant).

    Returns:
        RagResult with formatted context and citations list.
    """
    retriever = _get_retriever()

    try:
        chunks: list[RetrievedChunk] = await retriever.retrieve(
            query=query,
            corpus_filter=corpus_type,
            top_k_candidates=min(top_k * 3, 20),
            top_k_final=top_k,
            mmr_lambda=mmr_lambda,
        )
    except Exception as exc:
        logger.error("RAG retrieve failed for query '%s': %s", query[:60], exc)
        return RagResult(
            context_text="[Knowledge base unavailable — proceeding with general knowledge]",
            citations=[],
            chunks_retrieved=0,
            query=query,
        )

    if not chunks:
        logger.warning("No chunks found for query: '%s' corpus: %s", query[:60], corpus_type)
        return RagResult(
            context_text="[No relevant knowledge base entries found]",
            citations=[],
            chunks_retrieved=0,
            query=query,
        )

    # Assemble context text: numbered list of chunks with source attribution
    context_parts: list[str] = []
    citations: list[Citation] = []

    for i, chunk in enumerate(chunks, start=1):
        context_parts.append(
            f"[{i}] Source: {chunk.document_title} ({chunk.corpus_type})\n{chunk.text}"
        )
        citations.append(
            Citation(
                chunk_id=chunk.chunk_id,
                document=chunk.document_title,
                corpus_type=chunk.corpus_type,
                relevance_score=round(chunk.relevance_score, 4),
                excerpt=chunk.excerpt,
                source=chunk.source,
            )
        )

    context_text = "\n\n---\n\n".join(context_parts)

    return RagResult(
        context_text=context_text,
        citations=citations,
        chunks_retrieved=len(chunks),
        query=query,
    )
