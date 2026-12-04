from datetime import datetime
from enum import StrEnum
from typing import Any

from bson import ObjectId
from pydantic import BaseModel, ConfigDict


class DataSource(StrEnum):
    """Provenance of a value (FR-014, FR-054, NFR-030)."""

    user_entered = "user_entered"
    laboratory = "laboratory"
    external_estimate = "external_estimate"
    observed = "observed"
    forecast = "forecast"


class APIModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class Message(APIModel):
    message: str


def oid(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except Exception:
        return None


def serialize(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convert a Mongo document into JSON-friendly dict with string ids."""
    if doc is None:
        return None
    out: dict[str, Any] = {}
    for k, v in doc.items():
        key = "id" if k == "_id" else k
        if isinstance(v, ObjectId):
            out[key] = str(v)
        elif isinstance(v, dict):
            out[key] = serialize(v)
        elif isinstance(v, list):
            out[key] = [serialize(i) if isinstance(i, dict) else str(i) if isinstance(i, ObjectId) else i for i in v]
        else:
            out[key] = v
    return out


class TimestampedOut(APIModel):
    id: str
    created_at: datetime | None = None
