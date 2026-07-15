"""
VentureForge AI — Conversation Summarizer
Uses IBM Granite to compress conversation history into a rolling summary.
"""
from __future__ import annotations

import logging

from backend.memory.conversation_memory import Message

logger = logging.getLogger(__name__)

SUMMARY_PROMPT = """\
<|system|>
You are an expert assistant that summarizes conversations between a startup founder
and an AI startup advisor. Your summaries preserve all key decisions, preferences,
and context that would be useful for future interactions.
<|user|>
{existing_summary_block}

New conversation messages to incorporate:
{messages_block}

Write a concise summary (under 300 words) that captures:
- The startup idea and its key characteristics
- Any user preferences or constraints mentioned
- Key decisions made about the business model, market, or strategy
- Open questions or areas the user wants to explore further

Summary:
<|assistant|>
"""


class ConversationSummarizer:
    """
    Uses Granite (cheap, fast call) to produce a rolling conversation summary.
    The summary is stored in Redis and prepended to every subsequent LLM call.
    """

    def __init__(self) -> None:
        from backend.llm.watsonx_client import get_watsonx_client

        self._client = get_watsonx_client()

    async def summarize(
        self,
        existing_summary: str | None,
        new_messages: list[Message],
    ) -> str:
        """
        Produce an updated summary incorporating new_messages.
        If existing_summary is None, creates a fresh summary.
        """
        if not new_messages:
            return existing_summary or ""

        existing_block = (
            f"Existing summary:\n{existing_summary}"
            if existing_summary
            else "No existing summary yet."
        )

        messages_block = "\n".join(
            f"{'User' if m.role == 'user' else 'Assistant'}: {m.content}"
            for m in new_messages
        )

        prompt = SUMMARY_PROMPT.format(
            existing_summary_block=existing_block,
            messages_block=messages_block,
        )

        try:
            result = await self._client.generate(
                prompt=prompt,
                max_tokens=400,
                temperature=0.3,
            )
            return result.text.strip()
        except Exception as exc:
            logger.error("Summarizer failed: %s", exc)
            # Fall back to simple concatenation on LLM failure
            if existing_summary:
                return f"{existing_summary}\n\n[Recent: {messages_block[:500]}]"
            return messages_block[:500]
