"""InsightIQ Backend Dependency Injection & Dataset Store.

Provides dataset version manager retrieval.
Pre-loads the default dirty sales sample dataset so all endpoints are immediately testable.
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict
from fastapi import HTTPException, status
import pandas as pd
from core.cleaner import DatasetVersionManager
from core.ingestion import load_dataset

ROOT_DIR = Path(__file__).resolve().parent.parent


class DatasetStore:
    """In-memory dataset storage registry for M1."""

    def __init__(self):
        self._stores: Dict[str, DatasetVersionManager] = {}
        self._load_default_sample()

    def _load_default_sample(self):
        sample_path = ROOT_DIR / "data" / "sample" / "sales_data_dirty.csv"
        if sample_path.exists():
            res = load_dataset(sample_path)
            if res.is_valid and res.dataframe is not None:
                self._stores["default"] = DatasetVersionManager(
                    res.dataframe, "Dirty Sales Sample"
                )

    def get(self, dataset_id: str) -> DatasetVersionManager:
        if dataset_id not in self._stores:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset with ID '{dataset_id}' not found. Available datasets: {list(self._stores.keys())}",
            )
        return self._stores[dataset_id]

    def register(self, dataset_id: str, manager: DatasetVersionManager):
        self._stores[dataset_id] = manager

    def list_all(self) -> list[dict]:
        results = []
        for d_id, mgr in self._stores.items():
            active_ver = mgr.get_active_version()
            results.append({
                "dataset_id": d_id,
                "name": active_ver.name,
                "row_count": len(active_ver.df),
                "col_count": len(active_ver.df.columns),
                "active_version": active_ver.version_id,
                "health_score": active_ver.health_score,
                "created_at": active_ver.created_at,
            })
        return results


# Global Singleton Store for M1
dataset_store = DatasetStore()


def get_dataset_manager(dataset_id: str = "default") -> DatasetVersionManager:
    """FastAPI Dependency for accessing a dataset's version manager."""
    return dataset_store.get(dataset_id)
