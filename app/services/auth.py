"""Authentication use cases."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import AccessToken, User
from app.errors import DomainError
from app.services.security import SecurityService


class AuthService:
    def register(self, db: Session, email: str, full_name: str, password: str) -> User:
        normalized = email.strip().lower()
        if db.scalar(select(User).where(User.email == normalized)):
            raise DomainError("Пользователь с таким email уже существует", 409)
        user = User(email=normalized, full_name=full_name.strip(), password_hash=SecurityService.hash_password(password))
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def login(self, db: Session, email: str, password: str) -> tuple[str, User]:
        user = db.scalar(select(User).where(User.email == email.strip().lower()))
        if user is None or not SecurityService.verify_password(password, user.password_hash):
            raise DomainError("Неверный email или пароль", 401)
        token = SecurityService.issue_token()
        db.add(AccessToken(
            token_hash=SecurityService.hash_token(token),
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.token_ttl_hours),
        ))
        db.commit()
        return token, user

    def authenticate(self, db: Session, token: str | None) -> User:
        if not token:
            raise DomainError("Требуется авторизация", 401)
        record = db.scalar(select(AccessToken).where(AccessToken.token_hash == SecurityService.hash_token(token)))
        if record is None or record.expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
            raise DomainError("Недействительный или истекший токен", 401)
        user = db.get(User, record.user_id)
        if user is None:
            raise DomainError("Пользователь не найден", 401)
        return user

    def logout(self, db: Session, token: str | None) -> None:
        if token:
            record = db.scalar(select(AccessToken).where(AccessToken.token_hash == SecurityService.hash_token(token)))
            if record:
                db.delete(record)
                db.commit()
