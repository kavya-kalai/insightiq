"""Authentication & DPDP Compliance Router (Register, Login, Data Export, Erasure)."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status

from backend.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.db.repository import DatabaseRepository, repo
from backend.db.supabase_client import get_supabase_client, is_supabase_configured
from backend.schemas import (
    AccountDeleteResponse,
    DataExportResponse,
    TokenResponse,
    UserLoginRequest,
    UserProfileResponse,
    UserRegisterRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication & User Accounts"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserRegisterRequest,
    request: Request,
    db: DatabaseRepository = Depends(lambda: repo),
) -> TokenResponse:
    """Register a new user account via Supabase Auth or local encrypted store."""
    email = payload.email.lower().strip()
    existing_user = db.get_user_by_email(email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user_id = str(uuid.uuid4())
    hashed_pwd = hash_password(payload.password)

    # Supabase cloud registration if configured
    if is_supabase_configured():
        supabase = get_supabase_client()
        if supabase:
            try:
                auth_res = supabase.auth.sign_up({
                    "email": email,
                    "password": payload.password,
                    "options": {"data": {"full_name": payload.full_name}},
                })
                if auth_res and auth_res.user:
                    user_id = str(auth_res.user.id)
            except Exception as exc:
                err_msg = str(exc).lower()
                # Rate limit hit — fall through and create local-only account
                if "rate" in err_msg or "over_email_send_rate_limit" in err_msg:
                    pass  # will use local user_id and SQLite only
                else:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Registration failed: {str(exc)}",
                    )

    user_profile = db.create_user_profile(
        user_id=user_id,
        email=email,
        full_name=payload.full_name,
        password_hash=hashed_pwd,
    )

    token, expires_in = create_access_token(user_id=user_id, email=email)

    ip_address = request.client.host if request.client else None
    db.log_audit(
        user_id=user_id,
        action="auth_register",
        resource_type="user",
        resource_id=user_id,
        details={"email": email},
        ip_address=ip_address,
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserProfileResponse(**user_profile),
    )


@router.post("/login", response_model=TokenResponse)
def login_user(
    payload: UserLoginRequest,
    request: Request,
    db: DatabaseRepository = Depends(lambda: repo),
) -> TokenResponse:
    """Authenticate with email and password and receive a signed JWT token."""
    email = payload.email.lower().strip()
    user = db.get_user_by_email(email)

    # Try Supabase cloud auth if configured
    supabase_succeeded = False
    if is_supabase_configured():
        supabase = get_supabase_client()
        if supabase:
            try:
                auth_res = supabase.auth.sign_in_with_password({
                    "email": email,
                    "password": payload.password,
                })
                if auth_res and auth_res.user and auth_res.session:
                    user_id = str(auth_res.user.id)
                    profile = db.get_user_by_id(user_id)
                    if not profile:
                        profile = db.create_user_profile(
                            user_id=user_id,
                            email=email,
                            full_name=auth_res.user.user_metadata.get("full_name", ""),
                        )
                    return TokenResponse(
                        access_token=auth_res.session.access_token,
                        token_type="bearer",
                        expires_in=auth_res.session.expires_in or 3600,
                        user=UserProfileResponse(**profile),
                    )
            except Exception as supabase_exc:
                err_msg = str(supabase_exc).lower()
                # Wrong password confirmed by Supabase → no point trying local
                if "invalid login credentials" in err_msg and user and user.get("password_hash"):
                    # Still try local — user may exist locally but not in Supabase
                    pass
                # For all other errors (rate limit, network, etc.) fall through to local

    # Local authentication fallback
    if not user or not user.get("password_hash"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token, expires_in = create_access_token(user_id=user["id"], email=user["email"])

    ip_address = request.client.host if request.client else None
    db.log_audit(
        user_id=user["id"],
        action="auth_login",
        resource_type="user",
        resource_id=user["id"],
        ip_address=ip_address,
    )

    clean_profile = db.get_user_by_id(user["id"])
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserProfileResponse(**clean_profile),
    )


@router.post("/logout")
def logout_user(
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(lambda: repo),
):
    """Log out user and record logout in audit trail."""
    db.log_audit(
        user_id=current_user["id"],
        action="auth_logout",
        resource_type="user",
        resource_id=current_user["id"],
    )
    return {"status": "success", "message": "Successfully logged out."}


@router.get("/me", response_model=UserProfileResponse)
def get_current_user_profile(
    current_user: dict = Depends(get_current_user),
) -> UserProfileResponse:
    """Get the currently logged in user's profile."""
    return UserProfileResponse(
        id=current_user["id"],
        email=current_user["email"],
        full_name=current_user.get("full_name"),
        avatar_url=current_user.get("avatar_url"),
        created_at=current_user["created_at"],
    )


# -----------------------------------------------------------------------------
# DPDP Act 2023 Compliance: User Rights (Data Portability & Erasure)
# -----------------------------------------------------------------------------
@router.post("/data-export", response_model=DataExportResponse)
def export_user_data(
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(lambda: repo),
) -> DataExportResponse:
    """DPDP Act Right to Data Portability: export full user workspace, datasets, and logs."""
    export_payload = db.export_user_data(current_user["id"])
    db.log_audit(
        user_id=current_user["id"],
        action="data_export",
        resource_type="user",
        resource_id=current_user["id"],
    )
    return DataExportResponse(
        user=UserProfileResponse(**export_payload["user"]),
        exported_at=export_payload["exported_at"],
        projects=export_payload["projects"],
        datasets=export_payload["datasets"],
        analyses=export_payload["analyses"],
        consent_records=export_payload["consent_records"],
        audit_logs=export_payload["audit_logs"],
    )


@router.delete("/account", response_model=AccountDeleteResponse)
def delete_account(
    current_user: dict = Depends(get_current_user),
    db: DatabaseRepository = Depends(lambda: repo),
) -> AccountDeleteResponse:
    """DPDP Act Right to Erasure (Forgotten): completely purge user account and all data."""
    user_id = current_user["id"]
    db.log_audit(
        user_id=user_id,
        action="account_deleted",
        resource_type="user",
        resource_id=user_id,
    )
    success = db.delete_user_account(user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account could not be found for deletion.",
        )

    return AccountDeleteResponse(
        status="success",
        message="User account and all associated datasets, projects, and analyses have been permanently deleted.",
        purged_user_id=user_id,
    )
