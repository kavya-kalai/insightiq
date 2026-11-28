"""Unit and Integration Tests for InsightIQ Database, Storage, and DPDP Compliance (Milestone 2)."""

import os
import uuid
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
import pandas as pd

from backend.main import app
from backend.db.repository import DatabaseRepository, repo
from backend.config import settings

ROOT_DIR = Path(__file__).resolve().parent.parent
MIGRATION_PATH = ROOT_DIR / "backend" / "migrations" / "001_initial_schema.sql"

client = TestClient(app)


def test_migration_sql_structure():
    """Verify 001_initial_schema.sql defines all required 8 tables, RLS, and storage."""
    assert MIGRATION_PATH.exists()
    content = MIGRATION_PATH.read_text(encoding="utf-8")

    expected_tables = [
        "profiles",
        "projects",
        "datasets",
        "dataset_versions",
        "quality_reports",
        "analyses",
        "consent_records",
        "audit_logs",
    ]
    for tbl in expected_tables:
        assert f"CREATE TABLE IF NOT EXISTS public.{tbl}" in content or f"CREATE TABLE IF NOT EXISTS {tbl}" in content

    # Verify Row Level Security is enabled on all tables
    for tbl in expected_tables:
        assert f"ALTER TABLE public.{tbl} ENABLE ROW LEVEL SECURITY;" in content

    # Verify Storage bucket configuration
    assert "insightiq_datasets" in content
    assert "storage.buckets" in content


def test_repository_project_lifecycle():
    """Test project workspace creation, listing, and retrieval."""
    test_user = "00000000-0000-0000-0000-000000000001"
    proj = repo.create_project(
        user_id=test_user,
        name="Retail Analytics Q4",
        description="Quarterly sales evaluation project"
    )
    assert proj["name"] == "Retail Analytics Q4"
    assert proj["user_id"] == test_user

    retrieved = repo.get_project(proj["id"])
    assert retrieved is not None
    assert retrieved["name"] == "Retail Analytics Q4"

    projects = repo.list_projects(test_user)
    assert any(p["id"] == proj["id"] for p in projects)


def test_repository_storage_and_dataset():
    """Test storage upload/download and dataset creation."""
    test_user = "00000000-0000-0000-0000-000000000001"
    df = pd.DataFrame({"product": ["A", "B"], "revenue": [100.0, 250.0]})
    csv_bytes = df.to_csv(index=False).encode("utf-8")

    dataset_id = f"test_ds_storage_{uuid.uuid4().hex[:6]}"
    ds_res = repo.create_dataset(
        dataset_id=dataset_id,
        user_id=test_user,
        name="Test Inventory",
        original_filename="inventory.csv",
        file_bytes=csv_bytes,
        df=df,
    )
    assert ds_res["dataset_id"] == dataset_id
    assert ds_res["row_count"] == 2
    assert ds_res["col_count"] == 2

    # Check manager retrieval from database
    manager = repo.get_version_manager(dataset_id)
    assert manager is not None
    assert len(manager.get_active_version().df) == 2


def test_repository_dataset_versioning():
    """Test adding new versions to a dataset and switching active version."""
    dataset_id = "default"
    manager = repo.get_version_manager(dataset_id)
    raw_v = manager.get_active_version()

    # Create synthetic cleaned version
    cleaned_df = raw_v.df.dropna().head(50)
    repo.save_version(
        dataset_id=dataset_id,
        version_id="v2_synthetic_test",
        name="Cleaned Synthetic",
        df=cleaned_df,
        parent_version_id=raw_v.version_id,
        diff_summary={"rows_dropped": len(raw_v.df) - 50},
        recipes_applied=["drop_duplicates"],
        health_score=95.0,
    )

    versions = repo.list_dataset_versions(dataset_id)
    ver_ids = [v["version_id"] for v in versions]
    assert "v2_synthetic_test" in ver_ids

    # Switch active version
    repo.switch_active_version(dataset_id, "v2_synthetic_test")
    refreshed_mgr = repo.get_version_manager(dataset_id)
    assert refreshed_mgr.active_version_id == "v2_synthetic_test"

    # Switch back to raw
    repo.switch_active_version(dataset_id, "v1_raw")


def test_repository_dpdp_consent_and_audit():
    """Test India DPDP Act 2023 consent recording and audit logging."""
    test_user = "00000000-0000-0000-0000-000000000001"
    
    # Record Consent
    c_res = repo.record_consent(
        user_id=test_user,
        consent_type="data_processing",
        granted=True,
        ip_address="127.0.0.1",
        user_agent="pytest-client"
    )
    assert c_res["consent_type"] == "data_processing"
    assert c_res["granted"] is True

    consents = repo.list_consent_records(test_user)
    assert len(consents) >= 1
    assert any(c["consent_type"] == "data_processing" for c in consents)

    # Log Audit Event
    log_id = repo.log_audit(
        user_id=test_user,
        action="data_export",
        resource_type="dataset",
        resource_id="default",
        details={"format": "csv"},
        ip_address="127.0.0.1"
    )
    assert log_id is not None

    logs = repo.list_audit_logs(user_id=test_user, limit=10)
    assert len(logs) >= 1
    assert any(l["action"] == "data_export" for l in logs)


def test_api_projects_endpoints():
    """Test FastAPI /api/projects CRUD endpoints."""
    # List projects
    r = client.get("/api/projects")
    assert r.status_code == 200
    assert isinstance(r.json(), list)

    # Create project
    payload = {
        "name": "Supply Chain 2026",
        "description": "Logistics and shipment optimization"
    }
    r = client.post("/api/projects", json=payload)
    assert r.status_code == 201
    created = r.json()
    assert created["name"] == "Supply Chain 2026"
    assert "id" in created

    # Get project by ID
    r = client.get(f"/api/projects/{created['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "Supply Chain 2026"


def test_api_compliance_endpoints():
    """Test FastAPI /api/compliance endpoints for DPDP Act records and audit logs."""
    # Record consent
    payload = {
        "consent_type": "ai_analysis",
        "granted": True
    }
    r = client.post("/api/compliance/consent", json=payload)
    assert r.status_code == 201
    assert r.json()["consent_type"] == "ai_analysis"

    # List consents
    r = client.get("/api/compliance/consent")
    assert r.status_code == 200
    assert any(c["consent_type"] == "ai_analysis" for c in r.json())

    # Get audit logs
    r = client.get("/api/compliance/audit-logs")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
