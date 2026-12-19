from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, Pizza, User
from app.errors import DomainError
from app.services.orders import ALLOWED_TRANSITIONS, OrderService
from app.services.security import SecurityService


@pytest.fixture
def service_db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        user = User(email="unit@example.com", full_name="Unit", password_hash=SecurityService.hash_password("Password123"))
        pizza = Pizza(name="Unit Pizza", description="Cheese", price=Decimal("9.90"), is_available=True)
        db.add_all([user, pizza])
        db.commit()
        db.refresh(user)
        db.refresh(pizza)
        yield db, user, pizza
    engine.dispose()


@pytest.mark.parametrize(("zone", "fee"), [("CENTER", "2.00"), ("center", "2.00"), ("SUBURB", "4.50"), ("REMOTE", "7.00")])
def test_delivery_fee_for_supported_zones(zone, fee):
    assert OrderService().estimate_delivery(zone) == Decimal(fee)


def test_delivery_fee_rejects_unknown_zone():
    with pytest.raises(DomainError) as error:
        OrderService().estimate_delivery("MOON")
    assert error.value.status_code == 422


def test_order_creation_calculates_total_and_snapshots_items(service_db):
    db, user, pizza = service_db
    order = OrderService().create(db, user.id, "Main street 10", "CENTER", [{"pizza_id": pizza.id, "quantity": 2}])
    assert order.status == "CREATED"
    assert order.subtotal == Decimal("19.80")
    assert order.delivery_fee == Decimal("2.00")
    assert order.total == Decimal("21.80")
    assert order.items[0].pizza_name == "Unit Pizza"


def test_order_creation_rejects_empty_items(service_db):
    db, user, _ = service_db
    with pytest.raises(DomainError):
        OrderService().create(db, user.id, "Main street 10", "CENTER", [])


def test_order_creation_rejects_missing_pizza(service_db):
    db, user, _ = service_db
    with pytest.raises(DomainError) as error:
        OrderService().create(db, user.id, "Main street 10", "CENTER", [{"pizza_id": 9999, "quantity": 1}])
    assert error.value.status_code == 404


def test_order_creation_rejects_unavailable_pizza(service_db):
    db, user, pizza = service_db
    pizza.is_available = False
    db.commit()
    with pytest.raises(DomainError):
        OrderService().create(db, user.id, "Main street 10", "CENTER", [{"pizza_id": pizza.id, "quantity": 1}])


def test_transition_allows_created_to_confirmed(service_db):
    db, user, pizza = service_db
    service = OrderService()
    order = service.create(db, user.id, "Main street 10", "CENTER", [{"pizza_id": pizza.id, "quantity": 1}])
    assert service.transition(db, order, "CONFIRMED").status == "CONFIRMED"


@pytest.mark.parametrize(("current", "target"), [("CREATED", "PAID"), ("PAID", "CANCELLED"), ("DELIVERED", "CANCELLED"), ("CANCELLED", "CONFIRMED")])
def test_transition_rejects_forbidden_state_pairs(current, target, service_db):
    db, user, pizza = service_db
    service = OrderService()
    order = service.create(db, user.id, "Main street 10", "CENTER", [{"pizza_id": pizza.id, "quantity": 1}])
    order.status = current
    db.commit()
    with pytest.raises(DomainError) as error:
        service.transition(db, order, target)
    assert error.value.status_code == 409


def test_state_machine_has_terminal_states():
    assert ALLOWED_TRANSITIONS["DELIVERED"] == set()
    assert ALLOWED_TRANSITIONS["CANCELLED"] == set()
