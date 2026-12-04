"""Cryptographic helpers: Argon2id password hashing, JWTs, and token hashing."""

import hashlib
import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationRequiredError, ValidationError

_password_hasher = PasswordHasher()

_PASSWORD_UPPER = re.compile(r"[A-Z]")
_PASSWORD_LOWER = re.compile(r"[a-z]")
_PASSWORD_DIGIT = re.compile(r"[0-9]")
_PASSWORD_SPECIAL = re.compile(r"[^A-Za-z0-9]")


def validate_password_strength(password: str) -> None:
    """Enforce strong password rules (min 10 chars, upper, lower, digit, special)."""
    if len(password) < 10:
        raise ValidationError("Password must be at least 10 characters long.")
    if not (
        _PASSWORD_UPPER.search(password)
        and _PASSWORD_LOWER.search(password)
        and _PASSWORD_DIGIT.search(password)
        and _PASSWORD_SPECIAL.search(password)
    ):
        raise ValidationError(
            "Password must include uppercase, lowercase, numeric, and special characters."
        )


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def hash_token(raw_token: str) -> str:
    """Return SHA-256 hex digest for storing refresh tokens safely."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def hash_ip(ip_address: str | None) -> str | None:
    """Return a non-reversible SHA-256 hash of a client IP address."""
    if not ip_address:
        return None
    return hashlib.sha256(ip_address.encode("utf-8")).hexdigest()


def generate_opaque_token() -> str:
    """Generate a cryptographically random URL-safe token."""
    return secrets.token_urlsafe(48)


def create_access_token(
    *,
    user_id: UUID,
    session_id: UUID,
    active_business_id: UUID | None = None,
    settings: Settings | None = None,
) -> str:
    """Create a short-lived signed JWT access token without sensitive PII."""
    cfg = settings or get_settings()
    now = datetime.now(UTC)
    exp = now + timedelta(minutes=cfg.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "sid": str(session_id),
        "iss": cfg.jwt_issuer,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": str(uuid4()),
        "typ": "access",
    }
    if active_business_id is not None:
        payload["bid"] = str(active_business_id)
    return jwt.encode(payload, cfg.jwt_secret_key, algorithm=cfg.jwt_algorithm)


def decode_access_token(token: str, settings: Settings | None = None) -> dict[str, Any]:
    """Validate and decode a JWT access token."""
    cfg = settings or get_settings()
    try:
        payload = jwt.decode(
            token,
            cfg.jwt_secret_key,
            algorithms=[cfg.jwt_algorithm],
            issuer=cfg.jwt_issuer,
            options={"require": ["sub", "sid", "iss", "exp", "iat", "jti"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationRequiredError("Access token has expired.") from exc
    except jwt.PyJWTError as exc:
        raise AuthenticationRequiredError("Invalid authentication token.") from exc

    if payload.get("typ") != "access":
        raise AuthenticationRequiredError("Invalid token type.")
    return payload
