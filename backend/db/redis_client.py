"""
VentureForge AI — Redis Client
Async Redis client for conversation memory, blueprint caching, and rate limiting.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any

from backend.config import get_settings

logger = logging.getLogger(__name__)


class LocalRedisPipeline:
    def __init__(self, local_redis: LocalRedis) -> None:
        self._local_redis = local_redis
        self._commands = []

    def zremrangebyscore(self, key: str, min_score: Any, max_score: Any) -> LocalRedisPipeline:
        self._commands.append(("zremrangebyscore", (key, min_score, max_score)))
        return self

    def zcard(self, key: str) -> LocalRedisPipeline:
        self._commands.append(("zcard", (key,)))
        return self

    def zadd(self, key: str, mapping: dict) -> LocalRedisPipeline:
        self._commands.append(("zadd", (key, mapping)))
        return self

    def expire(self, key: str, ttl: int) -> LocalRedisPipeline:
        self._commands.append(("expire", (key, ttl)))
        return self

    async def execute(self) -> list[Any]:
        results = []
        for cmd, args in self._commands:
            if cmd == "zremrangebyscore":
                key, min_s, max_s = args
                zset = self._local_redis._store.setdefault(key, {})
                to_remove = [m for m, s in zset.items() if min_s <= s <= max_s]
                for m in to_remove:
                    del zset[m]
                results.append(len(to_remove))
            elif cmd == "zcard":
                key = args[0]
                zset = self._local_redis._store.get(key, {})
                results.append(len(zset))
            elif cmd == "zadd":
                key, mapping = args
                zset = self._local_redis._store.setdefault(key, {})
                for m, s in mapping.items():
                    zset[m] = float(s)
                results.append(len(mapping))
            elif cmd == "expire":
                results.append(True)
        return results


class LocalRedis:
    def __init__(self) -> None:
        self._store: dict[str, Any] = {}

    async def ping(self) -> bool:
        return True

    async def rpush(self, key: str, value: str) -> int:
        lst = self._store.setdefault(key, [])
        if not isinstance(lst, list):
            lst = []
            self._store[key] = lst
        lst.append(value)
        return len(lst)

    async def expire(self, key: str, seconds: int) -> bool:
        return True

    async def lrange(self, key: str, start: int, end: int) -> list[str]:
        lst = self._store.get(key, [])
        if not isinstance(lst, list):
            return []
        if start < 0:
            if end == -1:
                return lst[start:]
            return lst[start:end + 1]
        return lst[start:end + 1]

    async def llen(self, key: str) -> int:
        lst = self._store.get(key, [])
        return len(lst) if isinstance(lst, list) else 0

    async def ltrim(self, key: str, start: int, end: int) -> bool:
        lst = self._store.get(key, [])
        if isinstance(lst, list):
            if start < 0:
                if end == -1:
                    self._store[key] = lst[start:]
                else:
                    self._store[key] = lst[start:end + 1]
            else:
                self._store[key] = lst[start:end + 1]
        return True

    async def set(self, key: str, value: str, ex: int | None = None, nx: bool = False) -> bool | None:
        if nx and key in self._store:
            return None
        self._store[key] = value
        return True

    async def get(self, key: str) -> str | None:
        return self._store.get(key)

    async def delete(self, *keys: str) -> int:
        count = 0
        for k in keys:
            if k in self._store:
                del self._store[k]
                count += 1
        return count

    def pipeline(self) -> LocalRedisPipeline:
        return LocalRedisPipeline(self)

    async def aclose(self) -> None:
        pass


class RedisClient:
    """
    Async Redis wrapper using redis.asyncio.
    Key naming conventions follow the architecture plan exactly.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._redis: Any = None
        self._is_local = False
        self._local_redis = LocalRedis()

    async def _get_redis(self) -> Any:
        if self._is_local:
            return self._local_redis
        if self._redis is None:
            import redis.asyncio as aioredis
            try:
                self._redis = await aioredis.from_url(
                    self._settings.redis_url,
                    encoding="utf-8",
                    decode_responses=True,
                    socket_connect_timeout=2,
                )
            except Exception as exc:
                logger.warning("Failed to connect to Redis. Switching to local in-memory fallback: %s", exc)
                self._is_local = True
                return self._local_redis
        return self._redis

    async def ping(self) -> bool:
        if self._is_local:
            return True
        try:
            r = await self._get_redis()
            if self._is_local:
                return True
            return await r.ping()
        except Exception as exc:
            logger.warning("Redis ping failed. Switching to local in-memory fallback: %s", exc)
            self._is_local = True
            return True

    async def close(self) -> None:
        if self._is_local:
            return
        if self._redis:
            try:
                await self._redis.aclose()
            except Exception:
                pass
            self._redis = None


    # ------------------------------------------------------------------
    # Conversation memory  (Tier 2)
    # key: session:{session_id}:messages  → JSON-encoded list
    # ------------------------------------------------------------------

    async def push_message(self, session_id: str, message: dict) -> int:
        """Append a message to the session list. Returns new list length."""
        r = await self._get_redis()
        key = f"session:{session_id}:messages"
        length = await r.rpush(key, json.dumps(message))
        ttl_secs = self._settings.conversation_ttl_hours * 3600
        await r.expire(key, ttl_secs)
        return length

    async def get_messages(self, session_id: str, window: int | None = None) -> list[dict]:
        """Retrieve the last `window` messages (all if window is None)."""
        r = await self._get_redis()
        key = f"session:{session_id}:messages"
        win = window or self._settings.conversation_window_size
        raw = await r.lrange(key, -win, -1)
        return [json.loads(m) for m in raw]

    async def get_message_count(self, session_id: str) -> int:
        r = await self._get_redis()
        return await r.llen(f"session:{session_id}:messages")

    async def trim_messages(self, session_id: str, keep_last: int) -> None:
        """Trim message list to keep only the last `keep_last` entries."""
        r = await self._get_redis()
        key = f"session:{session_id}:messages"
        await r.ltrim(key, -keep_last, -1)

    async def set_summary(self, session_id: str, summary: str) -> None:
        r = await self._get_redis()
        key = f"session:{session_id}:summary"
        ttl_secs = self._settings.conversation_ttl_hours * 3600
        await r.set(key, summary, ex=ttl_secs)

    async def get_summary(self, session_id: str) -> str | None:
        r = await self._get_redis()
        return await r.get(f"session:{session_id}:summary")

    async def expire_session(self, session_id: str, ttl_hours: int | None = None) -> None:
        r = await self._get_redis()
        ttl = (ttl_hours or self._settings.conversation_ttl_hours) * 3600
        for suffix in ("messages", "summary"):
            await r.expire(f"session:{session_id}:{suffix}", ttl)

    async def clear_session(self, session_id: str) -> None:
        r = await self._get_redis()
        for suffix in ("messages", "summary"):
            await r.delete(f"session:{session_id}:{suffix}")

    # ------------------------------------------------------------------
    # Blueprint cache
    # key: project:{project_id}:cache  → JSON-encoded blueprint
    # ------------------------------------------------------------------

    async def cache_blueprint(self, project_id: str, data: dict, ttl: int = 3600) -> None:
        r = await self._get_redis()
        await r.set(f"project:{project_id}:cache", json.dumps(data), ex=ttl)

    async def get_cached_blueprint(self, project_id: str) -> dict | None:
        r = await self._get_redis()
        raw = await r.get(f"project:{project_id}:cache")
        return json.loads(raw) if raw else None

    async def invalidate_blueprint_cache(self, project_id: str) -> None:
        r = await self._get_redis()
        await r.delete(f"project:{project_id}:cache")

    # ------------------------------------------------------------------
    # JWKS cache (for IBM App ID JWT validation)
    # ------------------------------------------------------------------

    async def cache_jwks(self, jwks: dict, ttl: int = 3600) -> None:
        r = await self._get_redis()
        await r.set("appid:jwks", json.dumps(jwks), ex=ttl)

    async def get_cached_jwks(self) -> dict | None:
        r = await self._get_redis()
        raw = await r.get("appid:jwks")
        return json.loads(raw) if raw else None

    # ------------------------------------------------------------------
    # Rate limiting (sliding window counter)
    # key: ratelimit:{user_id}:{endpoint}
    # ------------------------------------------------------------------

    async def check_rate_limit(
        self,
        user_id: str,
        endpoint: str,
        limit: int | None = None,
        window_seconds: int = 60,
    ) -> tuple[bool, int]:
        """
        Sliding window rate limiter.
        Returns (allowed: bool, remaining: int).
        Uses a sorted set with timestamps as scores.
        """
        r = await self._get_redis()
        key = f"ratelimit:{user_id}:{endpoint}"
        max_requests = limit or self._settings.rate_limit_per_minute
        now = time.time()
        window_start = now - window_seconds

        pipe = r.pipeline()
        # Remove entries outside the window
        pipe.zremrangebyscore(key, 0, window_start)
        # Count current entries
        pipe.zcard(key)
        # Add current request timestamp
        pipe.zadd(key, {str(now): now})
        # Set TTL
        pipe.expire(key, window_seconds * 2)
        results = await pipe.execute()

        current_count: int = results[1]
        allowed = current_count < max_requests
        remaining = max(0, max_requests - current_count - (1 if allowed else 0))
        return allowed, remaining

    # ------------------------------------------------------------------
    # Distributed lock (prevent duplicate generation runs)
    # ------------------------------------------------------------------

    async def acquire_lock(self, resource: str, ttl: int = 30) -> bool:
        """Try to acquire a lock. Returns True if acquired."""
        r = await self._get_redis()
        key = f"lock:{resource}"
        result = await r.set(key, "1", nx=True, ex=ttl)
        return result is True

    async def release_lock(self, resource: str) -> None:
        r = await self._get_redis()
        await r.delete(f"lock:{resource}")

    # ------------------------------------------------------------------
    # Health
    # ------------------------------------------------------------------

    async def health_check(self) -> bool:
        try:
            return await self.ping()
        except Exception as exc:
            logger.warning("Redis health check failed: %s", exc)
            return False


# ---------------------------------------------------------------------------
# Singleton factory
# ---------------------------------------------------------------------------

_redis_instance: RedisClient | None = None


def get_redis_client() -> RedisClient:
    global _redis_instance
    if _redis_instance is None:
        _redis_instance = RedisClient()
    return _redis_instance
