import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app import auth, config, db, main, market_data
from conftest import add_user, login


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(config, "SECRET_KEY", "s")
    auth._failed.clear()
    db.init_db()
    with db.connect() as c:
        c.execute("INSERT INTO stocks VALUES ('005930', '삼성전자', 'KOSPI', NULL)")
        c.execute("INSERT INTO stocks VALUES ('069500', 'KODEX 200', 'ETF', NULL)")
    monkeypatch.setattr(market_data, "refresh_stock_list", lambda conn: None)

    def fake_download(code, start, market):
        close = {"005930": 181100, "069500": 81115}[code]
        idx = pd.to_datetime(["2026-12-28", "2026-12-29"])
        return pd.DataFrame([[1, 1, 1, close - 100, 10], [1, 1, 1, close, 10]], index=idx,
                            columns=["Open", "High", "Low", "Close", "Volume"])

    monkeypatch.setattr(market_data, "_download_prices", fake_download)
    with TestClient(main.app) as c:
        add_user("mom1")
        add_user("dad1")
        login(c, "mom1")
        yield c


def test_needs_login(client):
    client.cookies.clear()
    assert client.get("/api/watchlist").status_code == 401
    assert client.post("/api/watchlist", json={"code": "005930"}).status_code == 401


def test_add_list_remove(client):
    assert client.get("/api/watchlist").json() == {"items": []}

    assert client.post("/api/watchlist", json={"code": "005930"}).status_code == 201
    assert client.post("/api/watchlist", json={"code": "069500"}).status_code == 201

    items = client.get("/api/watchlist").json()["items"]
    assert [i["code"] for i in items] == ["005930", "069500"]  # 추가한 순서
    assert items[0]["name"] == "삼성전자" and items[0]["price"] == 181100
    assert items[0]["change"] == 100 and items[0]["as_of"] == "2026-12-29"
    assert client.get("/api/stocks/005930").json()["in_watchlist"] is True

    assert client.delete("/api/watchlist/005930").status_code == 204
    assert [i["code"] for i in client.get("/api/watchlist").json()["items"]] == ["069500"]
    assert client.get("/api/stocks/005930").json()["in_watchlist"] is False


def test_duplicate_and_unknown(client):
    client.post("/api/watchlist", json={"code": "005930"})
    r = client.post("/api/watchlist", json={"code": "005930"})
    assert r.status_code == 409 and r.json()["detail"] == "이미 관심 종목에 있어요"
    assert client.post("/api/watchlist", json={"code": "999999"}).status_code == 404
    assert client.delete("/api/watchlist/999999").status_code == 404


def test_each_person_has_own_list(client):
    client.post("/api/watchlist", json={"code": "005930"})
    other = TestClient(main.app)
    login(other, "dad1")
    assert other.get("/api/watchlist").json() == {"items": []}
    assert other.get("/api/stocks/005930").json()["in_watchlist"] is False
    assert other.delete("/api/watchlist/005930").status_code == 404
    assert other.post("/api/watchlist", json={"code": "005930"}).status_code == 201
    assert len(client.get("/api/watchlist").json()["items"]) == 1
