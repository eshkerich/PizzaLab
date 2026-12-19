"""Deterministic demo catalog and staff account seeding."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Pizza, User
from app.services.security import SecurityService

MENU = [
    ("Маргарита", "Томатный соус, моцарелла, базилик", "10.90"),
    ("Пепперони", "Пикантная пепперони, моцарелла, томатный соус", "12.50"),
    ("Четыре сыра", "Моцарелла, горгонзола, пармезан, чеддер", "13.90"),
    ("Гавайская", "Курица, ананас, моцарелла", "12.20"),
    ("Вегетарианская", "Перец, оливки, грибы, лук, томаты", "11.80"),
    ("Мясная", "Бекон, ветчина, салями, говядина", "14.50"),
]


def seed_database(db: Session) -> None:
    if db.scalar(select(Pizza.id).limit(1)) is None:
        db.add_all([Pizza(name=name, description=description, price=Decimal(price), is_available=True)
                    for name, description, price in MENU])
    if db.scalar(select(User.id).where(User.email == "staff@pizzalab.com")) is None:
        db.add(User(email="staff@pizzalab.com", full_name="Demo Staff",
                    password_hash=SecurityService.hash_password("StaffDemo2026!"), role="staff"))
    db.commit()
