"""
VentureForge AI — Memory Tool
Unified tool interface for agents to read/write conversation and project memory.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Literal, Any

logger = logging.getLogger(__name__)


@dataclass
class MemoryReadResult:
    conversation_context: str | None = None  # Formatted string for LLM injection
    project_context: dict = field(default_factory=dict)  # Full project doc


async def memory_read(
    session_id: str,
    project_id: str,
    memory_type: Literal["conversation", "project", "both"] = "both",
) -> MemoryReadResult:
    """
    Read memory for an agent invocation.

    Args:
        session_id: Current session identifier.
        project_id: Project being worked on.
        memory_type: Which memory tiers to read.

    Returns:
        MemoryReadResult with formatted context for LLM injection.
    """
    from backend.memory.conversation_memory import ConversationMemory
    from backend.memory.project_memory import ProjectMemory

    result = MemoryReadResult()

    if memory_type in ("conversation", "both"):
        conv_memory = ConversationMemory()
        context = await conv_memory.get_context(session_id)
        result.conversation_context = context.format_for_prompt()

    if memory_type in ("project", "both"):
        proj_memory = ProjectMemory()
        result.project_context = await proj_memory.get_full_context(project_id)

    return result


async def memory_write(
    session_id: str,
    project_id: str,
    content: Any,
    memory_type: Literal["conversation", "project"] = "project",
    role: str = "assistant",
) -> None:
    """
    Write to memory after an agent produces output.

    For conversation memory: content should be a string (the agent's response).
    For project memory: content should be a dict of section outputs.
    """
    from backend.memory.conversation_memory import ConversationMemory
    from backend.memory.project_memory import ProjectMemory

    if memory_type == "conversation":
        conv_memory = ConversationMemory()
        if isinstance(content, str):
            await conv_memory.add_message(session_id, role=role, content=content)
        else:
            await conv_memory.add_message(session_id, role=role, content=str(content))

    elif memory_type == "project":
        proj_memory = ProjectMemory()
        if isinstance(content, dict):
            await proj_memory.save_blueprint_version(project_id, content)
        else:
            logger.warning("memory_write project: content should be dict, got %s", type(content))
