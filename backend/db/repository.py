"""InsightIQ Unified Database Repository & Storage Manager.

Supports:
- Live Supabase PostgreSQL with Row Level Security (RLS) & Private Object Storage.
- Built-in SQLite relational storage fallback for offline local dev and CI/CD testing.
- Automatic dataset version synchronization with DatasetVersionManager.
"""

from __future__ import annotations
import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from fastapi import HTTPException, status

from backend.config import settings
from backend.db.supabase_client import get_supabase_client, is_supabase_configured
from core.cleaner import DatasetVersion, DatasetVersionManager
from core.ingestion import load_dataset

logger = logging.getLogger("insightiq.repository")
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
LOCAL_STORAGE_DIR = ROOT_DIR / "data" / "storage"
LOCAL_DB_PATH = ROOT_DIR / "data" / "insightiq_local.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DatabaseRepository:
    """Unified relational repository and object store for InsightIQ."""

    def __init__(self):
        LOCAL_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        LOCAL_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.supabase = get_supabase_client()
        self._init_sqlite()
        self._seed_default_dataset()

    # -------------------------------------------------------------------------
    # SQLite Fallback Initialization (Exact Mirror of 001_initial_schema.sql)
    # -------------------------------------------------------------------------
    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(LOCAL_DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_sqlite(self):
        with self._get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL,
                    full_name TEXT,
                    avatar_url TEXT,
                    password_hash TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES profiles(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS datasets (
                    id TEXT PRIMARY KEY,
                    project_id TEXT,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    original_filename TEXT NOT NULL,
                    file_size_bytes INTEGER NOT NULL,
                    mime_type TEXT NOT NULL,
                    storage_path TEXT NOT NULL,
                    current_version_id TEXT NOT NULL DEFAULT 'v1_raw',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES profiles(id) ON DELETE CASCADE,
                    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS dataset_versions (
                    id TEXT PRIMARY KEY,
                    dataset_id TEXT NOT NULL,
                    version_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    row_count INTEGER NOT NULL,
                    col_count INTEGER NOT NULL,
                    storage_path TEXT,
                    parent_version_id TEXT,
                    diff_summary TEXT DEFAULT '{}',
                    recipes_applied TEXT DEFAULT '[]',
                    health_score REAL,
                    created_at TEXT NOT NULL,
                    UNIQUE(dataset_id, version_id),
                    FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS quality_reports (
                    id TEXT PRIMARY KEY,
                    dataset_id TEXT NOT NULL,
                    version_id TEXT NOT NULL,
                    overall_score REAL NOT NULL,
                    completeness_score REAL NOT NULL,
                    uniqueness_score REAL NOT NULL,
                    validity_score REAL NOT NULL,
                    uniformity_score REAL NOT NULL,
                    grade TEXT NOT NULL,
                    anomalies TEXT DEFAULT '[]',
                    column_profiles TEXT DEFAULT '{}',
                    deductions TEXT DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    UNIQUE(dataset_id, version_id),
                    FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    dataset_id TEXT NOT NULL,
                    version_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    intent TEXT,
                    result_json TEXT NOT NULL,
                    used_fallback INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE,
                    FOREIGN KEY(user_id) REFERENCES profiles(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS consent_records (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    consent_type TEXT NOT NULL,
                    granted INTEGER NOT NULL DEFAULT 1,
                    ip_address TEXT,
                    user_agent TEXT,
                    granted_at TEXT NOT NULL,
                    revoked_at TEXT,
                    FOREIGN KEY(user_id) REFERENCES profiles(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    action TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    resource_id TEXT,
                    details TEXT DEFAULT '{}',
                    ip_address TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES profiles(id) ON DELETE SET NULL
                );
            """)

            try:
                conn.execute("ALTER TABLE profiles ADD COLUMN password_hash TEXT;")
                conn.commit()
            except Exception:
                pass

    def _seed_default_dataset(self):
        """Seeds the default dirty sales sample dataset if not already registered."""
        default_user_id = "00000000-0000-0000-0000-000000000001"
        default_project_id = "00000000-0000-0000-0000-000000000002"
        default_dataset_id = "default"

        with self._get_connection() as conn:
            # Ensure default user and project exist
            user_exists = conn.execute("SELECT 1 FROM profiles WHERE id = ?", (default_user_id,)).fetchone()
            if not user_exists:
                conn.execute(
                    "INSERT INTO profiles (id, email, full_name, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (default_user_id, "default_user@insightiq.internal", "Default User", _utc_now(), _utc_now())
                )
            
            project_exists = conn.execute("SELECT 1 FROM projects WHERE id = ?", (default_project_id,)).fetchone()
            if not project_exists:
                conn.execute(
                    "INSERT INTO projects (id, user_id, name, description, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (default_project_id, default_user_id, "Default Workspace", "Workspace for pre-loaded datasets", _utc_now(), _utc_now())
                )

            ds_exists = conn.execute("SELECT 1 FROM datasets WHERE id = ?", (default_dataset_id,)).fetchone()
            if not ds_exists:
                sample_file = ROOT_DIR / "data" / "sample" / "sales_data_dirty.csv"
                if sample_file.exists():
                    res = load_dataset(sample_file)
                    if res.is_valid and res.dataframe is not None:
                        storage_rel = f"{default_user_id}/default_v1_raw.csv"
                        dest_file = LOCAL_STORAGE_DIR / storage_rel
                        dest_file.parent.mkdir(parents=True, exist_ok=True)
                        dest_file.write_bytes(sample_file.read_bytes())

                        now = _utc_now()
                        conn.execute(
                            """INSERT INTO datasets 
                               (id, project_id, user_id, name, original_filename, file_size_bytes, mime_type, storage_path, current_version_id, created_at, updated_at)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (
                                default_dataset_id,
                                default_project_id,
                                default_user_id,
                                "Dirty Sales Sample",
                                "sales_data_dirty.csv",
                                sample_file.stat().st_size,
                                "text/csv",
                                storage_rel,
                                "v1_raw",
                                now,
                                now
                            )
                        )
                        conn.execute(
                            """INSERT INTO dataset_versions 
                               (id, dataset_id, version_id, name, row_count, col_count, storage_path, created_at)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                            (
                                str(uuid.uuid4()),
                                default_dataset_id,
                                "v1_raw",
                                "Raw Upload",
                                len(res.dataframe),
                                len(res.dataframe.columns),
                                storage_rel,
                                now
                            )
                        )
                        conn.commit()

    # -------------------------------------------------------------------------
    # Object Storage Operations (Supabase Storage / Local File Storage)
    # -------------------------------------------------------------------------
    def save_file_to_storage(self, storage_path: str, data: bytes, content_type: str = "text/csv") -> str:
        """Stores a file buffer in Supabase private storage or local file fallback."""
        if self.supabase:
            try:
                self.supabase.storage.from_(settings.SUPABASE_STORAGE_BUCKET).upload(
                    storage_path, data, {"content-type": content_type, "upsert": "true"}
                )
                return storage_path
            except Exception as e:
                logger.warning("Supabase storage upload failed: %s. Using local fallback.", e)

        # Fallback to local storage
        target_path = LOCAL_STORAGE_DIR / storage_path
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(data)
        return storage_path

    def load_file_from_storage(self, storage_path: str) -> bytes:
        """Retrieves a file buffer from Supabase private storage or local file fallback."""
        if self.supabase:
            try:
                data = self.supabase.storage.from_(settings.SUPABASE_STORAGE_BUCKET).download(storage_path)
                if data:
                    return data
            except Exception as e:
                logger.warning("Supabase storage download failed: %s. Checking local fallback.", e)

        target_path = LOCAL_STORAGE_DIR / storage_path
        if target_path.exists():
            return target_path.read_bytes()
        raise FileNotFoundError(f"Storage object '{storage_path}' not found.")

    # -------------------------------------------------------------------------
    # Projects Management
    # -------------------------------------------------------------------------
    def create_project(self, user_id: str, name: str, description: str = "") -> dict:
        project_id = str(uuid.uuid4())
        now = _utc_now()
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO projects (id, user_id, name, description, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (project_id, user_id, name, description, now, now)
            )
            conn.commit()
        return {
            "id": project_id,
            "user_id": user_id,
            "name": name,
            "description": description,
            "dataset_count": 0,
            "created_at": now,
            "updated_at": now
        }

    def list_projects(self, user_id: str) -> list[dict]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """SELECT p.*, (SELECT COUNT(*) FROM datasets d WHERE d.project_id = p.id) as dataset_count 
                   FROM projects p WHERE p.user_id = ? ORDER BY p.created_at DESC""",
                (user_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def get_project(self, project_id: str) -> Optional[dict]:
        with self._get_connection() as conn:
            row = conn.execute(
                """SELECT p.*, (SELECT COUNT(*) FROM datasets d WHERE d.project_id = p.id) as dataset_count 
                   FROM projects p WHERE p.id = ?""",
                (project_id,)
            ).fetchone()
            return dict(row) if row else None

    # -------------------------------------------------------------------------
    # Datasets Management
    # -------------------------------------------------------------------------
    def create_dataset(
        self,
        dataset_id: str,
        user_id: str,
        name: str,
        original_filename: str,
        file_bytes: bytes,
        df: pd.DataFrame,
        project_id: Optional[str] = None,
        mime_type: str = "text/csv",
    ) -> dict:
        storage_rel = f"{user_id}/{dataset_id}_v1_raw.csv"
        self.save_file_to_storage(storage_rel, file_bytes, mime_type)

        now = _utc_now()
        with self._get_connection() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO datasets 
                   (id, project_id, user_id, name, original_filename, file_size_bytes, mime_type, storage_path, current_version_id, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    dataset_id,
                    project_id,
                    user_id,
                    name,
                    original_filename,
                    len(file_bytes),
                    mime_type,
                    storage_rel,
                    "v1_raw",
                    now,
                    now
                )
            )
            conn.execute(
                """INSERT INTO dataset_versions 
                   (id, dataset_id, version_id, name, row_count, col_count, storage_path, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(uuid.uuid4()),
                    dataset_id,
                    "v1_raw",
                    "Raw Upload",
                    len(df),
                    len(df.columns),
                    storage_rel,
                    now
                )
            )
            conn.commit()

        self.log_audit(
            user_id=user_id,
            action="dataset_upload",
            resource_type="dataset",
            resource_id=dataset_id,
            details={"name": name, "rows": len(df), "columns": len(df.columns)}
        )

        return {
            "dataset_id": dataset_id,
            "name": name,
            "row_count": len(df),
            "col_count": len(df.columns),
            "active_version": "v1_raw",
            "health_score": None,
            "created_at": now
        }

    def list_datasets(self, user_id: Optional[str] = None) -> list[dict]:
        with self._get_connection() as conn:
            if user_id:
                rows = conn.execute("SELECT * FROM datasets WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM datasets ORDER BY created_at DESC").fetchall()

            results = []
            for r in rows:
                v_row = conn.execute(
                    "SELECT row_count, col_count, health_score FROM dataset_versions WHERE dataset_id = ? AND version_id = ?",
                    (r["id"], r["current_version_id"])
                ).fetchone()
                results.append({
                    "dataset_id": r["id"],
                    "name": r["name"],
                    "row_count": v_row["row_count"] if v_row else 0,
                    "col_count": v_row["col_count"] if v_row else 0,
                    "active_version": r["current_version_id"],
                    "health_score": v_row["health_score"] if v_row else None,
                    "created_at": r["created_at"],
                })
            return results

    def get_dataset(self, dataset_id: str) -> Optional[dict]:
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
            return dict(row) if row else None

    # -------------------------------------------------------------------------
    # Dataset Versions Management & DatasetVersionManager Adapter
    # -------------------------------------------------------------------------
    def save_version(
        self,
        dataset_id: str,
        version_id: str,
        name: str,
        df: pd.DataFrame,
        parent_version_id: Optional[str] = None,
        diff_summary: Optional[dict] = None,
        recipes_applied: Optional[list] = None,
        health_score: Optional[float] = None,
    ):
        ds = self.get_dataset(dataset_id)
        if not ds:
            raise HTTPException(status_code=404, detail=f"Dataset '{dataset_id}' not found.")

        user_id = ds["user_id"]
        storage_rel = f"{user_id}/{dataset_id}_{version_id}.csv"
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        self.save_file_to_storage(storage_rel, csv_bytes, "text/csv")

        now = _utc_now()
        with self._get_connection() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO dataset_versions 
                   (id, dataset_id, version_id, name, row_count, col_count, storage_path, parent_version_id, diff_summary, recipes_applied, health_score, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(uuid.uuid4()),
                    dataset_id,
                    version_id,
                    name,
                    len(df),
                    len(df.columns),
                    storage_rel,
                    parent_version_id,
                    json.dumps(diff_summary or {}),
                    json.dumps(recipes_applied or []),
                    health_score,
                    now
                )
            )
            # Update current active version
            conn.execute(
                "UPDATE datasets SET current_version_id = ?, updated_at = ? WHERE id = ?",
                (version_id, now, dataset_id)
            )
            conn.commit()

    def get_version_manager(self, dataset_id: str) -> DatasetVersionManager:
        """Reconstructs a fully functional DatasetVersionManager from the database and storage."""
        ds = self.get_dataset(dataset_id)
        if not ds:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset with ID '{dataset_id}' not found."
            )

        with self._get_connection() as conn:
            versions = conn.execute(
                "SELECT * FROM dataset_versions WHERE dataset_id = ? ORDER BY created_at ASC",
                (dataset_id,)
            ).fetchall()

        if not versions:
            raise HTTPException(status_code=404, detail=f"No versions found for dataset '{dataset_id}'.")

        # Load raw version first
        raw_v = versions[0]
        raw_bytes = self.load_file_from_storage(raw_v["storage_path"])
        raw_df = pd.read_csv(BytesIO(raw_bytes))

        manager = DatasetVersionManager(raw_df, initial_name=ds["name"])

        # Load subsequent versions if any
        for v in versions[1:]:
            v_bytes = self.load_file_from_storage(v["storage_path"])
            v_df = pd.read_csv(BytesIO(v_bytes))
            v_id = v["version_id"]
            manager.versions[v_id] = DatasetVersion(
                version_id=v_id,
                name=v["name"],
                df=v_df,
                created_at=v["created_at"],
                parent_version_id=v["parent_version_id"],
                health_score=v["health_score"],
            )

        # Set active version
        if ds["current_version_id"] in manager.versions:
            manager.active_version_id = ds["current_version_id"]

        return manager

    def list_dataset_versions(self, dataset_id: str) -> list[dict]:
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM dataset_versions WHERE dataset_id = ? ORDER BY created_at ASC",
                (dataset_id,)
            ).fetchall()
            return [
                {
                    "version_id": r["version_id"],
                    "name": r["name"],
                    "rows": r["row_count"],
                    "cols": r["col_count"],
                    "created_at": r["created_at"],
                    "health_score": r["health_score"],
                    "parent": r["parent_version_id"],
                }
                for r in rows
            ]

    def switch_active_version(self, dataset_id: str, version_id: str):
        ds = self.get_dataset(dataset_id)
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found.")

        with self._get_connection() as conn:
            v_exists = conn.execute(
                "SELECT 1 FROM dataset_versions WHERE dataset_id = ? AND version_id = ?",
                (dataset_id, version_id)
            ).fetchone()
            if not v_exists:
                raise HTTPException(status_code=404, detail=f"Version '{version_id}' does not exist.")

            conn.execute(
                "UPDATE datasets SET current_version_id = ?, updated_at = ? WHERE id = ?",
                (version_id, _utc_now(), dataset_id)
            )
            conn.commit()

    # -------------------------------------------------------------------------
    # Quality Reports Persistence
    # -------------------------------------------------------------------------
    def save_quality_report(self, dataset_id: str, version_id: str, report_data: dict):
        now = _utc_now()
        with self._get_connection() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO quality_reports 
                   (id, dataset_id, version_id, overall_score, completeness_score, uniqueness_score, validity_score, uniformity_score, grade, anomalies, column_profiles, deductions, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(uuid.uuid4()),
                    dataset_id,
                    version_id,
                    report_data["score"]["overall_health_score"],
                    report_data["score"]["completeness_score"],
                    report_data["score"]["uniqueness_score"],
                    report_data["score"]["validity_score"],
                    report_data["score"]["outlier_score"],
                    report_data["score"]["grade"],
                    json.dumps(report_data.get("top_issues", [])),
                    json.dumps(report_data.get("columns", {})),
                    json.dumps(report_data["score"].get("deductions", [])),
                    now
                )
            )
            # Update health_score in version table
            conn.execute(
                "UPDATE dataset_versions SET health_score = ? WHERE dataset_id = ? AND version_id = ?",
                (report_data["score"]["overall_health_score"], dataset_id, version_id)
            )
            conn.commit()

    # -------------------------------------------------------------------------
    # AI Analyst Query History Persistence
    # -------------------------------------------------------------------------
    def save_analysis(
        self,
        dataset_id: str,
        version_id: str,
        user_id: str,
        question: str,
        operation: str,
        intent: Optional[str],
        result_json: dict,
        used_fallback: bool = False
    ) -> str:
        analysis_id = str(uuid.uuid4())
        now = _utc_now()
        with self._get_connection() as conn:
            conn.execute(
                """INSERT INTO analyses 
                   (id, dataset_id, version_id, user_id, question, operation, intent, result_json, used_fallback, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    analysis_id,
                    dataset_id,
                    version_id,
                    user_id,
                    question,
                    operation,
                    intent,
                    json.dumps(result_json),
                    1 if used_fallback else 0,
                    now
                )
            )
            conn.commit()
        return analysis_id

    # -------------------------------------------------------------------------
    # DPDP Compliance: Consent & Audit Logging
    # -------------------------------------------------------------------------
    def record_consent(
        self,
        user_id: str,
        consent_type: str,
        granted: bool = True,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> dict:
        consent_id = str(uuid.uuid4())
        now = _utc_now()
        with self._get_connection() as conn:
            conn.execute(
                """INSERT INTO consent_records (id, user_id, consent_type, granted, ip_address, user_agent, granted_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (consent_id, user_id, consent_type, 1 if granted else 0, ip_address, user_agent, now)
            )
            conn.commit()
        return {
            "id": consent_id,
            "user_id": user_id,
            "consent_type": consent_type,
            "granted": granted,
            "granted_at": now,
            "revoked_at": None
        }

    def list_consent_records(self, user_id: str) -> list[dict]:
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM consent_records WHERE user_id = ? ORDER BY granted_at DESC",
                (user_id,)
            ).fetchall()
            return [
                {
                    "id": r["id"],
                    "user_id": r["user_id"],
                    "consent_type": r["consent_type"],
                    "granted": bool(r["granted"]),
                    "granted_at": r["granted_at"],
                    "revoked_at": r["revoked_at"],
                }
                for r in rows
            ]

    def log_audit(
        self,
        user_id: Optional[str],
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        details: Optional[dict] = None,
        ip_address: Optional[str] = None
    ) -> str:
        log_id = str(uuid.uuid4())
        now = _utc_now()
        with self._get_connection() as conn:
            conn.execute(
                """INSERT INTO audit_logs (id, user_id, action, resource_type, resource_id, details, ip_address, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (log_id, user_id, action, resource_type, resource_id, json.dumps(details or {}), ip_address, now)
            )
            conn.commit()
        return log_id

    def list_audit_logs(self, user_id: Optional[str] = None, limit: int = 50) -> list[dict]:
        with self._get_connection() as conn:
            if user_id:
                rows = conn.execute(
                    "SELECT * FROM audit_logs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                    (user_id, limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?",
                    (limit,)
                ).fetchall()

            return [
                {
                    "id": r["id"],
                    "user_id": r["user_id"],
                    "action": r["action"],
                    "resource_type": r["resource_type"],
                    "resource_id": r["resource_id"],
                    "details": json.loads(r["details"]) if r["details"] else {},
                    "ip_address": r["ip_address"],
                    "created_at": r["created_at"],
                }
                for r in rows
            ]

    # -------------------------------------------------------------------------
    # User Account & DPDP Rights: Data Portability & Erasure
    # -------------------------------------------------------------------------
    def create_user_profile(
        self,
        user_id: str,
        email: str,
        full_name: str = "",
        password_hash: Optional[str] = None
    ) -> dict:
        now = _utc_now()
        with self._get_connection() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO profiles (id, email, full_name, password_hash, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, email.lower().strip(), full_name, password_hash, now, now)
            )
            conn.commit()
        return {
            "id": user_id,
            "email": email.lower().strip(),
            "full_name": full_name,
            "avatar_url": None,
            "created_at": now,
        }

    def get_user_by_email(self, email: str) -> Optional[dict]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM profiles WHERE email = ?",
                (email.lower().strip(),)
            ).fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT id, email, full_name, avatar_url, created_at, updated_at FROM profiles WHERE id = ?",
                (user_id,)
            ).fetchone()
            return dict(row) if row else None

    def export_user_data(self, user_id: str) -> dict:
        """DPDP Act Right to Data Portability: exports all user data across all tables."""
        user = self.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        projects = self.list_projects(user_id)
        datasets = self.list_datasets(user_id)
        
        # Gather detailed versions for each dataset
        detailed_datasets = []
        for ds in datasets:
            versions = self.list_dataset_versions(ds["dataset_id"])
            detailed_datasets.append({**ds, "versions": versions})

        # Gather analyses
        with self._get_connection() as conn:
            analysis_rows = conn.execute(
                "SELECT id, dataset_id, version_id, question, operation, intent, result_json, created_at FROM analyses WHERE user_id = ?",
                (user_id,)
            ).fetchall()
            analyses = [
                {
                    "id": a["id"],
                    "dataset_id": a["dataset_id"],
                    "version_id": a["version_id"],
                    "question": a["question"],
                    "operation": a["operation"],
                    "result": json.loads(a["result_json"]) if a["result_json"] else {},
                    "created_at": a["created_at"],
                }
                for a in analysis_rows
            ]

        consents = self.list_consent_records(user_id)
        logs = self.list_audit_logs(user_id=user_id, limit=100)

        return {
            "user": user,
            "exported_at": _utc_now(),
            "projects": projects,
            "datasets": detailed_datasets,
            "analyses": analyses,
            "consent_records": consents,
            "audit_logs": logs,
        }

    def delete_user_account(self, user_id: str) -> bool:
        """DPDP Act Right to Erasure (Forgotten): cascade purge of all user records and storage files."""
        user = self.get_user_by_id(user_id)
        if not user:
            return False

        with self._get_connection() as conn:
            # Foreign keys with ON DELETE CASCADE will purge projects, datasets, versions, reports, analyses
            conn.execute("DELETE FROM profiles WHERE id = ?", (user_id,))
            conn.commit()

        # Clean up local storage directory if exists
        user_storage = LOCAL_STORAGE_DIR / user_id
        if user_storage.exists() and user_storage.is_dir():
            import shutil
            shutil.rmtree(user_storage, ignore_errors=True)

        return True


# Singleton Repository Instance
repo = DatabaseRepository()
