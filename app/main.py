"""FastAPI entry point for PizzaLab."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Generator

from fastapi import Depends, FastAPI, Header, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, Order, Pizza, User, make_engine, make_session_factory
from app.errors import DomainError
from app.schemas import CreateOrderRequest, LoginRequest, RegisterRequest, StatusRequest, TokenResponse, UserResponse
from app.seed import seed_database
from app.services.auth import AuthService
from app.services.orders import OrderService
from app.services.payment import PaymentGateway

ROOT = Path(__file__).resolve().parent
logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("pizzalab")


def serialize_order(order) -> dict:
    return {
        "id": order.id,
        "user_id": order.user_id,
        "address": order.address,
        "status": order.status,
        "subtotal": float(order.subtotal),
        "delivery_fee": float(order.delivery_fee),
        "total": float(order.total),
        "items": [{"pizza_id": item.pizza_id, "pizza_name": item.pizza_name,
                   "quantity": item.quantity, "unit_price": float(item.unit_price)} for item in order.items],
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
    }


def create_app(database_url: str | None = None, payment_gateway: PaymentGateway | None = None) -> FastAPI:
    app = FastAPI(title="PizzaLab API", version="1.0.0", docs_url="/api/docs", redoc_url=None)
    engine = make_engine(database_url or settings.database_url)
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)
    app.state.auth_service = AuthService()
    app.state.order_service = OrderService()
    app.state.payment_gateway = payment_gateway or PaymentGateway(settings.payment_gateway_url)
    app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

    def get_db() -> Generator[Session, None, None]:
        db = app.state.session_factory()
        try:
            yield db
        finally:
            db.close()

    def current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
        token = authorization.removeprefix("Bearer ").strip() if authorization and authorization.startswith("Bearer ") else None
        return app.state.auth_service.authenticate(db, token)

    def staff_user(user: User = Depends(current_user)) -> User:
        if user.role != "staff":
            raise DomainError("Недостаточно прав", 403)
        return user

    @app.on_event("startup")
    def startup() -> None:
        Base.metadata.create_all(bind=engine)
        with app.state.session_factory() as db:
            seed_database(db)

    @app.on_event("shutdown")
    def shutdown() -> None:
        engine.dispose()

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application error at %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Внутренняя ошибка сервера"})

    @app.get("/", include_in_schema=False)
    def home() -> FileResponse:
        return FileResponse(ROOT / "templates" / "index.html")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        return FileResponse(ROOT / "static" / "favicon.svg", media_type="image/svg+xml")

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "service": "pizzalab", "version": "1.0.0"}

    @app.post("/api/auth/register", response_model=UserResponse, status_code=201)
    def register(payload: RegisterRequest, db: Session = Depends(get_db)):
        user = app.state.auth_service.register(db, payload.email, payload.full_name, payload.password)
        logger.info("Registered customer user_id=%s", user.id)
        return user

    @app.post("/api/auth/login", response_model=TokenResponse)
    def login(payload: LoginRequest, db: Session = Depends(get_db)):
        token, user = app.state.auth_service.login(db, payload.email, payload.password)
        logger.info("Login succeeded user_id=%s", user.id)
        return {"access_token": token, "token_type": "bearer", "user": user}

    @app.post("/api/auth/logout", status_code=204)
    def logout(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
        token = authorization.removeprefix("Bearer ").strip() if authorization and authorization.startswith("Bearer ") else None
        app.state.auth_service.logout(db, token)
        return Response(status_code=204)

    @app.get("/api/me", response_model=UserResponse)
    def me(user: User = Depends(current_user)):
        return user

    @app.get("/api/pizzas")
    def list_pizzas(available_only: bool = True, db: Session = Depends(get_db)):
        query = select(Pizza).order_by(Pizza.id)
        if available_only:
            query = query.where(Pizza.is_available.is_(True))
        return [{"id": p.id, "name": p.name, "description": p.description,
                 "price": float(p.price), "is_available": p.is_available} for p in db.scalars(query)]

    @app.get("/api/pizzas/{pizza_id}")
    def get_pizza(pizza_id: int, db: Session = Depends(get_db)):
        pizza = db.get(Pizza, pizza_id)
        if pizza is None:
            raise DomainError("Пицца не найдена", 404)
        return {"id": pizza.id, "name": pizza.name, "description": pizza.description,
                "price": float(pizza.price), "is_available": pizza.is_available}

    @app.get("/api/delivery/estimate")
    def estimate_delivery(zone: str = "CENTER"):
        fee = app.state.order_service.estimate_delivery(zone)
        return {"zone": zone.upper(), "fee": float(fee), "currency": "EUR"}

    @app.post("/api/orders", status_code=201)
    def create_order(payload: CreateOrderRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
        order = app.state.order_service.create(db, user.id, payload.address, payload.zone,
                                               [item.model_dump() for item in payload.items])
        logger.info("Order created order_id=%s user_id=%s total=%s", order.id, user.id, order.total)
        return serialize_order(order)

    @app.get("/api/orders")
    def list_orders(user: User = Depends(current_user), db: Session = Depends(get_db)):
        return [serialize_order(order) for order in app.state.order_service.list_for_user(db, user.id)]

    @app.get("/api/orders/{order_id}")
    def get_order(order_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
        return serialize_order(app.state.order_service.get_owned(db, user.id, order_id))

    @app.post("/api/orders/{order_id}/checkout")
    def checkout(order_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
        order = app.state.order_service.get_owned(db, user.id, order_id)
        result = app.state.order_service.transition(db, order, "CONFIRMED")
        logger.info("Order confirmed order_id=%s", order_id)
        return serialize_order(result)

    @app.post("/api/orders/{order_id}/pay")
    def pay_order(order_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
        order = app.state.order_service.get_owned(db, user.id, order_id)
        if order.status != "CONFIRMED":
            raise DomainError("Перед оплатой заказ должен быть подтверждён", 409)
        payment_id = app.state.payment_gateway.charge(order.id, order.total, user.email)
        result = app.state.order_service.transition(db, order, "PAID")
        logger.info("Order paid order_id=%s payment_id=%s", order_id, payment_id)
        data = serialize_order(result)
        data["payment_id"] = payment_id
        return data

    @app.post("/api/orders/{order_id}/cancel")
    def cancel_order(order_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
        order = app.state.order_service.get_owned(db, user.id, order_id)
        return serialize_order(app.state.order_service.transition(db, order, "CANCELLED"))

    @app.patch("/api/staff/orders/{order_id}/status")
    def staff_update_order(order_id: int, payload: StatusRequest, _: User = Depends(staff_user), db: Session = Depends(get_db)):
        order = db.get(Order, order_id)
        if order is None:
            raise DomainError("Заказ не найден", 404)
        updated = app.state.order_service.transition(db, order, payload.status)
        logger.info("Staff changed order status order_id=%s status=%s", order_id, updated.status)
        return serialize_order(updated)

    @app.get("/api/staff/orders")
    def staff_orders(_: User = Depends(staff_user), db: Session = Depends(get_db)):
        return [serialize_order(order) for order in db.scalars(select(Order).order_by(Order.id.desc()))]

    return app


app = create_app()
