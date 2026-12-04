"""Shared FastAPI dependencies: database handle, current user, role checks (NFR-017/018)."""
import time
from typing import Annotated

import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.database import Database

from app.core.rbac import can
from app.core.security import decode_access_token
from app.database.mongo import get_db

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
        version = int(payload.get("ver", 0))
    except (jwt.PyJWTError, KeyError, Exception):
        raise unauth from None
    hit = _user_cache.get(str(user_id))
    if hit and hit[0] > time.monotonic() and hit[1].get("_db") is db:
        user = hit[1]["user"]
    else:
        user = db.users.find_one({"_id": user_id, "active": {"$ne": False}})
        if not user:
            raise unauth
        if len(_user_cache) > 5000:
            _user_cache.clear()
        _user_cache[str(user_id)] = (time.monotonic() + _USER_TTL, {"user": user, "_db": db})
    if version != user.get("token_version", 0):
        raise unauth   # session ended: password/role changed, account deactivated or signed out everywhere
    return user


CurrentUser = Annotated[dict, Depends(get_current_user)]


def require(permission: str):
    """Dependency factory: the signed-in user must hold `permission` (see app.core.rbac)."""
    def check(user: CurrentUser) -> dict:
        if not can(user.get("role"), permission):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")
        return user
    return check


AdminUser = Annotated[dict, Depends(require("users.manage"))]          # full administrator
StaffUser = Annotated[dict, Depends(require("admin.view"))]            # read-only administration area
CatalogueAdmin = Annotated[dict, Depends(require("catalogue.manage"))]


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
