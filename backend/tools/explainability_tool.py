"""
VentureForge AI — Explainability Tool
Builds and attaches XAI metadata tags to blueprint sections.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Any


@dataclass
class XAITag:
    """Standalone XAI tag that can be attached to any blueprint section."""
    section: str
    agent: str
    model: str
    reasoning_steps: list[str]
    sources: list[dict]
    assumptions: list[str]
    confidence_level: Literal["high", "medium", "low"]
    disclaimer: str = "AI-generated content. Validate with domain experts."

    def to_dict(self) -> dict:
        return {
            "section": self.section,
            "agent": self.agent,
            "model": self.model,
            "reasoning_steps": self.reasoning_steps,
            "sources": self.sources,
            "assumptions": self.assumptions,
            "confidence_level": self.confidence_level,
            "disclaimer": self.disclaimer,
        }


def build_xai_tag(
    section: str,
    agent_name: str,
    model_id: str,
    reasoning_steps: list[str],
    sources: list[dict],
    assumptions: list[str],
    confidence_level: Literal["high", "medium", "low"] = "medium",
    disclaimer: str | None = None,
) -> XAITag:
    """
    Build an XAITag for a blueprint section.
    Called by the OrchestratorAgent's aggregate_node to finalize XAI metadata.
    """
    return XAITag(
        section=section,
        agent=agent_name,
        model=model_id,
        reasoning_steps=reasoning_steps,
        sources=sources,
        assumptions=assumptions,
        confidence_level=confidence_level,
        disclaimer=disclaimer or "AI-generated content. Validate with domain experts before making business decisions.",
    )


def attach_xai_to_section(section_output: dict, xai_tag: XAITag) -> dict:
    """Attach XAI metadata to a section output dict (mutates in place for efficiency)."""
    section_output["xai_metadata"] = xai_tag.to_dict()
    return section_output


def get_confidence_color(level: Literal["high", "medium", "low"]) -> str:
    """Return CSS color class for confidence level display in the frontend."""
    return {"high": "green", "medium": "amber", "low": "red"}.get(level, "amber")
