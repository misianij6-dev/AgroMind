import math
import os
from datetime import UTC, date, datetime, timedelta

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret")
os.environ["ENVIRONMENT"] = "test"
os.environ["USE_EXTERNAL_SERVICES"] = "false"
os.environ["ADMIN_EMAILS"] = "admin@example.com"

import mongomock
import pytest
from fastapi.testclient import TestClient

from app.core import ratelimit
from app.core.config import get_settings
from app.database import mongo
from app.main import app
from app.ml.model_manager import ModelManager, set_model_manager
from app.services import external

get_settings.cache_clear()

# Bimodal East-African-like climate: long rains Mar-May, short rains Oct-Dec (mm per month)
RAIN = {1: 40, 2: 45, 3: 110, 4: 210, 5: 150, 6: 35, 7: 20, 8: 25, 9: 30, 10: 120, 11: 170, 12: 80}
TEMP = {m: 19 + 2 * math.sin((m - 1) / 12 * 2 * math.pi) for m in range(1, 13)}


def fake_monthly(lat, lon, years=10):
    recs = []
    for y in range(2016, 2026):
        for m in range(1, 13):
            jitter = 1 + 0.15 * math.sin(y * 7 + m)
            recs.append({"year": y, "month": m, "rain_mm": round(RAIN[m] * jitter, 1), "t_mean_c": round(TEMP[m], 2)})
    return {"source": "NASA POWER (test)", "data_type": "observed", "retrieved_at": datetime.now(UTC).isoformat(),
            "start_year": 2016, "end_year": 2025, "latitude": lat, "longitude": lon, "records": recs}


def fake_forecast(lat, lon, days=7):
    start = date.today()
    return {"source": "Open-Meteo (test)", "data_type": "forecast", "retrieved_at": datetime.now(UTC).isoformat(),
            "days": [{"date": (start + timedelta(days=i)).isoformat(), "rain_mm": 2.0 if i % 3 else 8.0,
                      "rain_probability": 40, "t_max_c": 26, "t_min_c": 13, "et0_mm": 4.5, "rh_percent": 60}
                     for i in range(days)]}


def fake_recent(lat, lon, days=30):
    end = date.today() - timedelta(days=3)
    return {"source": "NASA POWER (test)", "data_type": "observed", "retrieved_at": datetime.now(UTC).isoformat(),
            "elevation_m": 1600, "latest_date": end.isoformat(), "lag_days": 3,
            "days": [{"date": (end - timedelta(days=i)).isoformat(), "t_mean_c": 20, "t_max_c": 26, "t_min_c": 14,
                      "rain_mm": 1.0, "rh_percent": 60, "wind_2m_ms": 2.0, "solar_mj_m2": 20} for i in range(days)][::-1]}


def fake_soilgrids(lat, lon):
    return {"source": "SoilGrids (test)", "data_type": "external_estimate", "retrieved_at": datetime.now(UTC).isoformat(),
            "values": {"ph": 5.9, "nitrogen_g_per_kg": 1.8, "organic_carbon_g_per_kg": 18.0, "sand_percent": 40.0,
                       "clay_percent": 25.0}}


@pytest.fixture
def db():
    d = mongomock.MongoClient(tz_aware=True)["agromind_test"]
    mongo.init_db(d)
    return d


@pytest.fixture
def external_ok(monkeypatch):
    monkeypatch.setattr(external, "nasa_monthly", fake_monthly)
    monkeypatch.setattr(external, "forecast", fake_forecast)
    monkeypatch.setattr(external, "recent_observed", fake_recent)
    monkeypatch.setattr(external, "soilgrids", fake_soilgrids)


@pytest.fixture
def external_down(monkeypatch):
    def fail(*a, **k):
        raise external.ExternalServiceError("Test source", "down")
    for name in ("nasa_monthly", "forecast", "recent_observed", "soilgrids"):
        monkeypatch.setattr(external, name, fail)


@pytest.fixture
def client(db, tmp_path, monkeypatch):
    ratelimit.clear_all()
    set_model_manager(ModelManager(tmp_path / "artifacts"))
    monkeypatch.setattr(get_settings(), "upload_dir", tmp_path / "uploads")
    app.state.skip_db_init = True
    with TestClient(app) as c:
        yield c
    set_model_manager(None)


def register(client, email="farmer@example.com", name="Test Farmer"):
    r = client.post("/api/v1/auth/register", json={"name": name, "email": email, "password": "Mkulima2026!"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def auth(client):
    return register(client)


@pytest.fixture
def farm(client, auth):
    r = client.post("/api/v1/farms", headers=auth, json={"farm_name": "Shamba Juu", "latitude": -0.42,
                                                         "longitude": 36.95, "area_hectares": 2.5, "county": "Nyeri"})
    assert r.status_code == 201, r.text
    return r.json()
