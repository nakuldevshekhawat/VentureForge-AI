"""
VentureForge AI — IBM App ID Authentication Middleware
Validates Bearer JWT tokens from IBM App ID on all protected routes.
"""
from __future__ import annotations

import logging
from typing import Any

import httpx
from jose import JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from backend.config import get_settings

logger = logging.getLogger(__name__)

# Routes that skip authentication
SKIP_PATHS = {"/api/v1/health", "/docs", "/openapi.json", "/redoc", "/favicon.ico"}


class IBMAppIDMiddleware(BaseHTTPMiddleware):
    """
    Validates IBM App ID JWT tokens on every request.

    In development mode (APPID_BYPASS=true): extracts user_id from
    X-Dev-User-ID header (defaults to 'dev-user-001').

    In production: validates the JWT signature against the App ID JWKS endpoint.
    JWKS is cached in Redis for 1 hour to avoid per-request network calls.
    """

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Skip auth for public paths
        if any(path.startswith(skip) for skip in SKIP_PATHS):
            return await call_next(request)

        settings = get_settings()

        # Development bypass
        if settings.appid_bypass:
            user_id = request.headers.get("X-Dev-User-ID", "dev-user-001")
            request.state.user_id = user_id
            return await call_next(request)

        # Extract Bearer token
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"error": "unauthorized", "message": "Missing Bearer token"},
            )

        token = auth_header.removeprefix("Bearer ").strip()

        try:
            user_id = await self._validate_token(token, settings)
            request.state.user_id = user_id
            return await call_next(request)
        except JWTError as exc:
            logger.warning("JWT validation failed: %s", exc)
            return JSONResponse(
                status_code=401,
                content={"error": "unauthorized", "message": "Invalid or expired token"},
            )
        except Exception as exc:
            logger.error("Auth middleware error: %s", exc)
            return JSONResponse(
                status_code=500,
                content={"error": "auth_error", "message": "Authentication service error"},
            )

    async def _validate_token(self, token: str, settings) -> str:
        """Validate JWT against IBM App ID JWKS and return the user sub claim."""
        jwks = await self._get_jwks(settings)

        # Decode header to get key ID
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")

        # Find matching key
        rsa_key: dict[str, Any] = {}
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                rsa_key = key
                break

        if not rsa_key:
            raise JWTError("No matching key found in JWKS")

        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=["RS256"],
            issuer=settings.appid_issuer,
            audience=settings.appid_client_id,
            options={"verify_at_hash": False},
        )
        return payload.get("sub", "unknown")

    async def _get_jwks(self, settings) -> dict:
        """Fetch JWKS from App ID, using Redis cache if available."""
        try:
            from backend.db.redis_client import get_redis_client

            redis = get_redis_client()
            cached = await redis.get_cached_jwks()
            if cached:
                return cached
        except Exception:
            pass  # Cache miss is non-fatal

        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(settings.appid_jwks_uri)
            resp.raise_for_status()
            jwks = resp.json()

        try:
            from backend.db.redis_client import get_redis_client

            redis = get_redis_client()
            await redis.cache_jwks(jwks, ttl=3600)
        except Exception:
            pass

        return jwks
