"""Dataset management and upload router."""

import io
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from backend.config import settings
from backend.dependencies import dataset_store, get_dataset_manager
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
def list_datasets() -> list[DatasetSummary]:
    """List all available datasets in the workspace."""
    raw_list = dataset_store.list_all()
    return [DatasetSummary(**item) for item in raw_list]


@router.post("/upload", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
) -> DatasetUploadResponse:
    """Upload and validate a CSV or Excel dataset.
    
    Enforces extension allowlists, size limits, and robust encoding checks.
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

    # Create new Dataset Version Manager
    dataset_id = f"ds_{uuid.uuid4().hex[:8]}"
    manager = DatasetVersionManager(ingest_res.dataframe, filename)
    dataset_store.register(dataset_id, manager)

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
    manager: DatasetVersionManager = Depends(get_dataset_manager),
) -> list[VersionInfo]:
    """Retrieve the full non-destructive version history for a dataset."""
    versions = manager.list_versions()
    return [VersionInfo(**v) for v in versions]


@router.post("/{dataset_id}/versions/switch", response_model=VersionInfo)
def switch_active_version(
    payload: SwitchVersionRequest,
    manager: DatasetVersionManager = Depends(get_dataset_manager),
) -> VersionInfo:
    """Switch the active version of a dataset."""
    target_v = manager.get_version(payload.version_id)
    if not target_v:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version '{payload.version_id}' does not exist for this dataset.",
        )
    manager.active_version_id = payload.version_id
    return VersionInfo(
        version_id=target_v.version_id,
        name=target_v.name,
        rows=len(target_v.df),
        cols=len(target_v.df.columns),
        created_at=target_v.created_at,
        health_score=target_v.health_score,
        parent=target_v.parent_version_id,
    )
