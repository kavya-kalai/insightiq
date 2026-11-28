"""Evidence-First AI Analyst Router."""

import json
from fastapi import APIRouter, Depends, HTTPException, status
from backend.dependencies import get_dataset_manager
from backend.schemas import AnalystQueryRequest, AnalystQueryResponse
from core.analyst import ask_analyst
from core.cleaner import DatasetVersionManager

router = APIRouter(prefix="/datasets", tags=["AI Analyst"])


@router.post("/{dataset_id}/analyst/ask", response_model=AnalystQueryResponse)
def ask_ai_analyst(
    payload: AnalystQueryRequest,
    manager: DatasetVersionManager = Depends(get_dataset_manager),
) -> AnalystQueryResponse:
    """Natural language question to evidence-backed validated computation.
    
    Guarantees zero numerical hallucinations:
    1. Compiles question to structured JSON execution plan.
    2. Validates plan against strict operation whitelist.
    3. Executes deterministically via Pandas.
    4. Explains verified facts only with traceable mathematical proofs.
    """
    if not payload.question.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question string cannot be empty.",
        )

    # Use requested version or active version
    if payload.version_id:
        version_obj = manager.get_version(payload.version_id)
        if not version_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Version '{payload.version_id}' does not exist.",
            )
        df = version_obj.df
    else:
        df = manager.get_active_version().df

    # Execute Evidence-First Pipeline
    res = ask_analyst(payload.question, df)

    fig_json = None
    if res.figure is not None:
        try:
            fig_json = json.loads(res.figure.to_json())
        except Exception:
            fig_json = None

    return AnalystQueryResponse(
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
