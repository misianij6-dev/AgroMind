"""Integrated Agricultural Suitability and Decision Score (IASDS) - section 7. Algorithm: iasds-v1.

    IASDS = ws*S + ww*W + wp*P + wy*Y + wr*R      (all components on a 0-100 scale)

Components and sources
    S  soil suitability score            suitability module (soil factors)
    W  weather suitability score         suitability module (season temperature and rainfall)
    P  planting-window score             planting module (planned window, or best window if not planted)
    Y  yield-potential score             yield module: estimate / attainable reference yield x 100
    R  water-resource score              irrigated: 90 (water can be supplied; residual risk of supply/cost)
                                          rain-fed: season rainfall fit of the planting window

Weights (documented rationale, DE-005)
    ws 0.25  soil constraints are slow and costly to change
    ww 0.20  climate fit of the season
    wp 0.20  timing strongly drives rain-fed outcomes in bimodal Kenyan seasons
    wy 0.20  expected productivity
    wr 0.15  water availability (partly overlaps W, hence a lower weight)

Rules
  * Missing components are excluded and the remaining weights renormalised; they are never set to 0 or 100.
    If the available weight is below 0.6 no overall score is produced (DE-002, FR-057).
  * A component below 40 is a hard constraint: the recommendation cannot be better than "high risk", and a
    suitability class N caps it at "not recommended" - the average cannot hide it (section 7.4).
  * Y is partly derived from S and W (the yield baseline uses suitability). This double counting is a known
    limitation and is why wy is not larger.
  * Conflicts between modules are listed explicitly (FR-061, DE-006).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from pymongo import DESCENDING
from pymongo.database import Database

from app.repositories.farms import active_farm_crop
from app.services import external, irrigation, planting, suitability, yield_service
from app.services.crop_reference import CROPS, get_crop

ALGORITHM_VERSION = "iasds-v1"
WEIGHTS = {"S": 0.25, "W": 0.20, "P": 0.20, "Y": 0.20, "R": 0.15}
LABELS = {"S": "Soil suitability", "W": "Weather suitability", "P": "Planting window", "Y": "Yield potential",
          "R": "Water resources"}
MIN_COMPLETENESS = 0.6


def _band(score: float) -> dict:
    if score >= 75:
        return {"code": "favourable", "label": "Favourable",
                "advice": "Conditions look favourable. Follow the recommended planting window and good practice."}
    if score >= 55:
        return {"code": "workable", "label": "Workable with attention",
                "advice": "Workable, but address the limiting factors listed below to protect yields."}
    if score >= 40:
        return {"code": "high_risk", "label": "High risk",
                "advice": "Significant constraints. Address them first, or compare other crops for this farm."}
    return {"code": "not_recommended", "label": "Not recommended",
            "advice": "This crop is poorly matched to current farm conditions. Consider an alternative crop."}


def _safe(fn, *args, **kwargs) -> tuple[dict | None, str | None]:
    try:
        return fn(*args, **kwargs), None
    except external.ExternalServiceError as e:
        return None, f"{e.source}: {e.detail}"
    except KeyError as e:
        return None, f"Unsupported input: {e}"


def analyse(db: Database, farm: dict, crop_key: str, fertiliser: str = "low", improved_seed: bool = False,
            irrigated: bool | None = None, planting_month: int | None = None) -> dict:
    crop = get_crop(crop_key)
    fc = active_farm_crop(db, farm["_id"], crop_key)
    if irrigated is None:
        irrigated = bool(fc and fc.get("irrigated")) or farm.get("irrigation_method", "none") != "none"
    if planting_month is None and fc and fc.get("planting_date"):
        planting_month = fc["planting_date"].month

    modules: dict[str, dict] = {}
    errors: dict[str, str] = {}

    suit, err = _safe(suitability.evaluate, db, farm, crop_key, irrigated, planting_month)
    if err or not suit or suit.get("status") != "ok":
        errors["suitability"] = err or (suit or {}).get("message", "Unavailable")
    if suit:
        modules["suitability"] = suit

    plant, err = _safe(planting.recommend, farm, crop_key, irrigated, planting_month)
    if err or not plant or plant.get("status") != "ok":
        errors["planting"] = err or (plant or {}).get("message", "Unavailable")
    if plant:
        modules["planting"] = plant

    yld, err = _safe(yield_service.predict, db, farm, crop_key, fertiliser, improved_seed, irrigated, None, planting_month,
                     None, suit if suit and suit.get("status") == "ok" else None)
    if err or not yld or yld.get("status") != "ok":
        errors["yield"] = err or (yld or {}).get("message", "Unavailable")
    if yld:
        modules["yield"] = yld

    irr = None
    if fc and (fc.get("planting_date") or fc.get("growth_stage") not in (None, "planned", "harvested")):
        soil_tex = None
        if suit and suit.get("status") == "ok":
            tex = next((f for f in suit["factors"] if f["factor"] == "texture"), None)
            soil_tex = tex["value"] if tex else None
        irr, err = _safe(irrigation.recommend, farm, crop_key, fc.get("growth_stage"),
                         fc["planting_date"].date() if fc.get("planting_date") else None, soil_tex)
        if err:
            errors["irrigation"] = err
        if irr:
            modules["irrigation"] = irr

    # ---------------- components
    comps: dict[str, dict] = {}
    if suit and suit.get("status") == "ok":
        if suit["soil_score"] is not None:
            comps["S"] = {"score": suit["soil_score"], "from": "suitability"}
        if suit["weather_score"] is not None:
            comps["W"] = {"score": suit["weather_score"], "from": "suitability"}
    if plant and plant.get("status") == "ok":
        w = plant.get("intended_window") or plant["recommended"]
        comps["P"] = {"score": w["score"], "from": "planting",
                      "note": f"{'Planned' if plant.get('intended_window') else 'Best'} window starting {w['start_month_name']}"}
        if not irrigated:
            comps["R"] = {"score": w["rain_fit"], "from": "planting", "note": "Season rainfall fit (rain-fed)"}
    if irrigated:
        comps["R"] = {"score": 90.0, "from": "farm", "note": "Irrigation available"}
    if yld and yld.get("status") == "ok":
        comps["Y"] = {"score": yld["yield_potential_score"], "from": "yield",
                      "note": f"{yld['yield_t_per_ha']} t/ha vs {yld['reference_yields_t_per_ha']['attainable']} t/ha attainable"}

    available_weight = round(sum(WEIGHTS[k] for k in comps), 2)
    components = []
    for k in ["S", "W", "P", "Y", "R"]:
        c = comps.get(k)
        components.append({
            "key": k, "label": LABELS[k], "weight": WEIGHTS[k],
            "score": c["score"] if c else None,
            "effective_weight": round(WEIGHTS[k] / available_weight, 3) if c and available_weight else 0,
            "contribution": round(c["score"] * WEIGHTS[k] / available_weight, 1) if c and available_weight else None,
            "source_module": c["from"] if c else None, "note": c.get("note") if c else None,
            "status": "available" if c else "missing",
        })

    # ---------------- freshness, warnings
    warnings: list[str] = []
    missing: list[str] = []
    for m in modules.values():
        warnings += m.get("warnings", [])
        missing += m.get("missing_data", [])
    warnings = list(dict.fromkeys(warnings))
    missing = list(dict.fromkeys(missing))
    for k in comps.keys() ^ WEIGHTS.keys():
        missing.append(LABELS[k])

    # ---------------- conflicts
    conflicts: list[dict] = []
    S, W, P, Y, R = (comps.get(k, {}).get("score") for k in "SWPYR")
    if S is not None and W is not None and abs(S - W) >= 40:
        conflicts.append({"type": "soil_vs_weather", "message": f"Soil ({S:.0f}) and weather ({W:.0f}) suitability disagree "
                          "strongly; the weaker one is likely to limit the crop."})
    if plant and plant.get("status") == "ok" and P is not None and P >= 70 and R is not None and R < 50 and not irrigated:
        conflicts.append({"type": "timing_vs_water", "message": "The planting window ranks well relative to other months, "
                          "but season rainfall is still below what the crop needs. Plan for water harvesting or irrigation."})
    if suit and suit.get("status") == "ok" and Y is not None and Y >= 70 and any(f["score"] < 40 for f in suit["factors"]):
        conflicts.append({"type": "yield_vs_constraint", "message": "The yield estimate is high although at least one "
                          "soil or weather factor is severely limiting. Treat the yield estimate with caution."})
    if plant and plant.get("calendar_agreement") is False:
        conflicts.append({"type": "calendar", "message": "The data-driven planting window differs from the national crop calendar."})
    if irr and irr.get("status") == "ok" and irr["action"] == "irrigate" and not irrigated and irr["net_irrigation_mm"] > 20:
        conflicts.append({"type": "water_deficit_no_irrigation", "message": f"The crop needs about {irr['net_irrigation_mm']} mm "
                          "more water than forecast rain provides, but this farm is recorded as rain-fed."})
    recent_disease = db.predictions.find_one(
        {"farm_id": farm["_id"], "module": "disease", "result.crop": crop_key, "result.healthy": False,
         "result.uncertain": False, "created_at": {"$gte": datetime.now(UTC) - timedelta(days=30)}},
        sort=[("created_at", DESCENDING)])
    if recent_disease:
        conflicts.append({"type": "disease_alert", "message": f"A recent image on this farm suggested "
                          f"{recent_disease['result'].get('display_name')}; yield estimates do not account for disease."})

    # ---------------- score
    if available_weight < MIN_COMPLETENESS:
        overall = None
        band = {"code": "insufficient_data", "label": "Not enough data",
                "advice": "Too much information is missing to give an integrated recommendation. See the missing items."}
    else:
        overall = round(sum(comps[k]["score"] * WEIGHTS[k] for k in comps) / available_weight, 1)
        band = _band(overall)
        hard = [LABELS[k] for k, c in comps.items() if c["score"] < 40]
        if suit and suit.get("status") == "ok" and suit["class"]["code"] == "N":
            band = _band(0)
            band["advice"] = "Not recommended: overall soil and weather suitability is in class N (not suitable)."
        elif hard and band["code"] in ("favourable", "workable"):
            band = _band(45)
            band["advice"] = f"Capped at high risk because of severe constraint(s): {', '.join(hard)}."

    # ---------------- explanation
    explanation = []
    ranked = sorted([c for c in components if c["score"] is not None], key=lambda c: c["score"])
    if ranked:
        explanation.append(f"Strongest factor: {ranked[-1]['label']} ({ranked[-1]['score']:.0f}/100).")
        explanation.append(f"Weakest factor: {ranked[0]['label']} ({ranked[0]['score']:.0f}/100).")
    if suit and suit.get("status") == "ok" and suit["limiting_factors"]:
        explanation.append("Limiting soil/weather properties: " + ", ".join(suit["limiting_factors"]) + ".")
    if plant and plant.get("status") == "ok":
        r = plant["recommended"]
        explanation.append(f"Best planting window: {r['start_month_name']} ({r['suitability']}, score {r['score']:.0f}).")
    if yld and yld.get("status") == "ok":
        explanation.append(f"Estimated yield {yld['yield_t_per_ha']} t/ha "
                           f"(range {yld['range_t_per_ha'][0]}-{yld['range_t_per_ha'][1]}) using {yld['model']['name']}.")
    if irr and irr.get("status") == "ok":
        explanation.append(irr["headline"])

    reliability = "high" if available_weight >= 0.95 and not conflicts and len(missing) <= 2 else \
        "medium" if available_weight >= MIN_COMPLETENESS else "low"

    versions = {
        "decision": ALGORITHM_VERSION,
        "suitability": suit.get("method_version") if suit else None,
        "planting": plant.get("method_version") if plant else None,
        "yield": yld.get("method_version") if yld else None,
        "irrigation": irr.get("method_version") if irr else None,
    }
    return {
        "status": "ok" if overall is not None else "insufficient_data",
        "crop": crop_key,
        "crop_name": crop["name"],
        "farm_id": str(farm["_id"]),
        "overall_score": overall,
        "recommendation": band,
        "completeness": available_weight,
        "reliability": reliability,
        "components": components,
        "weights": WEIGHTS,
        "conflicts": conflicts,
        "explanation": explanation,
        "warnings": warnings,
        "missing_data": missing,
        "module_errors": errors,
        "module_results": modules,  # preserved original outputs (DE-003) - also the separate-module baseline view
        "inputs": {"irrigated": irrigated, "fertiliser": fertiliser, "improved_seed": improved_seed,
                   "planting_month": planting_month},
        "versions": versions,
        "algorithm_version": ALGORITHM_VERSION,
        "limitations": ["The integrated score is decision support, not a guarantee of agricultural success.",
                        "Component scores depend on the quality of soil records and ~50 km weather data.",
                        "Yield potential partly reuses soil and weather information (documented overlap)."],
        "created_at": datetime.now(UTC).isoformat(),
    }


def compare_crops(db: Database, farm: dict, fertiliser: str = "low", improved_seed: bool = False,
                  irrigated: bool | None = None) -> dict:
    rows = []
    for key in CROPS:
        enabled = db.crops.find_one({"key": key, "enabled": True})
        if not enabled:
            continue
        r = analyse(db, farm, key, fertiliser, improved_seed, irrigated)
        best = (r["module_results"].get("planting") or {}).get("recommended") or {}
        y = r["module_results"].get("yield") or {}
        rows.append({"crop": key, "crop_name": r["crop_name"], "overall_score": r["overall_score"],
                     "recommendation": r["recommendation"], "completeness": r["completeness"],
                     "best_window": best.get("start_month_name"), "yield_t_per_ha": y.get("yield_t_per_ha"),
                     "conflicts": len(r["conflicts"]), "components": r["components"]})
    rows.sort(key=lambda x: (x["overall_score"] is None, -(x["overall_score"] or 0)))
    return {"farm_id": str(farm["_id"]), "crops": rows, "algorithm_version": ALGORITHM_VERSION,
            "note": "Crops are ranked by IASDS. Compare the component scores, not only the total."}
