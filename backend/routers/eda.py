"""Automated EDA & Plotly Visualization Router."""

import json
from fastapi import APIRouter, Depends, HTTPException, status
from backend.dependencies import get_dataset_manager
from backend.schemas import (
    ChartRecommendationRequest,
    ChartRecommendationResponse,
    CorrelationPairModel,
    CorrelationResponse,
    SummaryStatisticsResponse,
)
from core.cleaner import DatasetVersionManager
from core.eda import (
    compute_correlation_matrix,
    compute_summary_statistics,
    recommend_chart,
)

router = APIRouter(prefix="/datasets", tags=["Automated EDA"])


@router.get("/{dataset_id}/eda/summary", response_model=SummaryStatisticsResponse)
def get_eda_summary(
    manager: DatasetVersionManager = Depends(get_dataset_manager),
) -> SummaryStatisticsResponse:
    """Retrieve statistical moments (mean, std, skewness, kurtosis) and mode distributions."""
    active_v = manager.get_active_version()
    stats = compute_summary_statistics(active_v.df)
    return SummaryStatisticsResponse(
        numeric=stats.get("numeric", {}),
        categorical=stats.get("categorical", {}),
        row_count=stats.get("row_count", len(active_v.df)),
        column_count=stats.get("column_count", len(active_v.df.columns)),
    )


@router.get("/{dataset_id}/eda/correlations", response_model=CorrelationResponse)
def get_eda_correlations(
    manager: DatasetVersionManager = Depends(get_dataset_manager),
) -> CorrelationResponse:
    """Retrieve Pearson correlation matrix and top correlated variable pairs."""
    active_v = manager.get_active_version()
    corr_df, pairs = compute_correlation_matrix(active_v.df)

    if corr_df.empty:
        return CorrelationResponse(columns=[], matrix=[], top_pairs=[])

    matrix_rows = corr_df.values.tolist()
    # Replace NaNs with None for valid JSON serialization
    safe_matrix = [
        [None if (val is None or val != val) else round(float(val), 3) for val in row]
        for row in matrix_rows
    ]

    top_pair_models = [
        CorrelationPairModel(
            col1=p["col1"],
            col2=p["col2"],
            correlation=p["correlation"],
            abs_correlation=p["abs_correlation"],
        )
        for p in pairs
    ]

    return CorrelationResponse(
        columns=list(corr_df.columns),
        matrix=safe_matrix,
        top_pairs=top_pair_models,
    )


@router.post("/{dataset_id}/eda/recommend-chart", response_model=ChartRecommendationResponse)
def get_recommended_chart(
    payload: ChartRecommendationRequest,
    manager: DatasetVersionManager = Depends(get_dataset_manager),
) -> ChartRecommendationResponse:
    """Automatically select and return interactive Plotly JSON chart specification."""
    active_v = manager.get_active_version()
    df = active_v.df

    if payload.col_x not in df.columns:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Column '{payload.col_x}' does not exist in dataset.",
        )
    if payload.col_y and payload.col_y not in df.columns:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Column '{payload.col_y}' does not exist in dataset.",
        )

    chart_type, fig = recommend_chart(df, payload.col_x, payload.col_y)
    fig_json = json.loads(fig.to_json())

    return ChartRecommendationResponse(
        chart_type=chart_type,
        figure_json=fig_json,
    )
