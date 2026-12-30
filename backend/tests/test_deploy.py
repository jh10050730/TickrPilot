"""배포용 기능: 화면 파일 보내기, 관리자 자동 생성, 보안 헤더."""

import pytest
from fastapi.testclient import TestClient

from app import auth, config, db, main
from conftest import add_user, login


@pytest.fixture
def dist(tmp_path, monkeypatch):
    d = tmp_path / "dist"
    (d / "assets").mkdir(parents=True)
    (d / "index.html").write_text("<html>INDEX</html>", encoding="utf-8")
    (d / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("SECRET", encoding="utf-8")
    monkeypatch.setattr(config, "FRONTEND_DIST", d)
    monkeypatch.setattr(config, "SECRET_KEY", "test-secret")
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(config, "ADMIN_USERNAME", "")
    auth._failed.clear()
    return d


def test_serves_index_assets_and_spa_routes(dist):
    with TestClient(main.app) as c:
        assert "INDEX" in c.get("/").text
        r = c.get("/assets/app.js")
        assert r.status_code == 200 and "immutable" in r.headers["cache-control"]
        assert "INDEX" in c.get("/stock/005930").text  # 화면 안의 주소
        assert c.get("/api/nothing").status_code == 404  # API는 화면으로 바꾸지 않는다


def test_never_serves_files_outside_dist(dist):
    with TestClient(main.app) as c:
        for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt"):
            assert "SECRET" not in c.get(path).text


def test_data_api_still_needs_login(dist):
    with TestClient(main.app) as c:
        assert c.get("/api/summary").status_code == 401


def test_security_headers(dist):
    with TestClient(main.app) as c:
        r = c.get("/")
        assert r.headers["x-frame-options"] == "DENY"
        assert r.headers["x-content-type-options"] == "nosniff"


def test_admin_created_from_env_once(dist, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_USERNAME", "boss1")
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "strong-pw1")
    monkeypatch.setattr(config, "ADMIN_NAME", "아빠")
    with TestClient(main.app) as c:
        assert login(c, "boss1", "strong-pw1").status_code == 200
        me = c.get("/api/me").json()
        assert me["role"] == "admin" and me["name"] == "아빠"
    # 이미 있으면 비밀번호를 바꾸지 않는다
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "other-pw2")
    with db.connect() as conn:
        assert auth.ensure_admin_from_env(conn) == "exists"


def test_admin_env_invalid_or_missing(dist, monkeypatch):
    db.init_db()
    with db.connect() as conn:
        assert auth.ensure_admin_from_env(conn) == "skip"
        monkeypatch.setattr(config, "ADMIN_USERNAME", "엄마")
        monkeypatch.setattr(config, "ADMIN_PASSWORD", "abcdef1")
        assert auth.ensure_admin_from_env(conn).startswith("invalid")


def test_existing_user_not_promoted(dist, monkeypatch):
    db.init_db()
    add_user("boss1", "user-pw1")
    monkeypatch.setattr(config, "ADMIN_USERNAME", "boss1")
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "strong-pw1")
    with db.connect() as conn:
        assert auth.ensure_admin_from_env(conn) == "exists"
        assert conn.execute("SELECT role FROM users WHERE username='boss1'").fetchone()[0] == "user"
