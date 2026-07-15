"""
VentureForge AI — Chat Schemas
Pydantic request/response models for conversational refinement.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str
    message: str = Field(..., min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    session_id: str
    message: str
    agent_used: str = ""
    refined_sections: list[str] = []
    blueprint_version: int | None = None
