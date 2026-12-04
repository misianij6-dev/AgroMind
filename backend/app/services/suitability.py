"""Soil and weather suitability (FR-052, FR-053; section 6.5). Method: suitability-rules-v1.

Each factor is scored 0-100 with a trapezoid against the crop's reference range (crop_reference.py).
* Soil score    = mean of available soil factor scores (pH, N, P, K, organic carbon, texture)
* Weather score = mean of season temperature and season rainfall scores (rainfall ignored when irrigated)
* Overall       = mean of all available factors, then capped by the most limiting factor:
                  overall <= limiting_factor + 40 (a single severe constraint cannot be averaged away)
Classes follow FAO land-suitability naming: S1 >= 80, S2 60-80, S3 40-60, N < 40.
Missing factors are excluded (never assumed favourable) and reported via `completeness`.
"""

import calendar

from pymongo.database import Database

from app.services import external
from app.services.crop_reference import NUTRIENT_LABELS, NUTRIENT_RANGES, get_crop, trapezoid_score
from app.services.planting import evaluate_months, season_months
from app.services.soil import resolve_soil

METHOD_VERSION = "suitability-rules-v1"
SOIL_FACTORS = ["ph", "nitrogen_g_per_kg", "phosphorus_mg_per_kg", "potassium_mg_per_kg",
                "organic_carbon_g_per_kg", "texture"]


def suitability_class(score: float) -> dict:
    if score >= 80:
        return {"code": "S1", "label": "Highly suitable"}
    if score >= 60:
        return {"code": "S2", "label": "Moderately suitable"}
    if score >= 40:
        return {"code": "S3", "label": "Marginally suitable"}
    return {"code": "N", "label": "Not suitable"}


def texture_score(texture: str, crop: dict) -> float:
    if texture in crop["preferred_textures"]:
        return 100.0
    if texture in crop["tolerated_textures"]:
        return 65.0
    return 30.0


def _factor(name: str, value, score: float, source_type: str, source: str, unit: str, reason: str) -> dict:
    return {"factor": name, "label": NUTRIENT_LABELS.get(name, name), "value": value, "unit": unit,
            "score": round(score, 1), "source_type": source_type, "source": source, "reason": reason,
            "limiting": score < 60}


def soil_factors(resolved: dict, crop: dict) -> list[dict]:
    vals = resolved["values"]
    out = []
    if "ph" in vals:
        v = vals["ph"]
        r = crop["ph"]
        s = trapezoid_score(v["value"], r)
        out.append(_factor("ph", v["value"], s, v["source_type"], v["source"], "pH",
                           f"Best pH for this crop is {r['opt_min']}-{r['opt_max']}."))
    for f in ("nitrogen_g_per_kg", "phosphorus_mg_per_kg", "potassium_mg_per_kg", "organic_carbon_g_per_kg"):
        if f in vals:
            v = vals[f]
            r = NUTRIENT_RANGES[f]
            s = trapezoid_score(v["value"], r)
            unit = "g/kg" if "g_per_kg" in f and "mg" not in f else "mg/kg"
            out.append(_factor(f, v["value"], s, v["source_type"], v["source"], unit,
                               f"Adequate range is {r['opt_min']}-{r['opt_max']} {unit}."))
    if "texture" in vals:
        v = vals["texture"]
        s = texture_score(v["value"], crop)
        out.append(_factor("texture", v["value"], s, v["source_type"], v["source"], "class",
                           "Preferred: " + ", ".join(crop["preferred_textures"][:4]) + "."))
    return out


def evaluate(db: Database, farm: dict, crop_key: str, irrigated: bool = False, season_start_month: int | None = None,
             soil_overrides: dict | None = None, use_external: bool = True) -> dict:
    crop = get_crop(crop_key)
    resolved = resolve_soil(db, farm, use_external, soil_overrides)
    factors = soil_factors(resolved, crop)
    warnings = list(resolved["warnings"])
    missing = [NUTRIENT_LABELS[m] for m in resolved["missing"] if m in NUTRIENT_LABELS]
    data_sources = []

    weather_factors: list[dict] = []
    season_info = None
    try:
        monthly = external.nasa_monthly(farm["latitude"], farm["longitude"])
        months = evaluate_months(crop, monthly, irrigated)
        if months:
            if season_start_month:
                w = next((m for m in months if m["start_month"] == season_start_month), None)
            else:
                w = max(months, key=lambda m: m["score"])
            if w:
                season_info = {"start_month": w["start_month"], "start_month_name": calendar.month_name[w["start_month"]],
                               "length_months": season_months(crop)}
                src = monthly["source"]
                t = crop["temperature_c"]
                weather_factors.append(_factor("temperature", w["mean_season_temp_c"], w["temperature_fit"], "observed",
                                               src, "°C", f"Best season temperature {t['opt_min']}-{t['opt_max']} °C."))
                if not irrigated:
                    r = crop["season_rain_mm"]
                    weather_factors.append(_factor("rainfall", w["median_season_rain_mm"], w["rain_fit"], "observed", src,
                                                   "mm/season", f"Best season rainfall {r['opt_min']:.0f}-{r['opt_max']:.0f} mm."))
                data_sources.append({"source": src, "retrieved_at": monthly["retrieved_at"], "data_type": "observed",
                                     "period": f"{monthly['start_year']}-{monthly['end_year']}"})
    except external.ExternalServiceError as e:
        warnings.append(f"Weather history unavailable ({e.detail}); weather suitability could not be assessed.")
        missing += ["Growing-season temperature", "Growing-season rainfall"]

    all_factors = factors + weather_factors
    if not all_factors:
        return {"status": "insufficient_data", "message": "No soil or weather information is available for this farm. "
                "Add a soil record or try again when weather data is reachable.", "missing_data": missing,
                "warnings": warnings, "method_version": METHOD_VERSION}

    soil_score = round(sum(f["score"] for f in factors) / len(factors), 1) if factors else None
    weather_score = round(sum(f["score"] for f in weather_factors) / len(weather_factors), 1) if weather_factors else None
    mean = sum(f["score"] for f in all_factors) / len(all_factors)
    worst = min(all_factors, key=lambda f: f["score"])
    overall = round(min(mean, worst["score"] + 40), 1)
    expected = len(SOIL_FACTORS) + (1 if irrigated else 2)
    completeness = round(len(all_factors) / expected, 2)
    if completeness < 0.5:
        warnings.append("Less than half of the suitability factors are available; treat this result as indicative.")

    limiting = sorted([f for f in all_factors if f["limiting"]], key=lambda f: f["score"])
    suggestions = []
    for f in limiting:
        if f["factor"] == "ph":
            suggestions.append("Soil pH is outside the crop's best range: test and consider liming (acidic soils) "
                               "or acidifying amendments, following local advice.")
        elif f["factor"] in NUTRIENT_RANGES:
            suggestions.append(f"{f['label']} is limiting: a fertiliser or manure plan based on a soil test may help.")
        elif f["factor"] == "texture":
            suggestions.append("Soil texture is not ideal: organic matter and drainage management can help.")
        elif f["factor"] == "rainfall":
            suggestions.append("Season rainfall is a constraint: consider irrigation, water harvesting or a "
                               "drought-tolerant variety.")
        elif f["factor"] == "temperature":
            suggestions.append("Temperature is a constraint here: consider a different crop, variety or season.")
    if missing:
        suggestions.append("Measure missing properties to improve this assessment: " + ", ".join(missing) + ".")

    return {
        "status": "ok",
        "crop": crop_key,
        "score": overall,
        "class": suitability_class(overall),
        "soil_score": soil_score,
        "weather_score": weather_score,
        "factors": all_factors,
        "limiting_factors": [f["label"] for f in limiting],
        "completeness": completeness,
        "season": season_info,
        "irrigated": irrigated,
        "suggestions": suggestions,
        "missing_data": missing,
        "warnings": warnings,
        "data_sources": data_sources,
        "method_version": METHOD_VERSION,
        "explanation": f"Average factor score {mean:.0f}/100; most limiting factor: {worst['label']} ({worst['score']:.0f}/100).",
    }
