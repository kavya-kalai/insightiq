"""Dataset management and upload router backed by DatabaseRepository."""

import io
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from backend.auth import get_current_user
from backend.config import settings
from backend.dependencies import get_dataset_manager, get_db_repo
from backend.db.repository import DatabaseRepository
from backend.schemas import (
    DatasetSummary,
    DatasetUploadResponse,
    SwitchVersionRequest,
    VersionInfo,
)
from core.cleaner import DatasetVersionManager
from core.ingestion import load_dataset, validate_file_metadata

router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.get("", response_model=list[DatasetSummary])
def list_datasets(
    db: DatabaseRepository = Depends(get_db_repo)
) -> list[DatasetSummary]:
    """List all available datasets in the workspace."""
    raw_list = db.list_datasets()
    return [DatasetSummary(**item) for item in raw_list]


@router.post("/upload", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(get_db_repo),
) -> DatasetUploadResponse:
    """Upload and validate a CSV or Excel dataset.
    
    Enforces extension allowlists, size limits, and robust encoding checks.
    Persists raw bytes to private storage and metadata to PostgreSQL.
    """
    filename = file.filename or "uploaded_file.csv"
    
    # Read file content safely into memory buffer
    content = await file.read()
    file_size = len(content)

    # Pre-validation of metadata and size
    is_valid_meta, ext, meta_errors = validate_file_metadata(
        filename=filename,
        file_size_bytes=file_size,
        max_size_bytes=settings.MAX_FILE_SIZE_BYTES,
    )
    if not is_valid_meta:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Validation failed: {'; '.join(meta_errors)}",
        )

    # Ingestion via core
    ingest_res = load_dataset(
        source=io.BytesIO(content),
        filename=filename,
        max_size_bytes=settings.MAX_FILE_SIZE_BYTES,
    )

    if not ingest_res.is_valid or ingest_res.dataframe is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Parsing error: {'; '.join(ingest_res.errors)}",
        )

    # Create new Dataset in database & storage
    dataset_id = f"ds_{uuid.uuid4().hex[:8]}"
    db.create_dataset(
        dataset_id=dataset_id,
        user_id=current_user["id"],
        name=filename,
        original_filename=filename,
        file_bytes=content,
        df=ingest_res.dataframe,
        mime_type="text/csv" if ext == ".csv" else "application/vnd.ms-excel",
    )

    manager = db.get_version_manager(dataset_id)
    active_v = manager.get_active_version()

    return DatasetUploadResponse(
        dataset_id=dataset_id,
        name=active_v.name,
        row_count=len(active_v.df),
        col_count=len(active_v.df.columns),
        active_version=active_v.version_id,
        health_score=active_v.health_score,
        warnings=ingest_res.warnings,
    )


@router.get("/{dataset_id}/versions", response_model=list[VersionInfo])
def list_dataset_versions(
    dataset_id: str,
    db: DatabaseRepository = Depends(get_db_repo),
) -> list[VersionInfo]:
    """Retrieve the full non-destructive version history for a dataset from database."""
    versions = db.list_dataset_versions(dataset_id)
    return [VersionInfo(**v) for v in versions]


@router.post("/{dataset_id}/versions/switch", response_model=VersionInfo)
def switch_active_version(
    dataset_id: str,
    payload: SwitchVersionRequest,
    db: DatabaseRepository = Depends(get_db_repo),
) -> VersionInfo:
    """Switch the active version of a dataset in the database."""
    db.switch_active_version(dataset_id, payload.version_id)
    manager = db.get_version_manager(dataset_id)
    target_v = manager.get_version(payload.version_id)
    if not target_v:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version '{payload.version_id}' does not exist for this dataset.",
        )
    return VersionInfo(
        version_id=target_v.version_id,
        name=target_v.name,
        rows=len(target_v.df),
        cols=len(target_v.df.columns),
        created_at=target_v.created_at,
        health_score=target_v.health_score,
        parent=target_v.parent_version_id,
    )
