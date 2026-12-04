"""Prediction history (FR-023, FR-039, FR-063, FR-064, FR-069).

All module outputs are stored in one `predictions` collection with a `module` field, which makes filtering by
farm, crop, module and date straightforward. Each record keeps the model/algorithm version and the inputs.
"""

from datetime import UTC, datetime

from pymongo.database import Database

SUMMARY_KEYS = {
    "disease": lambda r: f"{r.get('display_name', r.get('status'))} ({round((r.get('confidence') or 0) * 100)}% confidence)"
    if r.get("status") == "ok" else r.get("message", r.get("status")),
    "planting": lambda r: f"Plant in {r['recommended']['start_month_name']} ({r['recommended']['suitability']})"
    if r.get("status") == "ok" else r.get("message", r.get("status")),
    "yield": lambda r: f"{r['yield_t_per_ha']} t/ha (range {r['range_t_per_ha'][0]}-{r['range_t_per_ha'][1]})"
    if r.get("status") == "ok" else r.get("message", r.get("status")),
    "irrigation": lambda r: r.get("headline") or r.get("message", r.get("status")),
    "suitability": lambda r: f"{r['class']['label']} ({r['score']:.0f}/100)"
    if r.get("status") == "ok" else r.get("message", r.get("status")),
    "soil": lambda r: f"{len(r.get('properties', []))} properties analysed",
    "decision": lambda r: f"{r['recommendation']['label']} ({r['overall_score']:.0f}/100)"
    if r.get("overall_score") is not None else r["recommendation"]["label"],
}


def record(db: Database, user: dict, module: str, result: dict, inputs: dict, farm: dict | None = None,
           crop_key: str | None = None) -> str:
    now = datetime.now(UTC)
    doc = {
        "user_id": user["_id"],
        "farm_id": farm["_id"] if farm else None,
        "farm_name": farm.get("farm_name") if farm else None,
        "crop_key": crop_key,
        "module": module,
        "status": result.get("status", "ok"),
        "summary": SUMMARY_KEYS.get(module, lambda r: "")(result),
        "model_version": result.get("method_version") or result.get("algorithm_version"),
        "inputs": inputs,
        "result": result,
        "created_at": now,
    }
    res = db.predictions.insert_one(doc)
    if module == "decision":
        db.decision_reports.insert_one({
            "prediction_id": res.inserted_id, "user_id": user["_id"], "farm_id": farm["_id"] if farm else None,
            "crop_key": crop_key, "overall_score": result.get("overall_score"),
            "recommendation": result.get("recommendation", {}).get("label"),
            "algorithm_version": result.get("algorithm_version"), "versions": result.get("versions"), "created_at": now,
        })
    return str(res.inserted_id)
