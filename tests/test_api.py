"""Tests for FastAPI endpoints."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.api.app import create_app


@pytest.fixture(scope="module")
def client():
    """Create a test client for the FastAPI app."""
    app = create_app()
    with TestClient(app) as c:
        yield c


class TestHealthEndpoints:
    def test_root_json(self, client):
        resp = client.get("/", headers={"accept": "application/json"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "NoonHunter API"
        assert data["status"] == "online"
        assert data["dashboard"] == "http://localhost:8501"

    def test_root_html(self, client):
        resp = client.get("/", headers={"accept": "text/html"})
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]
        assert "Open Dashboard" in resp.text
        assert "Open API Docs" in resp.text

    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"


class TestProductEndpoints:
    @patch("src.api.routes.products._search_engine.search")
    def test_search_products(self, mock_search, client):
        mock_search.return_value = []
        resp = client.post("/api/products/search", json={"query": "iphone"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["query"] == "iphone"
        assert "results" in data

    def test_search_products_missing_query(self, client):
        resp = client.post("/api/products/search", json={})
        assert resp.status_code == 422  # Validation error

    def test_get_product_not_found(self, client):
        resp = client.get("/api/products/NONEXISTENT123A")
        assert resp.status_code == 404


class TestTrackingEndpoints:
    @patch("src.api.routes.tracking._tracker.add_product")
    def test_track_product_success(self, mock_add, client):
        mock_add.return_value = "N12345678A"
        resp = client.post(
            "/api/track",
            json={"product_url": "https://www.noon.com/uae-en/test/N12345678A/"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["product_id"] == "N12345678A"

    @patch("src.api.routes.tracking._tracker.add_product")
    def test_track_product_failure(self, mock_add, client):
        mock_add.return_value = None
        resp = client.post(
            "/api/track",
            json={"product_url": "https://invalid.url/"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is False


class TestAlertEndpoints:
    def test_list_alerts_empty(self, client):
        resp = client.get("/api/alerts")
        assert resp.status_code == 200
        data = resp.json()
        assert "alerts" in data
        assert "count" in data

    def test_create_alert_missing_product(self, client):
        resp = client.post(
            "/api/alerts",
            json={
                "product_id": "DOESNOTEXIST",
                "target_price": 100.0,
                "email": "test@example.com",
            },
        )
        # Should return 404 since product doesn't exist
        assert resp.status_code == 404


class TestAIEndpoints:
    @patch("src.api.routes.ai._smart_search.search")
    def test_ai_search(self, mock_search, client):
        mock_search.return_value = {
            "query": "cheap phone",
            "parsed_params": {"keywords": "phone"},
            "results": [],
            "count": 0,
        }
        resp = client.post("/api/ai/search", json={"query": "cheap phone"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["query"] == "cheap phone"

    @patch("src.api.routes.ai._chat.chat")
    def test_chat(self, mock_chat, client):
        mock_chat.return_value = {
            "reply": "Hello! How can I help?",
            "history_length": 2,
            "ai_powered": False,
        }
        resp = client.post("/api/ai/chat", json={"message": "Hello"})
        assert resp.status_code == 200
        data = resp.json()
        assert "reply" in data
