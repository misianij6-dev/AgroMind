from datetime import UTC, datetime, timedelta

from fastapi import APIRouter
from pymongo import DESCENDING

from app.core.deps import DB, AdminUser
from app.ml.model_manager import MODULES, get_model_manager
from app.schemas.common import serialize
from app.services import decision, irrigation, planting, suitability, yield_service

router = APIRouter(prefix="/admin", tags=["admin"])

RULE_METHODS = [
    ("planting", planting.METHOD_VERSION), ("suitability", suitability.METHOD_VERSION),
    ("irrigation", irrigation.METHOD_VERSION), ("yield", yield_service.BASELINE_VERSION),
    ("decision", decision.ALGORITHM_VERSION),
]


@router.get("/models")
def models(_: AdminUser, db: DB):
    mm = get_model_manager()
    return {"trained_models": [mm.status(m) for m in MODULES],
            "rule_based_methods": [{"module": m, "version": v} for m, v in RULE_METHODS],
            "registry": [serialize(r) for r in db.model_versions.find().sort("created_at", DESCENDING)]}


@router.get("/health")
def service_health(_: AdminUser, db: DB):
    since = datetime.now(UTC) - timedelta(days=7)
    events = list(db.service_events.find({"created_at": {"$gte": since}}).sort("created_at", DESCENDING).limit(50))
    by_source: dict[str, int] = {}
    for e in events:
        by_source[e["source"]] = by_source.get(e["source"], 0) + 1
    return {"external_errors_7d": by_source, "recent_events": [serialize(e) for e in events],
            "counts": {"users": db.users.count_documents({}), "farms": db.farms.count_documents({}),
                       "predictions": db.predictions.count_documents({})}}


@router.get("/users")
def users(_: AdminUser, db: DB):
    return [serialize(u) for u in db.users.find({}, {"password_hash": 0}).sort("created_at", DESCENDING).limit(200)]
