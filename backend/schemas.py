"""Request and response models for the ordering API."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator

from backend.auth import normalize_username, password_is_strong


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=100)

    @field_validator("username")
    @classmethod
    def canonical_username(cls, value: str) -> str:
        return normalize_username(value)


class RegisterRequest(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=50,
        pattern=r"^[A-Za-z0-9_.-]+$",
    )
    full_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8, max_length=100)
    confirm_password: str = Field(min_length=8, max_length=100)

    @field_validator("username", mode="before")
    @classmethod
    def canonical_username(cls, value: object) -> object:
        if isinstance(value, str):
            return normalize_username(value)
        return value

    @field_validator("full_name")
    @classmethod
    def trimmed_name(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def matching_strong_password(self) -> RegisterRequest:
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        if not password_is_strong(self.password):
            raise ValueError(
                "Password needs at least 8 characters with a letter and "
                "a number"
            )
        return self


class AuthUserOut(BaseModel):
    """Authenticated account payload shared by customers and admins."""

    user_id: int
    username: str
    full_name: str
    customer_id: int | None = None
    role: str


class UserOut(AuthUserOut):
    """Backward-compatible name for the authenticated user payload."""


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str = "customer"
    dashboard_url: str | None = None
    exchange_code: str | None = None
    user: AuthUserOut


class CodeExchangeIn(BaseModel):
    code: str = Field(min_length=1, max_length=128)


class PublicConfigOut(BaseModel):
    store_name: str
    tagline: str
    currency: str
    locale: str
    demo_users_enabled: bool
    dashboard_url: str


class CategoryOut(BaseModel):
    name: str
    slug: str
    icon: str
    image: str
    tint: str
    product_count: int


class CatalogItemOut(BaseModel):
    product_id: int
    product_name: str
    brand: str
    product_type: str
    variant_id: int
    variant_name: str
    quantity_grams: int
    unit_selling_price: float


class CartItemIn(BaseModel):
    variant_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100)


class OrderCreateIn(BaseModel):
    delivery_area: str = Field(min_length=2, max_length=100)
    items: list[CartItemIn] = Field(min_length=1)


class OrderItemOut(BaseModel):
    product_name: str
    variant_name: str
    quantity: int
    unit_selling_price: float
    line_total: float


class OrderOut(BaseModel):
    order_id: int
    order_datetime: str
    order_status: str
    delivery_area: str | None
    total_amount: float
    items: list[OrderItemOut]
