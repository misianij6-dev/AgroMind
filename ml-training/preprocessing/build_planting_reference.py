"""Build the county planting-calendar reference used to evaluate the planting module (notebook 02).

    python ml-training/preprocessing/build_planting_reference.py   # writes ml-training/datasets/kenya_planting_reference.csv

Source: FAO Crop Calendar (https://cropcalendar.apps.fao.org), Kenya, by agro-ecological zone (Jaetzold AEZ scheme).
Each zone lists the districts it covers; we map those names to the 47 counties and take, per county and crop, the union
of sowing months over every zone that touches the county. A county spanning several zones therefore gets a wider
window. That is permissive, but it is the most precise reference available without the AEZ map itself.

County centroids come from the HarvestStat boundary file (see build_yield_dataset.py), so evaluation sites match the
yield dataset.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_yield_dataset import BOUNDARY_FILE, RAW, cached, county_centroids, download, get  # noqa: E402

OUT = RAW.parent / "kenya_planting_reference.csv"
API = "https://api-cropcalendar.apps.fao.org/api/v1/countries/KE"
CROPS = {"maize": "0113", "beans": "0027", "potatoes": "0283", "tomatoes": "0356"}
CENTRAL = ["Kiambu", "Murang'a", "Nyeri", "Kirinyaga", "Nyandarua"]
# old district / area spellings used in the FAO zone descriptions -> county
ALIASES = {"tnzoia": "Trans Nzoia", "transnzoia": "Trans Nzoia", "wpokot": "West Pokot", "westpokot": "West Pokot",
           "keiyo": "Elgeyo-Marakwet", "marakwet": "Elgeyo-Marakwet", "muranga": "Murang'a", "mtelgon": "Bungoma",
           "uasingishu": "Uasin Gishu", "taitataveta": "Taita Taveta", "tanariver": "Tana River", "homabay": "Homa Bay",
           "tharaka": "Tharaka Nithi", "nithi": "Tharaka Nithi"}


def _key(s: str) -> str:
    return re.sub(r"[^a-z]", "", s.lower())


def counties_in(text: str, names: list[str]) -> set[str]:
    k = _key(text)
    found = {n for n in names if _key(n) in k}
    found |= {c for a, c in ALIASES.items() if a in k}
    if "centralprovince" in k or re.search(r"centralprov(?!\.?\()", text.lower().replace(" ", "")):
        found |= set(CENTRAL)
    if "exceptkirinyaga" in k:
        found |= set(CENTRAL) - {"Kirinyaga"}
    return found


def months(session: dict) -> set[int]:
    a, b = int(session["early_sowing"]["month"]), int(session["later_sowing"]["month"])
    return {(a - 1 + i) % 12 + 1 for i in range((b - a) % 12 + 1)}


def main() -> None:
    centroids = {c["county"]: c for c in county_centroids(download(BOUNDARY_FILE)).values()}
    names = sorted(centroids)
    zones = {z["zone_id"]: z for z in cached("fao_aez_KE.json", lambda: json.loads(get(f"{API}/aez", {"language": "en"})))}
    zone_counties = {zid: counties_in(z["administratrative_units"], names) for zid, z in zones.items()}

    rows = []
    for crop, cid in CROPS.items():
        cal = cached(f"fao_calendar_KE_{cid}.json",
                     lambda cid=cid: json.loads(get(f"{API}/cropCalendar", {"crop": cid, "language": "en"})))
        per: dict[str, dict] = {}
        for entry in cal:
            zid = entry["aez"]["id"]
            sow = set().union(*(months(s) for s in entry["sessions"])) if entry["sessions"] else set()
            for county in zone_counties.get(zid, ()):
                d = per.setdefault(county, {"months": set(), "zones": set()})
                d["months"] |= sow
                d["zones"].add(zones[zid]["name"])
        for county, d in sorted(per.items()):
            c = centroids[county]
            rows.append({"county": county, "lat": c["lat"], "lon": c["lon"], "crop": crop,
                         "fao_crop_name": cal[0]["crop"]["name"] if cal else "",
                         "sowing_months": ";".join(str(m) for m in sorted(d["months"])),
                         "zones": "; ".join(sorted(d["zones"]))})
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} county x crop rows covering {len({r['county'] for r in rows})} counties to {OUT}")
    unmapped = [zones[z]["name"] for z, cs in zone_counties.items() if not cs]
    if unmapped:
        print("zones with no county matched:", unmapped)


if __name__ == "__main__":
    sys.exit(main())
