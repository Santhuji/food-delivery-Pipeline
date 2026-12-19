"""Password hashing and stateless bearer tokens for the ordering API."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import string
import time
from dataclasses import dataclass
from typing import Final

from src.config import (
    APP_ENV,
    APP_SECRET_KEY,
    APP_USER_ROLE_CUSTOMER,
    DEFAULT_APP_SECRET_KEY,
    PLACEHOLDER_APP_SECRET_KEY,
)

if APP_ENV == "production" and APP_SECRET_KEY in {
    DEFAULT_APP_SECRET_KEY,
    PLACEHOLDER_APP_SECRET_KEY,
}:
    raise RuntimeError(
        "APP_SECRET_KEY must be set explicitly when APP_ENV=production."
    )

SECRET_KEY: Final = APP_SECRET_KEY.encode()
TOKEN_TTL_SECONDS: Final = 8 * 60 * 60
PBKDF2_ITERATIONS: Final = 200_000
MIN_PASSWORD_LENGTH: Final = 8
MAX_PASSWORD_LENGTH: Final = 100
_HASH_PREFIX: Final = "pbkdf2_sha256"


@dataclass(frozen=True)
class TokenPayload:
    """Claims carried by a signed ordering/admin session token."""

    user_id: int
    role: str
    expires_at: int


def normalize_username(username: str) -> str:
    """Return a canonical username for storage and lookup."""
    return username.strip().lower()


def password_is_strong(password: str) -> bool:
    """Require a minimum length plus at least one letter and one digit."""
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        return False
    has_letter = any(char.isalpha() for char in password)
    has_digit = any(char in string.digits for char in password)
    return has_letter and has_digit


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def hash_password(password: str) -> str:
    """Hash a password with a random salt and PBKDF2."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt, PBKDF2_ITERATIONS
    )
    return (
        f"{_HASH_PREFIX}${PBKDF2_ITERATIONS}$"
        f"{_b64encode(salt)}${_b64encode(digest)}"
    )


def verify_password(password: str, stored: str) -> bool:
    """Check a plain password against a stored PBKDF2 hash."""
    try:
        prefix, iterations, salt, digest = stored.split("$")
        if prefix != _HASH_PREFIX:
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            _b64decode(salt),
            int(iterations),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, _b64decode(digest))


def create_token(user_id: int, role: str = APP_USER_ROLE_CUSTOMER) -> str:
    """Create a short-lived signed token with a role claim."""
    expires_at = int(time.time()) + TOKEN_TTL_SECONDS
    payload = json.dumps(
        {"uid": user_id, "role": role, "exp": expires_at},
        separators=(",", ":"),
        sort_keys=True,
    )
    signature = hmac.new(
        SECRET_KEY, payload.encode(), hashlib.sha256
    ).hexdigest()
    return f"{_b64encode(payload.encode())}.{signature}"


def verify_token(token: str) -> TokenPayload | None:
    """Return signed claims for a valid, unexpired token."""
    try:
        encoded, signature = token.split(".", 1)
        payload = _b64decode(encoded).decode()
        expected = hmac.new(
            SECRET_KEY, payload.encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        claims = json.loads(payload)
        if not isinstance(claims, dict):
            return None
        user_id = int(claims["uid"])
        role = str(claims["role"])
        expires_at = int(claims["exp"])
    except (ValueError, TypeError, KeyError, UnicodeDecodeError):
        return None
    if expires_at < int(time.time()):
        return None
    return TokenPayload(user_id, role, expires_at)
