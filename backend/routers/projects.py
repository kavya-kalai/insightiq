"""Projects & Workspace Management Router backed by DatabaseRepository."""

from fastapi import APIRouter, Depends, HTTPException, status
from backend.auth import get_current_user
from backend.dependencies import get_db_repo
from backend.db.repository import DatabaseRepository
from backend.schemas import ProjectCreate, ProjectResponse

router = APIRouter(prefix="/projects", tags=["Projects & Workspaces"])


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(get_db_repo),
) -> list[ProjectResponse]:
    """List all projects belonging to the current user."""
    projects = db.list_projects(current_user["id"])
    return [ProjectResponse(**p) for p in projects]


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(get_db_repo),
) -> ProjectResponse:
    """Create a new project workspace in PostgreSQL."""
    project = db.create_project(
        user_id=current_user["id"],
        name=payload.name,
        description=payload.description,
    )
    db.log_audit(
        user_id=current_user["id"],
        action="project_create",
        resource_type="project",
        resource_id=project["id"],
        details={"name": payload.name},
    )
    return ProjectResponse(**project)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(get_db_repo),
) -> ProjectResponse:
    """Get project details by ID."""
    project = db.get_project(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID '{project_id}' not found.",
        )
    return ProjectResponse(**project)
