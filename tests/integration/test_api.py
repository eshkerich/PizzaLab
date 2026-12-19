from __future__ import annotations

import httpx
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.payment import PaymentGateway


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def make_order(client, token, pizza_id=1):
    return client.post("/api/orders", headers=auth(token), json={
        "address": "Damrak 1, Amsterdam", "zone": "CENTER",
        "items": [{"pizza_id": pizza_id, "quantity": 2}],
    })


def test_home_health_and_favicon_are_available(client):
    assert client.get("/").status_code == 200
    assert client.get("/favicon.ico").status_code == 200
    health = client.get("/api/health")
    assert health.status_code == 200 and health.json()["status"] == "ok"


def test_catalog_returns_seeded_pizzas_and_fields(client):
    response = client.get("/api/pizzas")
    assert response.status_code == 200
    assert len(response.json()) >= 5
    assert {"id", "name", "description", "price", "is_available"} <= response.json()[0].keys()


def test_catalog_detail_and_missing_item(client):
    assert client.get("/api/pizzas/1").json()["name"] == "Маргарита"
    assert client.get("/api/pizzas/9000").status_code == 404


def test_catalog_can_include_unavailable_items(client):
    assert client.get("/api/pizzas", params={"available_only": "false"}).status_code == 200


def test_register_login_and_profile(client, register_and_login):
    token, user = register_and_login()
    response = client.get("/api/me", headers=auth(token))
    assert response.status_code == 200
    assert response.json()["email"] == user["email"]


def test_duplicate_registration_is_conflict(client, register_and_login):
    register_and_login()
    response = client.post("/api/auth/register", json={"email": "anna@example.com", "full_name": "Anna", "password": "StrongPass123"})
    assert response.status_code == 409


def test_invalid_registration_is_rejected(client):
    assert client.post("/api/auth/register", json={"email": "not-email", "full_name": "A", "password": "123"}).status_code == 422


def test_wrong_credentials_and_unauthorized_access_are_rejected(client, register_and_login):
    register_and_login()
    assert client.post("/api/auth/login", json={"email": "anna@example.com", "password": "wrong"}).status_code == 401
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/orders", json={}).status_code == 401


def test_logout_revokes_token(client, register_and_login):
    token, _ = register_and_login()
    assert client.post("/api/auth/logout", headers=auth(token)).status_code == 204
    assert client.get("/api/me", headers=auth(token)).status_code == 401


def test_delivery_estimate_has_zone_and_eur_fee(client):
    estimate = client.get("/api/delivery/estimate", params={"zone": "suburb"})
    assert estimate.status_code == 200
    assert estimate.json() == {"zone": "SUBURB", "fee": 4.5, "currency": "EUR"}
    assert client.get("/api/delivery/estimate", params={"zone": "UNKNOWN"}).status_code == 422


def test_create_order_calculates_amount_and_lists_it(client, register_and_login):
    token, _ = register_and_login()
    created = make_order(client, token)
    assert created.status_code == 201
    data = created.json()
    assert data["status"] == "CREATED" and data["subtotal"] > 0
    assert data["total"] == data["subtotal"] + data["delivery_fee"]
    assert client.get("/api/orders", headers=auth(token)).json()[0]["id"] == data["id"]
    assert client.get(f"/api/orders/{data['id']}", headers=auth(token)).status_code == 200


def test_order_creation_rejects_invalid_item_and_unknown_pizza(client, register_and_login):
    token, _ = register_and_login()
    empty = client.post("/api/orders", headers=auth(token), json={"address": "Damrak 1, Amsterdam", "items": []})
    invalid_id = client.post("/api/orders", headers=auth(token), json={"address": "Damrak 1, Amsterdam", "items": [{"pizza_id": 8888, "quantity": 1}]})
    invalid_quantity = client.post("/api/orders", headers=auth(token), json={"address": "Damrak 1, Amsterdam", "items": [{"pizza_id": 1, "quantity": 99}]})
    assert empty.status_code == 422
    assert invalid_id.status_code == 404
    assert invalid_quantity.status_code == 422


def test_idor_is_blocked_for_foreign_order(client, register_and_login):
    owner_token, _ = register_and_login("owner@example.com", "Order Owner", "OwnerPass123")
    attacker_token, _ = register_and_login("attacker@example.com", "Order Attacker", "AttackerPass123")
    created = make_order(client, owner_token)
    order_id = created.json()["id"]
    assert client.get(f"/api/orders/{order_id}", headers=auth(attacker_token)).status_code == 404
    assert client.post(f"/api/orders/{order_id}/cancel", headers=auth(attacker_token)).status_code == 404


def test_customer_checkout_payment_and_full_staff_lifecycle(client, register_and_login):
    token, _ = register_and_login()
    created = make_order(client, token).json()
    order_id = created["id"]
    assert client.post(f"/api/orders/{order_id}/checkout", headers=auth(token)).json()["status"] == "CONFIRMED"
    paid = client.post(f"/api/orders/{order_id}/pay", headers=auth(token))
    assert paid.status_code == 200 and paid.json()["status"] == "PAID"
    staff_login = client.post("/api/auth/login", json={"email": "staff@pizzalab.com", "password": "StaffDemo2026!"}).json()
    staff_headers = auth(staff_login["access_token"])
    for next_status in ["PREPARING", "BAKING", "READY", "DELIVERING", "DELIVERED"]:
        response = client.patch(f"/api/staff/orders/{order_id}/status", headers=staff_headers, json={"status": next_status})
        assert response.status_code == 200 and response.json()["status"] == next_status
    assert client.get("/api/staff/orders", headers=staff_headers).status_code == 200
    assert client.patch(f"/api/staff/orders/{order_id}/status", headers=staff_headers, json={"status": "CANCELLED"}).status_code == 409


def test_customer_cannot_call_staff_api(client, register_and_login):
    token, _ = register_and_login()
    assert client.get("/api/staff/orders", headers=auth(token)).status_code == 403


def test_order_can_be_cancelled_before_payment(client, register_and_login):
    token, _ = register_and_login()
    order_id = make_order(client, token).json()["id"]
    assert client.post(f"/api/orders/{order_id}/cancel", headers=auth(token)).json()["status"] == "CANCELLED"
    assert client.post(f"/api/orders/{order_id}/checkout", headers=auth(token)).status_code == 409


def test_payment_requires_confirmed_order(client, register_and_login):
    token, _ = register_and_login()
    order_id = make_order(client, token).json()["id"]
    assert client.post(f"/api/orders/{order_id}/pay", headers=auth(token)).status_code == 409


def test_payment_gateway_failure_is_sanitized(tmp_path, register_and_login):
    def rejected(_: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"internal": "not for clients"})
    gateway = PaymentGateway("https://payments.test", transport=httpx.MockTransport(rejected))
    app = create_app(f"sqlite:///{tmp_path / 'payfail.db'}", gateway)
    with TestClient(app) as failing_client:
        token, _ = _register_and_login_local(failing_client)
        order_id = make_order(failing_client, token).json()["id"]
        failing_client.post(f"/api/orders/{order_id}/checkout", headers=auth(token))
        failed = failing_client.post(f"/api/orders/{order_id}/pay", headers=auth(token))
        assert failed.status_code == 502
        assert "internal" not in failed.text and "Traceback" not in failed.text
        current = failing_client.get(f"/api/orders/{order_id}", headers=auth(token))
        assert current.status_code == 200 and current.json()["status"] == "CONFIRMED"
    app.state.engine.dispose()


def _register_and_login_local(client):
    client.post("/api/auth/register", json={"email": "gateway@example.com", "full_name": "Gateway Test", "password": "StrongPass123"})
    response = client.post("/api/auth/login", json={"email": "gateway@example.com", "password": "StrongPass123"})
    return response.json()["access_token"], response.json()["user"]


def test_unknown_api_route_returns_404(client):
    assert client.get("/api/not-a-route").status_code == 404


def test_catalog_filters_unavailable_pizzas(client):
    from app.db import Pizza

    with client.app.state.session_factory() as db:
        pizza = db.get(Pizza, 1)
        pizza.is_available = False
        db.commit()
    available = client.get("/api/pizzas").json()
    all_items = client.get("/api/pizzas", params={"available_only": "false"}).json()
    assert all(item["id"] != 1 for item in available)
    assert any(item["id"] == 1 and item["is_available"] is False for item in all_items)


def test_important_operations_are_logged_without_secrets(client, register_and_login, caplog):
    import logging

    caplog.set_level(logging.INFO, logger="pizzalab")
    token, _ = register_and_login("audit@example.com", "Audit Tester", "AuditPass123")
    make_order(client, token)
    messages = [record.getMessage() for record in caplog.records if record.name == "pizzalab"]
    assert any("Login succeeded" in message for message in messages)
    assert any("Order created" in message for message in messages)
    assert all("AuditPass123" not in message and token not in message for message in messages)
