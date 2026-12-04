"""Build the Kenya county yield training set for notebook 03 (standard library only; runs locally or in Colab).

    python ml-training/preprocessing/build_yield_dataset.py            # writes ml-training/datasets/kenya_county_yields.csv

Sources (all open):
* Yields: HarvestStat Africa v1.2 (Lee et al. 2025, Scientific Data, doi:10.1038/s41597-025-05001-z), harmonised from
  FEWS NET / Kenya Ministry of Agriculture county statistics. Rows with a quality-control flag are dropped.
* Weather: NASA POWER monthly PRECTOTCORR and T2M at each county's centroid, 1981 onwards.
* Soil: ISRIC SoilGrids v2.0, 0-30 cm thickness-weighted means at the centroid (same as the backend).

Feature names and units match what backend/app/services/yield_service.py passes to a deployed model:
`crop`, `rainfall` (mm over the crop's season), `temperature` (season mean °C), `ph`, `nitrogen_g_per_kg`,
`organic_carbon_g_per_kg`. Seasons: Long rains start in March, Short rains in October; "Annual" county totals use
the long-rains window, the main season in most counties. The season length is the crop's season_days.

Limitations: county averages, not farm yields; one centroid stands for a whole county; management (fertiliser,
seed) is not recorded per county-year, so a model trained here estimates the typical yield for local conditions.
"""
from __future__ import annotations

import calendar
import csv
import json
import sqlite3
import struct
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "datasets" / "raw"
OUT = ROOT / "datasets" / "kenya_county_yields.csv"
HVSTAT = "https://raw.githubusercontent.com/HarvestStat/HarvestStat-Africa/main/public/"
DATA_FILE, BOUNDARY_FILE = "hvstat_africa_data_wQCflags_v1.2.csv", "hvstat_africa_boundary_v1.2.gpkg"
POWER = "https://power.larc.nasa.gov/api/temporal/monthly/point"
SOILGRIDS = "https://rest.isric.org/soilgrids/v2.0/properties/query"
FIRST_YEAR, LAST_YEAR = 1981, 2024

# HarvestStat product -> AgroMind crop key, and season length in months: ceil(season_days / 30.4), as in
# backend/app/services/planting.py, so training rainfall covers the same window the app uses at inference.
CROPS = {"Maize": ("maize", 5), "Beans (mixed)": ("beans", 4), "Potato": ("potatoes", 5), "Tomato": ("tomatoes", 5)}
SEASON_START = {"Long": 3, "Annual": 3, "Short": 10}
SG_PROPS = {"phh2o": ("ph", 10.0), "nitrogen": ("nitrogen_g_per_kg", 100.0), "soc": ("organic_carbon_g_per_kg", 10.0),
            "clay": ("clay_percent", 10.0), "sand": ("sand_percent", 10.0)}
SG_DEPTHS = {"0-5cm": 5, "5-15cm": 10, "15-30cm": 15}
UA = {"User-Agent": "AgroMind-research-dataset-builder/1.0"}


def get(url: str, params: list | dict | None = None, timeout: int = 120) -> bytes:
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - network: retry with backoff
            if attempt == 4:
                raise
            wait = 15 * (attempt + 1)
            print(f"  retry in {wait}s ({e})", flush=True)
            time.sleep(wait)
    raise RuntimeError("unreachable")


def download(name: str) -> Path:
    p = RAW / name
    if not p.exists():
        print("downloading", name, flush=True)
        p.write_bytes(get(HVSTAT + name))
    return p


# ---------- county centroids from the GeoPackage (WKB multipolygons, EPSG:4326)
def _rings(wkb: bytes, off: int = 0):
    order = "<" if wkb[off] == 1 else ">"
    gtype = struct.unpack_from(order + "I", wkb, off + 1)[0] % 1000
    off += 5
    if gtype == 3:  # polygon
        nrings = struct.unpack_from(order + "I", wkb, off)[0]
        off += 4
        rings = []
        for _ in range(nrings):
            n = struct.unpack_from(order + "I", wkb, off)[0]
            off += 4
            rings.append(struct.unpack_from(order + "d" * 2 * n, wkb, off))
            off += 16 * n
        return [rings], off
    if gtype == 6:  # multipolygon
        n = struct.unpack_from(order + "I", wkb, off)[0]
        off += 4
        polys = []
        for _ in range(n):
            p, off = _rings(wkb, off)
            polys += p
        return polys, off
    raise ValueError(f"unsupported geometry type {gtype}")


def _centroid(polys) -> tuple[float, float]:
    """Area-weighted centroid of the outer rings (lat, lon)."""
    a_sum = cx = cy = 0.0
    for rings in polys:
        xy = rings[0]
        pts = list(zip(xy[0::2], xy[1::2]))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            cross = x0 * y1 - x1 * y0
            a_sum += cross
            cx += (x0 + x1) * cross
            cy += (y0 + y1) * cross
    return round(cy / (3 * a_sum), 4), round(cx / (3 * a_sum), 4)


def county_centroids(gpkg: Path) -> dict[str, dict]:
    con = sqlite3.connect(gpkg)
    table = con.execute("select table_name from gpkg_contents where data_type='features'").fetchone()[0]
    out = {}
    for fnid, admin1, blob in con.execute(f"select fnid, admin_1, geom from '{table}' where fnid like 'KE2013A1%'"):
        flags = blob[3]
        env = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(flags >> 1) & 7]
        polys, _ = _rings(blob, 8 + env)
        lat, lon = _centroid(polys)
        out[fnid] = {"county": admin1, "lat": lat, "lon": lon}
    return out


# ---------- weather and soil per centroid (cached as JSON)
def cached(name: str, fetch):
    p = RAW / "cache" / name
    if p.exists():
        return json.loads(p.read_text())
    data = fetch()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data))
    return data


def monthly_weather(lat: float, lon: float) -> dict[tuple[int, int], tuple[float, float]]:
    def fetch():
        j = json.loads(get(POWER, {"parameters": "PRECTOTCORR,T2M", "community": "AG", "latitude": lat, "longitude": lon,
                                   "start": FIRST_YEAR, "end": LAST_YEAR, "format": "JSON"}))
        return j["properties"]["parameter"]
    p = cached(f"power_{lat}_{lon}.json", fetch)
    out = {}
    for k, rain in p["PRECTOTCORR"].items():
        y, m = int(k[:4]), int(k[4:])
        t = p["T2M"].get(k)
        if m == 13 or rain is None or rain < -900 or t is None or t < -900:
            continue
        out[(y, m)] = (rain * calendar.monthrange(y, m)[1], t)   # mm/day -> mm/month
    return out


def soil(lat: float, lon: float) -> dict[str, float]:
    def fetch():
        params = [("lon", lon), ("lat", lat), ("value", "mean")] + [("property", p) for p in SG_PROPS] + \
                 [("depth", d) for d in SG_DEPTHS]
        time.sleep(13)   # SoilGrids allows about 5 requests per minute
        return json.loads(get(SOILGRIDS, params, timeout=180))
    j = cached(f"soilgrids_{lat}_{lon}.json", fetch)
    values = {}
    for layer in j.get("properties", {}).get("layers", []):
        field, div = SG_PROPS.get(layer.get("name"), (None, 1))
        num = den = 0.0
        for d in layer.get("depths", []):
            w, mean = SG_DEPTHS.get(d.get("label")), (d.get("values") or {}).get("mean")
            if field and w and mean is not None:
                num, den = num + w * mean / div, den + w
        if den:
            values[field] = round(num / den, 2)
    return values


def season_weather(weather, year: int, start: int, months: int) -> tuple[float, float] | None:
    vals = []
    for i in range(months):
        m = start + i
        y = year + (m - 1) // 12
        m = (m - 1) % 12 + 1
        if (y, m) not in weather:
            return None
        vals.append(weather[(y, m)])
    return round(sum(v[0] for v in vals), 1), round(sum(v[1] for v in vals) / len(vals), 2)


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    data, boundary = download(DATA_FILE), download(BOUNDARY_FILE)
    centroids = county_centroids(boundary)
    print(len(centroids), "counties", flush=True)

    rows = [r for r in csv.DictReader(data.open(encoding="utf-8"))
            if r["country"] == "Kenya" and r["product"] in CROPS and r["qc_flag"] == "0"
            and r["yield"] not in ("", "nan") and FIRST_YEAR <= int(r["planting_year"]) <= LAST_YEAR]
    print(len(rows), "Kenya yield records for the four crops", flush=True)

    env = {}
    for i, (fnid, c) in enumerate(sorted(centroids.items()), 1):
        print(f"[{i}/{len(centroids)}] {c['county']} ({c['lat']}, {c['lon']})", flush=True)
        env[fnid] = (monthly_weather(c["lat"], c["lon"]), soil(c["lat"], c["lon"]))

    fields = ["county", "fnid", "lat", "lon", "crop", "season", "planting_year", "yield_t_ha", "area_ha", "production_t",
              "rainfall", "temperature", "ph", "nitrogen_g_per_kg", "organic_carbon_g_per_kg", "clay_percent", "sand_percent"]
    out, skipped = [], 0
    for r in rows:
        crop, months = CROPS[r["product"]]
        c = centroids.get(r["fnid"])
        if not c:
            skipped += 1
            continue
        weather, soil_vals = env[r["fnid"]]
        sw = season_weather(weather, int(r["planting_year"]), SEASON_START[r["season_name"]], months)
        y = float(r["yield"])
        if sw is None or not (0 < y < 80):
            skipped += 1
            continue
        out.append({"county": c["county"], "fnid": r["fnid"], "lat": c["lat"], "lon": c["lon"], "crop": crop,
                    "season": r["season_name"].lower(), "planting_year": int(r["planting_year"]),
                    "yield_t_ha": round(y, 3), "area_ha": r["area"], "production_t": r["production"],
                    "rainfall": sw[0], "temperature": sw[1], **{k: soil_vals.get(k) for k in fields[12:]}})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(sorted(out, key=lambda r: (r["crop"], r["county"], r["planting_year"], r["season"])))
    print(f"wrote {len(out)} rows to {OUT} ({skipped} skipped: no centroid, weather gap or implausible yield)")


if __name__ == "__main__":
    sys.exit(main())
