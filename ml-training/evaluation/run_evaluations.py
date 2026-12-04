"""Runs the reproducible evaluations reported in docs/research/evaluation.md.

Usage (from repo root):  backend/.venv/Scripts/python ml-training/evaluation/run_evaluations.py
Writes ml-training/evaluation/results.json. Needs internet access (NASA POWER, Open-Meteo archive).
"""
import calendar
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.crop_reference import CROPS  # noqa: E402
from app.services.et0 import daily_et0  # noqa: E402
from app.services.planting import evaluate_months  # noqa: E402

SITES = {"Nakuru": (-0.30, 36.07), "Eldoret": (0.52, 35.27), "Kitale": (1.02, 35.00), "Nyeri": (-0.42, 36.95),
         "Meru": (0.05, 37.65), "Embu": (-0.54, 37.45), "Machakos": (-1.52, 37.26), "Kisumu": (-0.09, 34.77),
         "Kakamega": (0.28, 34.75), "Bungoma": (0.56, 34.56), "Kisii": (-0.68, 34.77), "Narok": (-1.08, 35.87)}
client = httpx.Client(timeout=90)


def monthly(lat, lon, y0=2016, y1=2025):
    j = client.get("https://power.larc.nasa.gov/api/temporal/monthly/point", params=dict(
        parameters="PRECTOTCORR,T2M", community="AG", latitude=lat, longitude=lon, start=y0, end=y1, format="JSON")).json()
    p = j["properties"]["parameter"]
    recs = []
    for k, v in p["PRECTOTCORR"].items():
        y, m = int(k[:4]), int(k[4:])
        if m == 13 or v <= -999 or p["T2M"][k] <= -999:
            continue
        recs.append({"year": y, "month": m, "rain_mm": v * calendar.monthrange(y, m)[1], "t_mean_c": p["T2M"][k]})
    return {"records": recs}


def planting_agreement():
    rows = []
    for site, (lat, lon) in SITES.items():
        data = monthly(lat, lon)
        for key, crop in CROPS.items():
            cal = {m for s in crop["kenya_calendar"] for m in s["plant_months"]}
            ms = sorted(evaluate_months(crop, data, irrigated=False), key=lambda w: -w["score"])
            top1 = ms[0]["start_month"]
            # top-2 distinct windows (not adjacent), as presented to users
            second = next(w["start_month"] for w in ms[1:] if min((w["start_month"] - top1) % 12, (top1 - w["start_month"]) % 12) > 1)
            near = lambda x: any(min((x - c) % 12, (c - x) % 12) <= 1 for c in cal)  # noqa: E731
            rows.append({"site": site, "crop": key, "best_month": top1, "second_window": second,
                         "top1_exact": top1 in cal, "top1_within_1_month": near(top1),
                         "top2_any_exact": top1 in cal or second in cal})
        print("planting:", site, "done", flush=True)
    n = len(rows)
    summary = {k: round(sum(r[k] for r in rows) / n, 3) for k in ("top1_exact", "top1_within_1_month", "top2_any_exact")}
    by_crop = {c: {k: round(sum(r[k] for r in rows if r["crop"] == c) / len(SITES), 3)
                   for k in ("top1_exact", "top1_within_1_month", "top2_any_exact")} for c in CROPS}
    return {"cases": n, "overall": summary, "by_crop": by_crop, "rows": rows}


def et0_comparison(lat=-0.42, lon=36.95, days=90):
    end = date.today() - timedelta(days=10)
    start = end - timedelta(days=days)
    j = client.get("https://power.larc.nasa.gov/api/temporal/daily/point", params=dict(
        parameters="T2M_MAX,T2M_MIN,RH2M,WS2M,ALLSKY_SFC_SW_DWN", community="AG", latitude=lat, longitude=lon,
        start=start.strftime("%Y%m%d"), end=end.strftime("%Y%m%d"), format="JSON")).json()
    p = j["properties"]["parameter"]
    elev = j["geometry"]["coordinates"][2]
    ours = {}
    for d in p["T2M_MAX"]:
        row = {"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "t_max_c": p["T2M_MAX"][d], "t_min_c": p["T2M_MIN"][d],
               "rh_percent": p["RH2M"][d], "wind_2m_ms": p["WS2M"][d], "solar_mj_m2": p["ALLSKY_SFC_SW_DWN"][d]}
        if min(v for k, v in row.items() if k != "date") > -999:
            ours[row["date"]] = daily_et0(row, lat, elev)[0]
    om = client.get("https://archive-api.open-meteo.com/v1/archive", params=dict(
        latitude=lat, longitude=lon, start_date=start.isoformat(), end_date=end.isoformat(),
        daily="et0_fao_evapotranspiration", timezone="auto")).json()["daily"]
    ref = dict(zip(om["time"], om["et0_fao_evapotranspiration"]))
    pairs = [(ours[d], ref[d]) for d in ours if ref.get(d) is not None]
    err = [a - b for a, b in pairs]
    return {"site": "Nyeri", "days": len(pairs), "period": f"{start}..{end}",
            "mean_agromind_mm": round(sum(a for a, _ in pairs) / len(pairs), 2),
            "mean_open_meteo_mm": round(sum(b for _, b in pairs) / len(pairs), 2),
            "bias_mm": round(sum(err) / len(err), 2), "mae_mm": round(sum(abs(e) for e in err) / len(err), 2),
            "rmse_mm": round(math.sqrt(sum(e * e for e in err) / len(err)), 2)}


if __name__ == "__main__":
    out = {"generated": date.today().isoformat(), "planting_vs_calendar": planting_agreement(), "et0_vs_open_meteo": et0_comparison()}
    (Path(__file__).parent / "results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({"planting": out["planting_vs_calendar"]["overall"], "by_crop": out["planting_vs_calendar"]["by_crop"],
                      "et0": out["et0_vs_open_meteo"]}, indent=1))
