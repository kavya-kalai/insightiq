"""Data Cleaning Studio router."""

from fastapi import APIRouter, Depends, HTTPException, status
from backend.dependencies import get_dataset_manager
from backend.schemas import (
    CleaningDiffModel,
    CleaningRecipeModel,
    CleaningResultResponse,
    ExecuteCleaningRequest,
)
from core.cleaner import (
    DatasetVersionManager,
    apply_cleaning_pipeline,
    suggest_cleaning_recipes,
)
from core.profiler import profile_dataset

router = APIRouter(prefix="/datasets", tags=["Cleaning Studio"])


@router.get("/{dataset_id}/cleaning/recipes", response_model=list[CleaningRecipeModel])
def get_cleaning_recipes(
    manager: DatasetVersionManager = Depends(get_dataset_manager),
) -> list[CleaningRecipeModel]:
    """Inspect dataset health and suggest targeted, previewable cleaning recipes."""
    active_v = manager.get_active_version()
    report = profile_dataset(active_v.df, dataset_name=active_v.name)
    recipes = suggest_cleaning_recipes(report)

    return [
        CleaningRecipeModel(
            recipe_id=r.recipe_id,
            action_type=r.action_type,
            column=r.column,
            description=r.description,
            parameters=r.parameters,
            estimated_impact=r.estimated_impact,
            is_approved=r.is_approved,
        )
        for r in recipes
    ]


@router.post("/{dataset_id}/cleaning/execute", response_model=CleaningResultResponse)
def execute_cleaning_pipeline(
    payload: ExecuteCleaningRequest,
    manager: DatasetVersionManager = Depends(get_dataset_manager),
) -> CleaningResultResponse:
    """Execute approved cleaning recipes non-destructively and create a new version."""
    active_v = manager.get_active_version()
    report = profile_dataset(active_v.df, dataset_name=active_v.name)
    available_recipes = suggest_cleaning_recipes(report)

    if not available_recipes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No cleaning recipes applicable to this dataset version.",
        )

    # Filter recipes by approved IDs (or approve all if approved_recipe_ids is empty/all)
    approved_set = set(payload.approved_recipe_ids)
    recipes_to_run = []
    for r in available_recipes:
        if not approved_set or r.recipe_id in approved_set:
            r.is_approved = True
            recipes_to_run.append(r)

    if not recipes_to_run:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No recipes were approved for execution.",
        )

    # Execute non-destructively
    cleaned_df, diffs = apply_cleaning_pipeline(active_v.df, recipes_to_run)

    # Register new immutable version
    new_version_name = f"Cleaned ({active_v.version_id})"
    new_version = manager.create_new_version(
        new_df=cleaned_df,
        name=new_version_name,
        applied_recipes=recipes_to_run,
        diffs=diffs,
    )

    diff_models = [
        CleaningDiffModel(
            action_type=d.action_type,
            column=d.column,
            rows_before=d.rows_before,
            rows_after=d.rows_after,
            affected_rows_count=d.affected_rows_count,
            nulls_before=d.nulls_before,
            nulls_after=d.nulls_after,
            details=d.details,
            sample_before=d.sample_before,
            sample_after=d.sample_after,
        )
        for d in diffs
    ]

    return CleaningResultResponse(
        new_version_id=new_version.version_id,
        previous_health_score=active_v.health_score,
        new_health_score=new_version.health_score,
        rows_before=len(active_v.df),
        rows_after=len(new_version.df),
        diffs=diff_models,
    )
