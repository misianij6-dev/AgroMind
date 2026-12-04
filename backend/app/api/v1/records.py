from datetime import UTC, date, datetime, time
from typing import Literal

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse
from pymongo import DESCENDING

from app.core.deps import DB, CurrentUser
from app.core.errors import not_found
from app.repositories.farms import get_owned_farm
from app.schemas.common import oid, serialize
from app.services import reports

router = APIRouter(tags=["history"])
Module = Literal["disease", "planting", "yield", "irrigation", "suitability", "soil", "decision"]


@router.get("/predictions/history")
def prediction_history(user: CurrentUser, db: DB, farm_id: str | None = None, crop: str | None = None,
                       module: Module | None = None, date_from: date | None = None, date_to: date | None = None,
                       limit: int = Query(50, ge=1, le=200), skip: int = Query(0, ge=0)):
    q: dict = {"user_id": user["_id"]}
    if farm_id:
        q["farm_id"] = oid(farm_id)
    if crop:
        q["crop_key"] = crop
    if module:
        q["module"] = module
    if date_from or date_to:
        q["created_at"] = {}
        if date_from:
            q["created_at"]["$gte"] = datetime.combine(date_from, time.min, tzinfo=UTC)
        if date_to:
            q["created_at"]["$lte"] = datetime.combine(date_to, time.max, tzinfo=UTC)
    total = db.predictions.count_documents(q)
    items = db.predictions.find(q, {"result": 0}).sort("created_at", DESCENDING).skip(skip).limit(limit)
    return {"total": total, "items": [serialize(i) for i in items]}


@router.get("/predictions/{prediction_id}")
def prediction_detail(prediction_id: str, user: CurrentUser, db: DB):
    p = db.predictions.find_one({"_id": oid(prediction_id), "user_id": user["_id"]})
    if not p:
        raise not_found("Prediction")
    return serialize(p)


@router.get("/reports/{farm_id}")
def farm_report(farm_id: str, user: CurrentUser, db: DB, format: Literal["json", "html"] = "json"):
    farm = get_owned_farm(db, user, farm_id)
    r = reports.build(db, farm)
    if format == "html":
        name = "".join(ch for ch in farm["farm_name"] if ch.isalnum() or ch in "-_") or "farm"
        return HTMLResponse(reports.to_html(r), headers={
            "Content-Disposition": f'attachment; filename="agromind-report-{name}.html"'})
    return r


@router.get("/dashboard")
def dashboard(user: CurrentUser, db: DB):
    farms = list(db.farms.find({"user_id": user["_id"], "archived": False}))
    ids = [f["_id"] for f in farms]
    crops = list(db.farm_crops.find({"farm_id": {"$in": ids}, "active": True}))
    recent = list(db.predictions.find({"user_id": user["_id"]}, {"result": 0}).sort("created_at", DESCENDING).limit(6))
    reports_ = list(db.predictions.find({"user_id": user["_id"], "module": "decision"}, {"result": 0})
                    .sort("created_at", DESCENDING).limit(3))
    alerts = []
    now = datetime.now(UTC)
    latest_soil = {r["_id"]: r["latest"] for r in db.soil_records.aggregate([
        {"$match": {"farm_id": {"$in": ids}}}, {"$group": {"_id": "$farm_id", "latest": {"$max": "$recorded_at"}}}])}
    for f in farms:
        soil_at = latest_soil.get(f["_id"])
        if not soil_at:
            alerts.append({"level": "info", "farm_id": str(f["_id"]), "message": f"{f['farm_name']}: no soil record yet. "
                           "Add a soil test to improve suitability and yield advice."})
        elif (now - soil_at.replace(tzinfo=soil_at.tzinfo or UTC)).days > 3 * 365:
            alerts.append({"level": "warning", "farm_id": str(f["_id"]),
                           "message": f"{f['farm_name']}: the latest soil record is over 3 years old."})
        if not any(c["farm_id"] == f["_id"] for c in crops):
            alerts.append({"level": "info", "farm_id": str(f["_id"]), "message": f"{f['farm_name']}: no crops registered."})
    by_id = {f["_id"]: f["farm_name"] for f in farms}
    return {
        "user": {"name": user["name"], "role": user["role"]},
        "farm_count": len(farms),
        "total_area_ha": round(sum(f["area_hectares"] for f in farms), 2),
        "primary_farm": serialize(farms[0]) if farms else None,
        "active_crops": [{**serialize(c), "farm_name": by_id.get(c["farm_id"])} for c in crops],
        "recent_predictions": [serialize(p) for p in recent],
        "recent_reports": [serialize(p) for p in reports_],
        "alerts": alerts,
    }
