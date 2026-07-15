"""
VentureForge AI — Blueprint Schemas
Pydantic request/response models for blueprint generation and retrieval.
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    sections: list[Literal["market_intel", "business_model", "financial_model", "legal_risk", "pitch_narrative"]] = Field(
        default=["market_intel", "business_model", "financial_model", "legal_risk", "pitch_narrative"]
    )
    preferences: dict = Field(default_factory=dict)
    session_id: str | None = None


class XAIMetadataResponse(BaseModel):
    agent: str
    model: str
    reasoning_steps: list[str]
    sources: list[dict]
    assumptions: list[str]
    confidence_level: str
    disclaimer: str


class BlueprintSectionResponse(BaseModel):
    agent_name: str
    section: str
    content: dict[str, Any]
    xai_metadata: XAIMetadataResponse
    token_usage: dict[str, int]


class BlueprintResponse(BaseModel):
    blueprint_id: str
    project_id: str
    version: int
    created_at: str
    idea_summary: str
    sections: dict[str, Any]
    xai_summary: dict[str, Any]
    total_tokens_used: int
    generation_time_seconds: float
    download_url: str | None = None
