"""Short-lived one-time codes for handing admin sessions to Streamlit.

The storefront login receives a code for admin accounts. It redirects to the
dashboard with that code in the URL; Streamlit exchanges it once for a signed
token and immediately clears the code from the address bar.
"""

from __future__ import annotations

from dataclasses import dataclass
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from typing import Final

ADMIN_CODE_TTL_SECONDS: Final = 90
MIN_CODE_LENGTH: Final = 20


@dataclass(frozen=True)
class RedeemedCode:
    """Identity released by a successfully redeemed one-time code."""

    user_id: int
    role: str


class AdminCodeStore:
    """Bounded in-memory store for single-use admin login codes."""

    def __init__(self, ttl_seconds: float = ADMIN_CODE_TTL_SECONDS) -> None:
        self.ttl_seconds = ttl_seconds
        self._codes: dict[str, tuple[int, str, float]] = {}
        self._lock = Lock()

    def create(self, user_id: int, role: str) -> str:
        """Create and return a new one-time code."""
        code = token_urlsafe(24)
        with self._lock:
            self._prune_locked()
            self._codes[code] = (
                user_id,
                role,
                monotonic() + self.ttl_seconds,
            )
        return code

    def consume(self, code: str) -> RedeemedCode | None:
        """Redeem a code once, or return ``None`` if invalid/expired."""
        with self._lock:
            self._prune_locked()
            entry = self._codes.pop(code, None)
        if entry is None:
            return None
        return RedeemedCode(user_id=entry[0], role=entry[1])

    def _prune_locked(self) -> None:
        now = monotonic()
        expired = [
            code
            for code, (_, _, expires_at) in self._codes.items()
            if expires_at <= now
        ]
        for code in expired:
            del self._codes[code]


ADMIN_CODES: Final = AdminCodeStore()
