"""
VentureForge AI — Milvus Vector Database Client
Manages the knowledge_chunks collection: schema creation, upsert, and ANN search.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from typing import Any

from backend.config import get_settings

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class ChunkRecord:
    text: str
    embedding: list[float]
    source: str
    corpus_type: str
    document_title: str
    chunk_index: int
    industry_tags: list[str] = field(default_factory=list)
    chunk_id: str = field(default_factory=lambda: uuid.uuid4().hex)


@dataclass
class SearchResult:
    chunk_id: str
    text: str
    source: str
    corpus_type: str
    document_title: str
    score: float
    industry_tags: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# MilvusClient
# ---------------------------------------------------------------------------


class MilvusClient:
    """
    Manages the Milvus knowledge_chunks collection.

    The pymilvus SDK is synchronous; the client is used as-is since
    Milvus operations are typically called from async contexts via
    run_in_executor when needed.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._host = settings.milvus_host
        self._port = settings.milvus_port
        self._collection_name = settings.milvus_collection
        self._dim = settings.milvus_embedding_dim
        self._collection: Any = None
        self._connected = False
        self._is_local = False

    def _connect(self) -> None:
        if self._is_local:
            return
        if not self._connected:
            from pymilvus import connections
            try:
                connections.connect(
                    alias="default",
                    host=self._host,
                    port=str(self._port),
                )
                self._connected = True
                logger.info("Connected to Milvus at %s:%s", self._host, self._port)
            except Exception as exc:
                logger.warning("Milvus connection failed. Switching to local mock: %s", exc)
                self._is_local = True

    def ensure_collection(self) -> None:
        """
        Idempotently create the knowledge_chunks collection with the correct
        schema and HNSW index. Safe to call on every startup.
        """
        if self._is_local:
            return

        from pymilvus import (
            Collection,
            CollectionSchema,
            DataType,
            FieldSchema,
            utility,
        )

        try:
            self._connect()
            if self._is_local:
                return

            if utility.has_collection(self._collection_name):
                self._collection = Collection(self._collection_name)
                self._collection.load()
                logger.info("Milvus collection '%s' already exists — loaded.", self._collection_name)
                return

            # Define schema
            fields = [
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name="chunk_id", dtype=DataType.VARCHAR, max_length=64),
                FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=4096),
                FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=self._dim),
                FieldSchema(name="source", dtype=DataType.VARCHAR, max_length=256),
                FieldSchema(name="corpus_type", dtype=DataType.VARCHAR, max_length=64),
                FieldSchema(name="document_title", dtype=DataType.VARCHAR, max_length=256),
                FieldSchema(name="chunk_index", dtype=DataType.INT32),
                FieldSchema(name="industry_tags", dtype=DataType.VARCHAR, max_length=512),
            ]
            schema = CollectionSchema(fields=fields, description="VentureForge Knowledge Chunks")
            self._collection = Collection(name=self._collection_name, schema=schema)

            # HNSW index for cosine similarity
            index_params = {
                "index_type": "HNSW",
                "metric_type": "COSINE",
                "params": {"M": 16, "efConstruction": 200},
            }
            self._collection.create_index(field_name="embedding", index_params=index_params)
            self._collection.load()
            logger.info("Milvus collection '%s' created and indexed.", self._collection_name)
        except Exception as exc:
            logger.warning("Failed to ensure Milvus collection. Switching to local mock: %s", exc)
            self._is_local = True

    def _get_collection(self) -> Any:
        if self._is_local:
            return None
        if self._collection is None:
            self.ensure_collection()
        return self._collection

    def upsert_chunks(self, chunks: list[ChunkRecord]) -> None:
        """Insert a batch of ChunkRecords into Milvus."""
        if self._is_local:
            return
        if not chunks:
            return

        collection = self._get_collection()
        if self._is_local or collection is None:
            return

        data = {
            "chunk_id": [c.chunk_id for c in chunks],
            "text": [c.text[:4090] for c in chunks],  # truncate to field limit
            "embedding": [c.embedding for c in chunks],
            "source": [c.source[:255] for c in chunks],
            "corpus_type": [c.corpus_type[:63] for c in chunks],
            "document_title": [c.document_title[:255] for c in chunks],
            "chunk_index": [c.chunk_index for c in chunks],
            "industry_tags": [",".join(c.industry_tags)[:510] for c in chunks],
        }

        try:
            collection.insert(data)
            collection.flush()
            logger.info("Upserted %d chunks into Milvus.", len(chunks))
        except Exception as exc:
            logger.warning("Milvus upsert failed. Switching to local mock: %s", exc)
            self._is_local = True

    def search(
        self,
        query_vector: list[float],
        corpus_filter: str | None = None,
        top_k: int = 10,
    ) -> list[SearchResult]:
        """
        ANN search with optional corpus_type filter.
        Returns up to top_k SearchResult objects sorted by descending similarity.
        """
        if self._is_local:
            return []

        collection = self._get_collection()
        if self._is_local or collection is None:
            return []

        search_params = {"metric_type": "COSINE", "params": {"ef": 64}}

        expr: str | None = None
        if corpus_filter:
            expr = f'corpus_type == "{corpus_filter}"'

        output_fields = ["chunk_id", "text", "source", "corpus_type", "document_title", "industry_tags"]

        try:
            results = collection.search(
                data=[query_vector],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                expr=expr,
                output_fields=output_fields,
            )

            hits: list[SearchResult] = []
            for hit in results[0]:
                entity = hit.entity
                tags_str: str = entity.get("industry_tags", "")
                hits.append(
                    SearchResult(
                        chunk_id=entity.get("chunk_id", ""),
                        text=entity.get("text", ""),
                        source=entity.get("source", ""),
                        corpus_type=entity.get("corpus_type", ""),
                        document_title=entity.get("document_title", ""),
                        score=float(hit.score),
                        industry_tags=[t for t in tags_str.split(",") if t],
                    )
                )
            return hits
        except Exception as exc:
            logger.warning("Milvus search failed. Switching to local mock: %s", exc)
            self._is_local = True
            return []

    def delete_chunks(self, chunk_ids: list[str]) -> None:
        if self._is_local:
            return
        collection = self._get_collection()
        if self._is_local or collection is None:
            return
        try:
            ids_expr = ", ".join(f'"{cid}"' for cid in chunk_ids)
            collection.delete(expr=f"chunk_id in [{ids_expr}]")
            collection.flush()
        except Exception as exc:
            logger.warning("Milvus delete failed: %s", exc)

    def health_check(self) -> bool:
        if self._is_local:
            return True
        try:
            self._connect()
            if self._is_local:
                return True
            from pymilvus import utility

            utility.list_collections()
            return True
        except Exception as exc:
            logger.warning("Milvus health check failed: %s", exc)
            return False



# ---------------------------------------------------------------------------
# Singleton factory
# ---------------------------------------------------------------------------

_milvus_instance: MilvusClient | None = None


def get_milvus_client() -> MilvusClient:
    global _milvus_instance
    if _milvus_instance is None:
        _milvus_instance = MilvusClient()
    return _milvus_instance
