"""Train and evaluate the county yield regressor against AgroMind's agronomic baseline (notebook 03 runs this too).

    backend/.venv/Scripts/python ml-training/tools/train_yield.py            # evaluate only
    backend/.venv/Scripts/python ml-training/tools/train_yield.py --export   # also write backend/model_artifacts/yield/

Input: ml-training/datasets/kenya_county_yields.csv from preprocessing/build_yield_dataset.py.
Needs numpy and scikit-learn only (no pandas), so the exported model runs on the API server without extra packages.

Comparisons (MAE / RMSE / R^2 in t/ha, plus MAE as % of the crop's mean yield):
* crop_mean          - the training-set mean yield of the crop (the "know nothing" reference)
* agronomic_baseline - backend/app/services/yield_service._baseline, fed the same soil and weather values through the
                       backend's own suitability scoring, with "low" fertiliser and local seed (typical smallholder)
* hist_gradient_boosting, random_forest - learned regressors on the inference features
Splits: chronological (train <= 2014, validate 2015-2017, test >= 2018) and leave-county-out (5-fold GroupKFold).
The model is exported only if it beats both references on BOTH the chronological test and leave-county-out.
"""
from __future__ import annotations

import csv
import datetime
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.crop_reference import CROPS, NUTRIENT_RANGES, texture_from_fractions, trapezoid_score  # noqa: E402
from app.services.suitability import texture_score  # noqa: E402
from app.services.yield_service import _baseline  # noqa: E402

DATA = ROOT / "ml-training" / "datasets" / "kenya_county_yields.csv"
OUT = ROOT / "backend" / "model_artifacts" / "yield"
CROP_KEYS = ["maize", "beans", "potatoes", "tomatoes"]
NUMERIC = ["rainfall", "temperature", "ph", "nitrogen_g_per_kg", "organic_carbon_g_per_kg"]
FEATURES = [f"crop={c}" for c in CROP_KEYS] + NUMERIC
TRAIN_END, VAL_END = 2014, 2017


def load() -> list[dict]:
    rows = []
    for r in csv.DictReader(DATA.open(encoding="utf-8")):
        if any(r[k] in ("", "None") for k in NUMERIC):
            continue
        r = {**r, "planting_year": int(r["planting_year"]), "yield_t_ha": float(r["yield_t_ha"]),
             **{k: float(r[k]) for k in NUMERIC + ["clay_percent", "sand_percent"] if r[k] not in ("", "None")}}
        rows.append(r)
    # drop the top 0.5 % per crop: county statistics contain occasional unit/entry errors
    keep = []
    for c in CROP_KEYS:
        rc = [r for r in rows if r["crop"] == c]
        cap = np.quantile([r["yield_t_ha"] for r in rc], 0.995) if rc else 0
        keep += [r for r in rc if r["yield_t_ha"] <= cap]
    return keep


def matrix(rows: list[dict]) -> np.ndarray:
    return np.array([[1.0 if r["crop"] == c else 0.0 for c in CROP_KEYS] + [r[k] for k in NUMERIC] for r in rows])


def agronomic(r: dict) -> float:
    """The backend baseline, using the backend's scoring on the same inputs the model sees."""
    crop = CROPS[r["crop"]]
    scores = [trapezoid_score(r["ph"], crop["ph"]),
              trapezoid_score(r["nitrogen_g_per_kg"], NUTRIENT_RANGES["nitrogen_g_per_kg"]),
              trapezoid_score(r["organic_carbon_g_per_kg"], NUTRIENT_RANGES["organic_carbon_g_per_kg"]),
              trapezoid_score(r["temperature"], crop["temperature_c"])]
    rain = trapezoid_score(r["rainfall"], crop["season_rain_mm"])
    scores.append(rain)
    if "clay_percent" in r and "sand_percent" in r:
        scores.append(texture_score(texture_from_fractions(r["sand_percent"], r["clay_percent"]), crop))
    suit = min(sum(scores) / len(scores), min(scores) + 40)
    return _baseline(crop, suit, "low", False, rain >= 80)["estimate"]


def metrics(rows: list[dict], pred) -> dict:
    y = np.array([r["yield_t_ha"] for r in rows])
    p = np.asarray(pred, dtype=float)
    out = {"n": len(rows), "mae": mean_absolute_error(y, p), "rmse": mean_squared_error(y, p) ** 0.5, "r2": r2_score(y, p)}
    out["by_crop_mae_pct"] = {}
    for c in CROP_KEYS:
        idx = [i for i, r in enumerate(rows) if r["crop"] == c]
        if idx:
            out["by_crop_mae_pct"][c] = round(float(100 * mean_absolute_error(y[idx], p[idx]) / y[idx].mean()), 1)
    out["mean_mae_pct"] = round(float(np.mean(list(out["by_crop_mae_pct"].values()))), 1)
    return {k: (round(float(v), 3) if isinstance(v, (float, np.floating)) else v) for k, v in out.items()}


def candidates():
    return {"hist_gradient_boosting": lambda: HistGradientBoostingRegressor(max_iter=400, learning_rate=0.04,
                                                                            min_samples_leaf=20, random_state=42),
            "random_forest": lambda: RandomForestRegressor(n_estimators=200, min_samples_leaf=10, n_jobs=-1, random_state=42)}


def predict_all(train: list[dict], test: list[dict]) -> dict[str, np.ndarray]:
    means = {c: np.mean([r["yield_t_ha"] for r in train if r["crop"] == c]) for c in CROP_KEYS}
    out = {"crop_mean": np.array([means[r["crop"]] for r in test]),
           "agronomic_baseline": np.array([agronomic(r) for r in test])}
    y = np.array([r["yield_t_ha"] for r in train])
    for name, make in candidates().items():
        out[name] = make().fit(matrix(train), y).predict(matrix(test))
    return out


def main(export: bool) -> dict:
    rows = load()
    years = [r["planting_year"] for r in rows]
    print(f"{len(rows)} rows, {len({r['county'] for r in rows})} counties, {min(years)}-{max(years)}")
    train = [r for r in rows if r["planting_year"] <= TRAIN_END]
    val = [r for r in rows if TRAIN_END < r["planting_year"] <= VAL_END]
    test = [r for r in rows if r["planting_year"] > VAL_END]
    print(f"chronological split: train {len(train)}, validate {len(val)}, test {len(test)}")

    report: dict = {"dataset": {"rows": len(rows), "counties": len({r["county"] for r in rows}),
                                "years": [min(years), max(years)],
                                "by_crop": {c: sum(r["crop"] == c for r in rows) for c in CROP_KEYS}}}
    val_pred = predict_all(train, val)
    report["validation"] = {k: metrics(val, p) for k, p in val_pred.items()}
    learned = [k for k in candidates()]
    best = min(learned, key=lambda k: report["validation"][k]["mae"])
    test_pred = predict_all(train + val, test)
    report["test"] = {k: metrics(test, p) for k, p in test_pred.items()}

    groups = np.array([r["county"] for r in rows])
    lco = {k: np.zeros(len(rows)) for k in ["crop_mean", "agronomic_baseline", *learned]}
    for tr, te in GroupKFold(n_splits=5).split(np.zeros(len(rows)), groups=groups):
        preds = predict_all([rows[i] for i in tr], [rows[i] for i in te])
        for k, p in preds.items():
            lco[k][te] = p
    report["leave_county_out"] = {k: metrics(rows, p) for k, p in lco.items()}
    report["selected"] = best

    def beats(split: str) -> bool:
        m = report[split]
        return all(m[best]["mae"] < m[ref]["mae"] for ref in ("crop_mean", "agronomic_baseline"))
    report["deploy"] = beats("test") and beats("leave_county_out")

    for split in ("validation", "test", "leave_county_out"):
        print(f"\n{split}")
        for k, m in report[split].items():
            print(f"  {k:24s} MAE {m['mae']:6.3f}  RMSE {m['rmse']:6.3f}  R2 {m['r2']:6.3f}  MAE% by crop {m['by_crop_mae_pct']}")
    print(f"\nselected {best}; beats both references on test and leave-county-out: {report['deploy']}")

    if export and report["deploy"]:
        import joblib

        model = candidates()[best]().fit(matrix(rows), np.array([r["yield_t_ha"] for r in rows]))
        OUT.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, OUT / "yield_model.joblib", compress=3)
        sha = hashlib.sha256((OUT / "yield_model.joblib").read_bytes()).hexdigest()
        t = report["test"][best]
        meta = {"model_name": f"AgroMind county yield regressor ({best.replace('_', ' ')})",
                "version": "yield-" + datetime.date.today().strftime("%Y%m%d"), "framework": "sklearn-joblib",
                "artifact": "yield_model.joblib", "sha256": sha, "features": FEATURES, "input": "array",
                "target": "yield_t_ha", "metrics": {"mae": t["mae"], "rmse": t["rmse"], "r2": t["r2"], "by_crop_mae_pct": t["by_crop_mae_pct"]},
                "baseline_metrics": {"agronomic_baseline": {k: report["test"]["agronomic_baseline"][k] for k in ("mae", "rmse", "r2")},
                                     "crop_mean": {k: report["test"]["crop_mean"][k] for k in ("mae", "rmse", "r2")}},
                "leave_county_out": {k: report["leave_county_out"][best][k] for k in ("mae", "rmse", "r2")},
                "training_dataset": "HarvestStat Africa v1.2 Kenya county yields + NASA POWER season weather + "
                                    "SoilGrids 0-30 cm (ml-training/preprocessing/build_yield_dataset.py)",
                "training_rows": len(rows), "split": f"chronological (test >= {VAL_END + 1}) and leave-county-out",
                "scikit_learn": __import__("sklearn").__version__,
                "scope": "Typical county-level yield for rain-fed smallholder conditions; does not model farm management."}
        (OUT / "metadata.json").write_text(json.dumps(meta, indent=2))
        print("exported", OUT, "sha256", sha)
    (ROOT / "ml-training" / "evaluation" / "yield_results.json").write_text(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    main("--export" in sys.argv)
