"""Irrigation recommendation (FR-040 to FR-047; section 6.4). Method: fao56-water-balance-v1.

Water balance for the next `period_days` (default 7):

    ETc_day   = Kc(stage) x ET0_day                       (FAO-56 single crop coefficient)
    Peff_day  = 0.8 x rain_day if rain_day >= 5 mm else 0  (simplified effective rainfall)
    Net need  = sum(ETc) - sum(Peff) + current root-zone depletion above the readily available water
    Gross     = Net / application efficiency (method dependent)

ET0 comes from the Open-Meteo forecast (FAO-56 Penman-Monteith). The previous 7 days are reported from NASA
POWER observations, computed here with FAO-56 Penman-Monteith, so the farmer sees recent conditions too.
Units: millimetres of water over the stated period. 1 mm on 1 ha = 10 m³ = 10,000 litres.
"""

from datetime import UTC, date, datetime

from app.services import external
from app.services.crop_reference import IRRIGATION_EFFICIENCY, TAW_MM_PER_M, get_crop
from app.services.et0 import daily_et0, effective_rain

METHOD_VERSION = "fao56-water-balance-v1"
STAGES = ["initial", "development", "mid", "late"]


def stage_from_planting(crop: dict, planting_date: date, today: date) -> tuple[str, int]:
    days = (today - planting_date).days
    if days < 0:
        return "planned", days
    acc = 0
    for s in STAGES:
        acc += crop["stage_days"][s]
        if days < acc:
            return s, days
    return "harvested", days


def kc_for(crop: dict, stage: str, days_after_planting: int | None = None) -> float:
    k = crop["kc"]
    sd = crop["stage_days"]
    if stage == "initial":
        return k["initial"]
    if stage == "development":
        if days_after_planting is not None:
            frac = (days_after_planting - sd["initial"]) / sd["development"]
            return round(k["initial"] + max(0, min(1, frac)) * (k["mid"] - k["initial"]), 2)
        return round((k["initial"] + k["mid"]) / 2, 2)
    if stage == "mid":
        return k["mid"]
    if stage == "late":
        if days_after_planting is not None:
            start = sd["initial"] + sd["development"] + sd["mid"]
            frac = (days_after_planting - start) / sd["late"]
            return round(k["mid"] + max(0, min(1, frac)) * (k["end"] - k["mid"]), 2)
        return round((k["mid"] + k["end"]) / 2, 2)
    raise ValueError(stage)


def recommend(farm: dict, crop_key: str, growth_stage: str | None = None, planting_date: date | None = None,
              soil_texture: str | None = None, soil_moisture_percent: float | None = None,
              irrigation_method: str | None = None, area_hectares: float | None = None,
              period_days: int = 7, today: date | None = None) -> dict:
    today = today or date.today()
    crop = get_crop(crop_key)
    warnings: list[str] = []
    missing: list[str] = []

    dap = None
    if planting_date:
        stage, dap = stage_from_planting(crop, planting_date, today)
        if growth_stage and growth_stage not in ("planned", stage):
            warnings.append(f"The stage calculated from the planting date ({stage}) differs from the stage "
                            f"you entered ({growth_stage}); the calculated stage is used.")
    elif growth_stage:
        stage = growth_stage
    else:
        stage = "mid"
        missing.append("Growth stage or planting date")
        warnings.append("No growth stage was given, so the peak-water 'mid-season' stage is assumed. "
                        "This may overestimate needs for young or maturing crops.")
    if stage in ("planned", "harvested"):
        return {"status": "not_applicable", "stage": stage, "method_version": METHOD_VERSION,
                "message": "The crop is not in the field yet." if stage == "planned"
                else "The crop's season has ended, so no irrigation is recommended.",
                "warnings": warnings, "missing_data": missing}
    kc = kc_for(crop, stage, dap)

    method = irrigation_method or farm.get("irrigation_method") or "unknown"
    if method == "none":
        method = "unknown"
    efficiency = IRRIGATION_EFFICIENCY.get(method, IRRIGATION_EFFICIENCY["unknown"])
    if method == "unknown":
        warnings.append("Irrigation method unknown; a typical 65% application efficiency is assumed.")

    # --- forecast balance (required)
    try:
        fc = external.forecast(farm["latitude"], farm["longitude"], period_days)
    except external.ExternalServiceError as e:
        return {"status": "unavailable", "message": f"Weather forecast is unavailable ({e.detail}). An irrigation "
                "amount cannot be calculated reliably without it.", "method_version": METHOD_VERSION,
                "missing_data": ["Weather forecast"], "warnings": warnings}
    daily = []
    for d in fc["days"][:period_days]:
        if d["et0_mm"] is None:
            continue
        etc = round(kc * d["et0_mm"], 2)
        peff = effective_rain(d["rain_mm"])
        daily.append({"date": d["date"], "et0_mm": d["et0_mm"], "kc": kc, "etc_mm": etc, "rain_mm": d["rain_mm"] or 0,
                      "effective_rain_mm": peff, "balance_mm": round(peff - etc, 2)})
    if len(daily) < max(3, period_days // 2):
        return {"status": "unavailable", "message": "The forecast did not include enough evapotranspiration data.",
                "method_version": METHOD_VERSION, "missing_data": ["Forecast ET0"], "warnings": warnings}
    etc_total = round(sum(d["etc_mm"] for d in daily), 1)
    peff_total = round(sum(d["effective_rain_mm"] for d in daily), 1)
    rain_total = round(sum(d["rain_mm"] for d in daily), 1)

    # --- soil water
    taw = raw = None
    depletion_now = 0.0
    texture = soil_texture
    if texture and texture in TAW_MM_PER_M:
        taw = round(TAW_MM_PER_M[texture] * crop["root_depth_m"], 1)
        raw = round(taw * crop["depletion_fraction"], 1)
    else:
        missing.append("Soil texture")
    if soil_moisture_percent is not None:
        if taw is None:
            taw = round(140 * crop["root_depth_m"], 1)
            raw = round(taw * crop["depletion_fraction"], 1)
            warnings.append("Soil texture unknown; loam water-holding capacity is assumed.")
        depletion_now = round((1 - soil_moisture_percent / 100) * taw, 1)
    else:
        missing.append("Current soil moisture")

    extra_now = max(0.0, depletion_now - (raw or 0)) if soil_moisture_percent is not None else 0.0
    net = round(max(0.0, etc_total - peff_total) + extra_now, 1)
    gross = round(net / efficiency, 1) if net > 0 else 0.0
    area = area_hectares or farm.get("area_hectares")
    deficit = round(etc_total - peff_total, 1)

    if net <= 0.5:
        action = "no_irrigation"
        headline = f"No irrigation needed in the next {len(daily)} days: expected effective rain ({peff_total} mm) covers crop use ({etc_total} mm)."
        schedule = []
    else:
        action = "irrigate"
        n_apps = 1
        if raw:
            n_apps = max(1, min(len(daily), round(net / max(raw * 0.8, 1))))
        else:
            n_apps = 2 if net > 15 else 1
        each = round(gross / n_apps, 1)
        step = max(1, len(daily) // n_apps)
        schedule = [{"date": daily[min(i * step, len(daily) - 1)]["date"], "gross_mm": each,
                     "litres_per_hectare": round(each * 10000)} for i in range(n_apps)]
        headline = (f"Apply about {gross} mm of water over the next {len(daily)} days"
                    f" ({n_apps} application{'s' if n_apps > 1 else ''}).")
        if extra_now > 0:
            headline = "Irrigate soon: the soil is already drier than the crop's comfortable range. " + headline

    # --- recent observed context (optional)
    recent = None
    try:
        obs = external.recent_observed(farm["latitude"], farm["longitude"], 7)
        rows = []
        for d in obs["days"]:
            e0, mth = daily_et0(d, farm["latitude"], obs.get("elevation_m"))
            if e0 is not None:
                rows.append((e0, d["rain_mm"] or 0, mth))
        if rows:
            recent = {"days": len(rows), "et0_mm": round(sum(r[0] for r in rows), 1),
                      "etc_mm": round(kc * sum(r[0] for r in rows), 1), "rain_mm": round(sum(r[1] for r in rows), 1),
                      "et0_method": rows[0][2], "source": obs["source"], "latest_date": obs.get("latest_date"),
                      "data_type": "observed"}
    except external.ExternalServiceError as e:
        warnings.append(f"Recent observations unavailable ({e.detail}).")

    water_score = round(max(0.0, min(100.0, 100 * (1 - max(0.0, deficit) / etc_total))) if etc_total else 100.0, 1)
    factors = [
        f"Crop stage: {stage} (Kc = {kc}); the crop uses about {etc_total} mm over {len(daily)} days.",
        f"Forecast rain: {rain_total} mm, of which about {peff_total} mm is expected to be useful to the crop.",
    ]
    if soil_moisture_percent is not None:
        factors.append(f"Current soil moisture {soil_moisture_percent:.0f}% of capacity "
                       f"(depletion {depletion_now} mm; comfortable limit {raw} mm).")
    factors.append(f"Application efficiency {round(efficiency * 100)}% ({method}).")

    return {
        "status": "ok",
        "action": action,
        "headline": headline,
        "crop": crop_key,
        "growth_stage": stage,
        "days_after_planting": dap,
        "kc": kc,
        "period": {"start": daily[0]["date"], "end": daily[-1]["date"], "days": len(daily)},
        "etc_mm": etc_total,
        "rain_mm": rain_total,
        "effective_rain_mm": peff_total,
        "water_deficit_mm": deficit,
        "net_irrigation_mm": net,
        "gross_irrigation_mm": gross,
        "efficiency": efficiency,
        "irrigation_method": method,
        "litres_per_hectare": round(gross * 10000),
        "total_litres": round(gross * 10000 * area) if area else None,
        "area_hectares": area,
        "unit_note": "Millimetres of water over the period shown. 1 mm on 1 hectare = 10,000 litres.",
        "soil_water": {"texture": texture, "total_available_mm": taw, "readily_available_mm": raw,
                       "current_depletion_mm": depletion_now if soil_moisture_percent is not None else None},
        "schedule": schedule,
        "daily": daily,
        "recent_observed": recent,
        "water_score": water_score,
        "factors": factors,
        "data_sources": [{"source": fc["source"], "retrieved_at": fc["retrieved_at"], "data_type": "forecast"}]
        + ([{"source": recent["source"], "retrieved_at": datetime.now(UTC).isoformat(), "data_type": "observed"}] if recent else []),
        "warnings": warnings,
        "missing_data": missing,
        "method_version": METHOD_VERSION,
        "limitations": ["Forecast rainfall is uncertain; check again before irrigating.",
                        "Kc values are FAO-56 standard values; local varieties may differ.",
                        "Effective rainfall uses a simplified rule and ignores runoff on slopes."],
    }
