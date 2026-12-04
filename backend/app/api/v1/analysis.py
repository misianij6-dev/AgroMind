"""Analysis module endpoints. Each validates input, checks farm ownership, runs the module and stores the result."""
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.deps import DB, CurrentUser
from app.core.errors import unavailable
from app.repositories.farms import active_farm_crop, get_owned_farm
from app.schemas.analysis import (DecisionRequest, IrrigationRequest, PlantingRequest, SoilAnalyseRequest,
                                  SuitabilityRequest, YieldRequest)
from app.services import decision, disease, external, history, irrigation, planting, soil, suitability, yield_service

router = APIRouter(tags=["analysis"])


def _external_guard(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except external.ExternalServiceError as e:
        raise unavailable(f"{e.source} is unavailable: {e.detail}. Please try again later.") from None


def _with_id(result: dict, pid: str) -> dict:
    result["prediction_id"] = pid
    return result


@router.post("/disease/predict")
async def disease_predict(user: CurrentUser, db: DB, image: Annotated[UploadFile, File(description="Leaf image (JPEG/PNG/WebP)")],
                          crop: Annotated[str | None, Form()] = None, farm_id: Annotated[str | None, Form()] = None):
    s = get_settings()
    if image.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only JPEG, PNG and WebP images are supported.")
    data = await image.read(s.max_upload_bytes + 1)
    crop = (crop or "").lower() or None
    if crop and crop not in ("maize", "beans", "tomatoes", "potatoes"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown crop")
    farm = get_owned_farm(db, user, farm_id) if farm_id else None
    try:
        result = await run_in_threadpool(disease.predict, data, crop, str(user["_id"]))
    except disease.ImageRejected as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    if result["status"] == "ok":
        pid = history.record(db, user, "disease", result, {"crop": crop, "filename": image.filename}, farm, crop or result.get("crop"))
        result["prediction_id"] = pid
    return result


@router.post("/planting/recommend")
def planting_recommend(body: PlantingRequest, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, body.farm_id)
    r = _external_guard(planting.recommend, farm, body.crop, body.irrigated, body.intended_month)
    return _with_id(r, history.record(db, user, "planting", r, body.model_dump(), farm, body.crop))


@router.post("/suitability/evaluate")
def suitability_evaluate(body: SuitabilityRequest, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, body.farm_id)
    r = suitability.evaluate(db, farm, body.crop, body.irrigated, body.season_start_month,
                             body.soil.model_dump() if body.soil else None)
    return _with_id(r, history.record(db, user, "suitability", r, body.model_dump(), farm, body.crop))


@router.post("/yield/predict")
def yield_predict(body: YieldRequest, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, body.farm_id)
    r = yield_service.predict(db, farm, body.crop, body.fertiliser, body.improved_seed, body.irrigated,
                              body.area_hectares, body.season_start_month, body.soil.model_dump() if body.soil else None)
    return _with_id(r, history.record(db, user, "yield", r, body.model_dump(), farm, body.crop))


@router.post("/irrigation/recommend")
def irrigation_recommend(body: IrrigationRequest, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, body.farm_id)
    planting_date, stage = body.planting_date, body.growth_stage
    if planting_date is None and stage is None:
        fc = active_farm_crop(db, farm["_id"], body.crop)
        if fc:
            planting_date = fc["planting_date"].date() if fc.get("planting_date") else None
            stage = fc.get("growth_stage") if fc.get("growth_stage") in ("initial", "development", "mid", "late") else None
    texture = body.soil_texture
    if texture is None:
        sr = soil.resolve_soil(db, farm, use_external=False)
        texture = sr["values"].get("texture", {}).get("value")
    r = irrigation.recommend(farm, body.crop, stage, planting_date, texture, body.soil_moisture_percent,
                             body.irrigation_method, body.area_hectares, body.period_days)
    if r["status"] == "unavailable":
        raise unavailable(r["message"])
    return _with_id(r, history.record(db, user, "irrigation", r, body.model_dump(mode="json"), farm, body.crop))


@router.post("/soil/analyse")
def soil_analyse(body: SoilAnalyseRequest, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, body.farm_id)
    r = soil.analyse(db, farm, body.use_external, body.soil.model_dump() if body.soil else None)
    return _with_id(r, history.record(db, user, "soil", r, body.model_dump(), farm))


@router.post("/decision/analyse")
def decision_analyse(body: DecisionRequest, user: CurrentUser, db: DB):
    farm = get_owned_farm(db, user, body.farm_id)
    if body.compare_all:
        return decision.compare_crops(db, farm, body.fertiliser, body.improved_seed, body.irrigated)
    if not body.crop:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Choose a crop, or set compare_all to true")
    r = decision.analyse(db, farm, body.crop, body.fertiliser, body.improved_seed, body.irrigated, body.planting_month)
    return _with_id(r, history.record(db, user, "decision", r, body.model_dump(), farm, body.crop))


@router.get("/weather/{farm_id}")
def weather(farm_id: str, user: CurrentUser, db: DB):
    """Recent observations (NASA POWER), 7-day forecast (Open-Meteo) and monthly climate (NASA POWER)."""
    farm = get_owned_farm(db, user, farm_id)
    out: dict = {"farm_id": farm_id, "errors": []}
    for key, fn, args in (("observed", external.recent_observed, (farm["latitude"], farm["longitude"], 30)),
                          ("forecast", external.forecast, (farm["latitude"], farm["longitude"], 7)),
                          ("monthly", external.nasa_monthly, (farm["latitude"], farm["longitude"]))):
        try:
            out[key] = fn(*args)
        except external.ExternalServiceError as e:
            out[key] = None
            out["errors"].append(f"{e.source}: {e.detail}")
    if out.get("monthly"):
        out["climatology"] = external.monthly_climatology(out["monthly"])
        out["monthly"] = {k: v for k, v in out["monthly"].items() if k != "records"} | {"records": out["monthly"]["records"][-24:]}
    if out.get("observed") and out["observed"].get("lag_days", 0) > 10:
        out["errors"].append(f"Latest observation is {out['observed']['lag_days']} days old.")
    return out
