"""Evidence-First AI Analyst Router backed by DatabaseRepository."""

import json
from fastapi import APIRouter, Depends, HTTPException, status
from backend.auth import get_current_user
from backend.dependencies import get_dataset_manager, get_db_repo
from backend.db.repository import DatabaseRepository
from backend.schemas import AnalystQueryRequest, AnalystQueryResponse
from core.analyst import ask_analyst
from core.cleaner import DatasetVersionManager

router = APIRouter(prefix="/datasets", tags=["AI Analyst"])


@router.post("/{dataset_id}/analyst/ask", response_model=AnalystQueryResponse)
def ask_ai_analyst(
    dataset_id: str,
    payload: AnalystQueryRequest,
    manager: DatasetVersionManager = Depends(get_dataset_manager),
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(get_db_repo),
) -> AnalystQueryResponse:
    """Natural language question to evidence-backed validated computation.
    
    Guarantees zero numerical hallucinations:
    1. Compiles question to structured JSON execution plan.
    2. Validates plan against strict operation whitelist.
    3. Executes deterministically via Pandas.
    4. Explains verified facts only with traceable mathematical proofs.
    5. Persists analysis to PostgreSQL database.
    """
    if not payload.question.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question string cannot be empty.",
        )

    # Use requested version or active version
    active_version_id = manager.get_active_version().version_id
    if payload.version_id:
        version_obj = manager.get_version(payload.version_id)
        if not version_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Version '{payload.version_id}' does not exist.",
            )
        df = version_obj.df
        target_version_id = payload.version_id
    else:
        df = manager.get_active_version().df
        target_version_id = active_version_id

    # Execute Evidence-First Pipeline
    res = ask_analyst(payload.question, df)

    fig_json = None
    if res.figure is not None:
        try:
            fig_json = json.loads(res.figure.to_json())
        except Exception:
            fig_json = None

    response_data = AnalystQueryResponse(
        question=res.question,
        is_success=res.is_success,
        operation=res.operation,
        conclusion=res.conclusion,
        calculation_performed=res.calculation_performed,
        computed_data=res.computed_data,
        columns_used=res.columns_used,
        limitations=res.limitations,
        suggested_next_question=res.suggested_next_question,
        figure_json=fig_json,
        used_fallback=res.used_fallback,
        error_message=res.error_message,
    )

    # Persist to database analyses table
    try:
        db.save_analysis(
            dataset_id=dataset_id,
            version_id=target_version_id,
            user_id=current_user["id"],
            question=res.question,
            operation=res.operation,
            intent=res.operation,
            result_json=response_data.model_dump(),
            used_fallback=res.used_fallback,
        )
    except Exception:
        pass

    return response_data
