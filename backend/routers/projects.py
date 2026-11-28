"""Projects & Workspace Management Router backed by DatabaseRepository."""

from fastapi import APIRouter, Depends, HTTPException, status
from backend.dependencies import get_db_repo
from backend.db.repository import DatabaseRepository
from backend.schemas import ProjectCreate, ProjectResponse

router = APIRouter(prefix="/projects", tags=["Projects & Workspaces"])

# Default development user id until Milestone 3 Auth JWT is wired
DEFAULT_USER_ID = "00000000-0000-0000-0000-000000000001"


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    db: DatabaseRepository = Depends(get_db_repo),
) -> list[ProjectResponse]:
    """List all projects belonging to the current user."""
    projects = db.list_projects(DEFAULT_USER_ID)
    return [ProjectResponse(**p) for p in projects]


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: DatabaseRepository = Depends(get_db_repo),
) -> ProjectResponse:
    """Create a new project workspace in PostgreSQL."""
    project = db.create_project(
        user_id=DEFAULT_USER_ID,
        name=payload.name,
        description=payload.description,
    )
    db.log_audit(
        user_id=DEFAULT_USER_ID,
        action="project_create",
        resource_type="project",
        resource_id=project["id"],
        details={"name": payload.name},
    )
    return ProjectResponse(**project)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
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
