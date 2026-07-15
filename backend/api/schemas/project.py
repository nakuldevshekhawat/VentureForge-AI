"""
VentureForge AI — Project Schemas
Pydantic request/response models for the projects API.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CreateProjectRequest(BaseModel):
    project_name: str = Field(..., min_length=3, max_length=100)
    idea_summary: str = Field(..., min_length=20, max_length=3000)
    industry: str = Field(..., min_length=1, max_length=100)
    stage: Literal["idea", "mvp", "growth", "scale"] = "idea"
    geography: str = Field(default="India", max_length=100)
    preferences: dict = Field(default_factory=dict)


class UpdateProjectRequest(BaseModel):
    project_name: str | None = Field(None, min_length=3, max_length=100)
    idea_summary: str | None = Field(None, min_length=20, max_length=3000)
    preferences: dict | None = None


class ProjectResponse(BaseModel):
    project_id: str
    project_name: str
    idea_summary: str
    industry: str
    stage: str
    geography: str
    status: str
    created_at: str
    updated_at: str

    @classmethod
    def from_doc(cls, doc: dict) -> "ProjectResponse":
        return cls(
            project_id=doc.get("_id", ""),
            project_name=doc.get("project_name", ""),
            idea_summary=doc.get("idea_summary", ""),
            industry=doc.get("industry", ""),
            stage=doc.get("stage", "idea"),
            geography=doc.get("geography", "India"),
            status=doc.get("status", "draft"),
            created_at=doc.get("created_at", ""),
            updated_at=doc.get("updated_at", ""),
        )
