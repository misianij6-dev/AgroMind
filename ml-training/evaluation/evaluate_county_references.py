"""Evaluate the rule-based planting and suitability modules against county-level reference data.

    backend/.venv/Scripts/python ml-training/evaluation/evaluate_county_references.py

Needs the outputs of ml-training/preprocessing/build_yield_dataset.py and build_planting_reference.py (it reads their
CSVs and the cached NASA POWER responses; no network). Writes ml-training/evaluation/county_results.json.

1. Planting vs FAO Crop Calendar by agro-ecological zone: is AgroMind's best start month (and its second, distinct
   window) inside the county's FAO sowing months? Reported next to two references: chance (window size / 12) and a
   fixed rule "always plant at the start of the long rains" (March).
2. Suitability vs observed yields (convergent validity): Spearman rank correlation, per crop, between the AgroMind
   suitability score of each county and that county's mean observed yield (HarvestStat, 1981-2024). A useful score
   should rank higher-yielding counties higher. County means also reflect markets and management, so a moderate
   correlation is the realistic ceiling.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "ml-training" / "preprocessing"))
from app.services.crop_reference import CROPS, NUTRIENT_RANGES, texture_from_fractions, trapezoid_score  # noqa: E402
from app.services.planting import evaluate_months  # noqa: E402
from app.services.suitability import texture_score  # noqa: E402
from build_yield_dataset import monthly_weather  # noqa: E402  (reads the cache)

DATASETS = ROOT / "ml-training" / "datasets"
WINDOW = (2015, 2024)   # ten years, like the app's NASA POWER request


def monthly(lat: float, lon: float) -> dict:
    w = monthly_weather(lat, lon)
    return {"records": [{"year": y, "month": m, "rain_mm": v[0], "t_mean_c": v[1]}
                        for (y, m), v in sorted(w.items()) if WINDOW[0] <= y <= WINDOW[1]]}


def circ(a: int, b: int) -> int:
    return min((a - b) % 12, (b - a) % 12)


def planting() -> dict:
    rows = []
    for r in csv.DictReader((DATASETS / "kenya_planting_reference.csv").open(encoding="utf-8")):
        ref = {int(m) for m in r["sowing_months"].split(";") if m}
        if not ref:
            continue
        ms = sorted(evaluate_months(CROPS[r["crop"]], monthly(float(r["lat"]), float(r["lon"])), irrigated=False),
                    key=lambda w: -w["score"])
        top1 = ms[0]["start_month"]
        second = next(w["start_month"] for w in ms[1:] if circ(w["start_month"], top1) > 1)
        rows.append({"county": r["county"], "crop": r["crop"], "reference_months": sorted(ref), "best_month": top1,
                     "second_window": second, "top1_in_reference": top1 in ref,
                     "top1_within_1_month": any(circ(top1, m) <= 1 for m in ref),
                     "top2_any_in_reference": top1 in ref or second in ref,
                     "chance_top1": len(ref) / 12, "always_march": 3 in ref})

    def summary(rs):
        keys = ("top1_in_reference", "top1_within_1_month", "top2_any_in_reference", "chance_top1", "always_march")
        return {"cases": len(rs), **{k: round(float(np.mean([x[k] for x in rs])), 3) for k in keys}}
    return {"reference": "FAO Crop Calendar, Kenya agro-ecological zones (union of zones per county)",
            "weather_years": list(WINDOW), "overall": summary(rows),
            "by_crop": {c: summary([x for x in rows if x["crop"] == c]) for c in CROPS},
            "rows": rows}


def suitability_score(crop: dict, soil: dict, w: dict) -> float:
    s = [trapezoid_score(soil["ph"], crop["ph"]),
         trapezoid_score(soil["nitrogen_g_per_kg"], NUTRIENT_RANGES["nitrogen_g_per_kg"]),
         trapezoid_score(soil["organic_carbon_g_per_kg"], NUTRIENT_RANGES["organic_carbon_g_per_kg"]),
         texture_score(texture_from_fractions(soil["sand_percent"], soil["clay_percent"]), crop),
         w["temperature_fit"], w["rain_fit"]]
    return min(sum(s) / len(s), min(s) + 40)


def suitability() -> dict:
    by = defaultdict(list)
    info = {}
    for r in csv.DictReader((DATASETS / "kenya_county_yields.csv").open(encoding="utf-8")):
        if r["season"] in ("annual", "long") and "" not in (r["ph"], r["clay_percent"], r["sand_percent"]):
            by[(r["crop"], r["county"])].append(float(r["yield_t_ha"]))
            info[r["county"]] = r
    out = {}
    for crop_key, crop in CROPS.items():
        pts = []
        for (c, county), ys in by.items():
            if c != crop_key or len(ys) < 3:
                continue
            r = info[county]
            soil = {k: float(r[k]) for k in ("ph", "nitrogen_g_per_kg", "organic_carbon_g_per_kg", "clay_percent", "sand_percent")}
            w = next(m for m in evaluate_months(crop, monthly(float(r["lat"]), float(r["lon"])), False) if m["start_month"] == 3)
            pts.append((county, round(suitability_score(crop, soil, w), 1), round(float(np.median(ys)), 2), len(ys)))
        if len(pts) >= 5:
            rho, p = spearmanr([x[1] for x in pts], [x[2] for x in pts])
            out[crop_key] = {"counties": len(pts), "spearman_rho": round(float(rho), 3), "p_value": round(float(p), 4),
                             "points": [{"county": a, "suitability": b, "median_yield_t_ha": c, "years": d} for a, b, c, d in pts]}
    return {"reference": "HarvestStat Africa v1.2 county yields (long-rains / annual), median over years",
            "season_start_month": 3, "by_crop": out}


if __name__ == "__main__":
    res = {"planting_vs_fao_aez": planting(), "suitability_vs_county_yield": suitability()}
    (ROOT / "ml-training" / "evaluation" / "county_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({"planting": res["planting_vs_fao_aez"]["overall"],
                      "planting_by_crop": res["planting_vs_fao_aez"]["by_crop"],
                      "suitability": {k: {kk: v[kk] for kk in ("counties", "spearman_rho", "p_value")}
                                      for k, v in res["suitability_vs_county_yield"]["by_crop"].items()}}, indent=1))
