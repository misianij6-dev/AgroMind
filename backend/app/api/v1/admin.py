import re
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Query, Request, status
from pymongo import DESCENDING

from app.core.deps import DB, AdminUser, StaffUser, client_ip, forget_user
from app.core.errors import not_found
from app.core.rbac import ROLE_LABELS, ROLES
from app.ml.model_manager import MODULES, get_model_manager
from app.schemas.common import Message, oid, serialize
from app.schemas.user import AdminUserList, AdminUserOut, AdminUserUpdate
from app.services import audit, decision, irrigation, planting, suitability, yield_service

router = APIRouter(prefix="/admin", tags=["admin"])

RULE_METHODS = [
    ("planting", planting.METHOD_VERSION), ("suitability", suitability.METHOD_VERSION),
    ("irrigation", irrigation.METHOD_VERSION), ("yield", yield_service.BASELINE_VERSION),
    ("decision", decision.ALGORITHM_VERSION),
]


@router.get("/models")
def models(_: StaffUser, db: DB):
    mm = get_model_manager()
    return {"trained_models": [mm.status(m) for m in MODULES],
            "rule_based_methods": [{"module": m, "version": v} for m, v in RULE_METHODS],
            "registry": [serialize(r) for r in db.model_versions.find().sort("created_at", DESCENDING)]}


@router.get("/health")
def service_health(_: StaffUser, db: DB):
    since = datetime.now(UTC) - timedelta(days=7)
    events = list(db.service_events.find({"created_at": {"$gte": since}}).sort("created_at", DESCENDING).limit(50))
    by_source: dict[str, int] = {}
    for e in events:
        by_source[e["source"]] = by_source.get(e["source"], 0) + 1
    return {"external_errors_7d": by_source, "recent_events": [serialize(e) for e in events],
            "counts": {"users": db.users.count_documents({}), "farms": db.farms.count_documents({}),
                       "predictions": db.predictions.count_documents({})}}


# ---------------- user management
_PUBLIC = {"password_hash": 0}


def _with_farm_counts(db, users: list[dict]) -> list[AdminUserOut]:
    ids = [u["_id"] for u in users]
    counts = {r["_id"]: r["n"] for r in db.farms.aggregate([
        {"$match": {"user_id": {"$in": ids}, "archived": {"$ne": True}}},
        {"$group": {"_id": "$user_id", "n": {"$sum": 1}}}])}
    return [AdminUserOut(**serialize(u), farm_count=counts.get(u["_id"], 0)) for u in users]


@router.get("/roles")
def roles(_: StaffUser):
    return [{"key": r, "label": ROLE_LABELS[r]} for r in ROLES]


@router.get("/users", response_model=AdminUserList)
def list_users(_: StaffUser, db: DB, q: str = Query("", max_length=100), role: str | None = None,
               status_: str | None = Query(None, alias="status", pattern="^(active|inactive)$"),
               page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100)):
    flt: dict = {}
    if q.strip():
        rx = re.compile(re.escape(q.strip()), re.IGNORECASE)
        flt["$or"] = [{"name": rx}, {"email": rx}]
    if role in ROLES:
        flt["role"] = role
    if status_ == "active":
        flt["active"] = {"$ne": False}
    elif status_ == "inactive":
        flt["active"] = False
    total = db.users.count_documents(flt)
    found = list(db.users.find(flt, _PUBLIC).sort("created_at", DESCENDING).skip((page - 1) * page_size).limit(page_size))
    return AdminUserList(items=_with_farm_counts(db, found), total=total, page=page, page_size=page_size)


def _active_admins(db) -> int:
    return db.users.count_documents({"role": "admin", "active": {"$ne": False}})


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(user_id: str, body: AdminUserUpdate, admin: AdminUser, db: DB, request: Request):
    target = db.users.find_one({"_id": oid(user_id)})
    if not target:
        raise not_found("User")
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        return _with_farm_counts(db, [target])[0]
    if target["_id"] == admin["_id"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "You can't change your own role or status. Ask another administrator.")
    losing_admin = target.get("role") == "admin" and target.get("active", True) and (
        changes.get("role", "admin") != "admin" or changes.get("active") is False)
    if losing_admin and _active_admins(db) <= 1:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "AgroMind must keep at least one active administrator.")
    before = {k: target.get(k, True if k == "active" else None) for k in changes}
    changed = {k: v for k, v in changes.items() if before[k] != v}
    if changed:
        # a new role or a deactivation ends the user's current sessions
        db.users.update_one({"_id": target["_id"]}, {"$set": changed, "$inc": {"token_version": 1}})
        forget_user(target["_id"])
        for k, v in changed.items():
            action = {"role": "user.role_changed", "active": "user.activated" if v else "user.deactivated"}[k]
            audit.record(db, action, actor=admin, target=target, ip=client_ip(request), before=before[k], after=v)
    return _with_farm_counts(db, [db.users.find_one({"_id": target["_id"]}, _PUBLIC)])[0]


@router.post("/users/{user_id}/sign-out", response_model=Message)
def end_sessions(user_id: str, admin: AdminUser, db: DB, request: Request):
    target = db.users.find_one({"_id": oid(user_id)})
    if not target:
        raise not_found("User")
    db.users.update_one({"_id": target["_id"]}, {"$inc": {"token_version": 1}})
    forget_user(target["_id"])
    audit.record(db, "user.sessions_ended", actor=admin, target=target, ip=client_ip(request))
    return Message(message=f"{target['name']} has been signed out on all devices.")


@router.get("/audit")
def audit_log(_: StaffUser, db: DB, limit: int = Query(50, ge=1, le=200)):
    return [serialize(e) for e in db.audit_log.find().sort("created_at", DESCENDING).limit(limit)]
