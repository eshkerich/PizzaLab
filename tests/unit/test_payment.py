from decimal import Decimal

import httpx
import pytest

from app.errors import DomainError
from app.services.payment import PaymentGateway


def test_payment_gateway_uses_http_stub_and_sends_expected_payload():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["path"] = request.url.path
        seen["payload"] = request.read().decode()
        return httpx.Response(200, json={"status": "succeeded", "payment_id": "pay-stub-42"})

    gateway = PaymentGateway("https://payments.test", transport=httpx.MockTransport(handler))
    assert gateway.charge(42, Decimal("14.90"), "guest@example.com") == "pay-stub-42"
    assert seen["method"] == "POST"
    assert seen["path"] == "/v1/charges"
    assert '"amount":"14.90"' in seen["payload"]


def test_payment_gateway_rejects_declined_payment():
    gateway = PaymentGateway("https://payments.test", transport=httpx.MockTransport(
        lambda _: httpx.Response(200, json={"status": "declined"})
    ))
    with pytest.raises(DomainError) as error:
        gateway.charge(1, Decimal("10.00"), "guest@example.com")
    assert error.value.status_code == 402


def test_demo_payment_mode_succeeds_without_external_server():
    gateway = PaymentGateway("mock://demo")
    assert gateway.charge(17, Decimal("12.50"), "guest@example.com") == "demo-pay-17"
