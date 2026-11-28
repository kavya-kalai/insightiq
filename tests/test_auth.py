"""Comprehensive Integration Tests for Authentication, JWT Verification, and DPDP Rights (Milestone 3)."""

import uuid
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.auth import create_access_token, hash_password, verify_password

client = TestClient(app)


def test_password_hashing_and_verification():
    """Verify cryptographic PBKDF2 hashing with unique random salts."""
    pwd = "SecretPassword123!"
    hashed = hash_password(pwd)
    assert hashed != pwd
    assert "$" in hashed
    assert verify_password(pwd, hashed) is True
    assert verify_password("WrongPassword", hashed) is False

    # Two hashes of the same password should differ due to distinct random salts
    hashed2 = hash_password(pwd)
    assert hashed != hashed2
    assert verify_password(pwd, hashed2) is True


def test_jwt_token_generation_and_decoding():
    """Test standard PyJWT token generation and validation."""
    user_id = str(uuid.uuid4())
    email = "test_jwt@example.com"
    token, expires_in = create_access_token(user_id, email)
    assert isinstance(token, str)
    assert expires_in > 0

    # Test me endpoint with this token
    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    # If user doesn't exist in DB yet, it returns 401
    assert resp.status_code == 401


def test_user_registration_success():
    """Test successful user registration returning JWT and profile."""
    unique_email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "email": unique_email,
        "password": "Password123!",
        "full_name": "Kavya Student",
    }
    resp = client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == unique_email
    assert data["user"]["full_name"] == "Kavya Student"


def test_user_registration_duplicate_email():
    """Test that registering an existing email returns 409 Conflict."""
    unique_email = f"dup_{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "email": unique_email,
        "password": "Password123!",
        "full_name": "First User",
    }
    r1 = client.post("/api/auth/register", json=payload)
    assert r1.status_code == 201

    r2 = client.post("/api/auth/register", json=payload)
    assert r2.status_code == 409
    assert "already exists" in r2.json()["detail"]


def test_user_registration_validation():
    """Test validation errors for passwords shorter than 6 characters."""
    payload = {
        "email": "short@example.com",
        "password": "123",  # < 6 chars
        "full_name": "Short Pwd",
    }
    resp = client.post("/api/auth/register", json=payload)
    assert resp.status_code == 422


def test_user_login_success_and_failure():
    """Test login with valid, wrong, and non-existent credentials."""
    email = f"login_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "ValidPassword123!"
    reg_payload = {"email": email, "password": pwd, "full_name": "Login User"}
    r = client.post("/api/auth/register", json=reg_payload)
    assert r.status_code == 201

    # Login with correct password
    login_resp = client.post("/api/auth/login", json={"email": email, "password": pwd})
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    assert token is not None

    # Login with wrong password
    bad_resp = client.post("/api/auth/login", json={"email": email, "password": "WrongPassword!"})
    assert bad_resp.status_code == 401

    # Login with unknown email
    unknown_resp = client.post("/api/auth/login", json={"email": "nobody@nowhere.com", "password": "pwd"})
    assert unknown_resp.status_code == 401


def test_authenticated_me_and_invalid_token():
    """Test /api/auth/me with valid and invalid tokens."""
    email = f"me_{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/auth/register", json={"email": email, "password": "Password123!", "full_name": "Me User"})
    token = r.json()["access_token"]

    # Valid token
    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == email

    # Invalid / forged token
    bad_token_resp = client.get("/api/auth/me", headers={"Authorization": "Bearer forged.invalid.token"})
    assert bad_token_resp.status_code == 401


def test_project_multi_tenant_isolation():
    """Test that projects created by User A are invisible to User B."""
    # Register User A
    user_a_email = f"usera_{uuid.uuid4().hex[:6]}@example.com"
    ra = client.post("/api/auth/register", json={"email": user_a_email, "password": "Password123!", "full_name": "User A"})
    token_a = ra.json()["access_token"]

    # Register User B
    user_b_email = f"userb_{uuid.uuid4().hex[:6]}@example.com"
    rb = client.post("/api/auth/register", json={"email": user_b_email, "password": "Password123!", "full_name": "User B"})
    token_b = rb.json()["access_token"]

    # User A creates a confidential project
    proj_resp = client.post(
        "/api/projects",
        json={"name": "Confidential AI Project A", "description": "Top secret"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert proj_resp.status_code == 201
    proj_id = proj_resp.json()["id"]

    # User A sees it
    list_a = client.get("/api/projects", headers={"Authorization": f"Bearer {token_a}"})
    assert list_a.status_code == 200
    assert any(p["id"] == proj_id for p in list_a.json())

    # User B cannot see User A's project
    list_b = client.get("/api/projects", headers={"Authorization": f"Bearer {token_b}"})
    assert list_b.status_code == 200
    assert not any(p["id"] == proj_id for p in list_b.json())


def test_dpdp_data_export_and_erasure():
    """Test DPDP Act 2023 compliance: Data Export and Account Deletion (Right to Erasure)."""
    email = f"dpdp_{uuid.uuid4().hex[:6]}@example.com"
    r = client.post("/api/auth/register", json={"email": email, "password": "Password123!", "full_name": "DPDP Subject"})
    token = r.json()["access_token"]
    auth_header = {"Authorization": f"Bearer {token}"}

    # Create project and consent record
    client.post("/api/projects", json={"name": "DPDP Project", "description": "Subject Workspace"}, headers=auth_header)
    client.post("/api/compliance/consent", json={"consent_type": "data_processing", "granted": True}, headers=auth_header)

    # 1. Right to Data Portability (Data Export)
    export_resp = client.post("/api/auth/data-export", headers=auth_header)
    assert export_resp.status_code == 200
    export_data = export_resp.json()
    assert export_data["user"]["email"] == email
    assert len(export_data["projects"]) >= 1
    assert any(p["name"] == "DPDP Project" for p in export_data["projects"])
    assert len(export_data["consent_records"]) >= 1

    # 2. Right to Erasure (Account Deletion)
    del_resp = client.delete("/api/auth/account", headers=auth_header)
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] == "success"

    # Subsequent access with this token is unauthorized
    after_del = client.get("/api/auth/me", headers=auth_header)
    assert after_del.status_code == 401
