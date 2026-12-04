"""Planting-window recommendation (FR-025 to FR-031). Method: planting-window-rules-v2.

For each candidate start month the growing season is evaluated against every available historical year
(NASA POWER monthly, default 10 years):

* rain_fit      - mean trapezoid score of season rainfall vs. the crop's rainfall range
* reliability   - share of years whose first month reached the crop's establishment rainfall
* temp_fit      - mean trapezoid score of season mean temperature
* onset         - share of years in which the rains start in this month: the previous month was below the
                  establishment rainfall and this month reached it (sowing at onset is standard Kenyan advice;
                  late sowing shortens the useful rains)
* drought_risk  - share of years with season rainfall below the crop's optimal minimum

Rain-fed score  = 0.30*rain_fit + 0.15*reliability + 0.25*temp_fit + 0.30*onset

v1 had no onset term and picked the month after the onset (April-May instead of March, November instead of
October). Against FAO Crop Calendar agro-ecological-zone sowing months on held-out counties, the exact-month match
rose from 27% to 50% (within one month 79% to 90%); see docs/research/evaluation.md.
Irrigated score = 0.70*temp_fit + 0.30*excess_rain_fit (only waterlogging risk is penalised)

The Kenyan crop calendar (FAO GIEWS) is reported for comparison, not used in the score, so agreement with
it is an independent sanity check.
"""

import calendar
import math
from datetime import date

from app.services import external
from app.services.crop_reference import get_crop, trapezoid_score

METHOD_VERSION = "planting-window-rules-v2"
KENYA_BBOX = (-4.9, 33.8, 5.1, 42.0)  # lat_min, lon_min, lat_max, lon_max


def in_kenya(lat: float, lon: float) -> bool:
    return KENYA_BBOX[0] <= lat <= KENYA_BBOX[2] and KENYA_BBOX[1] <= lon <= KENYA_BBOX[3]


def season_months(crop: dict) -> int:
    return max(2, math.ceil(crop["season_days"] / 30.4))


def _next_occurrence(month: int, today: date) -> date:
    year = today.year if month >= today.month else today.year + 1
    return date(year, month, 1)


def evaluate_months(crop: dict, monthly: dict, irrigated: bool) -> list[dict]:
    by_ym = {(r["year"], r["month"]): r for r in monthly["records"]}
    years = sorted({r["year"] for r in monthly["records"]})
    n = season_months(crop)
    out = []
    for m in range(1, 13):
        rains, temps, establish_ok, seasons, onsets, onset_years = [], [], 0, 0, 0, 0
        for y in years:
            rows = []
            for i in range(n):
                mm = (m - 1 + i) % 12 + 1
                yy = y + (m - 1 + i) // 12
                if (yy, mm) not in by_ym:
                    break
                rows.append(by_ym[(yy, mm)])
            if len(rows) != n:
                continue
            seasons += 1
            rains.append(sum(r["rain_mm"] for r in rows))
            temps.append(sum(r["t_mean_c"] for r in rows) / n)
            if rows[0]["rain_mm"] >= crop["establishment_rain_mm"]:
                establish_ok += 1
            prev = by_ym.get((y - 1, 12) if m == 1 else (y, m - 1))
            if prev is not None:
                onset_years += 1
                onsets += prev["rain_mm"] < crop["establishment_rain_mm"] <= rows[0]["rain_mm"]
        if seasons == 0:
            continue
        rain_fit = sum(trapezoid_score(r, crop["season_rain_mm"]) for r in rains) / seasons
        temp_fit = sum(trapezoid_score(t, crop["temperature_c"]) for t in temps) / seasons
        reliability = establish_ok / seasons
        onset = onsets / onset_years if onset_years else 0.0
        drought = sum(1 for r in rains if r < crop["season_rain_mm"]["opt_min"]) / seasons
        excess = sum(1 for r in rains if r > crop["season_rain_mm"]["opt_max"]) / seasons
        if irrigated:
            excess_fit = sum(100.0 if r <= crop["season_rain_mm"]["opt_max"]
                             else trapezoid_score(r, crop["season_rain_mm"]) for r in rains) / seasons
            score = 0.70 * temp_fit + 0.30 * excess_fit
        else:
            score = 0.30 * rain_fit + 0.15 * reliability * 100 + 0.25 * temp_fit + 0.30 * onset * 100
        out.append({
            "start_month": m,
            "start_month_name": calendar.month_name[m],
            "season_months": [calendar.month_abbr[(m - 1 + i) % 12 + 1] for i in range(n)],
            "score": round(score, 1),
            "rain_fit": round(rain_fit, 1),
            "temperature_fit": round(temp_fit, 1),
            "establishment_reliability": round(reliability, 2),
            "onset_share": round(onset, 2),
            "drought_risk": round(drought, 2),
            "excess_rain_risk": round(excess, 2),
            "median_season_rain_mm": round(sorted(rains)[len(rains) // 2], 0),
            "mean_season_temp_c": round(sum(temps) / len(temps), 1),
            "years_evaluated": seasons,
        })
    return out


def _explain(w: dict, crop: dict, irrigated: bool) -> list[str]:
    r = crop["season_rain_mm"]
    t = crop["temperature_c"]
    lines = [
        f"Median rainfall over a {w['season_months'][0]}-{w['season_months'][-1]} season was "
        f"{w['median_season_rain_mm']:.0f} mm (the crop does best with {r['opt_min']:.0f}-{r['opt_max']:.0f} mm).",
        f"Average season temperature was {w['mean_season_temp_c']} °C (best range {t['opt_min']:.0f}-{t['opt_max']:.0f} °C).",
    ]
    if not irrigated:
        lines.append(f"In {round(w['establishment_reliability'] * 100)}% of the past {w['years_evaluated']} years "
                     f"the first month had enough rain (≥ {crop['establishment_rain_mm']} mm) to establish the crop.")
        if w["onset_share"] >= 0.3:
            lines.append(f"The rains usually start this month ({round(w['onset_share'] * 100)}% of years): sowing at "
                         "the onset makes the most of the season.")
        if w["drought_risk"] >= 0.3:
            lines.append(f"Dry-season risk: {round(w['drought_risk'] * 100)}% of years had less rain than the crop needs.")
    if w["excess_rain_risk"] >= 0.3:
        lines.append(f"Waterlogging/disease risk: {round(w['excess_rain_risk'] * 100)}% of years were wetter than ideal.")
    return lines


def recommend(farm: dict, crop_key: str, irrigated: bool = False, intended_month: int | None = None,
              today: date | None = None) -> dict:
    today = today or date.today()
    crop = get_crop(crop_key)
    monthly = external.nasa_monthly(farm["latitude"], farm["longitude"])
    windows = evaluate_months(crop, monthly, irrigated)
    if not windows:
        return {"status": "insufficient_data", "message": "Not enough historical weather data for this location.",
                "method_version": METHOD_VERSION}
    ranked = sorted(windows, key=lambda w: w["score"], reverse=True)
    # pick distinct windows (not adjacent to an already chosen month)
    chosen: list[dict] = []
    for w in ranked:
        if all(min((w["start_month"] - c["start_month"]) % 12, (c["start_month"] - w["start_month"]) % 12) > 1
               for c in chosen):
            chosen.append(w)
        if len(chosen) == 3:
            break
    for w in chosen:
        start = _next_occurrence(w["start_month"], today)
        w["next_window_start"] = start.isoformat()
        w["next_window_end"] = date(start.year, start.month, calendar.monthrange(start.year, start.month)[1]).isoformat()
        w["suitability"] = "Good" if w["score"] >= 70 else "Fair" if w["score"] >= 50 else "Poor"
        w["explanation"] = _explain(w, crop, irrigated)

    best = chosen[0]
    warnings, missing = [], []
    years = best["years_evaluated"]
    if years < 5:
        warnings.append(f"Only {years} years of weather history were available; reliability is reduced.")
    confidence = "high" if years >= 8 and best["score"] >= 70 else "medium" if years >= 5 else "low"

    calendar_ref, agreement = None, None
    if in_kenya(farm["latitude"], farm["longitude"]):
        calendar_ref = crop["kenya_calendar"]
        plant_months = {m for s in calendar_ref for m in s["plant_months"]}
        agreement = best["start_month"] in plant_months or any(
            (best["start_month"] + d - 1) % 12 + 1 in plant_months for d in (-1, 1))
        if not agreement:
            warnings.append("The recommended window differs from the national crop calendar. Local conditions "
                            "may differ; consider confirming with an extension officer.")
    else:
        missing.append("Reference crop calendar (only Kenya is covered in this release)")

    intended = None
    if intended_month:
        iw = next((w for w in windows if w["start_month"] == intended_month), None)
        if iw:
            intended = {**iw, "suitability": "Good" if iw["score"] >= 70 else "Fair" if iw["score"] >= 50 else "Poor",
                        "explanation": _explain(iw, crop, irrigated)}

    # near-term onset check from the forecast if the best window starts this month
    near_term = None
    if best["start_month"] == today.month:
        try:
            fc = external.forecast(farm["latitude"], farm["longitude"], 14)
            rain14 = sum(d["rain_mm"] or 0 for d in fc["days"])
            near_term = {"forecast_rain_14d_mm": round(rain14, 1), "source": fc["source"],
                         "retrieved_at": fc["retrieved_at"], "data_type": "forecast",
                         "comment": "Forecast rain looks sufficient for planting." if rain14 >= crop["establishment_rain_mm"] * 0.6
                         else "Little rain is forecast for the next two weeks; consider waiting for the rains to start."}
        except external.ExternalServiceError as e:
            warnings.append(f"Forecast unavailable ({e.detail}); recommendation is based on history only.")

    return {
        "status": "ok",
        "crop": crop_key,
        "irrigated": irrigated,
        "recommended": best,
        "alternatives": chosen[1:],
        "all_months": sorted(windows, key=lambda w: w["start_month"]),
        "intended_window": intended,
        "confidence": confidence,
        "crop_calendar_reference": calendar_ref,
        "calendar_agreement": agreement,
        "near_term_check": near_term,
        "data_sources": [{"source": monthly["source"], "retrieved_at": monthly["retrieved_at"],
                          "period": f"{monthly['start_year']}-{monthly['end_year']}", "data_type": "observed"}],
        "warnings": warnings,
        "missing_data": missing,
        "method_version": METHOD_VERSION,
        "limitations": ["Based on historical monthly weather at ~50 km resolution; local rainfall can differ.",
                        "Weather forecasts are not the same as observations.",
                        "Crop calendars are broad and may not represent every farm."],
    }
