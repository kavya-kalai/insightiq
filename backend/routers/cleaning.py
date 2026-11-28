"""Data Cleaning Studio router backed by DatabaseRepository."""

from fastapi import APIRouter, Depends, HTTPException, status
from backend.dependencies import get_dataset_manager, get_db_repo
from backend.db.repository import DatabaseRepository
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
    dataset_id: str,
    payload: ExecuteCleaningRequest,
    manager: DatasetVersionManager = Depends(get_dataset_manager),
    db: DatabaseRepository = Depends(get_db_repo),
) -> CleaningResultResponse:
    """Execute approved cleaning recipes non-destructively and persist new version to database."""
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

    # Register new immutable version in memory manager
    new_version_name = f"Cleaned ({active_v.version_id})"
    new_version = manager.create_new_version(
        new_df=cleaned_df,
        name=new_version_name,
        applied_recipes=recipes_to_run,
        diffs=diffs,
    )

    # Persist version to database & storage
    diff_summary_dict = {
        "recipes_count": len(recipes_to_run),
        "diffs": [
            {"action": d.action_type, "column": d.column, "details": d.details}
            for d in diffs
        ],
    }
    db.save_version(
        dataset_id=dataset_id,
        version_id=new_version.version_id,
        name=new_version_name,
        df=new_version.df,
        parent_version_id=active_v.version_id,
        diff_summary=diff_summary_dict,
        recipes_applied=[r.recipe_id for r in recipes_to_run],
        health_score=new_version.health_score,
    )

    # Log audit event
    db.log_audit(
        user_id=None,
        action="dataset_clean",
        resource_type="dataset",
        resource_id=dataset_id,
        details={
            "parent_version": active_v.version_id,
            "new_version": new_version.version_id,
            "recipes_count": len(recipes_to_run),
            "rows_affected": len(active_v.df) - len(new_version.df)
        }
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
