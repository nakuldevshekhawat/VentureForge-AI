"""
VentureForge AI — Blueprint Routes
Generation, retrieval, export, and XAI explain endpoints.
"""
from __future__ import annotations

import json
import logging
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sse_starlette.sse import EventSourceResponse

from backend.api.schemas.blueprint import BlueprintResponse, GenerateRequest
from backend.db.cloudant_client import CloudantClient, get_cloudant_client
from backend.db.redis_client import RedisClient, get_redis_client

logger = logging.getLogger(__name__)
router = APIRouter()


def _get_user_id(request: Request) -> str:
    return getattr(request.state, "user_id", "dev-user-001")


async def _check_project_ownership(
    project_id: str, user_id: str, cloudant: CloudantClient
) -> dict:
    """Raises 404 if project not found or not owned by user."""
    doc = await cloudant.get_project(project_id)
    if not doc or doc.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Project not found")
    return doc


# ---------------------------------------------------------------------------
# Blueprint generation (SSE streaming)
# ---------------------------------------------------------------------------


@router.post("/projects/{project_id}/generate")
async def generate_blueprint(
    project_id: str,
    body: GenerateRequest,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
    redis: RedisClient = Depends(get_redis_client),
):
    """
    Generate a startup blueprint via the multi-agent orchestrator.
    Returns a Server-Sent Events stream of progress events + final blueprint.
    """
    user_id = _get_user_id(request)
    project_doc = await _check_project_ownership(project_id, user_id, cloudant)

    # Acquire a lock to prevent duplicate concurrent generation
    lock_key = f"project:{project_id}"
    acquired = await redis.acquire_lock(lock_key, ttl=300)
    if not acquired:
        raise HTTPException(
            status_code=409,
            detail="Blueprint generation already in progress for this project",
        )

    async def event_generator() -> AsyncGenerator[dict, None]:
        from backend.agents.orchestrator import get_orchestrator

        orchestrator = get_orchestrator()
        try:
            async for event in orchestrator.stream(
                idea_summary=project_doc.get("idea_summary", ""),
                project_id=project_id,
                user_id=user_id,
                session_id=body.session_id,
                sections=body.sections,
                preferences=body.preferences,
            ):
                yield {"event": event.get("event", "message"), "data": json.dumps(event.get("data", {}))}

        except Exception as exc:
            logger.error("Blueprint generation error: %s", exc)
            yield {"event": "error", "data": json.dumps({"message": str(exc), "recoverable": False})}
        finally:
            await redis.release_lock(lock_key)

    return EventSourceResponse(event_generator())


# ---------------------------------------------------------------------------
# Blueprint retrieval
# ---------------------------------------------------------------------------


@router.get("/projects/{project_id}/blueprints/latest", response_model=BlueprintResponse)
async def get_latest_blueprint(
    project_id: str,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
    redis: RedisClient = Depends(get_redis_client),
):
    """Return the latest blueprint version (from cache or Cloudant)."""
    user_id = _get_user_id(request)
    await _check_project_ownership(project_id, user_id, cloudant)

    # Try Redis cache first
    cached = await redis.get_cached_blueprint(project_id)
    if cached:
        return BlueprintResponse(**cached)

    # Fall back to Cloudant
    from backend.memory.project_memory import ProjectMemory

    pm = ProjectMemory()
    version = await pm.get_latest_blueprint(project_id)
    if not version:
        raise HTTPException(status_code=404, detail="No blueprint generated for this project yet")

    return BlueprintResponse(
        blueprint_id="",
        project_id=project_id,
        version=version.version,
        created_at=version.created_at,
        idea_summary="",
        sections=version.sections,
        xai_summary={},
        total_tokens_used=0,
        generation_time_seconds=0.0,
    )


@router.get("/projects/{project_id}/blueprints/{version}")
async def get_blueprint_version(
    project_id: str,
    version: int,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
):
    """Return a specific blueprint version."""
    user_id = _get_user_id(request)
    await _check_project_ownership(project_id, user_id, cloudant)

    from backend.memory.project_memory import ProjectMemory

    pm = ProjectMemory()
    blueprint_version = await pm.get_blueprint_version(project_id, version)
    if not blueprint_version:
        raise HTTPException(status_code=404, detail=f"Blueprint version {version} not found")

    return {
        "project_id": project_id,
        "version": blueprint_version.version,
        "created_at": blueprint_version.created_at,
        "sections": blueprint_version.sections,
    }


@router.get("/projects/{project_id}/blueprints/export")
async def export_blueprint(
    project_id: str,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
):
    """Return a pre-signed COS URL for downloading the latest blueprint as Markdown."""
    user_id = _get_user_id(request)
    doc = await _check_project_ownership(project_id, user_id, cloudant)

    from backend.memory.project_memory import ProjectMemory

    pm = ProjectMemory()
    version = await pm.get_latest_blueprint(project_id)
    if not version:
        raise HTTPException(status_code=404, detail="No blueprint found for export")

    from backend.db.cos_client import get_cos_client

    cos = get_cos_client()
    url = await cos.get_blueprint_url(user_id, project_id, version.version)
    return {"download_url": url, "version": version.version}


# ---------------------------------------------------------------------------
# XAI explain endpoint
# ---------------------------------------------------------------------------


@router.get("/projects/{project_id}/blueprints/{version}/explain/{section}")
async def explain_section(
    project_id: str,
    version: int,
    section: str,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
):
    """Return XAI metadata for a specific blueprint section."""
    user_id = _get_user_id(request)
    await _check_project_ownership(project_id, user_id, cloudant)

    from backend.memory.project_memory import ProjectMemory

    pm = ProjectMemory()
    bv = await pm.get_blueprint_version(project_id, version)
    if not bv:
        raise HTTPException(status_code=404, detail=f"Blueprint version {version} not found")

    section_data = bv.sections.get(section)
    if not section_data:
        raise HTTPException(status_code=404, detail=f"Section '{section}' not found in blueprint v{version}")

    xai = section_data.get("xai_metadata", {})
    if not xai:
        raise HTTPException(status_code=404, detail="XAI metadata not available for this section")

    return xai
