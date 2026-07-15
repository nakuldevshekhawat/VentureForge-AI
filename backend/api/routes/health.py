"""
VentureForge AI — Health Check Routes
"""
from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    """Basic health check — always returns 200 if the process is running."""
    return {"status": "ok", "service": "ventureforge-ai"}


@router.get("/health/detailed")
async def health_detailed() -> dict:
    """
    Detailed health check — verifies all downstream dependencies.
    Returns 200 even if some deps are down (status field reflects actual health).
    """
    checks: dict[str, bool] = {}

    # Milvus
    try:
        from backend.db.milvus_client import get_milvus_client
        checks["milvus"] = get_milvus_client().health_check()
    except Exception:
        checks["milvus"] = False

    # Redis
    try:
        from backend.db.redis_client import get_redis_client
        checks["redis"] = await get_redis_client().health_check()
    except Exception:
        checks["redis"] = False

    # Cloudant
    try:
        from backend.db.cloudant_client import get_cloudant_client
        checks["cloudant"] = await get_cloudant_client().health_check()
    except Exception:
        checks["cloudant"] = False

    # COS
    try:
        from backend.db.cos_client import get_cos_client
        checks["cos"] = get_cos_client().health_check()
    except Exception:
        checks["cos"] = False

    # watsonx.ai
    try:
        from backend.llm.watsonx_client import get_watsonx_client
        checks["watsonx"] = await get_watsonx_client().health_check()
    except Exception:
        checks["watsonx"] = False

    all_healthy = all(checks.values())
    return {
        "status": "ok" if all_healthy else "degraded",
        "checks": checks,
    }
