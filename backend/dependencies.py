"""InsightIQ Backend Dependency Injection & Database-Backed Dataset Store.

Provides DatasetVersionManager retrieval backed by the unified DatabaseRepository.
Pre-loads the default dirty sales sample dataset so all endpoints are immediately testable.
"""

from __future__ import annotations
from fastapi import HTTPException, status
from core.cleaner import DatasetVersionManager
from backend.db.repository import DatabaseRepository, repo


class DatabaseDatasetStore:
    """Database-backed dataset store adapter preserving DatasetStore interface."""

    def __init__(self, repository: DatabaseRepository = repo):
        self._repo = repository

    def get(self, dataset_id: str) -> DatasetVersionManager:
        return self._repo.get_version_manager(dataset_id)

    def register(self, dataset_id: str, manager: DatasetVersionManager):
        active_v = manager.get_active_version()
        csv_bytes = active_v.df.to_csv(index=False).encode("utf-8")
        self._repo.create_dataset(
            dataset_id=dataset_id,
            user_id="00000000-0000-0000-0000-000000000001",
            name=active_v.name,
            original_filename=f"{dataset_id}.csv",
            file_bytes=csv_bytes,
            df=active_v.df,
        )

    def list_all(self) -> list[dict]:
        return self._repo.list_datasets()


# Global Repository-backed Store
dataset_store = DatabaseDatasetStore(repo)


def get_db_repo() -> DatabaseRepository:
    """FastAPI Dependency for accessing the DatabaseRepository."""
    return repo


def get_dataset_manager(dataset_id: str = "default") -> DatasetVersionManager:
    """FastAPI Dependency for accessing a dataset's version manager from database."""
    return repo.get_version_manager(dataset_id)
