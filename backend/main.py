"""
VentureForge AI — FastAPI Application Entry Point
Full implementation lives here; assembled after all sub-components are built.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle manager."""
    import logging
    _log = logging.getLogger(__name__)

    # Imports deferred to avoid circular imports at module load
    from backend.db.milvus_client import get_milvus_client
    from backend.db.redis_client import get_redis_client

    # Ensure Milvus collection schema is in place (non-fatal in dev)
    try:
        milvus = get_milvus_client()
        milvus.ensure_collection()
        _log.info("Milvus collection ready")
    except Exception as exc:
        _log.warning("Milvus not available at startup (non-fatal in dev): %s", exc)

    # Warm Redis connection pool (non-fatal in dev)
    redis = get_redis_client()
    try:
        await redis.ping()
        _log.info("Redis connection ready")
    except Exception as exc:
        _log.warning("Redis not available at startup (non-fatal in dev): %s", exc)

    yield

    # Graceful shutdown
    try:
        await redis.close()
    except Exception:
        pass


def create_app() -> FastAPI:
    app = FastAPI(
        title="VentureForge AI API",
        description="Enterprise Startup Blueprint Generator powered by IBM Granite & watsonx.ai",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url, "http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Auth + rate-limit middleware (registered after CORS so CORS runs first)
    from backend.api.middleware.auth import IBMAppIDMiddleware
    from backend.api.middleware.rate_limit import RateLimitMiddleware

    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(IBMAppIDMiddleware)

    # Routers
    from backend.api.routes.health import router as health_router
    from backend.api.routes.projects import router as projects_router
    from backend.api.routes.blueprints import router as blueprints_router
    from backend.api.routes.chat import router as chat_router

    app.include_router(health_router, prefix="/api/v1")
    app.include_router(projects_router, prefix="/api/v1", tags=["projects"])
    app.include_router(blueprints_router, prefix="/api/v1", tags=["blueprints"])
    app.include_router(chat_router, prefix="/api/v1", tags=["chat"])

    return app


app = create_app()
