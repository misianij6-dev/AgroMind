"""MongoDB Atlas connection, indexes and reference-data seeding."""
from datetime import UTC, datetime

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

from app.core.config import get_settings

_client: MongoClient | None = None
_db: Database | None = None


def init_db(db: Database | None = None) -> Database:
    """Connect (or accept an injected database for tests), create indexes and seed crops."""
    global _client, _db
    if db is None:
        s = get_settings()
        _client = MongoClient(s.mongodb_uri, serverSelectionTimeoutMS=15000, tz_aware=True, appname="agromind-api")
        db = _client[s.mongodb_db]
    _db = db
    ensure_indexes(db)
    seed_crops(db)
    return db


def get_db() -> Database:
    if _db is None:
        return init_db()
    return _db


def close_db() -> None:
    global _client, _db
    if _client is not None:
        _client.close()
    _client, _db = None, None


def ensure_indexes(db: Database) -> None:
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.farms.create_index([("user_id", ASCENDING), ("archived", ASCENDING)])
    db.soil_records.create_index([("farm_id", ASCENDING), ("recorded_at", DESCENDING)])
    db.weather_records.create_index([("farm_id", ASCENDING), ("observed_at", DESCENDING)])
    db.farm_crops.create_index([("farm_id", ASCENDING)])
    db.crops.create_index([("key", ASCENDING)], unique=True)
    db.predictions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.predictions.create_index([("farm_id", ASCENDING), ("module", ASCENDING), ("created_at", DESCENDING)])
    db.decision_reports.create_index([("farm_id", ASCENDING), ("created_at", DESCENDING)])
    db.model_versions.create_index([("model_name", ASCENDING), ("version", ASCENDING)], unique=True)
    db.external_cache.create_index([("key", ASCENDING)], unique=True)
    db.external_cache.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
    db.password_resets.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
    db.service_events.create_index([("created_at", DESCENDING)])
    db.audit_log.create_index([("created_at", DESCENDING)])
    db.users.create_index([("role", ASCENDING)])


def seed_crops(db: Database) -> None:
    from app.services.crop_reference import CROPS

    now = datetime.now(UTC)
    for key, c in CROPS.items():
        db.crops.update_one(
            {"key": key},
            {
                "$setOnInsert": {
                    "key": key,
                    "crop_name": c["name"],
                    "scientific_name": c["scientific_name"],
                    "category": c["category"],
                    "enabled": True,
                    "created_at": now,
                }
            },
            upsert=True,
        )
