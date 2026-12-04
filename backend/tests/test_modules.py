import hashlib
import io
import json
from datetime import date, timedelta

import numpy as np
from PIL import Image

from app.ml.model_manager import ModelManager


def _soil(client, auth, fid, **kw):
    body = {"ph": 6.2, "nitrogen_g_per_kg": 2.0, "phosphorus_mg_per_kg": 25, "potassium_mg_per_kg": 200,
            "organic_carbon_g_per_kg": 20, "texture": "loam", "source_type": "laboratory",
            "recorded_at": date.today().isoformat(), **kw}
    assert client.post(f"/api/v1/farms/{fid}/soil", headers=auth, json=body).status_code == 201


def test_planting_recommendation(client, auth, farm, external_ok):
    r = client.post("/api/v1/planting/recommend", headers=auth, json={"farm_id": farm["id"], "crop": "maize"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["status"] == "ok" and d["recommended"]["start_month"] in (3, 4, 10, 11)
    assert d["explanation"] if "explanation" in d else d["recommended"]["explanation"]
    assert d["crop_calendar_reference"] and d["method_version"]
    assert len(d["alternatives"]) >= 1
    assert d["prediction_id"]


def test_planting_external_failure_is_503(client, auth, farm, external_down):
    r = client.post("/api/v1/planting/recommend", headers=auth, json={"farm_id": farm["id"], "crop": "beans"})
    assert r.status_code == 503
    assert "unavailable" in r.json()["detail"]


def test_soil_analysis_provenance(client, auth, farm, external_ok):
    _soil(client, auth, farm["id"], nitrogen_g_per_kg=None, organic_carbon_g_per_kg=None)
    d = client.post("/api/v1/soil/analyse", headers=auth, json={"farm_id": farm["id"]}).json()
    by = {p["property"]: p for p in d["properties"]}
    assert by["ph"]["source_type"] == "laboratory"
    assert by["nitrogen_g_per_kg"]["source_type"] == "external_estimate"
    assert any("estimates" in w for w in d["warnings"])


def test_suitability_good_and_limited(client, auth, farm, external_ok):
    _soil(client, auth, farm["id"])
    good = client.post("/api/v1/suitability/evaluate", headers=auth, json={"farm_id": farm["id"], "crop": "maize"}).json()
    assert good["status"] == "ok" and good["score"] >= 60 and good["completeness"] == 1.0
    _soil(client, auth, farm["id"], ph=4.6)
    bad = client.post("/api/v1/suitability/evaluate", headers=auth, json={"farm_id": farm["id"], "crop": "maize"}).json()
    assert "Soil pH" in bad["limiting_factors"] and bad["score"] < good["score"]
    assert bad["score"] <= min(f["score"] for f in bad["factors"]) + 40


def test_suitability_without_any_data(client, auth, farm, external_down):
    d = client.post("/api/v1/suitability/evaluate", headers=auth, json={"farm_id": farm["id"], "crop": "maize"}).json()
    assert d["status"] == "insufficient_data"


def test_yield_baseline_labelled(client, auth, farm, external_ok):
    _soil(client, auth, farm["id"])
    lo = client.post("/api/v1/yield/predict", headers=auth, json={"farm_id": farm["id"], "crop": "maize", "fertiliser": "none"}).json()
    hi = client.post("/api/v1/yield/predict", headers=auth,
                     json={"farm_id": farm["id"], "crop": "maize", "fertiliser": "recommended", "improved_seed": True}).json()
    assert lo["status"] == "ok" and lo["unit"].startswith("tonnes per hectare")
    assert hi["yield_t_per_ha"] > lo["yield_t_per_ha"]
    assert lo["range_t_per_ha"][0] < lo["yield_t_per_ha"] < lo["range_t_per_ha"][1]
    assert lo["total_production_t"] == round(lo["yield_t_per_ha"] * 2.5, 2)
    assert lo["model"]["type"] == "rule_based_baseline"
    assert any("baseline" in w for w in lo["warnings"])


def test_irrigation(client, auth, farm, external_ok):
    pd = (date.today() - timedelta(days=75)).isoformat()
    d = client.post("/api/v1/irrigation/recommend", headers=auth,
                    json={"farm_id": farm["id"], "crop": "maize", "planting_date": pd, "soil_texture": "loam",
                          "soil_moisture_percent": 40, "irrigation_method": "drip"}).json()
    assert d["status"] == "ok" and d["growth_stage"] == "mid" and d["kc"] == 1.2
    assert d["etc_mm"] == round(1.2 * 4.5 * 7, 1)
    assert d["action"] == "irrigate" and d["gross_irrigation_mm"] > d["net_irrigation_mm"]
    assert d["litres_per_hectare"] == round(d["gross_irrigation_mm"] * 10000)
    assert "mm" in d["unit_note"]


def test_irrigation_missing_stage_warns(client, auth, farm, external_ok):
    d = client.post("/api/v1/irrigation/recommend", headers=auth, json={"farm_id": farm["id"], "crop": "beans"}).json()
    assert "Growth stage or planting date" in d["missing_data"]


def test_irrigation_forecast_down_is_503(client, auth, farm, external_down):
    r = client.post("/api/v1/irrigation/recommend", headers=auth, json={"farm_id": farm["id"], "crop": "beans", "growth_stage": "mid"})
    assert r.status_code == 503


def test_decision_engine_full(client, auth, farm, external_ok):
    _soil(client, auth, farm["id"])
    client.post(f"/api/v1/farms/{farm['id']}/crops", headers=auth,
                json={"crop_key": "maize", "planting_date": (date.today() - timedelta(days=40)).isoformat()})
    d = client.post("/api/v1/decision/analyse", headers=auth, json={"farm_id": farm["id"], "crop": "maize"}).json()
    assert d["status"] == "ok" and 0 <= d["overall_score"] <= 100
    assert {c["key"] for c in d["components"] if c["score"] is not None} == {"S", "W", "P", "Y", "R"}
    assert abs(sum(c["contribution"] for c in d["components"]) - d["overall_score"]) < 0.6
    assert set(d["module_results"]) >= {"suitability", "planting", "yield", "irrigation"}
    assert d["versions"]["decision"] == "iasds-v1" and d["explanation"]


def test_decision_missing_data_not_zeroed(client, auth, farm, external_down):
    d = client.post("/api/v1/decision/analyse", headers=auth, json={"farm_id": farm["id"], "crop": "maize"}).json()
    assert d["status"] == "insufficient_data" and d["overall_score"] is None
    assert all(c["status"] == "missing" for c in d["components"])


def test_decision_compare_crops(client, auth, farm, external_ok):
    _soil(client, auth, farm["id"])
    d = client.post("/api/v1/decision/analyse", headers=auth, json={"farm_id": farm["id"], "compare_all": True}).json()
    assert len(d["crops"]) == 4
    scores = [c["overall_score"] for c in d["crops"]]
    assert scores == sorted(scores, reverse=True)


def _jpeg(size=(256, 256), noise=True):
    arr = (np.random.default_rng(0).random((*size, 3)) * 255).astype("uint8") if noise else np.full((*size, 3), 120, "uint8")
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, "JPEG")
    return buf.getvalue()


def test_disease_rejects_bad_files(client, auth):
    r = client.post("/api/v1/disease/predict", headers=auth, files={"image": ("x.jpg", b"not an image", "image/jpeg")})
    assert r.status_code == 422
    r = client.post("/api/v1/disease/predict", headers=auth, files={"image": ("x.txt", b"hello", "text/plain")})
    assert r.status_code == 415
    r = client.post("/api/v1/disease/predict", headers=auth, files={"image": ("s.jpg", _jpeg((20, 20)), "image/jpeg")})
    assert r.status_code == 422


def test_disease_without_model_does_not_guess(client, auth):
    d = client.post("/api/v1/disease/predict", headers=auth, files={"image": ("leaf.jpg", _jpeg(), "image/jpeg")}).json()
    assert d["status"] == "model_unavailable" and "predicted_class" not in d


def test_model_manager_refuses_untrusted(tmp_path):
    folder = tmp_path / "yield"
    folder.mkdir(parents=True)
    (folder / "m.joblib").write_bytes(b"pretend model")
    digest = hashlib.sha256(b"pretend model").hexdigest()
    (folder / "metadata.json").write_text(json.dumps({"artifact": "m.joblib", "sha256": digest, "framework": "sklearn-joblib"}))
    mm = ModelManager(tmp_path)
    assert mm.status("yield")["available"] is False and "allowlist" in mm.status("yield")["reason"]
    (tmp_path / "trusted_models.json").write_text(json.dumps({"yield": [digest]}))
    assert mm.status("yield")["available"] is True
    (folder / "m.joblib").write_bytes(b"tampered")
    assert "checksum" in mm.status("yield")["reason"]
    (folder / "metadata.json").write_text(json.dumps({"artifact": "../evil.joblib", "sha256": digest}))
    assert mm.status("yield")["available"] is False


def test_history_filters_report_dashboard(client, auth, farm, external_ok):
    _soil(client, auth, farm["id"])
    client.post("/api/v1/planting/recommend", headers=auth, json={"farm_id": farm["id"], "crop": "maize"})
    client.post("/api/v1/yield/predict", headers=auth, json={"farm_id": farm["id"], "crop": "beans"})
    h = client.get("/api/v1/predictions/history", headers=auth).json()
    assert h["total"] == 2 and all(i["model_version"] for i in h["items"])
    assert client.get("/api/v1/predictions/history?module=yield", headers=auth).json()["total"] == 1
    assert client.get("/api/v1/predictions/history?crop=maize", headers=auth).json()["total"] == 1
    pid = h["items"][0]["id"]
    assert client.get(f"/api/v1/predictions/{pid}", headers=auth).json()["result"]
    rep = client.get(f"/api/v1/reports/{farm['id']}?format=html", headers=auth)
    assert rep.status_code == 200 and "AgroMind farm report" in rep.text and "attachment" in rep.headers["content-disposition"]
    dash = client.get("/api/v1/dashboard", headers=auth).json()
    assert dash["farm_count"] == 1 and len(dash["recent_predictions"]) == 2


def test_other_user_cannot_read_prediction(client, auth, farm, external_ok):
    from tests.conftest import register
    client.post("/api/v1/planting/recommend", headers=auth, json={"farm_id": farm["id"], "crop": "maize"})
    pid = client.get("/api/v1/predictions/history", headers=auth).json()["items"][0]["id"]
    other = register(client, email="o@example.com", name="Other One")
    assert client.get(f"/api/v1/predictions/{pid}", headers=other).status_code == 404
    assert client.get("/api/v1/predictions/history", headers=other).json()["total"] == 0


def test_health(client):
    d = client.get("/api/v1/health").json()
    assert d["status"] == "ok" and "disease" in d["models"]


def test_yield_trained_model(client, auth, farm, external_ok):
    """The committed county yield model loads (checksum + allowlist), responds to management and skips irrigated fields."""
    from app.core.config import get_settings
    from app.ml.model_manager import ModelManager, set_model_manager

    set_model_manager(ModelManager(get_settings().artifacts_dir))
    _soil(client, auth, farm["id"])
    body = {"farm_id": farm["id"], "crop": "maize"}
    lo = client.post("/api/v1/yield/predict", headers=auth, json={**body, "fertiliser": "none"}).json()
    hi = client.post("/api/v1/yield/predict", headers=auth,
                     json={**body, "fertiliser": "recommended", "improved_seed": True}).json()
    assert lo["model"]["type"] == "trained_model" and lo["method_version"].startswith("yield-")
    assert 0 < lo["yield_t_per_ha"] < hi["yield_t_per_ha"] < 10
    assert lo["range_t_per_ha"][0] < lo["yield_t_per_ha"] < lo["range_t_per_ha"][1]
    assert any("county-average" in x for x in lo["limitations"])
    irr = client.post("/api/v1/yield/predict", headers=auth, json={**body, "irrigated": True}).json()
    assert irr["model"]["type"] == "rule_based_baseline"
    assert any("rain-fed" in w for w in irr["warnings"])
