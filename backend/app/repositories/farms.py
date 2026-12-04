"""Farm data access. Every query is scoped to the owning user (FR-004, NFR-018)."""

from datetime import UTC, datetime

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.errors import not_found
from app.schemas.common import oid


def get_owned_farm(db: Database, user: dict, farm_id: str) -> dict:
    """Return the farm if it belongs to the user (admins may read any farm). 404 otherwise, so that the
    existence of other users' farms is not revealed."""
    _id = oid(farm_id)
    if _id is None:
        raise not_found("Farm")
    query: dict = {"_id": _id}
    if user.get("role") != "admin":
        query["user_id"] = user["_id"]
    farm = db.farms.find_one(query)
    if not farm:
        raise not_found("Farm")
    return farm


def latest_soil_record(db: Database, farm_id) -> dict | None:
    return db.soil_records.find_one({"farm_id": farm_id}, sort=[("recorded_at", DESCENDING), ("created_at", DESCENDING)])


def active_farm_crop(db: Database, farm_id, crop_key: str) -> dict | None:
    return db.farm_crops.find_one({"farm_id": farm_id, "crop_key": crop_key, "active": True},
                                  sort=[("created_at", DESCENDING)])


def touch(db: Database, farm_id) -> None:
    db.farms.update_one({"_id": farm_id}, {"$set": {"updated_at": datetime.now(UTC)}})
