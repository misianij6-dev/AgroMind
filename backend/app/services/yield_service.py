"""Crop yield estimation (FR-032 to FR-039; section 6.3).

If a trusted trained regression model is deployed (model_artifacts/yield), it is used. Otherwise the
documented agronomic baseline below is used and clearly labelled as such - it is NOT a trained ML model.

agronomic-yield-baseline-v1:
    management index M = 0.5*fertiliser + 0.3*improved_seed + 0.2*water_management   (each 0..1)
    potential yield    = typical + (attainable - typical) * M                        (t/ha, crop_reference.py)
    estimate           = potential * (0.5 + 0.5 * S/100)    where S = soil & weather suitability score
    range              = estimate * (1 +/- 0.35)            (uncertainty of an unvalidated baseline)
"""

from pymongo.database import Database

from app.ml.model_manager import ModelUnavailable, get_model_manager
from app.services.crop_reference import get_crop
from app.services.suitability import evaluate as evaluate_suitability

BASELINE_VERSION = "agronomic-yield-baseline-v1"
FERTILISER = {"none": 0.0, "low": 0.4, "recommended": 1.0}


def _baseline(crop: dict, suit_score: float, fertiliser: str, improved_seed: bool, water_managed: bool) -> dict:
    t, a = crop["yield_t_ha"]["typical"], crop["yield_t_ha"]["attainable"]
    m = 0.5 * FERTILISER[fertiliser] + 0.3 * (1.0 if improved_seed else 0.0) + 0.2 * (1.0 if water_managed else 0.0)
    potential = t + (a - t) * m
    est = potential * (0.5 + 0.5 * suit_score / 100)
    return {"estimate": round(est, 2), "low": round(est * 0.65, 2), "high": round(est * 1.35, 2),
            "management_index": round(m, 2), "potential": round(potential, 2)}


def predict(db: Database, farm: dict, crop_key: str, fertiliser: str = "low", improved_seed: bool = False,
            irrigated: bool = False, area_hectares: float | None = None, season_start_month: int | None = None,
            soil_overrides: dict | None = None, suitability_result: dict | None = None) -> dict:
    crop = get_crop(crop_key)
    area = area_hectares or farm.get("area_hectares")
    suit = suitability_result or evaluate_suitability(db, farm, crop_key, irrigated, season_start_month, soil_overrides)
    if suit.get("status") != "ok":
        return {"status": "insufficient_data", "message": "Yield cannot be estimated without soil or weather "
                "information for this farm.", "missing_data": suit.get("missing_data", []),
                "warnings": suit.get("warnings", []), "method_version": BASELINE_VERSION}
    warnings = list(suit["warnings"])
    rain = next((f for f in suit["factors"] if f["factor"] == "rainfall"), None)
    water_managed = irrigated or (rain is not None and rain["score"] >= 80)

    model_used = None
    model_loaded = False
    mm = get_model_manager()
    try:
        model, meta = mm.get("yield")
        model_loaded = True
        feats = meta.get("features", [])
        row = {
            "crop": crop_key, "area_hectares": area or 1.0, "irrigated": int(irrigated),
            "fertiliser": FERTILISER[fertiliser], "improved_seed": int(improved_seed),
            **{f["factor"]: f["value"] for f in suit["factors"] if isinstance(f["value"], (int, float))},
            # one-hot crop columns, named "crop=<key>" in the model's feature list
            **{f: float(f == f"crop={crop_key}") for f in feats if f.startswith("crop=")},
        }
        crop_cols = [f for f in feats if f.startswith("crop=")]
        if crop_cols and f"crop={crop_key}" not in crop_cols:
            warnings.append("The trained yield model does not cover this crop; the agronomic baseline is used.")
        elif irrigated and "rainfall" in feats:
            warnings.append("The trained yield model covers rain-fed farms; the agronomic baseline is used for "
                            "irrigated fields.")
        elif all(f in row for f in feats):
            if meta.get("input") == "array":
                import numpy as np

                value = float(model.predict(np.array([[float(row[f]) for f in feats]]))[0])
            else:
                import pandas as pd  # type: ignore

                value = float(model.predict(pd.DataFrame([{f: row[f] for f in feats}]))[0])
            value = max(0.0, value)
            if meta.get("scope", "").startswith("Typical county-level"):
                # The model learned typical smallholder yields (county statistics). Apply the farm's own
                # management with the documented index: potential(M_farm) / potential(M_typical).
                typical = _baseline(crop, 100, "low", False, water_managed)["potential"]
                farm = _baseline(crop, 100, fertiliser, improved_seed, water_managed)["potential"]
                value *= farm / typical if typical else 1.0
            # range from the crop's measured test error (MAE as % of mean yield); 30 % if not recorded
            err = ((meta.get("metrics") or {}).get("by_crop_mae_pct") or {}).get(crop_key, 30) / 100
            res = {"estimate": round(value, 2), "low": round(max(0, value * (1 - err)), 2),
                   "high": round(value * (1 + err), 2)}
            model_used = {"name": meta.get("model_name"), "version": meta.get("version"), "type": "trained_model"}
        else:
            warnings.append("The deployed yield model needs inputs that are not available; the agronomic baseline is used.")
    except (ModelUnavailable, ImportError):
        pass

    if model_used is None:
        res = _baseline(crop, suit["score"], fertiliser, improved_seed, water_managed)
        model_used = {"name": "Agronomic yield baseline", "version": BASELINE_VERSION, "type": "rule_based_baseline"}
        if not model_loaded:
            warnings.append("No validated machine-learning yield model is deployed yet. This estimate comes from a "
                            "documented agronomic baseline and is indicative only.")

    total = round(res["estimate"] * area, 2) if area else None
    typical, attainable = crop["yield_t_ha"]["typical"], crop["yield_t_ha"]["attainable"]
    factors = [
        f"Soil and weather suitability: {suit['score']:.0f}/100 ({suit['class']['label']}).",
        f"Fertiliser use: {fertiliser}; improved seed: {'yes' if improved_seed else 'no'}; "
        f"water: {'irrigated' if irrigated else 'rain-fed'}.",
        f"Reference yields for {crop['name']}: typical Kenyan smallholder ≈ {typical} t/ha, well-managed ≈ {attainable} t/ha.",
    ]
    if suit["limiting_factors"]:
        factors.append("Factors reducing the estimate: " + ", ".join(suit["limiting_factors"]) + ".")

    return {
        "status": "ok",
        "crop": crop_key,
        "yield_t_per_ha": res["estimate"],
        "range_t_per_ha": [res["low"], res["high"]],
        "unit": "tonnes per hectare (t/ha)",
        "area_hectares": area,
        "total_production_t": total,
        "total_range_t": [round(res["low"] * area, 2), round(res["high"] * area, 2)] if area else None,
        "yield_potential_score": round(min(100.0, 100 * res["estimate"] / attainable), 1),
        "reference_yields_t_per_ha": crop["yield_t_ha"],
        "suitability_score": suit["score"],
        "factors": factors,
        "model": model_used,
        "method_version": model_used["version"],
        "missing_data": suit["missing_data"],
        "warnings": warnings,
        "data_sources": suit["data_sources"],
        "limitations": ["Yield estimates are not guaranteed harvest quantities.",
                        "Pests, diseases, management timing and markets are not modelled."]
        + (["The model learned from county-average yields (HarvestStat Africa, 1981-2024), not individual farms; "
            "fertiliser and seed choices are applied with the documented management index."]
           if model_used["type"] == "trained_model" else []),
    }
