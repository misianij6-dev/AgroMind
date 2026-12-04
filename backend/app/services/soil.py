"""Soil input resolution and interpretation (FR-048 to FR-054).

Measured values (laboratory or user-entered) always take precedence. Missing properties may be filled from
SoilGrids estimates, and every value keeps its provenance so that the UI can distinguish them.
"""

from datetime import UTC, datetime

from pymongo.database import Database

from app.repositories.farms import latest_soil_record
from app.services import external
from app.services.crop_reference import NUTRIENT_LABELS, NUTRIENT_RANGES, texture_from_fractions

SOIL_FIELDS = ["ph", "nitrogen_g_per_kg", "phosphorus_mg_per_kg", "potassium_mg_per_kg",
               "organic_carbon_g_per_kg", "texture", "sand_percent", "clay_percent"]
STALE_SOIL_DAYS = 3 * 365

UNITS = {
    "ph": "pH units", "nitrogen_g_per_kg": "g/kg", "phosphorus_mg_per_kg": "mg/kg",
    "potassium_mg_per_kg": "mg/kg", "organic_carbon_g_per_kg": "g/kg", "sand_percent": "%",
    "clay_percent": "%", "texture": "USDA class",
}


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def resolve_soil(db: Database, farm: dict, use_external: bool = True, overrides: dict | None = None) -> dict:
    """Return {values: {field: {value, source_type, source, recorded_at}}, warnings: [...], missing: [...]}."""
    values: dict[str, dict] = {}
    warnings: list[str] = []
    rec = latest_soil_record(db, farm["_id"])
    if rec:
        age = (datetime.now(UTC) - _aware(rec["recorded_at"])).days
        if age > STALE_SOIL_DAYS:
            warnings.append(f"The latest soil record is {age // 365} years old; soil properties may have changed. "
                            "Consider a new soil test.")
        for f in SOIL_FIELDS:
            if rec.get(f) is not None:
                values[f] = {"value": rec[f], "source_type": rec.get("source_type", "user_entered"),
                             "source": rec.get("source_name") or "Farm soil record",
                             "recorded_at": _aware(rec["recorded_at"]).date().isoformat(), "age_days": age}
    for f, v in (overrides or {}).items():
        if v is not None and f in SOIL_FIELDS:
            values[f] = {"value": v, "source_type": "user_entered", "source": "Entered for this analysis",
                         "recorded_at": datetime.now(UTC).date().isoformat(), "age_days": 0}

    external_error = None
    needs_external = [f for f in ("ph", "nitrogen_g_per_kg", "organic_carbon_g_per_kg", "sand_percent", "clay_percent")
                      if f not in values]
    if use_external and needs_external:
        try:
            sg = external.soilgrids(farm["latitude"], farm["longitude"])
            for f in needs_external:
                if f in sg["values"]:
                    values[f] = {"value": sg["values"][f], "source_type": "external_estimate", "source": sg["source"],
                                 "recorded_at": sg["retrieved_at"][:10], "age_days": 0}
        except external.ExternalServiceError as e:
            external_error = f"{e.source}: {e.detail}"
            warnings.append(f"Soil estimates could not be retrieved ({external_error}). Analysis uses only "
                            "your recorded soil values.")

    if "texture" not in values and "sand_percent" in values and "clay_percent" in values:
        src = values["sand_percent"]
        values["texture"] = {
            "value": texture_from_fractions(values["sand_percent"]["value"], values["clay_percent"]["value"]),
            "source_type": src["source_type"], "source": f"Derived from sand/clay ({src['source']})",
            "recorded_at": src["recorded_at"], "age_days": src.get("age_days", 0),
        }

    missing = [f for f in ("ph", "nitrogen_g_per_kg", "phosphorus_mg_per_kg", "potassium_mg_per_kg",
                           "organic_carbon_g_per_kg", "texture") if f not in values]
    if any(v["source_type"] == "external_estimate" for v in values.values()):
        warnings.append("Some soil values are modelled SoilGrids estimates, not measurements from your field.")
    return {"values": values, "warnings": warnings, "missing": missing, "external_error": external_error}


def interpret(field: str, value) -> dict:
    """Plain-language band for a soil property."""
    if field == "ph":
        bands = [(5.0, "Strongly acidic", "Liming is usually needed for most crops."),
                 (5.5, "Acidic", "Many crops benefit from liming; check crop requirements."),
                 (6.5, "Slightly acidic", "Good range for most crops."),
                 (7.5, "Neutral", "Good range for most crops."),
                 (8.5, "Alkaline", "Some nutrients (P, Fe, Zn) may be less available."),
                 (99, "Strongly alkaline", "Many crops are limited; seek advice.")]
        for hi, label, advice in bands:
            if value < hi:
                return {"band": label, "advice": advice}
    if field in NUTRIENT_RANGES:
        r = NUTRIENT_RANGES[field]
        if value < r["opt_min"]:
            return {"band": "Low", "advice": f"{NUTRIENT_LABELS[field]} is below the commonly recommended level."}
        if value > r["opt_max"]:
            return {"band": "High", "advice": f"{NUTRIENT_LABELS[field]} is above typical levels."}
        return {"band": "Adequate", "advice": f"{NUTRIENT_LABELS[field]} is within the commonly recommended range."}
    if field == "texture":
        light = {"sand", "loamy sand"}
        heavy = {"clay", "silty clay", "sandy clay"}
        if value in light:
            return {"band": "Light (coarse)", "advice": "Drains fast and holds little water; irrigate little and often."}
        if value in heavy:
            return {"band": "Heavy (fine)", "advice": "Holds water but may waterlog; ensure drainage."}
        return {"band": "Medium", "advice": "Balanced drainage and water holding."}
    return {"band": "-", "advice": ""}


def analyse(db: Database, farm: dict, use_external: bool = True, overrides: dict | None = None) -> dict:
    resolved = resolve_soil(db, farm, use_external, overrides)
    props = []
    for f, v in resolved["values"].items():
        if f in ("sand_percent", "clay_percent"):
            props.append({"property": f, "label": f.replace("_percent", "").title() + " fraction",
                          "unit": "%", **v, "band": "-", "advice": ""})
            continue
        props.append({"property": f, "label": NUTRIENT_LABELS.get(f, f), "unit": UNITS.get(f, ""), **v,
                      **interpret(f, v["value"])})
    suggestions = []
    if any(m in resolved["missing"] for m in ("phosphorus_mg_per_kg", "potassium_mg_per_kg")):
        suggestions.append("Phosphorus and potassium are not available from map estimates. A laboratory soil test "
                           "would improve fertiliser and suitability advice.")
    if any(p["source_type"] == "external_estimate" for p in props):
        suggestions.append("Confirm map-estimated values with a soil sample from your field.")
    measured = sum(1 for p in props if p["source_type"] in ("laboratory", "user_entered"))
    return {
        "properties": props,
        "missing": [NUTRIENT_LABELS.get(m, m) for m in resolved["missing"]],
        "warnings": resolved["warnings"],
        "suggestions": suggestions,
        "completeness": round(1 - len(resolved["missing"]) / 6, 2),
        "measured_count": measured,
        "method_version": "soil-interpretation-v1",
    }
