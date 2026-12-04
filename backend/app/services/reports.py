"""Farm analysis report (FR-066): JSON summary and a printable, self-contained HTML document."""

from datetime import UTC, datetime
from html import escape

from pymongo import DESCENDING
from pymongo.database import Database

from app.repositories.farms import latest_soil_record
from app.schemas.common import serialize

MODULE_NAMES = {"disease": "Crop disease", "planting": "Planting advisor", "yield": "Yield predictor",
                "irrigation": "Irrigation advisor", "suitability": "Soil & weather suitability", "soil": "Soil analysis",
                "decision": "Integrated analysis"}


def build(db: Database, farm: dict) -> dict:
    crops = list(db.farm_crops.find({"farm_id": farm["_id"], "active": True}))
    soil = latest_soil_record(db, farm["_id"])
    latest = {}
    for m in MODULE_NAMES:
        p = db.predictions.find_one({"farm_id": farm["_id"], "module": m}, sort=[("created_at", DESCENDING)])
        if p:
            latest[m] = {"summary": p["summary"], "crop_key": p.get("crop_key"), "created_at": p["created_at"],
                         "model_version": p.get("model_version"), "status": p.get("status")}
    decisions = list(db.predictions.find({"farm_id": farm["_id"], "module": "decision"},
                                         sort=[("created_at", DESCENDING)]).limit(5))
    return {
        "farm": serialize(farm),
        "crops": [serialize(c) for c in crops],
        "latest_soil": serialize(soil),
        "latest_by_module": latest,
        "recent_decisions": [{"crop_key": d.get("crop_key"), "summary": d["summary"], "created_at": d["created_at"],
                              "explanation": d["result"].get("explanation", []),
                              "conflicts": d["result"].get("conflicts", []),
                              "components": d["result"].get("components", [])} for d in decisions],
        "generated_at": datetime.now(UTC),
        "disclaimer": "AgroMind provides decision support. It is not a substitute for professional agricultural "
                      "advice, laboratory soil analysis or field inspection.",
    }


def to_html(r: dict) -> str:
    f = r["farm"]
    e = lambda x: escape(str(x)) if x is not None else "-"  # noqa: E731
    rows = "".join(f"<tr><td>{e(MODULE_NAMES[m])}</td><td>{e(v['crop_key'])}</td><td>{e(v['summary'])}</td>"
                   f"<td>{e(v['created_at'].strftime('%Y-%m-%d'))}</td><td>{e(v['model_version'])}</td></tr>"
                   for m, v in r["latest_by_module"].items())
    crops = ", ".join(f"{c['crop_key']} ({c.get('growth_stage')})" for c in r["crops"]) or "None registered"
    soil = r["latest_soil"]
    soil_html = "<p>No soil record.</p>"
    if soil:
        items = [("pH", soil.get("ph")), ("Total N (g/kg)", soil.get("nitrogen_g_per_kg")),
                 ("Available P (mg/kg)", soil.get("phosphorus_mg_per_kg")), ("Exch. K (mg/kg)", soil.get("potassium_mg_per_kg")),
                 ("Organic C (g/kg)", soil.get("organic_carbon_g_per_kg")), ("Texture", soil.get("texture"))]
        soil_html = "<table><tr>" + "".join(f"<th>{e(k)}</th>" for k, _ in items) + "</tr><tr>" + \
            "".join(f"<td>{e(v)}</td>" for _, v in items) + "</tr></table>" + \
            f"<p class='muted'>Source: {e(soil.get('source_type'))}, recorded {e(str(soil.get('recorded_at'))[:10])}</p>"
    dec_html = ""
    for d in r["recent_decisions"][:3]:
        comps = "".join(f"<li>{e(c['label'])}: {e(c['score'])}</li>" for c in d["components"])
        expl = "".join(f"<li>{e(x)}</li>" for x in d["explanation"])
        conf = "".join(f"<li>{e(c['message'])}</li>" for c in d["conflicts"]) or "<li>None detected</li>"
        dec_html += (f"<section><h3>{e(d['crop_key'])} - {e(d['summary'])}</h3><p class='muted'>"
                     f"{e(d['created_at'].strftime('%Y-%m-%d %H:%M'))} UTC</p><h4>Components</h4><ul>{comps}</ul>"
                     f"<h4>Why</h4><ul>{expl}</ul><h4>Conflicts</h4><ul>{conf}</ul></section>")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>AgroMind report - {e(f['farm_name'])}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#1c2a20;line-height:1.5}}
h1{{color:#2f5d3a}}table{{border-collapse:collapse;width:100%;margin:.5rem 0}}td,th{{border:1px solid #cfd8cf;padding:.4rem;text-align:left;font-size:.9rem}}
th{{background:#eef3ec}}.muted{{color:#5b6b5e;font-size:.85rem}}section{{border-top:1px solid #dde5dc;margin-top:1rem}}
.note{{background:#fbf6e6;border-left:4px solid #c99a2e;padding:.6rem .9rem;font-size:.9rem}}@media print{{body{{margin:0}}}}</style></head>
<body><h1>AgroMind farm report</h1><p class="muted">Generated {e(r['generated_at'].strftime('%Y-%m-%d %H:%M'))} UTC</p>
<h2>{e(f['farm_name'])}</h2><table><tr><th>Location (WGS84)</th><th>Area</th><th>County</th><th>Irrigation</th></tr>
<tr><td>{e(f['latitude'])}, {e(f['longitude'])}</td><td>{e(f['area_hectares'])} ha</td><td>{e(f.get('county'))}</td><td>{e(f.get('irrigation_method'))}</td></tr></table>
<p><strong>Active crops:</strong> {e(crops)}</p><h2>Latest soil record</h2>{soil_html}
<h2>Latest results by module</h2><table><tr><th>Module</th><th>Crop</th><th>Result</th><th>Date</th><th>Model / method</th></tr>{rows or '<tr><td colspan=5>No analyses yet.</td></tr>'}</table>
<h2>Integrated analyses</h2>{dec_html or '<p>No integrated analyses yet.</p>'}
<p class="note">{e(r['disclaimer'])}</p></body></html>"""
