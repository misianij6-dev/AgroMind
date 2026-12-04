"""External agricultural data sources with caching and graceful failure (NFR-005, NFR-007, FR-051).

* NASA POWER (https://power.larc.nasa.gov/) - historical daily and monthly meteorology. Public data,
  free to use with attribution.
* Open-Meteo (https://open-meteo.com/) - 16-day forecast incl. FAO-56 reference ET0. CC BY 4.0.
* ISRIC SoilGrids v2.0 (https://www.isric.org/explore/soilgrids) - 250 m modelled soil properties. CC BY 4.0.

All functions return dicts carrying ``source``, ``retrieved_at`` and ``data_type`` (observed / forecast /
external_estimate). Failures raise ExternalServiceError; callers must report missing data rather than invent it.
"""

from __future__ import annotations

import calendar
import logging
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from app.core.config import get_settings
from app.database.mongo import get_db

log = logging.getLogger(__name__)

NASA_DAILY = "https://power.larc.nasa.gov/api/temporal/daily/point"
NASA_MONTHLY = "https://power.larc.nasa.gov/api/temporal/monthly/point"
OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
SOILGRIDS = "https://rest.isric.org/soilgrids/v2.0/properties/query"

NASA_FILL = -999.0


class ExternalServiceError(Exception):
    def __init__(self, source: str, detail: str):
        super().__init__(f"{source}: {detail}")
        self.source = source
        self.detail = detail


def _round_coord(x: float) -> float:
    return round(x, 3)  # ~110 m; enough for 0.5 degree NASA grid and 250 m SoilGrids


_memory: dict[str, tuple[datetime, dict]] = {}
_MEMORY_MAX = 512


def _cached(key: str, ttl: timedelta, fetch) -> dict:
    """Two-level cache: in-process (avoids database round trips within a burst of module calls) and MongoDB
    (shared across workers and restarts). Returns a shallow copy so callers cannot corrupt the cache."""
    now = datetime.now(UTC)
    mem = _memory.get(key)
    if mem and mem[0] > now:
        return {**mem[1], "cache": "hit"}
    db = get_db()
    hit = db.external_cache.find_one({"key": key})
    if hit and hit["expires_at"].replace(tzinfo=hit["expires_at"].tzinfo or UTC) > now:
        data = hit["data"]
        expires = hit["expires_at"].replace(tzinfo=hit["expires_at"].tzinfo or UTC)
    else:
        data = fetch()
        expires = now + ttl
        db.external_cache.update_one(
            {"key": key}, {"$set": {"key": key, "data": data, "expires_at": expires, "stored_at": now}}, upsert=True
        )
    data.pop("_id", None)
    if len(_memory) >= _MEMORY_MAX:
        _memory.clear()
    _memory[key] = (expires, data)
    return {**data, "cache": "hit" if hit else "miss"}


def _get(url: str, params: Any, source: str) -> dict:
    s = get_settings()
    if not s.use_external_services:
        raise ExternalServiceError(source, "External services are disabled in this environment")
    try:
        with httpx.Client(timeout=s.http_timeout_seconds) as c:
            r = c.get(url, params=params)
        r.raise_for_status()
        return r.json()
    except httpx.TimeoutException:
        _record_event(source, "timeout")
        raise ExternalServiceError(source, "The data service did not respond in time") from None
    except httpx.HTTPStatusError as e:
        _record_event(source, f"http {e.response.status_code}")
        raise ExternalServiceError(source, f"The data service returned an error ({e.response.status_code})") from None
    except (httpx.HTTPError, ValueError) as e:
        _record_event(source, type(e).__name__)
        raise ExternalServiceError(source, "The data service could not be reached") from None


def _record_event(source: str, detail: str) -> None:
    try:
        get_db().service_events.insert_one(
            {"kind": "external_error", "source": source, "detail": detail, "created_at": datetime.now(UTC)}
        )
    except Exception:  # pragma: no cover - logging must never break requests
        log.warning("could not record service event")


# ---------------------------------------------------------------- NASA POWER daily (observed history)

def nasa_daily(lat: float, lon: float, start: date, end: date) -> dict:
    lat, lon = _round_coord(lat), _round_coord(lon)
    key = f"nasa_daily:{lat}:{lon}:{start:%Y%m%d}:{end:%Y%m%d}"

    def fetch() -> dict:
        j = _get(
            NASA_DAILY,
            {
                "parameters": "T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M,WS2M,ALLSKY_SFC_SW_DWN",
                "community": "AG", "latitude": lat, "longitude": lon,
                "start": f"{start:%Y%m%d}", "end": f"{end:%Y%m%d}", "format": "JSON",
            },
            "NASA POWER",
        )
        p = j["properties"]["parameter"]
        elevation = j.get("geometry", {}).get("coordinates", [None, None, None])[2]
        days = []
        for d in sorted(p["T2M_MAX"].keys()):
            def v(name: str) -> float | None:
                x = p.get(name, {}).get(d)
                return None if x is None or x <= NASA_FILL else float(x)

            days.append({
                "date": f"{d[:4]}-{d[4:6]}-{d[6:]}",
                "t_mean_c": v("T2M"), "t_max_c": v("T2M_MAX"), "t_min_c": v("T2M_MIN"),
                "rain_mm": v("PRECTOTCORR"), "rh_percent": v("RH2M"), "wind_2m_ms": v("WS2M"),
                "solar_mj_m2": v("ALLSKY_SFC_SW_DWN"),
            })
        return {
            "source": "NASA POWER (Daily, AG community)", "source_url": "https://power.larc.nasa.gov/",
            "data_type": "observed", "retrieved_at": datetime.now(UTC).isoformat(),
            "latitude": lat, "longitude": lon, "elevation_m": elevation, "days": days,
        }

    return _cached(key, timedelta(hours=12), fetch)


def recent_observed(lat: float, lon: float, days: int = 30) -> dict:
    """Most recent `days` of observations. NASA POWER typically lags real time by a few days."""
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=days + 7)
    data = nasa_daily(lat, lon, start, end)
    valid = [d for d in data["days"] if d["t_max_c"] is not None and d["rain_mm"] is not None]
    data = dict(data)
    data["days"] = valid[-days:]
    if valid:
        last = date.fromisoformat(valid[-1]["date"])
        data["latest_date"] = last.isoformat()
        data["lag_days"] = (date.today() - last).days
    return data


# ---------------------------------------------------------------- NASA POWER monthly (multi-year climate)

def nasa_monthly(lat: float, lon: float, years: int = 10) -> dict:
    lat, lon = _round_coord(lat), _round_coord(lon)
    end_year = date.today().year - 1
    start_year = end_year - years + 1
    key = f"nasa_monthly:{lat}:{lon}:{start_year}:{end_year}"

    def fetch() -> dict:
        j = _get(
            NASA_MONTHLY,
            {"parameters": "PRECTOTCORR,T2M", "community": "AG", "latitude": lat, "longitude": lon,
             "start": str(start_year), "end": str(end_year), "format": "JSON"},
            "NASA POWER",
        )
        p = j["properties"]["parameter"]
        records = []
        for k, rain_per_day in p["PRECTOTCORR"].items():
            y, m = int(k[:4]), int(k[4:])
            if m == 13:  # annual aggregate
                continue
            t = p["T2M"].get(k)
            if rain_per_day is None or rain_per_day <= NASA_FILL or t is None or t <= NASA_FILL:
                continue
            records.append({
                "year": y, "month": m,
                "rain_mm": round(rain_per_day * calendar.monthrange(y, m)[1], 1),
                "t_mean_c": round(float(t), 2),
            })
        return {
            "source": "NASA POWER (Monthly, AG community)", "source_url": "https://power.larc.nasa.gov/",
            "data_type": "observed", "retrieved_at": datetime.now(UTC).isoformat(),
            "start_year": start_year, "end_year": end_year, "latitude": lat, "longitude": lon,
            "records": sorted(records, key=lambda r: (r["year"], r["month"])),
        }

    return _cached(key, timedelta(days=30), fetch)


def monthly_climatology(monthly: dict) -> list[dict]:
    out = []
    for m in range(1, 13):
        rows = [r for r in monthly["records"] if r["month"] == m]
        if rows:
            out.append({
                "month": m,
                "rain_mm": round(sum(r["rain_mm"] for r in rows) / len(rows), 1),
                "t_mean_c": round(sum(r["t_mean_c"] for r in rows) / len(rows), 1),
                "years": len(rows),
            })
    return out


# ---------------------------------------------------------------- Open-Meteo forecast

def forecast(lat: float, lon: float, days: int = 7) -> dict:
    lat, lon = _round_coord(lat), _round_coord(lon)
    key = f"openmeteo:{lat}:{lon}:{days}:{date.today()}"

    def fetch() -> dict:
        j = _get(
            OPEN_METEO,
            {"latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": days,
             "daily": "precipitation_sum,precipitation_probability_max,temperature_2m_max,temperature_2m_min,"
                      "et0_fao_evapotranspiration,relative_humidity_2m_mean"},
            "Open-Meteo",
        )
        d = j["daily"]
        rows = []
        for i, day in enumerate(d["time"]):
            def v(name: str):
                arr = d.get(name) or []
                return arr[i] if i < len(arr) else None

            rows.append({
                "date": day, "rain_mm": v("precipitation_sum"), "rain_probability": v("precipitation_probability_max"),
                "t_max_c": v("temperature_2m_max"), "t_min_c": v("temperature_2m_min"),
                "et0_mm": v("et0_fao_evapotranspiration"), "rh_percent": v("relative_humidity_2m_mean"),
            })
        return {
            "source": "Open-Meteo forecast API", "source_url": "https://open-meteo.com/", "licence": "CC BY 4.0",
            "data_type": "forecast", "retrieved_at": datetime.now(UTC).isoformat(), "days": rows,
        }

    return _cached(key, timedelta(hours=3), fetch)


# ---------------------------------------------------------------- SoilGrids

_SG_PROPS = {
    # property: (output field, divide-by to reach target unit)
    "phh2o": ("ph", 10.0),                      # pH*10 -> pH
    "nitrogen": ("nitrogen_g_per_kg", 100.0),   # cg/kg -> g/kg
    "soc": ("organic_carbon_g_per_kg", 10.0),   # dg/kg -> g/kg
    "clay": ("clay_percent", 10.0),             # g/kg -> %
    "sand": ("sand_percent", 10.0),             # g/kg -> %
}
_SG_DEPTHS = {"0-5cm": 5, "5-15cm": 10, "15-30cm": 15}  # thickness weights for 0-30 cm average


def soilgrids(lat: float, lon: float) -> dict:
    lat, lon = _round_coord(lat), _round_coord(lon)
    key = f"soilgrids:{lat}:{lon}"

    def fetch() -> dict:
        params: list[tuple[str, Any]] = [("lon", lon), ("lat", lat), ("value", "mean")]
        params += [("property", p) for p in _SG_PROPS] + [("depth", d) for d in _SG_DEPTHS]
        j = _get(SOILGRIDS, params, "ISRIC SoilGrids")
        values: dict[str, float] = {}
        for layer in j.get("properties", {}).get("layers", []):
            name = layer.get("name")
            if name not in _SG_PROPS:
                continue
            field, div = _SG_PROPS[name]
            num = den = 0.0
            for depth in layer.get("depths", []):
                w = _SG_DEPTHS.get(depth.get("label"))
                mean = (depth.get("values") or {}).get("mean")
                if w and mean is not None:
                    num += w * mean / div
                    den += w
            if den:
                values[field] = round(num / den, 2)
        if not values:
            raise ExternalServiceError("ISRIC SoilGrids", "No soil estimates are available for this location")
        return {
            "source": "ISRIC SoilGrids v2.0 (0-30 cm weighted mean)", "source_url": "https://soilgrids.org/",
            "licence": "CC BY 4.0", "data_type": "external_estimate",
            "retrieved_at": datetime.now(UTC).isoformat(), "values": values,
            "note": "Modelled 250 m estimates; not equivalent to laboratory measurements of your field.",
        }

    s = get_settings()
    old_timeout = s.http_timeout_seconds
    try:
        s.http_timeout_seconds = max(old_timeout, 45.0)  # SoilGrids is slow
        return _cached(key, timedelta(days=90), fetch)
    finally:
        s.http_timeout_seconds = old_timeout
