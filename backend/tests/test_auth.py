import bcrypt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app import auth, config


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "APP_PASSWORD_HASH", bcrypt.hashpw(b"1234", bcrypt.gensalt()).decode())
    monkeypatch.setattr(config, "SECRET_KEY", "test-secret")
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "test.db"))
    auth._failed.clear()

    app = FastAPI()
    app.include_router(auth.router)

    @app.get("/api/secret", dependencies=[Depends(auth.require_login)])
    def secret():
        return {"data": "ok"}

    return TestClient(app)


def test_data_api_needs_login(client):
    assert client.get("/api/secret").status_code == 401
    assert client.get("/api/me").status_code == 401


def test_wrong_password(client):
    r = client.post("/api/login", json={"password": "0000"})
    assert r.status_code == 401
    assert r.json()["detail"] == "비밀번호가 맞지 않아요"


def test_login_then_access(client):
    r = client.post("/api/login", json={"password": "1234"})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "max-age=2592000" in cookie  # 30일
    assert client.get("/api/secret").status_code == 200
    assert client.get("/api/me").json() == {"logged_in": True}


def test_logout(client):
    client.post("/api/login", json={"password": "1234"})
    client.post("/api/logout")
    assert client.get("/api/secret").status_code == 401


def test_forged_cookie_rejected(client):
    client.cookies.set("session", "family.fake.signature")
    assert client.get("/api/secret").status_code == 401


def test_lockout_after_5_failures(client):
    for _ in range(4):
        assert client.post("/api/login", json={"password": "x"}).status_code == 401
    assert client.post("/api/login", json={"password": "x"}).status_code == 429
    # 잠긴 동안에는 맞는 비밀번호도 막힌다
    assert client.post("/api/login", json={"password": "1234"}).status_code == 429


def test_lockout_expires(client, monkeypatch):
    for _ in range(5):
        client.post("/api/login", json={"password": "x"})
    now = auth.time.time()
    monkeypatch.setattr(auth.time, "time", lambda: now + config.LOCKOUT_SECONDS + 1)
    assert client.post("/api/login", json={"password": "1234"}).status_code == 200
