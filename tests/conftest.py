"""Shared pytest fixtures. Every test receives an isolated SQLite database."""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.payment import PaymentGateway


@pytest.fixture
def sqlite_url(tmp_path):
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def success_gateway():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/v1/charges"
        payload = __import__("json").loads(request.content.decode())
        return httpx.Response(200, json={"status": "succeeded", "payment_id": f"pay-{payload['order_id']}"})
    return PaymentGateway("https://payments.test", transport=httpx.MockTransport(handler))


@pytest.fixture
def client(sqlite_url, success_gateway):
    application = create_app(sqlite_url, success_gateway)
    with TestClient(application) as test_client:
        yield test_client
    application.state.engine.dispose()


@pytest.fixture
def register_and_login(client):
    def create(email="anna@example.com", full_name="Anna Tester", password="StrongPass123"):
        response = client.post("/api/auth/register", json={"email": email, "full_name": full_name, "password": password})
        assert response.status_code == 201, response.text
        login = client.post("/api/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200, login.text
        return login.json()["access_token"], login.json()["user"]
    return create
