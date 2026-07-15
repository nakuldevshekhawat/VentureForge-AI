"""
VentureForge AI — Project Memory (Tier 3)
Cloudant-backed persistent storage for project state and blueprint versions.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class BlueprintVersion:
    version: int
    created_at: str
    sections: dict[str, Any]

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "created_at": self.created_at,
            "sections": self.sections,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BlueprintVersion":
        return cls(
            version=d["version"],
            created_at=d["created_at"],
            sections=d.get("sections", {}),
        )


class ProjectMemory:
    """
    Tier 3 memory: persists project state across sessions in IBM Cloudant.

    Each project document stores all blueprint versions, allowing users to
    return to the product after days and continue refining their blueprint.
    """

    def __init__(self) -> None:
        from backend.db.cloudant_client import get_cloudant_client

        self._cloudant = get_cloudant_client()

    async def save_blueprint_version(
        self, project_id: str, sections: dict[str, Any]
    ) -> int:
        """
        Append a new blueprint version to the project document.
        Returns the new version number.
        """
        project = await self._cloudant.get_project(project_id)
        if project is None:
            raise ValueError(f"Project {project_id} not found")

        versions: list[dict] = project.get("blueprint_versions", [])
        new_version_number = len(versions) + 1

        new_version = BlueprintVersion(
            version=new_version_number,
            created_at=datetime.now(timezone.utc).isoformat(),
            sections=sections,
        )
        versions.append(new_version.to_dict())

        await self._cloudant.update_project(
            project_id,
            {
                "blueprint_versions": versions,
                "status": "complete",
            },
        )
        logger.info("Saved blueprint version %d for project %s", new_version_number, project_id)
        return new_version_number

    async def get_latest_blueprint(self, project_id: str) -> BlueprintVersion | None:
        """Return the most recent blueprint version, or None if none exist."""
        project = await self._cloudant.get_project(project_id)
        if not project:
            return None
        versions = project.get("blueprint_versions", [])
        if not versions:
            return None
        return BlueprintVersion.from_dict(versions[-1])

    async def get_blueprint_version(
        self, project_id: str, version: int
    ) -> BlueprintVersion | None:
        """Return a specific blueprint version by version number."""
        project = await self._cloudant.get_project(project_id)
        if not project:
            return None
        for v in project.get("blueprint_versions", []):
            if v["version"] == version:
                return BlueprintVersion.from_dict(v)
        return None

    async def update_project_metadata(self, project_id: str, updates: dict) -> None:
        """Patch project metadata fields."""
        await self._cloudant.update_project(project_id, updates)

    async def get_full_context(self, project_id: str) -> dict:
        """
        Return the full project document for use as agent context.
        Includes all blueprint versions for continuity.
        """
        project = await self._cloudant.get_project(project_id)
        return project or {}

    async def update_conversation_summary(
        self, project_id: str, summary: str
    ) -> None:
        await self._cloudant.update_project(
            project_id, {"conversation_summary": summary}
        )
