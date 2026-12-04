from datetime import date, timedelta

from tests.conftest import register


def test_register_login_me(client):
    h = register(client)
    assert client.get("/api/v1/users/me", headers=h).json()["email"] == "farmer@example.com"
    r = client.post("/api/v1/auth/login", json={"email": "FARMER@example.com", "password": "Mkulima2026!"})
    assert r.status_code == 200 and r.json()["user"]["role"] == "farmer"
    assert "password_hash" not in r.json()["user"]


def test_login_wrong_password_and_duplicate(client):
    register(client)
    assert client.post("/api/v1/auth/login", json={"email": "farmer@example.com", "password": "nope"}).status_code == 401
    r = client.post("/api/v1/auth/register", json={"name": "X Y", "email": "farmer@example.com", "password": "Another123!"})
    assert r.status_code == 409


def test_weak_password_rejected(client):
    r = client.post("/api/v1/auth/register", json={"name": "Weak", "email": "w@example.com", "password": "abcdefgh"})
    assert r.status_code == 422


def test_password_stored_hashed(client, db):
    register(client)
    u = db.users.find_one({"email": "farmer@example.com"})
    assert u["password_hash"].startswith("$argon2")


def test_protected_requires_auth(client):
    assert client.get("/api/v1/farms").status_code == 401
    assert client.get("/api/v1/farms", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_password_reset_flow(client, db):
    register(client)
    assert client.post("/api/v1/auth/password-reset/request", json={"email": "farmer@example.com"}).status_code == 200
    assert client.post("/api/v1/auth/password-reset/request", json={"email": "ghost@example.com"}).status_code == 200
    from app.core.security import new_reset_token
    raw, hashed = new_reset_token()
    db.password_resets.update_one({}, {"$set": {"token_hash": hashed}})
    r = client.post("/api/v1/auth/password-reset/confirm", json={"token": raw, "new_password": "NewPass2026!"})
    assert r.status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": "farmer@example.com", "password": "NewPass2026!"}).status_code == 200
    assert client.post("/api/v1/auth/password-reset/confirm", json={"token": raw, "new_password": "Again2026!!"}).status_code == 400


def test_profile_update(client, auth):
    r = client.put("/api/v1/users/me", headers=auth, json={"name": "Wanjiku M", "county": "Nyeri"})
    assert r.json()["name"] == "Wanjiku M" and r.json()["county"] == "Nyeri"


def test_admin_role_from_env(client):
    h = register(client, email="admin@example.com")
    assert client.get("/api/v1/users/me", headers=h).json()["role"] == "admin"
    assert client.get("/api/v1/admin/models", headers=h).status_code == 200


def test_farmer_cannot_use_admin(client, auth):
    assert client.get("/api/v1/admin/models", headers=auth).status_code == 403
    assert client.put("/api/v1/crops/maize", headers=auth, json={"enabled": False}).status_code == 403


def test_farm_crud_and_archive(client, auth, farm):
    fid = farm["id"]
    assert farm["area_hectares"] == 2.5
    r = client.put(f"/api/v1/farms/{fid}", headers=auth, json={"area_hectares": 3.0, "irrigation_method": "drip"})
    assert r.json()["area_hectares"] == 3.0 and r.json()["irrigation_method"] == "drip"
    assert len(client.get("/api/v1/farms", headers=auth).json()) == 1
    assert client.delete(f"/api/v1/farms/{fid}", headers=auth).json()["archived"] is True
    assert client.get("/api/v1/farms", headers=auth).json() == []
    assert len(client.get("/api/v1/farms?include_archived=true", headers=auth).json()) == 1


def test_farm_validation(client, auth):
    r = client.post("/api/v1/farms", headers=auth, json={"farm_name": "Bad", "latitude": 120, "longitude": 36, "area_hectares": 1})
    assert r.status_code == 422
    r = client.post("/api/v1/farms", headers=auth, json={"farm_name": "Bad", "latitude": 0, "longitude": 36, "area_hectares": -1})
    assert r.status_code == 422


def test_ownership_enforced(client, auth, farm):
    other = register(client, email="other@example.com", name="Other Farmer")
    fid = farm["id"]
    assert client.get(f"/api/v1/farms/{fid}", headers=other).status_code == 404
    assert client.put(f"/api/v1/farms/{fid}", headers=other, json={"farm_name": "Mine now"}).status_code == 404
    assert client.get(f"/api/v1/farms/{fid}/soil", headers=other).status_code == 404
    assert client.post("/api/v1/planting/recommend", headers=other, json={"farm_id": fid, "crop": "maize"}).status_code == 404
    assert client.get(f"/api/v1/reports/{fid}", headers=other).status_code == 404
    assert client.get("/api/v1/farms", headers=other).json() == []
    assert client.get("/api/v1/farms/not-an-id", headers=auth).status_code == 404


def test_soil_records(client, auth, farm):
    fid = farm["id"]
    body = {"ph": 5.2, "phosphorus_mg_per_kg": 8, "texture": "Clay Loam", "source_type": "laboratory",
            "recorded_at": date.today().isoformat()}
    r = client.post(f"/api/v1/farms/{fid}/soil", headers=auth, json=body)
    assert r.status_code == 201 and r.json()["texture"] == "clay loam" and r.json()["source_type"] == "laboratory"
    future = {**body, "recorded_at": (date.today() + timedelta(days=2)).isoformat()}
    assert client.post(f"/api/v1/farms/{fid}/soil", headers=auth, json=future).status_code == 422
    empty = {"source_type": "user_entered", "recorded_at": date.today().isoformat()}
    assert client.post(f"/api/v1/farms/{fid}/soil", headers=auth, json=empty).status_code == 422
    assert client.post(f"/api/v1/farms/{fid}/soil", headers=auth, json={**body, "texture": "mud"}).status_code == 422
    assert len(client.get(f"/api/v1/farms/{fid}/soil", headers=auth).json()) == 1


def test_farm_crops(client, auth, farm):
    fid = farm["id"]
    r = client.post(f"/api/v1/farms/{fid}/crops", headers=auth,
                    json={"crop_key": "maize", "planting_date": (date.today() - timedelta(days=30)).isoformat(),
                          "growth_stage": "development"})
    assert r.status_code == 201 and r.json()["crop_name"] == "Maize"
    assert client.post(f"/api/v1/farms/{fid}/crops", headers=auth, json={"crop_key": "cassava"}).status_code == 422
    # typed names: supported crops resolve to the catalogue, others are kept as records-only crops
    r2 = client.post(f"/api/v1/farms/{fid}/crops", headers=auth, json={"crop_name": "  irish   potato "})
    assert r2.status_code == 201 and r2.json()["crop_key"] == "potatoes" and r2.json()["supported"]
    r3 = client.post(f"/api/v1/farms/{fid}/crops", headers=auth, json={"crop_name": "sukuma wiki"})
    assert r3.status_code == 201 and r3.json()["crop_name"] == "Sukuma wiki"
    assert r3.json()["crop_key"] == "custom:sukuma-wiki" and r3.json()["supported"] is False
    assert client.post(f"/api/v1/farms/{fid}/crops", headers=auth, json={"crop_name": "<script>"}).status_code == 422
    assert client.post(f"/api/v1/farms/{fid}/crops", headers=auth, json={}).status_code == 422
    for c in (r2.json()["id"], r3.json()["id"]):
        client.put(f"/api/v1/farms/{fid}/crops/{c}", headers=auth, json={"active": False})
    cid = r.json()["id"]
    r = client.put(f"/api/v1/farms/{fid}/crops/{cid}", headers=auth, json={"growth_stage": "mid"})
    assert r.json()["growth_stage"] == "mid"
    assert client.get(f"/api/v1/farms/{fid}", headers=auth).json()["crop_count"] == 1


def test_crops_catalogue(client, auth):
    keys = {c["key"] for c in client.get("/api/v1/crops", headers=auth).json()}
    assert keys == {"maize", "beans", "tomatoes", "potatoes"}
