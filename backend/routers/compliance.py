"""DPDP Compliance & Security Audit Router backed by DatabaseRepository."""

from fastapi import APIRouter, Depends, Request, status
from backend.auth import get_current_user
from backend.dependencies import get_db_repo
from backend.db.repository import DatabaseRepository
from backend.schemas import AuditLogResponse, ConsentRecordCreate, ConsentRecordResponse

router = APIRouter(prefix="/compliance", tags=["DPDP Compliance & Audit"])


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def get_audit_logs(
    limit: int = 50,
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(get_db_repo),
) -> list[AuditLogResponse]:
    """Retrieve tamper-evident audit logs for security and compliance."""
    logs = db.list_audit_logs(user_id=current_user["id"], limit=limit)
    return [AuditLogResponse(**log) for log in logs]


@router.get("/consent", response_model=list[ConsentRecordResponse])
def get_consent_records(
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(get_db_repo),
) -> list[ConsentRecordResponse]:
    """Retrieve all DPDP Act 2023 consent records for the current user."""
    records = db.list_consent_records(user_id=current_user["id"])
    return [ConsentRecordResponse(**r) for r in records]


@router.post("/consent", response_model=ConsentRecordResponse, status_code=status.HTTP_201_CREATED)
def record_consent(
    payload: ConsentRecordCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(get_db_repo),
) -> ConsentRecordResponse:
    """Record purpose-specific user consent under India's DPDP Act 2023."""
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    record = db.record_consent(
        user_id=current_user["id"],
        consent_type=payload.consent_type,
        granted=payload.granted,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    db.log_audit(
        user_id=current_user["id"],
        action="consent_updated",
        resource_type="consent",
        resource_id=record["id"],
        details={"type": payload.consent_type, "granted": payload.granted},
        ip_address=ip_address,
    )

    return ConsentRecordResponse(**record)
