"""Data Profiling & Health Scoring Router."""

from fastapi import APIRouter, Depends
from backend.dependencies import get_dataset_manager
from backend.schemas import (
    ColumnProfileResponse,
    DataHealthReportResponse,
    ScoreBreakdownResponse,
    ScoreDeduction,
)
from core.cleaner import DatasetVersionManager
from core.profiler import profile_dataset

router = APIRouter(prefix="/datasets", tags=["Profiling & Data Health"])


@router.get("/{dataset_id}/profile", response_model=DataHealthReportResponse)
def get_data_health_report(
    manager: DatasetVersionManager = Depends(get_dataset_manager),
) -> DataHealthReportResponse:
    """Generate comprehensive Data Health Report with transparent 0-100 score."""
    active_v = manager.get_active_version()
    report = profile_dataset(active_v.df, dataset_name=active_v.name)
    sb = report.score

    # Map column profiles
    col_profiles: dict[str, ColumnProfileResponse] = {}
    for col_name, cp in report.columns.items():
        col_profiles[col_name] = ColumnProfileResponse(
            name=cp.name,
            physical_dtype=cp.physical_dtype,
            semantic_type=cp.semantic_type,
            total_count=cp.total_count,
            null_count=cp.null_count,
            null_percentage=cp.null_percentage,
            unique_count=cp.unique_count,
            unique_percentage=cp.unique_percentage,
            sample_values=cp.sample_values,
            mean=cp.mean,
            std=cp.std,
            min_value=cp.min_value,
            q1=cp.q1,
            median=cp.median,
            q3=cp.q3,
            max_value=cp.max_value,
            iqr=cp.iqr,
            lower_bound=cp.lower_bound,
            upper_bound=cp.upper_bound,
            outlier_count=cp.outlier_count,
            outlier_percentage=cp.outlier_percentage,
            invalid_count=cp.invalid_count,
            invalid_samples=cp.invalid_samples,
        )

    deductions = [
        ScoreDeduction(dimension=d["dimension"], penalty=d["penalty"], reason=d["reason"])
        for d in sb.deductions
    ]

    score_resp = ScoreBreakdownResponse(
        completeness_score=sb.completeness_score,
        uniqueness_score=sb.uniqueness_score,
        validity_score=sb.validity_score,
        outlier_score=sb.outlier_score,
        overall_health_score=sb.overall_health_score,
        grade=sb.grade,
        deductions=deductions,
    )

    return DataHealthReportResponse(
        dataset_name=report.dataset_name,
        version_id=active_v.version_id,
        total_rows=report.total_rows,
        total_columns=report.total_columns,
        total_cells=report.total_cells,
        total_missing_cells=report.total_missing_cells,
        total_duplicate_rows=report.total_duplicate_rows,
        score=score_resp,
        top_issues=report.top_issues,
        columns=col_profiles,
    )
