"""
VentureForge AI — Document Ingestion
Loads documents from disk, splits into overlapping chunks with metadata.
"""
from __future__ import annotations

import logging
import os
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

CORPUS_TYPE_MAP: dict[str, str] = {
    "startup_playbooks": "startup_playbooks",
    "market_reports": "market_reports",
    "financial_benchmarks": "financial_benchmarks",
    "legal_regulatory": "legal_regulatory",
    "pitch_examples": "pitch_examples",
    "competitor_profiles": "competitor_profiles",
}


@dataclass
class RawDocument:
    text: str
    source: str           # file path relative to knowledge_base root
    corpus_type: str
    document_title: str
    industry_tags: list[str] = field(default_factory=list)


@dataclass
class Chunk:
    chunk_id: str
    text: str
    source: str
    corpus_type: str
    document_title: str
    chunk_index: int
    industry_tags: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# DocumentIngester
# ---------------------------------------------------------------------------


class DocumentIngester:
    """
    Loads supported document formats (.md, .txt, .csv) from a directory tree
    and splits them into overlapping chunks using a recursive character splitter.
    """

    SUPPORTED_EXTENSIONS = {".md", ".txt", ".csv"}

    def load_documents(self, path: str) -> list[RawDocument]:
        """
        Walk path recursively, load all supported files, and return RawDocuments.
        The corpus_type is inferred from the immediate parent directory name.
        """
        docs: list[RawDocument] = []
        base = Path(path)

        for file_path in sorted(base.rglob("*")):
            if file_path.suffix not in self.SUPPORTED_EXTENSIONS:
                continue
            if file_path.stat().st_size == 0:
                continue

            # Infer corpus type from parent directory name
            parent_name = file_path.parent.name
            corpus_type = CORPUS_TYPE_MAP.get(parent_name, parent_name)

            try:
                text = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                text = file_path.read_text(encoding="latin-1")

            if not text.strip():
                continue

            relative_source = str(file_path.relative_to(base))
            title = file_path.stem.replace("_", " ").replace("-", " ").title()

            docs.append(
                RawDocument(
                    text=text,
                    source=relative_source,
                    corpus_type=corpus_type,
                    document_title=title,
                    industry_tags=self._infer_industry_tags(text, corpus_type),
                )
            )
            logger.debug("Loaded document: %s (%d chars)", relative_source, len(text))

        logger.info("Loaded %d documents from %s", len(docs), path)
        return docs

    def chunk_documents(
        self,
        documents: list[RawDocument],
        chunk_size: int = 512,
        overlap: int = 64,
    ) -> list[Chunk]:
        """
        Split each document into overlapping character chunks.
        Uses a recursive strategy: tries to split at double-newlines first,
        then single newlines, then spaces, then characters.
        """
        chunks: list[Chunk] = []
        for doc in documents:
            doc_chunks = list(self._recursive_split(doc.text, chunk_size, overlap))
            for idx, chunk_text in enumerate(doc_chunks):
                if not chunk_text.strip():
                    continue
                chunks.append(
                    Chunk(
                        chunk_id=uuid.uuid4().hex,
                        text=chunk_text.strip(),
                        source=doc.source,
                        corpus_type=doc.corpus_type,
                        document_title=doc.document_title,
                        chunk_index=idx,
                        industry_tags=doc.industry_tags,
                    )
                )
        logger.info("Produced %d chunks from %d documents", len(chunks), len(documents))
        return chunks

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _recursive_split(
        self, text: str, chunk_size: int, overlap: int
    ) -> Iterator[str]:
        """
        Greedy recursive character splitter.
        Tries separators in order: \\n\\n, \\n, ' ', '' (char).
        """
        separators = ["\n\n", "\n", " ", ""]
        yield from self._split_with_separators(text, chunk_size, overlap, separators)

    def _split_with_separators(
        self, text: str, chunk_size: int, overlap: int, separators: list[str]
    ) -> Iterator[str]:
        if len(text) <= chunk_size:
            yield text
            return

        sep = separators[0] if separators else ""
        remaining_seps = separators[1:] if len(separators) > 1 else []

        # Split on first separator that produces at least one piece < chunk_size
        parts = text.split(sep) if sep else list(text)

        current = ""
        for part in parts:
            segment = part if not sep else part + sep
            if len(current) + len(segment) > chunk_size:
                if current:
                    yield current
                    # Carry overlap into next chunk
                    current = current[-overlap:] if overlap > 0 else ""
                if len(segment) > chunk_size and remaining_seps:
                    # Recursively split large segment
                    yield from self._split_with_separators(
                        segment, chunk_size, overlap, remaining_seps
                    )
                    current = ""
                else:
                    current += segment
            else:
                current += segment

        if current.strip():
            yield current

    def _infer_industry_tags(self, text: str, corpus_type: str) -> list[str]:
        """
        Simple keyword-based industry tag inference.
        Returns up to 5 tags from a fixed taxonomy.
        """
        tag_keywords: dict[str, list[str]] = {
            "saas": ["saas", "software as a service", "subscription", "mrr", "arr"],
            "fintech": ["fintech", "payments", "banking", "lending", "insurance"],
            "edtech": ["edtech", "education", "learning", "e-learning", "tutoring"],
            "healthtech": ["healthtech", "health", "medical", "telemedicine", "hospital"],
            "ecommerce": ["ecommerce", "e-commerce", "marketplace", "retail", "shopify"],
            "ai_ml": ["artificial intelligence", "machine learning", "deep learning", "nlp", "llm"],
            "india": ["india", "indian", "bharat", "sebi", "rbi", "mca"],
            "usa": ["united states", "sec", "delaware", "silicon valley"],
            "b2b": ["b2b", "enterprise", "smb", "business to business"],
            "b2c": ["b2c", "consumer", "d2c", "direct to consumer"],
        }
        text_lower = text.lower()
        found = [tag for tag, keywords in tag_keywords.items() if any(kw in text_lower for kw in keywords)]
        # Always include corpus-derived tag
        corpus_tag = corpus_type.replace("_", "-")
        if corpus_tag not in found:
            found.insert(0, corpus_tag)
        return found[:5]
