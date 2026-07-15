"""
VentureForge AI — BaseAgent
Abstract base class and shared data structures for all sub-agents.
"""
from __future__ import annotations

import json
import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Shared data structures
# ---------------------------------------------------------------------------


@dataclass
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def to_dict(self) -> dict:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass
class SourceCitation:
    chunk_id: str
    document: str
    corpus_type: str
    relevance_score: float
    excerpt: str

    def to_dict(self) -> dict:
        return {
            "chunk_id": self.chunk_id,
            "document": self.document,
            "corpus_type": self.corpus_type,
            "relevance_score": self.relevance_score,
            "excerpt": self.excerpt,
        }


@dataclass
class XAIMetadata:
    agent: str
    model: str
    reasoning_steps: list[str]
    sources: list[SourceCitation]
    assumptions: list[str]
    confidence_level: Literal["high", "medium", "low"]
    disclaimer: str = "AI-generated content. Validate with domain experts before making business decisions."

    def to_dict(self) -> dict:
        return {
            "agent": self.agent,
            "model": self.model,
            "reasoning_steps": self.reasoning_steps,
            "sources": [s.to_dict() for s in self.sources],
            "assumptions": self.assumptions,
            "confidence_level": self.confidence_level,
            "disclaimer": self.disclaimer,
        }


@dataclass
class AgentOutput:
    agent_name: str
    section: str
    content: dict[str, Any]
    xai_metadata: XAIMetadata
    token_usage: TokenUsage

    def to_dict(self) -> dict:
        return {
            "agent_name": self.agent_name,
            "section": self.section,
            "content": self.content,
            "xai_metadata": self.xai_metadata.to_dict(),
            "token_usage": self.token_usage.to_dict(),
        }


# ---------------------------------------------------------------------------
# BaseAgent
# ---------------------------------------------------------------------------


class BaseAgent(ABC):
    """
    Abstract base class for all VentureForge sub-agents.

    Concrete agents implement `run()` and optionally override `run_fallback()`.
    All common operations (LLM calls, RAG retrieval, memory reads) are
    provided here to ensure consistent behaviour across agents.
    """

    AGENT_NAME: str = "BaseAgent"
    SECTION: str = "base"

    def __init__(self) -> None:
        from backend.llm.watsonx_client import get_watsonx_client
        from backend.config import get_settings

        self._llm = get_watsonx_client()
        self._settings = get_settings()
        self._model_id = self._settings.watsonx_llm_model_id

    @abstractmethod
    async def run(
        self,
        inputs: dict[str, Any],
        session_id: str,
        project_id: str,
    ) -> AgentOutput:
        """Execute the agent's core task and return a structured AgentOutput."""
        ...

    async def run_fallback(
        self,
        inputs: dict[str, Any],
        session_id: str,
        project_id: str,
    ) -> AgentOutput:
        """
        Simplified fallback execution — no RAG, uses general knowledge only.
        Called by the orchestrator if the primary run() fails.
        """
        # Default implementation: same as run() but agents can override
        return await self.run(inputs, session_id, project_id)

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    async def _call_llm(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.3,
    ) -> tuple[str, TokenUsage]:
        """Call Granite and return (text, token_usage)."""
        result = await self._llm.generate(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        usage = TokenUsage(
            prompt_tokens=result.usage.prompt_tokens,
            completion_tokens=result.usage.completion_tokens,
        )
        return result.text, usage

    async def _retrieve(
        self,
        query: str,
        corpus_type: str | None = None,
        top_k: int = 5,
    ):
        """Call the RAG tool and return a RagResult."""
        from backend.tools.rag_tool import rag_retrieve

        return await rag_retrieve(query=query, corpus_type=corpus_type, top_k=top_k)

    async def _read_memory(
        self,
        session_id: str,
        project_id: str,
        memory_type: Literal["conversation", "project", "both"] = "both",
    ):
        """Read memory context for this session/project."""
        from backend.tools.memory_tool import memory_read

        return await memory_read(
            session_id=session_id,
            project_id=project_id,
            memory_type=memory_type,
        )

    def _parse_json_response(self, text: str) -> dict:
        """
        Robustly parse a JSON object from LLM output.
        Handles markdown code blocks, trailing text, unescaped newlines, and trailing commas.
        """
        import ast

        # Strip markdown code fences
        text = re.sub(r"```(?:json)?\s*", "", text).strip()
        text = text.replace("```", "").strip()

        # Find first { and last }
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            json_str = text[start : end + 1]
            
            # Try 1: Standard JSON loads
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass

            # Try 2: Clean comments and trailing commas
            try:
                # Remove trailing commas before closing braces/brackets
                cleaned = re.sub(r",\s*([\]\}])", r"\1", json_str)
                
                # Strip single-line comments (starting with // or #) that are not inside quotes
                lines = []
                for line in cleaned.splitlines():
                    stripped = line.strip()
                    if stripped.startswith("//") or stripped.startswith("#"):
                        continue
                    lines.append(line)
                cleaned = "\n".join(lines)
                
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass

            # Try 3: ast.literal_eval for python-like dict syntax (e.g. single quotes)
            try:
                val = ast.literal_eval(cleaned)
                if isinstance(val, dict):
                    return val
            except Exception:
                pass

            # Try 4: Escape unescaped raw newlines inside double-quoted string values
            try:
                parts = re.split(r'("(?:\\.|[^"\\])*")', cleaned)
                for idx in range(1, len(parts), 2):
                    parts[idx] = parts[idx].replace('\n', '\\n').replace('\r', '\\r')
                cleaned_newlines = "".join(parts)
                return json.loads(cleaned_newlines)
            except Exception:
                pass

        # Last resort: return a dict with the raw text
        logger.warning("Failed to parse JSON from LLM output for %s", self.AGENT_NAME)
        return {"raw_output": text, "_parse_error": True}

    def _build_xai_metadata(
        self,
        rag_result,
        reasoning_steps: list[str],
        assumptions: list[str],
        confidence_level: Literal["high", "medium", "low"] = "medium",
    ) -> XAIMetadata:
        """Build XAI metadata from a RagResult and agent reasoning."""
        from backend.tools.rag_tool import RagResult

        sources = []
        if isinstance(rag_result, RagResult):
            for c in rag_result.citations:
                sources.append(
                    SourceCitation(
                        chunk_id=c.chunk_id,
                        document=c.document,
                        corpus_type=c.corpus_type,
                        relevance_score=c.relevance_score,
                        excerpt=c.excerpt,
                    )
                )

        return XAIMetadata(
            agent=self.AGENT_NAME,
            model=self._model_id,
            reasoning_steps=reasoning_steps,
            sources=sources,
            assumptions=assumptions,
            confidence_level=confidence_level,
        )
