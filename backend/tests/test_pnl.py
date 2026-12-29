import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app import auth, config, db, main, market_data
from app.pnl import holding_pnl, total_pnl
from conftest import add_user, login


# ---- 계산만 ----

def test_gain():
    r = holding_pnl(50000, 10, 55000)
    assert r == {"cost": 500000, "value": 550000, "pnl": 50000, "pnl_rate": 10.0}


def test_loss():
    r = holding_pnl(80000, 3, 72000)
    assert r["pnl"] == -24000 and r["pnl_rate"] == -10.0


def test_no_change():
    assert holding_pnl(1000, 1, 1000)["pnl"] == 0


def test_rate_rounding():
    assert holding_pnl(3, 1, 4)["pnl_rate"] == 33.33


def test_unknown_price():
    r = holding_pnl(1000, 2, None)
    assert r == {"cost": 2000, "value": None, "pnl": None, "pnl_rate": None}


def test_total_skips_unknown():
    items = [holding_pnl(100, 10, 120), holding_pnl(200, 5, 150), holding_pnl(999, 1, None)]
    t = total_pnl(items)
    # 1000→1200 (+200), 1000→750 (-250): 합계 2000→1950
    assert t == {"cost": 2000, "value": 1950, "pnl": -50, "pnl_rate": -2.5, "missing": 1}


def test_total_empty():
    assert total_pnl([]) == {"cost": 0, "value": 0, "pnl": 0, "pnl_rate": None, "missing": 0}


# ---- API ----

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
        close = {"005930": 180000, "069500": 80000}[code]
        idx = pd.to_datetime(["2026-12-28", "2026-12-29"])
        return pd.DataFrame([[1, 1, 1, close - 100, 10], [1, 1, 1, close, 10]], index=idx,
                            columns=["Open", "High", "Low", "Close", "Volume"])

    monkeypatch.setattr(market_data, "_download_prices", fake_download)
    with TestClient(main.app) as c:
        add_user("mom1")
        add_user("dad1")
        login(c, "mom1")
        yield c


def test_holdings_flow(client):
    assert client.post("/api/holdings", json={"code": "005930", "buy_price": 150000, "quantity": 10}).status_code == 201
    assert client.post("/api/holdings", json={"code": "069500", "buy_price": 100000, "quantity": 2}).status_code == 201

    s = client.get("/api/summary").json()
    assert s["total"] == {"cost": 1700000, "value": 1960000, "pnl": 260000, "pnl_rate": 15.29, "missing": 0}
    assert s["as_of"] == "2026-12-29"
    sam = s["items"][0]
    assert sam["name"] == "삼성전자" and sam["pnl"] == 300000 and sam["pnl_rate"] == 20.0

    hid = sam["id"]
    assert client.put(f"/api/holdings/{hid}", json={"buy_price": 200000, "quantity": 10}).status_code == 200
    sam = client.get("/api/holdings").json()["items"][0]
    assert sam["pnl"] == -200000 and sam["pnl_rate"] == -10.0

    assert client.delete(f"/api/holdings/{hid}").status_code == 204
    assert [i["code"] for i in client.get("/api/holdings").json()["items"]] == ["069500"]


def test_holdings_validation(client):
    bad = [
        {"code": "005930", "buy_price": 0, "quantity": 1},
        {"code": "005930", "buy_price": 1000, "quantity": -1},
        {"code": "005930", "buy_price": "abc", "quantity": 1},
    ]
    for body in bad:
        assert client.post("/api/holdings", json=body).status_code == 422
    assert client.post("/api/holdings", json={"code": "999999", "buy_price": 1, "quantity": 1}).status_code == 404
    client.post("/api/holdings", json={"code": "005930", "buy_price": 1000, "quantity": 1})
    r = client.post("/api/holdings", json={"code": "005930", "buy_price": 1000, "quantity": 1})
    assert r.status_code == 409


def test_holdings_are_private(client):
    client.post("/api/holdings", json={"code": "005930", "buy_price": 1000, "quantity": 1})
    hid = client.get("/api/holdings").json()["items"][0]["id"]
    other = TestClient(main.app)
    login(other, "dad1")
    assert other.get("/api/holdings").json() == {"items": []}
    assert other.put(f"/api/holdings/{hid}", json={"buy_price": 1, "quantity": 1}).status_code == 404
    assert other.delete(f"/api/holdings/{hid}").status_code == 404
    assert other.get("/api/summary").json()["total"]["cost"] == 0


def test_needs_login(client):
    client.cookies.clear()
    assert client.get("/api/holdings").status_code == 401
    assert client.get("/api/summary").status_code == 401
