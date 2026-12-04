from datetime import date, datetime
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.schemas.common import APIModel, DataSource
from app.services.crop_reference import TEXTURE_CLASSES

GrowthStage = Literal["planned", "initial", "development", "mid", "late", "harvested"]
IrrigationMethod = Literal["none", "surface", "sprinkler", "drip"]


class FarmBase(APIModel):
    farm_name: str = Field(min_length=2, max_length=100)
    latitude: float = Field(ge=-90, le=90, description="WGS84 decimal degrees")
    longitude: float = Field(ge=-180, le=180, description="WGS84 decimal degrees")
    area_hectares: float = Field(gt=0, le=100000, description="Farm area in hectares")
    county: str | None = Field(default=None, max_length=60)
    irrigation_method: IrrigationMethod = "none"
    notes: str | None = Field(default=None, max_length=1000)


class FarmCreate(FarmBase):
    pass


class FarmUpdate(APIModel):
    farm_name: str | None = Field(default=None, min_length=2, max_length=100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    area_hectares: float | None = Field(default=None, gt=0, le=100000)
    county: str | None = Field(default=None, max_length=60)
    irrigation_method: IrrigationMethod | None = None
    notes: str | None = Field(default=None, max_length=1000)
    archived: bool | None = None


class FarmOut(FarmBase):
    id: str
    user_id: str
    archived: bool = False
    created_at: datetime
    updated_at: datetime | None = None
    crop_count: int = 0
    latest_soil_at: datetime | None = None


class SoilRecordCreate(APIModel):
    ph: float | None = Field(default=None, ge=2, le=11)
    nitrogen_g_per_kg: float | None = Field(default=None, ge=0, le=50, description="Total nitrogen, g/kg")
    phosphorus_mg_per_kg: float | None = Field(default=None, ge=0, le=2000, description="Available P (Olsen), mg/kg")
    potassium_mg_per_kg: float | None = Field(default=None, ge=0, le=5000, description="Exchangeable K, mg/kg")
    organic_carbon_g_per_kg: float | None = Field(default=None, ge=0, le=600, description="Organic carbon, g/kg")
    sand_percent: float | None = Field(default=None, ge=0, le=100)
    clay_percent: float | None = Field(default=None, ge=0, le=100)
    texture: str | None = None
    source_type: Literal["user_entered", "laboratory", "external_estimate"] = "user_entered"
    source_name: str | None = Field(default=None, max_length=120)
    recorded_at: date

    @field_validator("texture")
    @classmethod
    def valid_texture(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        v = v.strip().lower()
        if v not in TEXTURE_CLASSES:
            raise ValueError(f"Texture must be one of: {', '.join(TEXTURE_CLASSES)}")
        return v

    @field_validator("recorded_at")
    @classmethod
    def not_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Measurement date cannot be in the future")
        return v

    @model_validator(mode="after")
    def has_values(self):
        fields = ["ph", "nitrogen_g_per_kg", "phosphorus_mg_per_kg", "potassium_mg_per_kg",
                  "organic_carbon_g_per_kg", "texture", "sand_percent", "clay_percent"]
        if all(getattr(self, f) is None for f in fields):
            raise ValueError("Provide at least one soil measurement")
        if self.sand_percent is not None and self.clay_percent is not None and self.sand_percent + self.clay_percent > 100:
            raise ValueError("Sand + clay cannot exceed 100%")
        return self


class SoilRecordOut(APIModel):
    id: str
    farm_id: str
    ph: float | None = None
    nitrogen_g_per_kg: float | None = None
    phosphorus_mg_per_kg: float | None = None
    potassium_mg_per_kg: float | None = None
    organic_carbon_g_per_kg: float | None = None
    sand_percent: float | None = None
    clay_percent: float | None = None
    texture: str | None = None
    source_type: DataSource
    source_name: str | None = None
    recorded_at: datetime
    created_at: datetime


class FarmCropCreate(APIModel):
    """Either a catalogue key (crop_key) or any crop name the farmer types (crop_name)."""
    crop_key: str | None = Field(default=None, max_length=40)
    crop_name: str | None = Field(default=None, max_length=40)
    planting_date: date | None = None
    growth_stage: GrowthStage = "planned"
    area_hectares: float | None = Field(default=None, gt=0)
    irrigated: bool = False

    @field_validator("crop_name")
    @classmethod
    def _clean_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Crop name must be at least 2 characters")
        if not all(ch.isalpha() or ch in " -'()" for ch in v):
            raise ValueError("Crop name can only contain letters, spaces, hyphens and apostrophes")
        return v[0].upper() + v[1:]

    @model_validator(mode="after")
    def _one_given(self):
        if not (self.crop_key or self.crop_name):
            raise ValueError("Give the crop")
        return self


class FarmCropUpdate(APIModel):
    planting_date: date | None = None
    growth_stage: GrowthStage | None = None
    area_hectares: float | None = Field(default=None, gt=0)
    irrigated: bool | None = None
    active: bool | None = None


class FarmCropOut(APIModel):
    id: str
    farm_id: str
    crop_key: str
    crop_name: str
    planting_date: datetime | None = None
    growth_stage: GrowthStage
    area_hectares: float | None = None
    irrigated: bool = False
    active: bool = True
    created_at: datetime
    supported: bool = True   # False: recorded on the farm, but AgroMind has no agronomic data to advise on it


class CropOut(APIModel):
    id: str
    key: str
    crop_name: str
    scientific_name: str
    category: str
    enabled: bool = True
    description: str | None = None


class CropUpdate(APIModel):
    crop_name: str | None = Field(default=None, min_length=2, max_length=60)
    scientific_name: str | None = Field(default=None, max_length=80)
    category: str | None = Field(default=None, max_length=40)
    enabled: bool | None = None
    description: str | None = Field(default=None, max_length=1000)
