"""Agronomic reference data for the initial crop catalogue.

Every number here is an *indicative reference value* for rule-based baselines.
Sources (see docs/research/agronomic_references.md for detail):

* Crop coefficients (Kc) and stage lengths: FAO Irrigation & Drainage Paper 56
  (Allen et al., 1998), Tables 11 and 12.
* Temperature / pH / rainfall ranges: FAO ECOCROP database and FAO
  "Crop Water Information" pages; ranges are rounded and conservative.
* Kenyan crop calendars: FAO GIEWS Country Brief / Crop Calendar for Kenya
  (bimodal long rains Mar-May, short rains Oct-Dec).
* Typical vs attainable yields: order-of-magnitude values for Kenya from
  FAOSTAT / KNBS Economic Survey ranges. They are NOT farm-level guarantees.

Ranges use a trapezoid: (absolute_min, optimal_min, optimal_max, absolute_max).
Values between the absolute and optimal limits score linearly between 0 and 100.
"""

from typing import TypedDict


class Range(TypedDict):
    abs_min: float
    opt_min: float
    opt_max: float
    abs_max: float


def rng(a: float, b: float, c: float, d: float) -> Range:
    return {"abs_min": a, "opt_min": b, "opt_max": c, "abs_max": d}


CROPS: dict[str, dict] = {
    "maize": {
        "name": "Maize",
        "scientific_name": "Zea mays",
        "category": "cereal",
        "season_days": 140,
        # FAO-56: Kc_ini 0.30, Kc_mid 1.20, Kc_end 0.60 (grain harvested moist; 0.35 if dried in field)
        "kc": {"initial": 0.30, "mid": 1.20, "end": 0.60},
        "stage_days": {"initial": 25, "development": 40, "mid": 45, "late": 30},
        "root_depth_m": 1.0,
        "depletion_fraction": 0.55,
        "temperature_c": rng(10, 18, 30, 38),
        "season_rain_mm": rng(300, 500, 800, 1400),
        "establishment_rain_mm": 60,
        "ph": rng(4.5, 5.5, 7.0, 8.5),
        "preferred_textures": ["loam", "silt loam", "clay loam", "sandy clay loam", "silty clay loam"],
        "tolerated_textures": ["sandy loam", "silty clay", "clay"],
        "yield_t_ha": {"typical": 1.8, "attainable": 6.0},
        "kenya_calendar": [
            {"season": "Long rains", "plant_months": [3, 4], "harvest_months": [7, 8, 9]},
            {"season": "Short rains", "plant_months": [10, 11], "harvest_months": [1, 2]},
        ],
    },
    "beans": {
        "name": "Beans",
        "scientific_name": "Phaseolus vulgaris",
        "category": "legume",
        "season_days": 110,
        # FAO-56 dry beans: Kc_ini 0.40, Kc_mid 1.15, Kc_end 0.35; stages 20/30/40/20
        "kc": {"initial": 0.40, "mid": 1.15, "end": 0.35},
        "stage_days": {"initial": 20, "development": 30, "mid": 40, "late": 20},
        "root_depth_m": 0.7,
        "depletion_fraction": 0.45,
        "temperature_c": rng(10, 16, 26, 32),
        "season_rain_mm": rng(250, 300, 500, 900),
        "establishment_rain_mm": 50,
        "ph": rng(4.5, 5.5, 6.8, 8.0),
        "preferred_textures": ["loam", "silt loam", "sandy loam", "clay loam"],
        "tolerated_textures": ["sandy clay loam", "silty clay loam", "loamy sand"],
        "yield_t_ha": {"typical": 0.6, "attainable": 2.0},
        "kenya_calendar": [
            {"season": "Long rains", "plant_months": [3, 4], "harvest_months": [6, 7]},
            {"season": "Short rains", "plant_months": [10, 11], "harvest_months": [1, 2]},
        ],
    },
    "tomatoes": {
        "name": "Tomatoes",
        "scientific_name": "Solanum lycopersicum",
        "category": "vegetable",
        "season_days": 135,
        # FAO-56 tomato: Kc_ini 0.60, Kc_mid 1.15, Kc_end 0.70-0.90; stages 30/40/40/25
        "kc": {"initial": 0.60, "mid": 1.15, "end": 0.80},
        "stage_days": {"initial": 30, "development": 40, "mid": 40, "late": 25},
        "root_depth_m": 0.7,
        "depletion_fraction": 0.40,
        "temperature_c": rng(10, 18, 27, 35),
        "season_rain_mm": rng(300, 400, 600, 1000),
        "establishment_rain_mm": 50,
        "ph": rng(5.0, 6.0, 7.0, 8.0),
        "preferred_textures": ["loam", "sandy loam", "silt loam", "sandy clay loam"],
        "tolerated_textures": ["clay loam", "loamy sand", "silty clay loam"],
        "yield_t_ha": {"typical": 15.0, "attainable": 40.0},
        "kenya_calendar": [
            {"season": "Long rains", "plant_months": [2, 3], "harvest_months": [5, 6, 7]},
            {"season": "Short rains", "plant_months": [9, 10], "harvest_months": [12, 1, 2]},
        ],
    },
    "potatoes": {
        "name": "Potatoes",
        "scientific_name": "Solanum tuberosum",
        "category": "tuber",
        "season_days": 130,
        # FAO-56 potato: Kc_ini 0.50, Kc_mid 1.15, Kc_end 0.75; stages 25/30/45/30
        "kc": {"initial": 0.50, "mid": 1.15, "end": 0.75},
        "stage_days": {"initial": 25, "development": 30, "mid": 45, "late": 30},
        "root_depth_m": 0.5,
        "depletion_fraction": 0.35,
        "temperature_c": rng(7, 15, 20, 28),
        "season_rain_mm": rng(300, 500, 700, 1100),
        "establishment_rain_mm": 50,
        "ph": rng(4.5, 5.0, 6.5, 7.5),
        "preferred_textures": ["loam", "sandy loam", "silt loam"],
        "tolerated_textures": ["loamy sand", "clay loam", "sandy clay loam"],
        "yield_t_ha": {"typical": 10.0, "attainable": 25.0},
        "kenya_calendar": [
            {"season": "Long rains", "plant_months": [3, 4], "harvest_months": [7, 8]},
            {"season": "Short rains", "plant_months": [10, 11], "harvest_months": [1, 2]},
        ],
    },
}

# Soil nutrient interpretation bands (generic East-African soil-test guides; indicative).
# total nitrogen g/kg, available P mg/kg (Olsen), exchangeable K mg/kg, organic carbon g/kg
NUTRIENT_RANGES: dict[str, Range] = {
    "nitrogen_g_per_kg": rng(0.3, 1.5, 5.0, 20.0),
    "phosphorus_mg_per_kg": rng(3, 15, 60, 200),
    "potassium_mg_per_kg": rng(40, 120, 400, 1500),
    "organic_carbon_g_per_kg": rng(3, 12, 60, 200),
}

NUTRIENT_LABELS = {
    "ph": "Soil pH",
    "nitrogen_g_per_kg": "Total nitrogen",
    "phosphorus_mg_per_kg": "Available phosphorus",
    "potassium_mg_per_kg": "Exchangeable potassium",
    "organic_carbon_g_per_kg": "Organic carbon",
    "texture": "Soil texture",
    "temperature": "Growing-season temperature",
    "rainfall": "Growing-season rainfall",
}

TEXTURE_CLASSES = [
    "sand", "loamy sand", "sandy loam", "loam", "silt loam", "silt", "sandy clay loam",
    "clay loam", "silty clay loam", "sandy clay", "silty clay", "clay",
]

# Irrigation application efficiency by method (FAO Irrigation Water Management guides, typical values)
IRRIGATION_EFFICIENCY = {"surface": 0.60, "sprinkler": 0.75, "drip": 0.90, "unknown": 0.65}

# Total available water (mm water per m soil depth) by texture class (FAO-56 Table 19, mid-range)
TAW_MM_PER_M = {
    "sand": 55, "loamy sand": 80, "sandy loam": 110, "loam": 140, "silt loam": 165, "silt": 170,
    "sandy clay loam": 125, "clay loam": 150, "silty clay loam": 160, "sandy clay": 140,
    "silty clay": 155, "clay": 150,
}


def get_crop(key: str) -> dict:
    k = key.strip().lower()
    if k not in CROPS:
        raise KeyError(k)
    return CROPS[k]


def trapezoid_score(value: float, r: Range) -> float:
    """0-100 score; 100 inside the optimal range, linear to 0 at the absolute limits."""
    a, b, c, d = r["abs_min"], r["opt_min"], r["opt_max"], r["abs_max"]
    if value <= a or value >= d:
        return 0.0
    if b <= value <= c:
        return 100.0
    if value < b:
        return round(100.0 * (value - a) / (b - a), 1)
    return round(100.0 * (d - value) / (d - c), 1)


def texture_from_fractions(sand: float, clay: float) -> str:
    """USDA texture class from sand % and clay % (silt = remainder)."""
    silt = 100 - sand - clay
    if silt + 1.5 * clay < 15:
        return "sand"
    if silt + 1.5 * clay >= 15 and silt + 2 * clay < 30:
        return "loamy sand"
    if (7 <= clay < 20 and sand > 52 and silt + 2 * clay >= 30) or (clay < 7 and silt < 50 and silt + 2 * clay >= 30):
        return "sandy loam"
    if 7 <= clay < 27 and 28 <= silt < 50 and sand <= 52:
        return "loam"
    if (silt >= 50 and 12 <= clay < 27) or (50 <= silt < 80 and clay < 12):
        return "silt loam"
    if silt >= 80 and clay < 12:
        return "silt"
    if 20 <= clay < 35 and silt < 28 and sand > 45:
        return "sandy clay loam"
    if 27 <= clay < 40 and 20 < sand <= 45:
        return "clay loam"
    if 27 <= clay < 40 and sand <= 20:
        return "silty clay loam"
    if clay >= 35 and sand > 45:
        return "sandy clay"
    if clay >= 40 and silt >= 40:
        return "silty clay"
    return "clay"
