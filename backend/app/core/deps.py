"""Shared FastAPI dependencies: database handle, current user, role checks (NFR-017/018)."""
from typing import Annotated

import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.database import Database

from app.core.security import decode_access_token
from app.database.mongo import get_db

import time

bearer = HTTPBearer(auto_error=False)
_USER_TTL = 30.0
_user_cache: dict[str, tuple[float, dict]] = {}


def forget_user(user_id) -> None:
    """Drop a cached user after profile, password or role changes."""
    _user_cache.pop(str(user_id), None)
DB = Annotated[Database, Depends(get_db)]


def get_current_user(db: DB, creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> dict:
    unauth = HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    if creds is None:
        raise unauth
    try:
        payload = decode_access_token(creds.credentials)
        user_id = ObjectId(payload["sub"])
    except (jwt.PyJWTError, KeyError, Exception):
        raise unauth from None
    hit = _user_cache.get(str(user_id))
    if hit and hit[0] > time.monotonic() and hit[1].get("_db") is db:
        return hit[1]["user"]
    user = db.users.find_one({"_id": user_id, "active": {"$ne": False}})
    if not user:
        raise unauth
    if len(_user_cache) > 5000:
        _user_cache.clear()
    _user_cache[str(user_id)] = (time.monotonic() + _USER_TTL, {"user": user, "_db": db})
    return user


CurrentUser = Annotated[dict, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrator role required")
    return user


AdminUser = Annotated[dict, Depends(require_admin)]
