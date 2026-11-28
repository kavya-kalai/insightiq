"""Integration tests for FastAPI Backend Endpoints."""

import io
from fastapi.testclient import TestClient
import pytest
from backend.main import app

client = TestClient(app)


def test_health_check_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "InsightIQ API"
    assert "timestamp" in data


def test_list_datasets():
    response = client.get("/api/datasets")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert any(d["dataset_id"] == "default" for d in data)


def test_upload_valid_csv():
    csv_content = b"date,product,revenue\n2024-01-01,Laptop,1200\n2024-01-02,Mouse,30\n"
    response = client.post(
        "/api/datasets/upload",
        files={"file": ("test_sales.csv", io.BytesIO(csv_content), "text/csv")},
    )
    assert response.status_code == 201
    data = response.json()
    assert "ds_" in data["dataset_id"]
    assert data["row_count"] == 2
    assert data["col_count"] == 3


def test_upload_invalid_extension():
    fake_content = b"binary content"
    response = client.post(
        "/api/datasets/upload",
        files={"file": ("malicious.exe", io.BytesIO(fake_content), "application/octet-stream")},
    )
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]


def test_get_dataset_versions():
    response = client.get("/api/datasets/default/versions")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["version_id"] == "v1_raw"


def test_switch_version_invalid():
    response = client.post(
        "/api/datasets/default/versions/switch",
        json={"version_id": "non_existent_version"},
    )
    assert response.status_code == 404


def test_get_data_health_report():
    response = client.get("/api/datasets/default/profile")
    assert response.status_code == 200
    data = response.json()
    assert "score" in data
    assert "overall_health_score" in data["score"]
    assert data["score"]["overall_health_score"] >= 90.0
    assert "columns" in data
    assert "revenue" in data["columns"]


def test_get_cleaning_recipes():
    response = client.get("/api/datasets/default/cleaning/recipes")
    assert response.status_code == 200
    recipes = response.json()
    assert isinstance(recipes, list)
    assert len(recipes) >= 2


def test_execute_cleaning_pipeline():
    # First get recipes
    recipes_resp = client.get("/api/datasets/default/cleaning/recipes")
    recipes = recipes_resp.json()
    recipe_ids = [r["recipe_id"] for r in recipes[:2]]

    response = client.post(
        "/api/datasets/default/cleaning/execute",
        json={"approved_recipe_ids": recipe_ids},
    )
    assert response.status_code == 200
    data = response.json()
    assert "cleaned" in data["new_version_id"].lower() or "Cleaned" in data["new_version_id"]
    assert len(data["diffs"]) >= 1


def test_get_eda_summary():
    response = client.get("/api/datasets/default/eda/summary")
    assert response.status_code == 200
    data = response.json()
    assert "numeric" in data
    assert "categorical" in data
    assert data["row_count"] > 1000


def test_get_eda_correlations():
    response = client.get("/api/datasets/default/eda/correlations")
    assert response.status_code == 200
    data = response.json()
    assert "columns" in data
    assert "matrix" in data
    assert "top_pairs" in data
    assert len(data["top_pairs"]) >= 1


def test_eda_recommend_chart():
    response = client.post(
        "/api/datasets/default/eda/recommend-chart",
        json={"col_x": "revenue", "col_y": None},
    )
    assert response.status_code == 200
    data = response.json()
    assert "Distribution" in data["chart_type"]
    assert "figure_json" in data
    assert "data" in data["figure_json"]


def test_analyst_ask_endpoint():
    response = client.post(
        "/api/datasets/default/analyst/ask",
        json={"question": "Which products generate the highest revenue?"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_success"] is True
    assert data["operation"] == "ranking"
    assert len(data["conclusion"]) > 10
    assert "product" in data["columns_used"]
    assert data["figure_json"] is not None


def test_analyst_empty_question():
    response = client.post(
        "/api/datasets/default/analyst/ask",
        json={"question": "   "},
    )
    assert response.status_code == 400
