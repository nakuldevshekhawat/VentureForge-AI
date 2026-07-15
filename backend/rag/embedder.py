"""
VentureForge AI — Embedder
Wraps WatsonxClient to embed chunks and queries for the RAG pipeline.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from backend.rag.ingestion import Chunk

logger = logging.getLogger(__name__)


@dataclass
class ChunkWithEmbedding:
    chunk: Chunk
    embedding: list[float]


class Embedder:
    """
    Generates embeddings for document chunks and queries using IBM watsonx.ai.
    Chunks are batched at 25 per API call to stay within SDK limits.
    """

    BATCH_SIZE = 25

    def __init__(self) -> None:
        from backend.llm.watsonx_client import get_watsonx_client

        self._client = get_watsonx_client()

    async def embed_chunks(self, chunks: list[Chunk]) -> list[ChunkWithEmbedding]:
        """Embed a list of Chunks. Returns ChunkWithEmbedding preserving order."""
        if not chunks:
            return []

        texts = [c.text for c in chunks]
        embeddings = await self._embed_texts(texts)

        return [
            ChunkWithEmbedding(chunk=chunk, embedding=emb)
            for chunk, emb in zip(chunks, embeddings, strict=True)
        ]

    async def embed_query(self, query: str) -> list[float]:
        """Embed a single query string and return its vector."""
        vectors = await self._embed_texts([query])
        return vectors[0]

    async def _embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Batch-embed a list of strings, 25 at a time."""
        results: list[list[float]] = []
        for i in range(0, len(texts), self.BATCH_SIZE):
            batch = texts[i : i + self.BATCH_SIZE]
            vectors = await self._client.embed(batch)
            results.extend(vectors)
            logger.debug("Embedded batch %d/%d (%d texts)", i // self.BATCH_SIZE + 1,
                         (len(texts) + self.BATCH_SIZE - 1) // self.BATCH_SIZE, len(batch))
        return results
