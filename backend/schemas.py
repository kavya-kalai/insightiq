"""InsightIQ FastAPI Request and Response Pydantic Schemas."""

from __future__ import annotations
from typing import Any, Literal
from pydantic import BaseModel, Field


# ------------------------------------------
# General & Health Schemas
# ------------------------------------------
class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    timestamp: str


class ErrorResponse(BaseModel):
    detail: str
    error_type: str | None = None


# ------------------------------------------
# Dataset & Ingestion Schemas
# ------------------------------------------
class DatasetSummary(BaseModel):
    dataset_id: str
    name: str
    row_count: int
    col_count: int
    active_version: str
    health_score: float | None = None
    created_at: str


class DatasetUploadResponse(BaseModel):
    dataset_id: str
    name: str
    row_count: int
    col_count: int
    active_version: str
    health_score: float | None = None
    warnings: list[str] = Field(default_factory=list)


class VersionInfo(BaseModel):
    version_id: str
    name: str
    rows: int
    cols: int
    created_at: str
    health_score: float | None = None
    parent: str | None = None


class SwitchVersionRequest(BaseModel):
    version_id: str


# ------------------------------------------
# Profiling & Health Report Schemas
# ------------------------------------------
class ColumnProfileResponse(BaseModel):
    name: str
    physical_dtype: str
    semantic_type: str
    total_count: int
    null_count: int
    null_percentage: float
    unique_count: int
    unique_percentage: float
    sample_values: list[Any] = Field(default_factory=list)
    mean: float | None = None
    std: float | None = None
    min_value: float | None = None
    q1: float | None = None
    median: float | None = None
    q3: float | None = None
    max_value: float | None = None
    iqr: float | None = None
    lower_bound: float | None = None
    upper_bound: float | None = None
    outlier_count: int = 0
    outlier_percentage: float = 0.0
    invalid_count: int = 0
    invalid_samples: list[str] = Field(default_factory=list)


class ScoreDeduction(BaseModel):
    dimension: str
    penalty: float
    reason: str


class ScoreBreakdownResponse(BaseModel):
    completeness_score: float
    uniqueness_score: float
    validity_score: float
    outlier_score: float
    overall_health_score: float
    grade: str
    deductions: list[ScoreDeduction] = Field(default_factory=list)


class DataHealthReportResponse(BaseModel):
    dataset_name: str
    version_id: str
    total_rows: int
    total_columns: int
    total_cells: int
    total_missing_cells: int
    total_duplicate_rows: int
    score: ScoreBreakdownResponse
    top_issues: list[str] = Field(default_factory=list)
    columns: dict[str, ColumnProfileResponse]


# ------------------------------------------
# Cleaning Schemas
# ------------------------------------------
class CleaningRecipeModel(BaseModel):
    recipe_id: str
    action_type: str
    column: str | None = None
    description: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    estimated_impact: str = ""
    is_approved: bool = True


class ExecuteCleaningRequest(BaseModel):
    approved_recipe_ids: list[str] = Field(default_factory=list)


class CleaningDiffModel(BaseModel):
    action_type: str
    column: str | None = None
    rows_before: int
    rows_after: int
    affected_rows_count: int
    nulls_before: int
    nulls_after: int
    details: str
    sample_before: list[Any] = Field(default_factory=list)
    sample_after: list[Any] = Field(default_factory=list)


class CleaningResultResponse(BaseModel):
    new_version_id: str
    previous_health_score: float | None = None
    new_health_score: float | None = None
    rows_before: int
    rows_after: int
    diffs: list[CleaningDiffModel] = Field(default_factory=list)


# ------------------------------------------
# EDA Schemas
# ------------------------------------------
class SummaryStatisticsResponse(BaseModel):
    numeric: dict[str, Any] = Field(default_factory=dict)
    categorical: dict[str, Any] = Field(default_factory=dict)
    row_count: int
    column_count: int


class CorrelationPairModel(BaseModel):
    col1: str
    col2: str
    correlation: float
    abs_correlation: float


class CorrelationResponse(BaseModel):
    columns: list[str]
    matrix: list[list[float | None]]
    top_pairs: list[CorrelationPairModel]


class ChartRecommendationRequest(BaseModel):
    col_x: str
    col_y: str | None = None


class ChartRecommendationResponse(BaseModel):
    chart_type: str
    figure_json: dict[str, Any]


# ------------------------------------------
# AI Analyst Schemas
# ------------------------------------------
class AnalystQueryRequest(BaseModel):
    question: str
    version_id: str | None = None


class AnalystQueryResponse(BaseModel):
    question: str
    is_success: bool
    operation: str
    conclusion: str
    calculation_performed: str
    computed_data: Any
    columns_used: list[str] = Field(default_factory=list)
    limitations: str
    suggested_next_question: str
    figure_json: dict[str, Any] | None = None
    used_fallback: bool = False
    error_message: str | None = None


# ------------------------------------------
# Projects & Workspace Schemas (M2)
# ------------------------------------------
class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str
    user_id: str
    dataset_count: int = 0
    created_at: str
    updated_at: str


# ------------------------------------------
# Privacy & DPDP Compliance Schemas (M2/M3)
# ------------------------------------------
class ConsentRecordCreate(BaseModel):
    consent_type: Literal["data_processing", "ai_analysis", "analytics_cookies"]
    granted: bool = True


class ConsentRecordResponse(BaseModel):
    id: str
    user_id: str
    consent_type: str
    granted: bool
    granted_at: str
    revoked_at: str | None = None


class AuditLogResponse(BaseModel):
    id: str
    user_id: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    ip_address: str | None = None
    created_at: str


# ------------------------------------------
# Authentication & User Account Schemas (M3)
# ------------------------------------------
class UserRegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(default="", max_length=100)


class UserLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str | None = None
    avatar_url: str | None = None
    created_at: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600
    user: UserProfileResponse


class DataExportResponse(BaseModel):
    user: UserProfileResponse
    exported_at: str
    projects: list[dict[str, Any]] = Field(default_factory=list)
    datasets: list[dict[str, Any]] = Field(default_factory=list)
    analyses: list[dict[str, Any]] = Field(default_factory=list)
    consent_records: list[dict[str, Any]] = Field(default_factory=list)
    audit_logs: list[dict[str, Any]] = Field(default_factory=list)


class AccountDeleteResponse(BaseModel):
    status: str
    message: str
    purged_user_id: str


