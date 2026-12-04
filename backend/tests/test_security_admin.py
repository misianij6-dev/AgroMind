"""Sign-in hardening, role-based access and admin user management."""
import jwt

from app.core.config import get_settings
from tests.conftest import register

PW = "Mkulima2026!"


def login(client, email, password=PW):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def admin(client):
    return register(client, email="admin@example.com", name="Admin One")


def uid(client, headers):
    return client.get("/api/v1/users/me", headers=headers).json()["id"]


# ---------- sign-in security
def test_role_cannot_be_self_assigned(client):
    r = client.post("/api/v1/auth/register", json={"name": "Sneaky", "email": "s@example.com", "password": PW,
                                                    "role": "admin"})
    assert r.status_code == 201 and r.json()["user"]["role"] == "farmer"


def test_login_lockout_after_repeated_failures(client):
    register(client, email="f@example.com")
    for _ in range(5):
        assert login(client, "f@example.com", "wrong-pass-1").status_code == 401
    r = login(client, "f@example.com")          # even the right password waits out the lockout
    assert r.status_code == 429 and "Retry-After" in r.headers
    # unknown accounts are limited the same way (no account enumeration)
    for _ in range(5):
        login(client, "ghost@example.com", "x1")
    assert login(client, "ghost@example.com", "x1").status_code == 429


def test_success_resets_failure_count(client):
    register(client, email="f@example.com")
    for _ in range(4):
        login(client, "f@example.com", "wrong-pass-1")
    assert login(client, "f@example.com").status_code == 200
    for _ in range(4):
        login(client, "f@example.com", "wrong-pass-1")
    assert login(client, "f@example.com").status_code == 200


def test_reset_requests_are_rate_limited(client):
    for _ in range(3):
        assert client.post("/api/v1/auth/password-reset/request", json={"email": "x@example.com"}).status_code == 200
    assert client.post("/api/v1/auth/password-reset/request", json={"email": "x@example.com"}).status_code == 429


def test_forged_and_foreign_tokens_rejected(client):
    h = register(client)
    token = h["Authorization"].split()[1]
    claims = jwt.decode(token, options={"verify_signature": False})
    s = get_settings()
    no_aud = {k: v for k, v in claims.items() if k != "aud"}
    assert client.get("/api/v1/users/me", headers=bearer(jwt.encode(no_aud, s.jwt_secret))).status_code == 401
    as_admin = {**claims, "role": "admin"}  # role claim is ignored; permissions come from the stored user
    assert client.get("/api/v1/admin/users", headers=bearer(jwt.encode(as_admin, s.jwt_secret))).status_code == 403
    assert client.get("/api/v1/users/me", headers=bearer(jwt.encode(claims, "another-secret-another-secret"))).status_code == 401


def test_password_change_ends_other_sessions(client):
    h = register(client)
    other_device = bearer(login(client, "farmer@example.com").json()["access_token"])
    r = client.post("/api/v1/users/me/password", headers=h, json={"current_password": PW, "new_password": "Shamba2027!"})
    assert r.status_code == 200
    assert client.get("/api/v1/users/me", headers=other_device).status_code == 401
    assert client.get("/api/v1/users/me", headers=h).status_code == 401
    assert client.get("/api/v1/users/me", headers=bearer(r.json()["access_token"])).status_code == 200


def test_sign_out_everywhere(client):
    h = register(client)
    assert client.post("/api/v1/users/me/sign-out-everywhere", headers=h).status_code == 200
    assert client.get("/api/v1/users/me", headers=h).status_code == 401
    assert login(client, "farmer@example.com").status_code == 200


# ---------- role-based access
def test_permissions_by_role(client, db):
    a, farmer = admin(client), register(client)
    staff = register(client, email="staff@example.com", name="Support Person")
    client.patch(f"/api/v1/admin/users/{uid(client, staff)}", headers=a, json={"role": "staff"})
    staff = bearer(login(client, "staff@example.com").json()["access_token"])  # role change ended the old session
    for path in ("/api/v1/admin/users", "/api/v1/admin/models", "/api/v1/admin/health", "/api/v1/admin/audit"):
        assert client.get(path, headers=farmer).status_code == 403
        assert client.get(path, headers=staff).status_code == 200
        assert client.get(path, headers=a).status_code == 200
    target = uid(client, farmer)
    assert client.patch(f"/api/v1/admin/users/{target}", headers=staff, json={"active": False}).status_code == 403
    assert client.post(f"/api/v1/admin/users/{target}/sign-out", headers=staff).status_code == 403
    assert client.put("/api/v1/crops/beans", headers=staff, json={"enabled": False}).status_code == 403
    assert client.put("/api/v1/crops/beans", headers=a, json={"enabled": True}).status_code == 200


# ---------- admin user management
def test_admin_lists_and_filters_users(client):
    a = admin(client)
    register(client, email="wanjiru@example.com", name="Wanjiru Kamau")
    register(client, email="otieno@example.com", name="Otieno Odhiambo")
    r = client.get("/api/v1/admin/users", headers=a, params={"q": "wanj"}).json()
    assert r["total"] == 1 and r["items"][0]["email"] == "wanjiru@example.com"
    assert "password_hash" not in r["items"][0]
    assert client.get("/api/v1/admin/users", headers=a, params={"role": "admin"}).json()["total"] == 1
    assert client.get("/api/v1/admin/users", headers=a, params={"q": ".*"}).json()["total"] == 0  # regex is escaped


def test_admin_deactivates_and_reactivates(client):
    a, farmer = admin(client), register(client)
    target = uid(client, farmer)
    r = client.patch(f"/api/v1/admin/users/{target}", headers=a, json={"active": False})
    assert r.status_code == 200 and r.json()["active"] is False
    assert client.get("/api/v1/users/me", headers=farmer).status_code == 401
    assert login(client, "farmer@example.com").status_code == 401
    client.patch(f"/api/v1/admin/users/{target}", headers=a, json={"active": True})
    assert login(client, "farmer@example.com").status_code == 200
    actions = [e["action"] for e in client.get("/api/v1/admin/audit", headers=a).json()]
    assert actions[:2] == ["user.activated", "user.deactivated"]


def test_admin_promotes_and_ends_sessions(client):
    a, farmer = admin(client), register(client)
    target = uid(client, farmer)
    assert client.patch(f"/api/v1/admin/users/{target}", headers=a, json={"role": "admin"}).json()["role"] == "admin"
    new_admin = bearer(login(client, "farmer@example.com").json()["access_token"])
    assert client.get("/api/v1/admin/users", headers=new_admin).status_code == 200
    assert client.post(f"/api/v1/admin/users/{target}/sign-out", headers=a).status_code == 200
    assert client.get("/api/v1/users/me", headers=new_admin).status_code == 401
    assert client.patch(f"/api/v1/admin/users/{target}", headers=a, json={"role": "superuser"}).status_code == 422


def test_admin_safety_rails(client):
    a = admin(client)
    me = uid(client, a)
    r = client.patch(f"/api/v1/admin/users/{me}", headers=a, json={"role": "farmer"})
    assert r.status_code == 400   # no self-demotion or self-deactivation
    farmer = register(client)
    target = uid(client, farmer)
    client.patch(f"/api/v1/admin/users/{target}", headers=a, json={"role": "admin"})
    second = bearer(login(client, "farmer@example.com").json()["access_token"])
    assert client.patch(f"/api/v1/admin/users/{me}", headers=second, json={"active": False}).status_code == 200
    # the second admin is now the only active one: it can't be removed by anyone
    assert client.patch(f"/api/v1/admin/users/{target}", headers=second, json={"role": "farmer"}).status_code == 400
    assert client.patch("/api/v1/admin/users/not-an-id", headers=second, json={"active": False}).status_code == 404
