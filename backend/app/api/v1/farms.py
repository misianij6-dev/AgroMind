from datetime import UTC, datetime, time

from fastapi import APIRouter, Query, status
from pymongo import DESCENDING

from app.core.deps import DB, CurrentUser
from app.core.errors import not_found, unprocessable
from app.repositories.farms import get_owned_farm, touch
from app.schemas.common import oid, serialize
from app.schemas.farm import (FarmCreate, FarmCropCreate, FarmCropOut, FarmCropUpdate, FarmOut, FarmUpdate,
                              SoilRecordCreate, SoilRecordOut)
from app.services.crop_reference import CROPS

router = APIRouter(prefix="/farms", tags=["farms"])


def _farm_summaries(db, farms: list[dict]) -> list[FarmOut]:
    """Crop counts and latest soil dates for many farms in two queries (not 2 per farm)."""
    ids = [f["_id"] for f in farms]
    counts = {r["_id"]: r["n"] for r in db.farm_crops.aggregate([
        {"$match": {"farm_id": {"$in": ids}, "active": True}}, {"$group": {"_id": "$farm_id", "n": {"$sum": 1}}}])}
    soil = {r["_id"]: r["latest"] for r in db.soil_records.aggregate([
        {"$match": {"farm_id": {"$in": ids}}}, {"$group": {"_id": "$farm_id", "latest": {"$max": "$recorded_at"}}}])}
    out = []
    for f in farms:
        d = serialize(f)
        d["crop_count"] = counts.get(f["_id"], 0)
        d["latest_soil_at"] = soil.get(f["_id"])
        out.append(FarmOut(**d))
    return out


def _farm_out(db, farm: dict) -> FarmOut:
    return _farm_summaries(db, [farm])[0]


@router.post("", response_model=FarmOut, status_code=status.HTTP_201_CREATED)
def create_farm(body: FarmCreate, user: CurrentUser, db: DB):
    now = datetime.now(UTC)
    doc = {**body.model_dump(), "user_id": user["_id"], "archived": False, "created_at": now, "updated_at": now}
    doc["_id"] = db.farms.insert_one(doc).inserted_id
    return _farm_out(db, doc)


@router.get("", response_model=list[FarmOut])
def list_farms(user: CurrentUser, db: DB, include_archived: bool = False):
    q: dict = {"user_id": user["_id"]}
    if not include_archived:
        q["archived"] = False
    return _farm_summaries(db, list(db.farms.find(q).sort("created_at", DESCENDING)))


@router.get("/{farm_id}", response_model=FarmOut)
def get_farm(farm_id: str, user: CurrentUser, db: DB):
    return _farm_out(db, get_owned_farm(db, user, farm_id))


@router.put("/{farm_id}", response_model=FarmOut)
def update_farm(farm_id: str, body: FarmUpdate, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, farm_id)
    changes = body.model_dump(exclude_unset=True)
    if changes:
        changes["updated_at"] = datetime.now(UTC)
        db.farms.update_one({"_id": farm["_id"]}, {"$set": changes})
    return _farm_out(db, db.farms.find_one({"_id": farm["_id"]}))


@router.delete("/{farm_id}", response_model=FarmOut)
def archive_farm(farm_id: str, user: CurrentUser, db: DB):
    """Archive (soft-delete) a farm; history is kept."""
    farm = get_owned_farm(db, user, farm_id)
    db.farms.update_one({"_id": farm["_id"]}, {"$set": {"archived": True, "updated_at": datetime.now(UTC)}})
    return _farm_out(db, db.farms.find_one({"_id": farm["_id"]}))


# ---------------- soil records
@router.post("/{farm_id}/soil", response_model=SoilRecordOut, status_code=status.HTTP_201_CREATED)
def add_soil(farm_id: str, body: SoilRecordCreate, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, farm_id)
    doc = body.model_dump()
    doc["recorded_at"] = datetime.combine(body.recorded_at, time(12), tzinfo=UTC)
    doc.update({"farm_id": farm["_id"], "created_at": datetime.now(UTC), "created_by": user["_id"]})
    doc["_id"] = db.soil_records.insert_one(doc).inserted_id
    touch(db, farm["_id"])
    return SoilRecordOut(**serialize(doc))


@router.get("/{farm_id}/soil", response_model=list[SoilRecordOut])
def list_soil(farm_id: str, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, farm_id)
    return [SoilRecordOut(**serialize(r)) for r in db.soil_records.find({"farm_id": farm["_id"]}).sort("recorded_at", DESCENDING)]


@router.delete("/{farm_id}/soil/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_soil(farm_id: str, record_id: str, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, farm_id)
    res = db.soil_records.delete_one({"_id": oid(record_id), "farm_id": farm["_id"]})
    if res.deleted_count == 0:
        raise not_found("Soil record")


# ---------------- crops on a farm
def _crop_out(fc: dict) -> FarmCropOut:
    return FarmCropOut(**serialize(fc), supported=fc["crop_key"] in CROPS)


# Names farmers commonly type for the supported crops.
_ALIASES = {"corn": "maize", "mahindi": "maize", "bean": "beans", "maharagwe": "beans", "tomato": "tomatoes",
            "nyanya": "tomatoes", "potato": "potatoes", "irish potato": "potatoes", "irish potatoes": "potatoes",
            "viazi": "potatoes"}


def _resolve_crop(db, body: FarmCropCreate) -> tuple[str, str]:
    """(crop_key, crop_name). Supported crops map to their catalogue key; anything else is kept as typed."""
    for raw in (body.crop_key, body.crop_name):
        if not raw:
            continue
        k = " ".join(raw.lower().split())
        k = _ALIASES.get(k, k)
        crop = db.crops.find_one({"key": k, "enabled": True}) if k in CROPS else None
        if crop:
            return k, crop["crop_name"]
    if not body.crop_name:
        raise unprocessable(f"Unsupported crop. Supported: {', '.join(CROPS)}, or type the crop's name.")
    slug = "-".join(body.crop_name.lower().replace("'", "").replace("(", " ").replace(")", " ").split())
    return f"custom:{slug}", body.crop_name


@router.post("/{farm_id}/crops", response_model=FarmCropOut, status_code=status.HTTP_201_CREATED)
def add_crop(farm_id: str, body: FarmCropCreate, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, farm_id)
    key, name = _resolve_crop(db, body)
    doc = body.model_dump()
    doc["crop_key"] = key
    doc["crop_name"] = name
    if body.planting_date:
        doc["planting_date"] = datetime.combine(body.planting_date, time(12), tzinfo=UTC)
    doc.update({"farm_id": farm["_id"], "active": True, "created_at": datetime.now(UTC)})
    doc["_id"] = db.farm_crops.insert_one(doc).inserted_id
    touch(db, farm["_id"])
    return _crop_out(doc)


@router.get("/{farm_id}/crops", response_model=list[FarmCropOut])
def list_crops(farm_id: str, user: CurrentUser, db: DB, include_inactive: bool = Query(False)):
    farm = get_owned_farm(db, user, farm_id)
    q: dict = {"farm_id": farm["_id"]}
    if not include_inactive:
        q["active"] = True
    return [_crop_out(c) for c in db.farm_crops.find(q).sort("created_at", DESCENDING)]


@router.put("/{farm_id}/crops/{crop_id}", response_model=FarmCropOut)
def update_crop(farm_id: str, crop_id: str, body: FarmCropUpdate, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, farm_id)
    fc = db.farm_crops.find_one({"_id": oid(crop_id), "farm_id": farm["_id"]})
    if not fc:
        raise not_found("Farm crop")
    changes = body.model_dump(exclude_unset=True)
    if "planting_date" in changes and changes["planting_date"] is not None:
        changes["planting_date"] = datetime.combine(changes["planting_date"], time(12), tzinfo=UTC)
    if changes:
        db.farm_crops.update_one({"_id": fc["_id"]}, {"$set": changes})
    return _crop_out(db.farm_crops.find_one({"_id": fc["_id"]}))
