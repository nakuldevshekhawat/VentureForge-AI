"""
VentureForge AI — Conversation Memory (Tier 2)
Redis-backed sliding window with automatic Granite summarization.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class Message:
    role: str          # "user" | "assistant" | "system"
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {"role": self.role, "content": self.content, "timestamp": self.timestamp}

    @classmethod
    def from_dict(cls, d: dict) -> "Message":
        return cls(role=d["role"], content=d["content"], timestamp=d.get("timestamp", ""))


@dataclass
class ConversationContext:
    """The assembled context to inject into an agent's prompt."""
    summary: str | None
    recent_messages: list[Message]

    def format_for_prompt(self) -> str:
        """Return a formatted string suitable for injection into an LLM prompt."""
        parts: list[str] = []
        if self.summary:
            parts.append(f"[Conversation Summary]\n{self.summary}")
        if self.recent_messages:
            history_lines = []
            for msg in self.recent_messages:
                prefix = "User" if msg.role == "user" else "Assistant"
                history_lines.append(f"{prefix}: {msg.content}")
            parts.append("[Recent Messages]\n" + "\n".join(history_lines))
        return "\n\n".join(parts) if parts else ""


class ConversationMemory:
    """
    Tier 2 memory: rolling window conversation stored in Redis.

    When the message count exceeds WINDOW_SIZE, older messages are summarized
    using Granite (via ConversationSummarizer) before being trimmed.
    This preserves decision context without exceeding LLM context limits.
    """

    def __init__(self) -> None:
        from backend.db.redis_client import get_redis_client
        from backend.memory.summarizer import ConversationSummarizer

        self._redis = get_redis_client()
        self._summarizer = ConversationSummarizer()

    @property
    def _window_size(self) -> int:
        from backend.config import get_settings
        return get_settings().conversation_window_size

    async def add_message(self, session_id: str, role: str, content: str) -> None:
        """
        Add a message to the session.
        Triggers summarization + trim if message count exceeds window size.
        """
        msg = Message(role=role, content=content)
        count = await self._redis.push_message(session_id, msg.to_dict())

        if count > self._window_size * 2:
            await self._compress(session_id)

    async def get_context(self, session_id: str) -> ConversationContext:
        """Retrieve current conversation context (summary + recent messages)."""
        summary = await self._redis.get_summary(session_id)
        raw_messages = await self._redis.get_messages(session_id, window=self._window_size)
        messages = [Message.from_dict(m) for m in raw_messages]
        return ConversationContext(summary=summary, recent_messages=messages)

    async def clear(self, session_id: str) -> None:
        await self._redis.clear_session(session_id)

    async def _compress(self, session_id: str) -> None:
        """
        Summarize the overflow messages and store summary.
        Trims the message list to WINDOW_SIZE.
        """
        logger.debug("Compressing conversation memory for session: %s", session_id)
        existing_summary = await self._redis.get_summary(session_id)
        all_messages_raw = await self._redis.get_messages(session_id, window=None)
        all_messages = [Message.from_dict(m) for m in all_messages_raw]

        # Summarize all but the last WINDOW_SIZE messages
        messages_to_summarize = all_messages[: -self._window_size]
        if messages_to_summarize:
            new_summary = await self._summarizer.summarize(
                existing_summary=existing_summary,
                new_messages=messages_to_summarize,
            )
            await self._redis.set_summary(session_id, new_summary)

        # Keep only the last WINDOW_SIZE messages
        await self._redis.trim_messages(session_id, keep_last=self._window_size)
        logger.debug("Conversation compressed for session: %s", session_id)
