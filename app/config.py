"""Application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./pizzalab.db")
    token_ttl_hours: int = int(os.getenv("TOKEN_TTL_HOURS", "12"))
    payment_gateway_url: str = os.getenv("PAYMENT_GATEWAY_URL", "mock://demo")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
