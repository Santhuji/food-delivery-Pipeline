"""FastAPI service for the React ordering frontend."""

from __future__ import annotations

import logging
import os
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.staticfiles import StaticFiles

from backend.admin_codes import ADMIN_CODES
from backend.auth import (
    create_token,
    hash_password,
    verify_password,
    verify_token,
)
from backend.orders import line_total
from backend.schemas import (
    AuthUserOut,
    CatalogItemOut,
    CategoryOut,
    CodeExchangeIn,
    LoginRequest,
    OrderCreateIn,
    OrderOut,
    PublicConfigOut,
    RegisterRequest,
    TokenOut,
    UserOut,
)
from src.config import (
    APP_USER_INSERT,
    APP_USER_ROLE_ADMIN,
    APP_USER_ROLE_CUSTOMER,
    AUTH_RATE_LIMIT,
    AUTH_RATE_WINDOW_SECONDS,
    CATEGORIES,
    CATEGORY_META,
    DASHBOARD_URL,
    INSERT_QUERIES,
    SEED_DEMO_USERS,
    STORE_CURRENCY,
    STORE_LOCALE,
    STORE_NAME,
    STORE_TAGLINE,
    TABLE_COLUMNS,
    WEB_ORDER_SOURCE,
    WEB_WRITE_LOCK_NAME,
    category_slug,
)
from src.database import get_cursor

LOGGER = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
STATIC_FRONTEND = Path(__file__).resolve().parent / "static"
MEDIA_FRONTEND = STATIC_FRONTEND / "media"

app = FastAPI(title="Food Delivery Ordering API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if MEDIA_FRONTEND.exists():
    app.mount(
        "/media",
        StaticFiles(directory=MEDIA_FRONTEND),
        name="media",
    )

_AUTH_ATTEMPTS: dict[str, deque[float]] = defaultdict(deque)
_AUTH_LOCK = Lock()


@app.middleware("http")
async def security_headers(request: Request, call_next: object) -> object:
    """Add baseline security headers to every response."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _check_auth_rate_limit(request: Request) -> None:
    """Apply a bounded, in-memory attempt limit to auth endpoints."""
    key = _client_key(request)
    now = monotonic()

    with _AUTH_LOCK:
        attempts = _AUTH_ATTEMPTS[key]
        while attempts and now - attempts[0] > AUTH_RATE_WINDOW_SECONDS:
            attempts.popleft()
        if len(attempts) >= AUTH_RATE_LIMIT:
            raise HTTPException(
                status_code=429,
                detail="Too many attempts. Try again shortly.",
            )
        attempts.append(now)


def _acquire_write_lock(cur: object) -> None:
    """Serialize web writes that allocate their own primary keys."""
    cur.execute(
        "SELECT pg_advisory_xact_lock(hashtext(%s)::bigint)",
        (WEB_WRITE_LOCK_NAME,),
    )


def _insert_row(cur: object, table: str, values: dict[str, object]) -> None:
    """Insert one row using the shared column contract."""
    columns = TABLE_COLUMNS[table]
    cur.execute(
        INSERT_QUERIES[table],
        tuple(values[column] for column in columns),
    )


bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer)
    ],
) -> dict[str, Any]:
    """Resolve the bearer token to an active customer account."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Bearer token required")

    claims = verify_token(credentials.credentials)
    if claims is None or claims.role != APP_USER_ROLE_CUSTOMER:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    with get_cursor() as cur:
        cur.execute(
            "SELECT user_id, username, full_name, customer_id, role "
            "FROM app_users "
            "WHERE user_id = %s AND role = %s AND is_active = TRUE",
            (claims.user_id, APP_USER_ROLE_CUSTOMER),
        )
        row = cur.fetchone()

    if row is None:
        raise HTTPException(status_code=401, detail="Unknown user account")
    return dict(
        zip(
            ("user_id", "username", "full_name", "customer_id", "role"),
            row,
            strict=True,
        )
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    """Report that the API process is running."""
    return {"status": "ok"}


@app.get("/api/config", response_model=PublicConfigOut)
def public_config() -> PublicConfigOut:
    """Return public store branding for any frontend."""
    return PublicConfigOut(
        store_name=STORE_NAME,
        tagline=STORE_TAGLINE,
        currency=STORE_CURRENCY,
        locale=STORE_LOCALE,
        demo_users_enabled=SEED_DEMO_USERS,
        dashboard_url=DASHBOARD_URL,
    )


@app.get("/api/categories", response_model=list[CategoryOut])
def categories() -> list[CategoryOut]:
    """Return category tiles with product counts and image metadata."""
    with get_cursor() as cur:
        cur.execute(
            "SELECT p.product_type, COUNT(DISTINCT p.product_id) "
            "FROM products p "
            "JOIN product_variants pv ON pv.product_id = p.product_id "
            "GROUP BY p.product_type"
        )
        rows = cur.fetchall()

    order = {name: index for index, name in enumerate(CATEGORIES)}
    result = []
    for name, count in rows:
        meta = CATEGORY_META.get(
            name,
            {
                "slug": category_slug(name),
                "icon": "🛒",
                "image": "/media/categories/default.svg",
                "tint": "#eef2ed",
            },
        )
        result.append(
            CategoryOut(
                name=name,
                slug=meta["slug"],
                icon=meta["icon"],
                image=meta["image"],
                tint=meta["tint"],
                product_count=int(count),
            )
        )

    return sorted(
        result,
        key=lambda category: (
            order.get(category.name, len(order)),
            category.name,
        ),
    )


@app.post("/api/auth/login", response_model=TokenOut)
def login(request: Request, payload: LoginRequest) -> TokenOut:
    """Authenticate a customer or admin and return a role-aware session."""
    _check_auth_rate_limit(request)

    with get_cursor() as cur:
        cur.execute(
            "SELECT user_id, username, full_name, customer_id, role, "
            "password_hash FROM app_users "
            "WHERE username = %s AND is_active = TRUE",
            (payload.username,),
        )
        row = cur.fetchone()

    if row is None or row[4] not in {
        APP_USER_ROLE_CUSTOMER,
        APP_USER_ROLE_ADMIN,
    }:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(payload.password, row[5]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    role = str(row[4])
    user = AuthUserOut(
        user_id=row[0],
        username=row[1],
        full_name=row[2],
        customer_id=row[3],
        role=role,
    )
    is_admin = role == APP_USER_ROLE_ADMIN
    return TokenOut(
        access_token=create_token(user.user_id, role),
        role=role,
        dashboard_url=DASHBOARD_URL if is_admin else None,
        exchange_code=(
            ADMIN_CODES.create(user.user_id, role) if is_admin else None
        ),
        user=user,
    )


@app.post("/api/auth/exchange", response_model=TokenOut)
def exchange_admin_code(request: Request, payload: CodeExchangeIn) -> TokenOut:
    """Exchange a one-time admin code for a verified dashboard session."""
    _check_auth_rate_limit(request)
    redeemed = ADMIN_CODES.consume(payload.code)
    if redeemed is None or redeemed.role != APP_USER_ROLE_ADMIN:
        raise HTTPException(status_code=401, detail="Invalid or expired code")

    with get_cursor() as cur:
        cur.execute(
            "SELECT user_id, username, full_name, customer_id, role "
            "FROM app_users "
            "WHERE user_id = %s AND role = %s AND is_active = TRUE",
            (redeemed.user_id, APP_USER_ROLE_ADMIN),
        )
        row = cur.fetchone()

    if row is None:
        raise HTTPException(status_code=401, detail="Invalid or expired code")

    user = AuthUserOut(
        user_id=row[0],
        username=row[1],
        full_name=row[2],
        customer_id=row[3],
        role=row[4],
    )
    return TokenOut(
        access_token=create_token(user.user_id, APP_USER_ROLE_ADMIN),
        role=APP_USER_ROLE_ADMIN,
        user=user,
    )


@app.post("/api/auth/register", response_model=TokenOut, status_code=201)
def register(request: Request, payload: RegisterRequest) -> TokenOut:
    """Create a customer account, linked customer record, and token."""
    _check_auth_rate_limit(request)
    now = datetime.now()

    with get_cursor() as cur:
        _acquire_write_lock(cur)
        cur.execute(
            "SELECT 1 FROM app_users WHERE lower(username) = %s",
            (payload.username,),
        )
        if cur.fetchone() is not None:
            raise HTTPException(
                status_code=409,
                detail="That username is already registered.",
            )

        cur.execute("SELECT COALESCE(MAX(customer_id), 0) + 1 FROM customers")
        customer_id = int(cur.fetchone()[0])
        cur.execute(
            INSERT_QUERIES["customers"],
            (customer_id, payload.full_name, None),
        )
        cur.execute(
            APP_USER_INSERT,
            (
                payload.username,
                payload.full_name,
                hash_password(payload.password),
                customer_id,
                APP_USER_ROLE_CUSTOMER,
                True,
                now,
            ),
        )
        row = cur.fetchone()

    user = AuthUserOut(
        user_id=row[0],
        username=row[1],
        full_name=row[2],
        customer_id=row[3],
        role=APP_USER_ROLE_CUSTOMER,
    )
    LOGGER.info("Registered app user %s", user.username)
    return TokenOut(
        access_token=create_token(user.user_id, APP_USER_ROLE_CUSTOMER),
        role=APP_USER_ROLE_CUSTOMER,
        user=user,
    )


@app.get("/api/me", response_model=UserOut)
def me(user: Annotated[dict[str, Any], Depends(current_user)]) -> UserOut:
    """Return the signed-in customer's profile."""
    return UserOut(**user)


@app.get("/api/catalog", response_model=list[CatalogItemOut])
def catalog() -> list[CatalogItemOut]:
    """Return purchasable product variants and their current prices."""
    with get_cursor() as cur:
        cur.execute(
            "SELECT p.product_id, p.product_name, p.brand, p.product_type, "
            "pv.variant_id, pv.variant_name, pv.quantity_grams, "
            "pv.unit_selling_price::float "
            "FROM product_variants pv "
            "JOIN products p ON p.product_id = pv.product_id "
            "ORDER BY p.product_name, pv.quantity_grams"
        )
        rows = cur.fetchall()

    return [
        CatalogItemOut(
            product_id=row[0],
            product_name=row[1],
            brand=row[2],
            product_type=row[3],
            variant_id=row[4],
            variant_name=row[5],
            quantity_grams=row[6],
            unit_selling_price=row[7],
        )
        for row in rows
    ]


def _fetch_variants(
    cur: object, variant_ids: list[int]
) -> dict[int, dict[str, Any]]:
    cur.execute(
        "SELECT pv.variant_id, pv.product_id, pv.unit_selling_price::float, "
        "pv.unit_product_cost::float, p.product_name, pv.variant_name "
        "FROM product_variants pv "
        "JOIN products p ON p.product_id = pv.product_id "
        "WHERE pv.variant_id = ANY(%s)",
        (variant_ids,),
    )
    return {
        row[0]: {
            "product_id": row[1],
            "unit_price": row[2],
            "unit_cost": row[3],
            "product_name": row[4],
            "variant_name": row[5],
        }
        for row in cur.fetchall()
    }


def _next_id(cur: object, query: str) -> int:
    cur.execute(query)
    return int(cur.fetchone()[0])


@app.post("/api/orders", response_model=OrderOut, status_code=201)
def create_order(
    payload: OrderCreateIn,
    user: Annotated[dict[str, Any], Depends(current_user)],
) -> OrderOut:
    """Save a customer order with status ``placed``."""
    variant_ids = [item.variant_id for item in payload.items]
    now = datetime.now()

    with get_cursor() as cur:
        _acquire_write_lock(cur)
        variants = _fetch_variants(cur, variant_ids)
        missing = set(variant_ids) - set(variants)
        if missing:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown variant IDs: {sorted(missing)}",
            )

        order_id = _next_id(
            cur, "SELECT COALESCE(MAX(order_id), 0) + 1 FROM orders"
        )
        item_id = _next_id(
            cur,
            "SELECT COALESCE(MAX(order_item_id), 0) + 1 FROM order_items",
        )
        status_id = _next_id(
            cur,
            "SELECT COALESCE(MAX(status_id), 0) + 1 FROM order_status_history",
        )

        _insert_row(
            cur,
            "orders",
            {
                "order_id": order_id,
                "order_datetime": now,
                "customer_id": user["customer_id"],
                "delivery_area": payload.delivery_area,
                "delivery_id": None,
                "order_status": "placed",
                "order_source": WEB_ORDER_SOURCE,
            },
        )

        items: list[dict[str, Any]] = []
        for offset, item in enumerate(payload.items):
            variant = variants[item.variant_id]
            price = float(variant["unit_price"])
            _insert_row(
                cur,
                "order_items",
                {
                    "order_item_id": item_id + offset,
                    "order_id": order_id,
                    "product_id": variant["product_id"],
                    "variant_id": item.variant_id,
                    "quantity": item.quantity,
                    "unit_selling_price": price,
                    "discount_amount": 0,
                    "refund_amount": 0,
                    "unit_product_cost": variant["unit_cost"],
                },
            )
            items.append(
                {
                    "product_name": variant["product_name"],
                    "variant_name": variant["variant_name"],
                    "quantity": item.quantity,
                    "unit_selling_price": price,
                    "line_total": line_total(price, item.quantity),
                }
            )

        _insert_row(
            cur,
            "order_status_history",
            {
                "status_id": status_id,
                "order_id": order_id,
                "order_status": "placed",
                "changed_at": now,
            },
        )

    LOGGER.info("Web order %s created", order_id)
    return OrderOut(
        order_id=order_id,
        order_datetime=now.isoformat(sep=" "),
        order_status="placed",
        delivery_area=payload.delivery_area,
        total_amount=round(sum(item["line_total"] for item in items), 2),
        items=items,
    )


@app.get("/api/orders", response_model=list[OrderOut])
def list_orders(
    user: Annotated[dict[str, Any], Depends(current_user)],
) -> list[OrderOut]:
    """Return the signed-in customer's orders with their items."""
    with get_cursor() as cur:
        cur.execute(
            "SELECT order_id, order_datetime::text, order_status, "
            "delivery_area FROM orders "
            "WHERE customer_id = %s ORDER BY order_datetime DESC",
            (user["customer_id"],),
        )
        orders = cur.fetchall()

        result: list[OrderOut] = []
        for row in orders:
            cur.execute(
                "SELECT p.product_name, pv.variant_name, oi.quantity, "
                "oi.unit_selling_price::float "
                "FROM order_items oi "
                "JOIN product_variants pv "
                "ON pv.variant_id = oi.variant_id "
                "JOIN products p ON p.product_id = oi.product_id "
                "WHERE oi.order_id = %s ORDER BY oi.order_item_id",
                (row[0],),
            )
            items = [
                {
                    "product_name": item[0],
                    "variant_name": item[1],
                    "quantity": item[2],
                    "unit_selling_price": item[3],
                    "line_total": line_total(item[3], item[2]),
                }
                for item in cur.fetchall()
            ]
            result.append(
                OrderOut(
                    order_id=row[0],
                    order_datetime=row[1],
                    order_status=row[2],
                    delivery_area=row[3],
                    total_amount=round(
                        sum(item["line_total"] for item in items), 2
                    ),
                    items=items,
                )
            )

    return result


@app.get("/", include_in_schema=False, response_model=None)
def storefront() -> FileResponse | dict[str, str]:
    """Serve the ordering frontend."""
    for directory in (FRONTEND_DIST, STATIC_FRONTEND):
        index = directory / "index.html"
        if index.exists():
            return FileResponse(index)
    return {"detail": "Frontend not built. Run the React app or use /docs."}


if FRONTEND_DIST.exists():
    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIST / "assets"),
        name="assets",
    )
