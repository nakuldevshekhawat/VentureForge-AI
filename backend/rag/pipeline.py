"""
VentureForge AI — RAG Pipeline
Orchestrates: document loading → chunking → embedding → Milvus upsert.
Used by the seed_knowledge_base.py script.
"""
from __future__ import annotations

import logging
from pathlib import Path

from backend.db.milvus_client import ChunkRecord, get_milvus_client
from backend.rag.embedder import Embedder
from backend.rag.ingestion import DocumentIngester

logger = logging.getLogger(__name__)


class RAGPipeline:
    """
    End-to-end ingestion pipeline.
    Designed for one-time seeding and incremental updates.
    """

    def __init__(self, batch_size: int = 50) -> None:
        self._ingester = DocumentIngester()
        self._embedder = Embedder()
        self._milvus = get_milvus_client()
        self._batch_size = batch_size

    async def ingest_directory(self, directory: str) -> int:
        """
        Ingest all supported files under `directory`.
        Returns the total number of chunks upserted.
        """
        logger.info("Starting ingestion from: %s", directory)

        # 1. Load documents
        docs = self._ingester.load_documents(directory)
        if not docs:
            logger.warning("No documents found in %s", directory)
            return 0

        # 2. Chunk documents
        chunks = self._ingester.chunk_documents(docs)
        if not chunks:
            logger.warning("No chunks produced from documents in %s", directory)
            return 0

        total_upserted = 0

        # 3. Embed + upsert in batches
        for i in range(0, len(chunks), self._batch_size):
            batch = chunks[i : i + self._batch_size]
            logger.info(
                "Processing batch %d/%d (%d chunks)",
                i // self._batch_size + 1,
                (len(chunks) + self._batch_size - 1) // self._batch_size,
                len(batch),
            )

            # Embed
            embedded = await self._embedder.embed_chunks(batch)

            # Convert to MilvusClient's ChunkRecord format
            records = [
                ChunkRecord(
                    text=e.chunk.text,
                    embedding=e.embedding,
                    source=e.chunk.source,
                    corpus_type=e.chunk.corpus_type,
                    document_title=e.chunk.document_title,
                    chunk_index=e.chunk.chunk_index,
                    industry_tags=e.chunk.industry_tags,
                    chunk_id=e.chunk.chunk_id,
                )
                for e in embedded
            ]

            # Upsert into Milvus
            self._milvus.upsert_chunks(records)
            total_upserted += len(records)

        logger.info("Ingestion complete. Total chunks upserted: %d", total_upserted)
        return total_upserted

    async def ingest_corpus(self, kb_root: str, corpus_type: str) -> int:
        """Ingest only the specified corpus subfolder."""
        corpus_path = Path(kb_root) / corpus_type
        if not corpus_path.exists():
            logger.warning("Corpus path does not exist: %s", corpus_path)
            return 0
        return await self.ingest_directory(str(corpus_path))
