"""Password hashing (Argon2, NFR-016) and JWT access tokens."""
import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password, password_hash)
    except Exception:
        return False


TOKEN_ISSUER = "agromind-api"
TOKEN_AUDIENCE = "agromind-web"


def create_access_token(user_id: str, role: str, version: int = 0) -> str:
    """`ver` is the user's token_version: raising it (password change, role change, deactivation,
    "sign out everywhere") invalidates every token issued before. The role claim is informational only:
    permissions are always checked against the stored user."""
    s = get_settings()
    now = datetime.now(UTC)
    payload = {"sub": user_id, "role": role, "ver": version, "iss": TOKEN_ISSUER, "aud": TOKEN_AUDIENCE,
               "iat": now, "exp": now + timedelta(minutes=s.access_token_minutes)}
    return jwt.encode(payload, s.jwt_secret, algorithm=s.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    s = get_settings()
    return jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm], audience=TOKEN_AUDIENCE, issuer=TOKEN_ISSUER,
                      options={"require": ["exp", "iat", "sub", "iss", "aud"]})


def new_reset_token() -> tuple[str, str]:
    """Return (raw token for the user, sha256 hash to store)."""
    raw = secrets.token_urlsafe(32)
    return raw, hashlib.sha256(raw.encode()).hexdigest()


def hash_reset_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
