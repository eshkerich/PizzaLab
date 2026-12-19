"""Order creation, ownership checks and lifecycle transitions."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import Order, OrderItem, Pizza
from app.errors import DomainError

ALLOWED_TRANSITIONS = {
    "CREATED": {"CONFIRMED", "CANCELLED"},
    "CONFIRMED": {"PAID", "CANCELLED"},
    "PAID": {"PREPARING"},
    "PREPARING": {"BAKING"},
    "BAKING": {"READY"},
    "READY": {"DELIVERING"},
    "DELIVERING": {"DELIVERED"},
    "DELIVERED": set(),
    "CANCELLED": set(),
}

DELIVERY_FEES = {"CENTER": Decimal("2.00"), "SUBURB": Decimal("4.50"), "REMOTE": Decimal("7.00")}


class OrderService:
    def estimate_delivery(self, zone: str) -> Decimal:
        try:
            return DELIVERY_FEES[zone.strip().upper()]
        except (KeyError, AttributeError):
            raise DomainError("Неизвестная зона доставки", 422) from None

    def create(self, db: Session, user_id: int, address: str, zone: str, items: list[dict]) -> Order:
        if not items:
            raise DomainError("Заказ должен содержать хотя бы одну позицию", 422)
        subtotal = Decimal("0.00")
        resolved: list[tuple[Pizza, int]] = []
        for item in items:
            pizza = db.get(Pizza, item["pizza_id"])
            if pizza is None or not pizza.is_available:
                raise DomainError(f"Пицца с id={item['pizza_id']} недоступна", 404)
            quantity = item["quantity"]
            if not isinstance(quantity, int) or quantity < 1 or quantity > 10:
                raise DomainError("Количество должно быть от 1 до 10", 422)
            subtotal += pizza.price * quantity
            resolved.append((pizza, quantity))
        delivery_fee = self.estimate_delivery(zone)
        order = Order(
            user_id=user_id,
            address=address.strip(),
            status="CREATED",
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total=subtotal + delivery_fee,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        order.items = [OrderItem(pizza_id=p.id, pizza_name=p.name, quantity=q, unit_price=p.price) for p, q in resolved]
        db.add(order)
        db.commit()
        return self.get_owned(db, user_id, order.id)

    def get_owned(self, db: Session, user_id: int, order_id: int) -> Order:
        order = db.scalar(
            select(Order).options(selectinload(Order.items)).where(Order.id == order_id, Order.user_id == user_id)
        )
        if order is None:
            raise DomainError("Заказ не найден", 404)
        return order

    def list_for_user(self, db: Session, user_id: int) -> list[Order]:
        return list(db.scalars(
            select(Order).options(selectinload(Order.items)).where(Order.user_id == user_id).order_by(Order.id.desc())
        ))

    def transition(self, db: Session, order: Order, target: str) -> Order:
        target = target.strip().upper()
        if target not in ALLOWED_TRANSITIONS.get(order.status, set()):
            raise DomainError(f"Недопустимый переход заказа: {order.status} -> {target}", 409)
        order.status = target
        order.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(order)
        return order
