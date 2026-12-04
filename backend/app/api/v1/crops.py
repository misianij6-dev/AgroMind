from fastapi import APIRouter

from app.core.deps import DB, CatalogueAdmin, CurrentUser
from app.core.errors import not_found
from app.schemas.common import serialize
from app.schemas.farm import CropOut, CropUpdate
from app.services.crop_reference import CROPS

router = APIRouter(prefix="/crops", tags=["crops"])


@router.get("", response_model=list[CropOut])
def list_crops(_: CurrentUser, db: DB, include_disabled: bool = False):
    q = {} if include_disabled else {"enabled": True}
    return [CropOut(**serialize(c)) for c in db.crops.find(q).sort("crop_name")]


@router.get("/{key}/reference")
def crop_reference(key: str, _: CurrentUser):
    if key not in CROPS:
        raise not_found("Crop")
    c = CROPS[key]
    return {k: v for k, v in c.items()} | {"key": key, "note": "Indicative reference values; see documentation for sources."}


@router.put("/{key}", response_model=CropOut)
def update_crop(key: str, body: CropUpdate, _: CatalogueAdmin, db: DB):
    if not db.crops.find_one({"key": key}):
        raise not_found("Crop")
    changes = body.model_dump(exclude_unset=True)
    if changes:
        db.crops.update_one({"key": key}, {"$set": changes})
    return CropOut(**serialize(db.crops.find_one({"key": key})))
