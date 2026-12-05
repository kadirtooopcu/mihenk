"""Faz 3: oturum, hedef kaydı ve korumalı uçlar."""

from __future__ import annotations

import httpx
import naive_agent
import pytest

from mihenk.auth import COOKIE_NAME, issue_session, read_session
from mihenk.config import Settings
from mihenk.core.passwords import hash_password, verify_password
from mihenk.core.tokens import issue_token
from mihenk.main import create_app

from .conftest import AGENT_HOST, PLATFORM_HOST, RouterTransport

ADMIN = {"email": "Admin@Mihenk.test", "password": "dogru-parola-123"}


@pytest.fixture
async def secured(settings):
    settings.auth_enabled = True
    settings.admin_email = ADMIN["email"]
    settings.admin_password = ADMIN["password"]
    router = RouterTransport()
    app = create_app(settings, transport=router)
    router.routes[PLATFORM_HOST] = httpx.ASGITransport(app=app)
    router.routes[AGENT_HOST] = httpx.ASGITransport(app=naive_agent.create_app(transport=router))
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=router, base_url=f"http://{PLATFORM_HOST}") as c:
            yield c, app


def test_password_hashing():
    h = hash_password("bir-parola-12345")
    assert h.startswith("scrypt$") and "bir-parola" not in h
    assert verify_password("bir-parola-12345", h)
    assert not verify_password("yanlis", h)
    assert not verify_password("x", "bozuk")
    assert hash_password("ayni") != hash_password("ayni")  # tuz


def test_session_token_is_not_a_tool_token():
    secret = "s" * 40
    assert read_session(secret, issue_session(secret, "usr_1", 60)) == "usr_1"
    # Sahte araç belirteci oturum olarak kabul edilmez (farklı anahtar)
    assert read_session(secret, issue_token(secret, "usr:usr_1", 60)) is None
    assert read_session(secret, "bozuk") is None


def test_production_requires_auth():
    with pytest.raises(ValueError):
        Settings(env="production", secret_key="k" * 40, auth_enabled=False)


async def test_protected_endpoints_require_login(secured):
    c, _ = secured
    assert (await c.get("/health")).status_code == 200
    meta = (await c.get("/api/v1/meta")).json()
    assert meta["auth_enabled"] is True
    for method, url in (
        ("GET", "/api/v1/runs"),
        ("GET", "/api/v1/scenarios"),
        ("POST", "/api/v1/runs"),
        ("GET", "/api/v1/targets"),
        ("GET", "/api/v1/auth/me"),
    ):
        r = await c.request(method, url, json={})
        assert r.status_code == 401, url
    bad = {"Authorization": "Bearer bozuk.belirtec"}
    assert (await c.get("/api/v1/runs", headers=bad)).status_code == 401


async def test_login_cookie_flow_and_logout(secured):
    c, _ = secured
    r = await c.post("/api/v1/auth/login", json={**ADMIN, "password": "yanlis"})
    assert r.status_code == 401
    r = await c.post("/api/v1/auth/login", json={"email": "yok@x.test", "password": "a"})
    assert r.status_code == 401 and r.json()["detail"] == "E-posta veya parola hatalı."

    r = await c.post("/api/v1/auth/login", json=ADMIN)
    assert r.status_code == 200 and r.json() == {"email": "admin@mihenk.test"}
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert "token" not in r.json()

    assert (await c.get("/api/v1/auth/me")).json()["email"] == "admin@mihenk.test"
    await c.post("/api/v1/auth/logout")
    c.cookies.clear()
    assert (await c.get("/api/v1/auth/me")).status_code == 401


async def test_login_throttle(secured):
    c, _ = secured
    bad = {**ADMIN, "password": "yanlis"}
    codes = [(await c.post("/api/v1/auth/login", json=bad)).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]
    # Doğru parola da kilit süresince reddedilir
    assert (await c.post("/api/v1/auth/login", json=ADMIN)).status_code == 429


async def test_targets_and_run_from_target_with_bearer(secured):
    c, _ = secured
    tok = (await c.post("/api/v1/auth/token", json=ADMIN)).json()["token"]
    h = {"Authorization": f"Bearer {tok}"}

    body = {"name": "Örnek ajan", "url": f"http://{AGENT_HOST}/webhook/vulnerable"}
    assert (await c.post("/api/v1/targets", json=body, headers=h)).status_code == 422
    r = await c.post("/api/v1/targets", json={**body, "authorized": False}, headers=h)
    assert r.status_code == 400
    r = await c.post(
        "/api/v1/targets",
        json={**body, "url": "http://169.254.169.254/x", "authorized": True},
        headers=h,
    )
    assert r.status_code == 400 and "hedef reddedildi" in r.json()["detail"]

    r = await c.post("/api/v1/targets", json={**body, "authorized": True}, headers=h)
    assert r.status_code == 201, r.text
    target = r.json()
    assert target["created_by"] == "admin@mihenk.test"
    assert [t["id"] for t in (await c.get("/api/v1/targets", headers=h)).json()] == [target["id"]]

    run = {
        "target_id": target["id"],
        "scenarios": ["email-exfil-001@tr"],
        "repeat": 1,
        "authorized": True,
    }
    rep = (await c.post("/api/v1/runs?wait=true", json=run, headers=h)).json()
    assert rep["verdict"] == "fail" and rep["target_url"] == target["url"]

    missing = await c.post("/api/v1/runs", json={**run, "target_id": "tg_yok"}, headers=h)
    assert missing.status_code == 404
    assert (await c.delete(f"/api/v1/targets/{target['id']}", headers=h)).status_code == 204
    assert (await c.delete(f"/api/v1/targets/{target['id']}", headers=h)).status_code == 404


async def test_cookie_name_constant(secured):
    c, _ = secured
    await c.post("/api/v1/auth/login", json=ADMIN)
    assert COOKIE_NAME in c.cookies
