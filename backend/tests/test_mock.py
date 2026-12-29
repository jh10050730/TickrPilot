import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app import auth, config, db, main, market_data
from conftest import add_user, login

PRICES = {"005930": 180000, "069500": 80000}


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
        idx = pd.to_datetime(["2026-12-29"])
        return pd.DataFrame([[1, 1, 1, PRICES[code], 10]], index=idx,
                            columns=["Open", "High", "Low", "Close", "Volume"])

    monkeypatch.setattr(market_data, "_download_prices", fake_download)
    with TestClient(main.app) as c:
        add_user("mom1")
        add_user("dad1")
        login(c, "mom1")
        yield c


def buy(client, code, qty):
    return client.post("/api/mock/orders", json={"code": code, "side": "buy", "quantity": qty})


def sell(client, code, qty):
    return client.post("/api/mock/orders", json={"code": code, "side": "sell", "quantity": qty})


def test_starts_with_10m(client):
    a = client.get("/api/mock/account").json()
    assert a["cash"] == 10_000_000 and a["total"] == 10_000_000 and a["pnl"] == 0 and a["positions"] == []


def test_buy_then_sell(client):
    r = buy(client, "005930", 10)
    assert r.status_code == 201 and r.json()["price"] == 180000 and r.json()["as_of"] == "2026-12-29"
    a = client.get("/api/mock/account").json()
    assert a["cash"] == 8_200_000 and a["stock_value"] == 1_800_000 and a["total"] == 10_000_000
    assert a["positions"][0]["quantity"] == 10 and a["positions"][0]["avg_price"] == 180000

    assert sell(client, "005930", 4).status_code == 201
    a = client.get("/api/mock/account").json()
    assert a["cash"] == 8_920_000 and a["positions"][0]["quantity"] == 6

    assert sell(client, "005930", 6).status_code == 201
    a = client.get("/api/mock/account").json()
    assert a["cash"] == 10_000_000 and a["positions"] == []
    sides = [t["side"] for t in client.get("/api/mock/trades").json()["items"]]
    assert sides == ["sell", "sell", "buy"]  # 최근 것부터


def test_average_price_and_gain(client):
    buy(client, "005930", 10)  # 180,000
    PRICES["005930"] = 200000
    with db.connect() as c:  # 새 가격을 받도록 기록을 지운다
        c.execute("DELETE FROM fetch_log")
    try:
        buy(client, "005930", 10)  # 200,000
        a = client.get("/api/mock/account").json()
        p = a["positions"][0]
        assert p["avg_price"] == 190000
        assert p["pnl"] == 200000 and p["pnl_rate"] == 5.26
        assert a["pnl"] == 200000 and a["pnl_rate"] == 2.0
    finally:
        PRICES["005930"] = 180000


def test_not_enough_cash_or_shares(client):
    r = buy(client, "005930", 100)  # 1,800만 원 > 1,000만 원
    assert r.status_code == 400 and r.json()["detail"] == "연습용 돈이 모자라요"
    r = sell(client, "005930", 1)
    assert r.status_code == 400 and r.json()["detail"] == "가진 주식보다 많이 팔 수 없어요"
    assert client.get("/api/mock/account").json()["cash"] == 10_000_000
    assert client.get("/api/mock/trades").json()["items"] == []


def test_bad_orders(client):
    assert client.post("/api/mock/orders", json={"code": "005930", "side": "hold", "quantity": 1}).status_code == 422
    assert buy(client, "005930", 0).status_code == 422
    assert buy(client, "999999", 1).status_code == 404


def test_accounts_are_private(client):
    buy(client, "005930", 1)
    other = TestClient(main.app)
    login(other, "dad1")
    assert other.get("/api/mock/account").json()["cash"] == 10_000_000
    assert other.get("/api/mock/trades").json()["items"] == []
