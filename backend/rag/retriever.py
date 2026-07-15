"""
VentureForge AI — Retriever
Milvus ANN search + Maximal Marginal Relevance (MMR) re-ranking.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    source: str
    corpus_type: str
    document_title: str
    relevance_score: float
    industry_tags: list[str] = field(default_factory=list)

    @property
    def excerpt(self) -> str:
        """First 200 characters for display in citations."""
        return self.text[:200].replace("\n", " ").strip()


class Retriever:
    """
    Two-stage retrieval:
    1. ANN search in Milvus (top_k_candidates)
    2. MMR re-ranking to top_k_final
    """

    def __init__(self) -> None:
        from backend.rag.embedder import Embedder
        from backend.db.milvus_client import get_milvus_client

        self._embedder = Embedder()
        self._milvus = get_milvus_client()

    async def retrieve(
        self,
        query: str,
        corpus_filter: str | None = None,
        top_k_candidates: int = 10,
        top_k_final: int = 5,
        mmr_lambda: float = 0.6,
    ) -> list[RetrievedChunk]:
        """
        Retrieve top_k_final diverse, relevant chunks for query.

        mmr_lambda: 0.0 = maximum diversity, 1.0 = maximum relevance.
        0.6 is a good default (slightly relevance-biased).
        """
        # Stage 1: embed query
        query_vector = await self._embedder.embed_query(query)

        # Stage 2: ANN search
        raw_results = self._milvus.search(
            query_vector=query_vector,
            corpus_filter=corpus_filter,
            top_k=max(top_k_candidates, top_k_final * 2),
        )

        if not raw_results:
            logger.warning("Milvus returned 0 results for query: '%s'", query[:80])
            return []

        candidates = [
            RetrievedChunk(
                chunk_id=r.chunk_id,
                text=r.text,
                source=r.source,
                corpus_type=r.corpus_type,
                document_title=r.document_title,
                relevance_score=float(r.score),
                industry_tags=r.industry_tags,
            )
            for r in raw_results
        ]

        # Stage 3: MMR re-ranking
        selected = self._mmr_select(
            query_vector=query_vector,
            candidates=candidates,
            top_k=min(top_k_final, len(candidates)),
            mmr_lambda=mmr_lambda,
        )

        logger.debug(
            "Retriever: %d candidates → %d selected (MMR λ=%.2f) for: '%s'",
            len(candidates), len(selected), mmr_lambda, query[:60],
        )
        return selected

    # ------------------------------------------------------------------
    # MMR implementation
    # ------------------------------------------------------------------

    def _mmr_select(
        self,
        query_vector: list[float],
        candidates: list[RetrievedChunk],
        top_k: int,
        mmr_lambda: float,
    ) -> list[RetrievedChunk]:
        """
        Maximal Marginal Relevance selection.

        MMR(d_i) = λ * sim(d_i, q) - (1-λ) * max_{d_j ∈ S} sim(d_i, d_j)

        Iteratively selects the candidate maximising this score until top_k reached.
        Similarity is approximated from the Milvus cosine scores and intra-candidate
        cosine using lightweight dot-product on normalised vectors.
        """
        if not candidates:
            return []

        selected: list[RetrievedChunk] = []
        remaining = list(candidates)

        # Use Milvus relevance scores as query similarity proxy (already cosine)
        relevance: dict[str, float] = {c.chunk_id: c.relevance_score for c in candidates}

        # We don't have the raw vectors for candidates (only returned from Milvus
        # as text), so we approximate intra-set similarity by comparing
        # document-title similarity (fast heuristic for production).
        # A full implementation would store chunk vectors in Milvus output_fields.

        while len(selected) < top_k and remaining:
            if not selected:
                # First pick: highest relevance
                best = max(remaining, key=lambda c: relevance[c.chunk_id])
            else:
                # Subsequent picks: MMR score
                selected_ids = {c.chunk_id for c in selected}
                best_score = float("-inf")
                best = remaining[0]

                for cand in remaining:
                    rel = relevance.get(cand.chunk_id, 0.0)
                    # Intra-set redundancy: count shared document title as proxy
                    max_redundancy = max(
                        (1.0 if c.document_title == cand.document_title else 0.3)
                        for c in selected
                    )
                    mmr_score = mmr_lambda * rel - (1.0 - mmr_lambda) * max_redundancy
                    if mmr_score > best_score:
                        best_score = mmr_score
                        best = cand

            selected.append(best)
            remaining.remove(best)

        return selected

    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(y * y for y in b))
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot / (mag_a * mag_b)
