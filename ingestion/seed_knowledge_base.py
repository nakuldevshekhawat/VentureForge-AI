#!/usr/bin/env python3
"""
VentureForge AI — Knowledge Base Seeding Script
Ingests all documents from ingestion/knowledge_base/ into Milvus.

Usage:
    python -m ingestion.seed_knowledge_base
    python -m ingestion.seed_knowledge_base --corpus market_reports
    python -m ingestion.seed_knowledge_base --dir /custom/path
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("seed_knowledge_base")

KB_ROOT = Path(__file__).parent / "knowledge_base"

CORPUS_TYPES = [
    "startup_playbooks",
    "market_reports",
    "financial_benchmarks",
    "legal_regulatory",
    "pitch_examples",
    "competitor_profiles",
]


async def seed(corpus_type: str | None = None, kb_dir: str | None = None) -> None:
    from backend.db.milvus_client import get_milvus_client
    from backend.rag.pipeline import RAGPipeline

    # Ensure Milvus collection is ready
    milvus = get_milvus_client()
    milvus.ensure_collection()
    logger.info("Milvus collection ready.")

    pipeline = RAGPipeline()
    root = Path(kb_dir) if kb_dir else KB_ROOT

    corpora = [corpus_type] if corpus_type else CORPUS_TYPES
    total = 0

    for corpus in corpora:
        corpus_path = root / corpus
        if not corpus_path.exists():
            logger.warning("Corpus directory not found: %s — skipping", corpus_path)
            continue
        logger.info("Ingesting corpus: %s", corpus)
        count = await pipeline.ingest_directory(str(corpus_path))
        logger.info("  → %d chunks from '%s'", count, corpus)
        total += count

    logger.info("=" * 60)
    logger.info("Seeding complete. Total chunks inserted: %d", total)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed VentureForge knowledge base")
    parser.add_argument(
        "--corpus",
        choices=CORPUS_TYPES,
        default=None,
        help="Ingest only this corpus type (default: all)",
    )
    parser.add_argument(
        "--dir",
        default=None,
        help="Custom knowledge base root directory",
    )
    args = parser.parse_args()

    asyncio.run(seed(corpus_type=args.corpus, kb_dir=args.dir))


if __name__ == "__main__":
    main()
