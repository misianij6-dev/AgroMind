"""Reference evapotranspiration (ET0), FAO Irrigation and Drainage Paper 56 (Allen et al., 1998).

Units: temperatures in deg C, solar radiation MJ m-2 day-1, wind m s-1 at 2 m, elevation m, result mm day-1.
"""

import math
from datetime import date

SIGMA = 4.903e-9  # Stefan-Boltzmann, MJ K-4 m-2 day-1


def sat_vp(t: float) -> float:
    """Saturation vapour pressure e°(T), kPa (Eq. 11)."""
    return 0.6108 * math.exp(17.27 * t / (t + 237.3))


def extraterrestrial_radiation(lat_deg: float, day: date) -> float:
    """Ra, MJ m-2 day-1 (Eqs. 21-25)."""
    j = day.timetuple().tm_yday
    phi = math.radians(lat_deg)
    dr = 1 + 0.033 * math.cos(2 * math.pi * j / 365)
    delta = 0.409 * math.sin(2 * math.pi * j / 365 - 1.39)
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(delta))))
    return (24 * 60 / math.pi) * 0.0820 * dr * (
        ws * math.sin(phi) * math.sin(delta) + math.cos(phi) * math.cos(delta) * math.sin(ws)
    )


def penman_monteith(
    t_max: float, t_min: float, rh_mean: float, wind_2m: float, solar: float, lat_deg: float,
    elevation_m: float, day: date,
) -> float:
    """FAO-56 Penman-Monteith daily ET0 (Eq. 6), mm/day."""
    t = (t_max + t_min) / 2
    p = 101.3 * ((293 - 0.0065 * elevation_m) / 293) ** 5.26
    gamma = 0.000665 * p
    es = (sat_vp(t_max) + sat_vp(t_min)) / 2
    ea = max(0.0, min(es, rh_mean / 100 * es))
    delta = 4098 * sat_vp(t) / (t + 237.3) ** 2
    ra = extraterrestrial_radiation(lat_deg, day)
    rso = (0.75 + 2e-5 * elevation_m) * ra
    rns = 0.77 * solar
    ratio = min(1.0, solar / rso) if rso > 0 else 0.5
    rnl = SIGMA * (((t_max + 273.16) ** 4 + (t_min + 273.16) ** 4) / 2) * (0.34 - 0.14 * math.sqrt(ea)) * (
        1.35 * ratio - 0.35
    )
    rn = rns - rnl
    et0 = (0.408 * delta * rn + gamma * (900 / (t + 273)) * wind_2m * (es - ea)) / (delta + gamma * (1 + 0.34 * wind_2m))
    return max(0.0, round(et0, 2))


def hargreaves(t_max: float, t_min: float, lat_deg: float, day: date) -> float:
    """Hargreaves ET0 (FAO-56 Eq. 52) used when humidity, wind or radiation are missing."""
    ra = extraterrestrial_radiation(lat_deg, day)
    t = (t_max + t_min) / 2
    return max(0.0, round(0.0023 * (t + 17.8) * math.sqrt(max(0.0, t_max - t_min)) * 0.408 * ra, 2))


def daily_et0(row: dict, lat: float, elevation_m: float | None) -> tuple[float | None, str]:
    """Compute ET0 for a NASA POWER day row. Returns (value, method)."""
    d = date.fromisoformat(row["date"])
    tx, tn = row.get("t_max_c"), row.get("t_min_c")
    if tx is None or tn is None:
        return None, "missing"
    if None not in (row.get("rh_percent"), row.get("wind_2m_ms"), row.get("solar_mj_m2")):
        return penman_monteith(tx, tn, row["rh_percent"], row["wind_2m_ms"], row["solar_mj_m2"], lat, elevation_m or 0.0, d), "FAO-56 Penman-Monteith"
    return hargreaves(tx, tn, lat, d), "Hargreaves (FAO-56 Eq. 52)"


def effective_rain(rain_mm: float | None) -> float:
    """Simplified daily effective rainfall: rain below 5 mm is assumed lost to interception and
    evaporation; 80 % of the remainder is assumed to enter the root zone. Documented assumption."""
    if not rain_mm or rain_mm < 5:
        return 0.0
    return round(0.8 * rain_mm, 1)
