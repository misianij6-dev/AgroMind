from datetime import date
from typing import Literal

from pydantic import Field, field_validator

from app.schemas.common import APIModel
from app.services.crop_reference import CROPS, TEXTURE_CLASSES

CropKey = Literal["maize", "beans", "tomatoes", "potatoes"]
assert set(CropKey.__args__) == set(CROPS)  # type: ignore[attr-defined]


class SoilOverrides(APIModel):
    ph: float | None = Field(default=None, ge=2, le=11)
    nitrogen_g_per_kg: float | None = Field(default=None, ge=0, le=50)
    phosphorus_mg_per_kg: float | None = Field(default=None, ge=0, le=2000)
    potassium_mg_per_kg: float | None = Field(default=None, ge=0, le=5000)
    organic_carbon_g_per_kg: float | None = Field(default=None, ge=0, le=600)
    texture: str | None = None

    @field_validator("texture")
    @classmethod
    def tex(cls, v):
        if v in (None, ""):
            return None
        if v.lower() not in TEXTURE_CLASSES:
            raise ValueError("Unknown texture class")
        return v.lower()


class FarmCropRequest(APIModel):
    farm_id: str
    crop: CropKey


class PlantingRequest(FarmCropRequest):
    irrigated: bool = False
    intended_month: int | None = Field(default=None, ge=1, le=12)


class SuitabilityRequest(FarmCropRequest):
    irrigated: bool = False
    season_start_month: int | None = Field(default=None, ge=1, le=12)
    soil: SoilOverrides | None = None


class YieldRequest(FarmCropRequest):
    fertiliser: Literal["none", "low", "recommended"] = "low"
    improved_seed: bool = False
    irrigated: bool = False
    area_hectares: float | None = Field(default=None, gt=0, le=100000)
    season_start_month: int | None = Field(default=None, ge=1, le=12)
    soil: SoilOverrides | None = None


class IrrigationRequest(FarmCropRequest):
    growth_stage: Literal["initial", "development", "mid", "late"] | None = None
    planting_date: date | None = None
    soil_texture: str | None = None
    soil_moisture_percent: float | None = Field(default=None, ge=0, le=100,
                                                description="Current soil moisture as % of field capacity")
    irrigation_method: Literal["surface", "sprinkler", "drip", "unknown"] | None = None
    area_hectares: float | None = Field(default=None, gt=0, le=100000)
    period_days: int = Field(default=7, ge=3, le=14)

    @field_validator("planting_date")
    @classmethod
    def past(cls, v):
        if v and v > date.today():
            raise ValueError("Planting date cannot be in the future")
        return v

    @field_validator("soil_texture")
    @classmethod
    def tex(cls, v):
        if v in (None, ""):
            return None
        if v.lower() not in TEXTURE_CLASSES:
            raise ValueError("Unknown texture class")
        return v.lower()


class SoilAnalyseRequest(APIModel):
    farm_id: str
    use_external: bool = True
    soil: SoilOverrides | None = None


class DecisionRequest(APIModel):
    farm_id: str
    crop: CropKey | None = None
    compare_all: bool = False
    fertiliser: Literal["none", "low", "recommended"] = "low"
    improved_seed: bool = False
    irrigated: bool | None = None
    planting_month: int | None = Field(default=None, ge=1, le=12)
