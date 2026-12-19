"""Request and response schemas."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

NonEmptyName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, min_length=8, max_length=300)]


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: NonEmptyName
    password: Annotated[str, Field(min_length=8, max_length=128)]


class LoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=128)]


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class OrderItemInput(BaseModel):
    pizza_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=10)


class CreateOrderRequest(BaseModel):
    address: Address
    zone: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)] = "CENTER"
    items: list[OrderItemInput] = Field(min_length=1, max_length=20)


class StatusRequest(BaseModel):
    status: str


class PizzaResponse(BaseModel):
    id: int
    name: str
    description: str
    price: Decimal
    is_available: bool

    model_config = ConfigDict(from_attributes=True)
