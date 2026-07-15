"""
VentureForge AI — Projects Routes
CRUD for startup projects.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from backend.api.schemas.project import (
    CreateProjectRequest,
    ProjectResponse,
    UpdateProjectRequest,
)
from backend.db.cloudant_client import CloudantClient, get_cloudant_client

router = APIRouter()


def _get_user_id(request: Request) -> str:
    return getattr(request.state, "user_id", "dev-user-001")


@router.get("/projects", response_model=list[ProjectResponse])
async def list_projects(
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
):
    """List all projects belonging to the authenticated user."""
    user_id = _get_user_id(request)
    docs = await cloudant.list_projects_for_user(user_id)
    return [ProjectResponse.from_doc(doc) for doc in docs]


@router.post("/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    body: CreateProjectRequest,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
):
    """Create a new startup project."""
    from backend.utils.validators import validate_idea_input

    validate_idea_input(body.idea_summary)
    user_id = _get_user_id(request)

    project_id = await cloudant.create_project(
        {
            "user_id": user_id,
            "project_name": body.project_name,
            "idea_summary": body.idea_summary,
            "industry": body.industry,
            "stage": body.stage,
            "geography": body.geography,
            "user_preferences": body.preferences,
        }
    )

    doc = await cloudant.get_project(project_id)
    if not doc:
        raise HTTPException(status_code=500, detail="Failed to retrieve created project")
    return ProjectResponse.from_doc(doc)


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
):
    """Get a project by ID."""
    user_id = _get_user_id(request)
    doc = await cloudant.get_project(project_id)
    if not doc or doc.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectResponse.from_doc(doc)


@router.put("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    body: UpdateProjectRequest,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
):
    """Update project metadata."""
    user_id = _get_user_id(request)
    doc = await cloudant.get_project(project_id)
    if not doc or doc.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Project not found")

    updates = {k: v for k, v in body.model_dump(exclude_none=True).items()}
    if updates:
        await cloudant.update_project(project_id, updates)

    updated_doc = await cloudant.get_project(project_id)
    return ProjectResponse.from_doc(updated_doc)


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
):
    """Soft-delete (archive) a project."""
    user_id = _get_user_id(request)
    doc = await cloudant.get_project(project_id)
    if not doc or doc.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Project not found")
    await cloudant.delete_project(project_id)
