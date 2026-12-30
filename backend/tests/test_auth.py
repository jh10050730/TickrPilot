import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app import auth, config, db
from conftest import add_user, login


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SECRET_KEY", "test-secret")
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "test.db"))
    auth._failed.clear()
    db.init_db()
    add_user("mom1", "1234ab")
    add_user("admin", "admin1", role="admin")

    app = FastAPI()
    app.include_router(auth.router)

    @app.get("/api/secret", dependencies=[Depends(auth.require_login)])
    def secret():
        return {"data": "ok"}

    return TestClient(app)


def test_data_api_needs_login(client):
    assert client.get("/api/secret").status_code == 401
    assert client.get("/api/me").status_code == 401


def test_wrong_password_or_user(client):
    r = login(client, "mom1", "000000")
    assert r.status_code == 401 and r.json()["detail"] == "아이디나 비밀번호가 맞지 않아요"
    assert login(client, "nobody", "1234ab").status_code == 401


def test_login_then_access(client):
    r = login(client, "mom1", "1234ab")
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "max-age=2592000" in cookie  # 30일
    assert client.get("/api/secret").status_code == 200
    me = client.get("/api/me").json()
    assert me["username"] == "mom1" and me["role"] == "user"


def test_logout(client):
    login(client, "mom1", "1234ab")
    client.post("/api/logout")
    assert client.get("/api/secret").status_code == 401


def test_forged_cookie_rejected(client):
    client.cookies.set("session", "1.fake.signature")
    assert client.get("/api/secret").status_code == 401


def test_lockout_after_5_failures(client):
    for _ in range(4):
        assert login(client, "mom1", "x").status_code == 401
    assert login(client, "mom1", "x").status_code == 429
    # 잠긴 동안에는 맞는 비밀번호도 막힌다
    assert login(client, "mom1", "1234ab").status_code == 429


def test_lockout_expires(client, monkeypatch):
    for _ in range(5):
        login(client, "mom1", "x")
    now = auth.time.time()
    monkeypatch.setattr(auth.time, "time", lambda: now + config.LOCKOUT_SECONDS + 1)
    assert login(client, "mom1", "1234ab").status_code == 200


def test_signup_waits_for_approval(client):
    r = client.post("/api/signup", json={"username": "dad1", "password": "abcdef", "name": "아빠"})
    assert r.status_code == 201
    r = login(client, "dad1", "abcdef")
    assert r.status_code == 403 and r.json()["detail"] == "관리자 승인을 기다리고 있어요"

    login(client, "admin", "admin1")
    users = client.get("/api/admin/users").json()["items"]
    assert users[0]["username"] == "dad1" and users[0]["status"] == "pending"  # 대기 중이 맨 위
    assert users[0]["name"] == "아빠"
    assert "password_hash" not in users[0]
    assert client.post(f"/api/admin/users/{users[0]['id']}/approve").status_code == 200

    client.post("/api/logout")
    assert login(client, "dad1", "abcdef").status_code == 200
    assert client.get("/api/secret").status_code == 200
    assert client.get("/api/me").json()["name"] == "아빠"


def signup(client, username, password="abcdef", name="누나"):
    return client.post("/api/signup", json={"username": username, "password": password, "name": name})


def test_signup_rules(client):
    assert signup(client, "mom1").status_code == 409
    r = signup(client, "누나1234")
    assert r.status_code == 400 and r.json()["detail"] == "아이디에는 한글을 넣을 수 없어요"
    r = signup(client, "sister", password="비밀번호1234")
    assert r.status_code == 400 and r.json()["detail"] == "비밀번호에는 한글을 넣을 수 없어요"
    assert signup(client, "abc").status_code == 400  # 너무 짧음
    assert signup(client, "a bcd").status_code == 400  # 띄어쓰기
    assert signup(client, "sister", password="12345").status_code == 400
    assert signup(client, "sister", name="  ").status_code == 400
    # 영어·숫자·기호는 된다
    assert signup(client, "sis.ter_01", password="p@ss w0rd!", name="누나").status_code == 201


def test_rejected_user_cannot_login_and_is_logged_out(client):
    login(client, "mom1", "1234ab")
    assert client.get("/api/secret").status_code == 200

    admin = TestClient(client.app)
    login(admin, "admin", "admin1")
    mom_id = [u for u in admin.get("/api/admin/users").json()["items"] if u["username"] == "mom1"][0]["id"]
    assert admin.post(f"/api/admin/users/{mom_id}/reject").status_code == 200

    assert client.get("/api/secret").status_code == 401  # 이미 들어와 있던 쿠키도 막힘
    r = login(client, "mom1", "1234ab")
    assert r.status_code == 403 and r.json()["detail"] == "가입이 승인되지 않았어요"


def test_admin_only(client):
    login(client, "mom1", "1234ab")
    assert client.get("/api/admin/users").status_code == 403
    assert client.post("/api/admin/users/1/approve").status_code == 403


def test_admin_cannot_change_self(client):
    login(client, "admin", "admin1")
    me = client.get("/api/me").json()
    assert client.post(f"/api/admin/users/{me['id']}/reject").status_code == 400
    assert client.post("/api/admin/users/999/approve").status_code == 404


def test_account_locks_even_when_ip_changes(client):
    """IP를 바꿔 가며 맞혀 봐도 같은 아이디는 10번 틀리면 잠긴다."""
    for i in range(10):
        auth._failed.pop("ip:testclient", None)  # 테스트 클라이언트 IP 잠금은 지워서 IP가 바뀐 것처럼
        client.post("/api/login", json={"username": "mom1", "password": f"wrong{i}"})
    auth._failed.pop("ip:testclient", None)
    assert login(client, "mom1", "1234ab").status_code == 429
    # 다른 아이디는 영향 없음
    assert login(client, "admin", "admin1").status_code == 200
