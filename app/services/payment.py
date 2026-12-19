"""External payment gateway adapter."""

from __future__ import annotations

import logging
from decimal import Decimal

import httpx

from app.errors import DomainError

logger = logging.getLogger(__name__)


class PaymentGateway:
    def __init__(self, base_url: str, transport: httpx.BaseTransport | None = None, timeout: float = 3.0):
        self.base_url = base_url.rstrip("/")
        self.transport = transport
        self.timeout = timeout

    def charge(self, order_id: int, amount: Decimal, customer_email: str) -> str:
        if self.base_url == "mock://demo":
            logger.info("Demo payment accepted for order %s amount %s", order_id, amount)
            return f"demo-pay-{order_id}"
        try:
            with httpx.Client(base_url=self.base_url, transport=self.transport, timeout=self.timeout) as client:
                response = client.post("/v1/charges", json={
                    "order_id": order_id,
                    "amount": str(amount),
                    "currency": "EUR",
                    "customer": customer_email,
                })
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Payment gateway unavailable for order %s: %s", order_id, type(exc).__name__)
            raise DomainError("Платёжный сервис временно недоступен", 502) from None
        if payload.get("status") != "succeeded" or not payload.get("payment_id"):
            raise DomainError("Платёж отклонён платёжным сервисом", 402)
        return str(payload["payment_id"])
