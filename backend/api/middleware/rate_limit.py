"""
VentureForge AI — Rate Limiting Middleware
Redis sliding-window rate limiter applied per user per endpoint.
"""
from __future__ import annotations

import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)

SKIP_PATHS = {"/api/v1/health", "/docs", "/openapi.json", "/redoc", "/favicon.ico"}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Sliding window rate limiter backed by Redis.
    Enforces per-user, per-path limits. Returns 429 with Retry-After header.
    """

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        if any(path.startswith(skip) for skip in SKIP_PATHS):
            return await call_next(request)

        user_id = getattr(request.state, "user_id", None)
        if not user_id:
            # Auth middleware hasn't run yet or user is anonymous — allow
            return await call_next(request)

        try:
            from backend.db.redis_client import get_redis_client
            from backend.config import get_settings

            settings = get_settings()
            redis = get_redis_client()

            # Tighter limit for generation endpoint (expensive LLM calls)
            if "/generate" in path:
                limit = 5   # 5 generation calls per minute
            else:
                limit = settings.rate_limit_per_minute

            allowed, remaining = await redis.check_rate_limit(
                user_id=user_id,
                endpoint=path,
                limit=limit,
                window_seconds=60,
            )

            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": "rate_limit_exceeded",
                        "message": f"Rate limit exceeded. Maximum {limit} requests/minute.",
                    },
                    headers={"Retry-After": "60", "X-RateLimit-Limit": str(limit)},
                )

            response = await call_next(request)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            return response

        except Exception as exc:
            # Rate limiter failure must not block requests
            logger.warning("Rate limit check failed (allowing request): %s", exc)
            return await call_next(request)
