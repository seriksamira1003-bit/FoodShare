"""Ортақ қателер, уақыт және құпиясөз хэштеу көмекшілері."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime


class FoodShareError(ValueError):
    """A validation or authorization error translated by the interface."""


EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE = re.compile(r"^\+[1-9][0-9]{7,14}$")
ITERATIONS = 260_000


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat(timespec="seconds")


def hash_password(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS).hex()


def local_datetime(value: str) -> datetime:
    """All local-installation times use local naive datetimes, never mixed zones."""
    parsed = datetime.fromisoformat(str(value))
    if parsed.tzinfo is not None:
        raise ValueError("Timezone-aware values are not supported")
    return parsed.replace(microsecond=0)


def new_pickup_token() -> str:
    import secrets
    return "FS5-" + secrets.token_urlsafe(18)
