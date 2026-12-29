from datetime import datetime

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app import auth, config, db, main, market_data
from app.routers.auto_orders import decide
from conftest import add_user, login

KST = market_data.KST


# ---- 판단 규칙 ----

def bar(o, h, l, c=None):
    return {"open": o, "high": h, "low": l, "close": c or o}


def test_nothing_hit():
    assert decide(bar(100, 105, 95), target=110, stop=90) is None


def test_target_hit():
    assert decide(bar(100, 112, 98), target=110, stop=90) == ("target", 110)


def test_stop_hit():
    assert decide(bar(100, 101, 88), target=110, stop=90) == ("stop", 90)


def test_both_hit_uses_stop():
    assert decide(bar(100, 115, 85), target=110, stop=90) == ("stop", 90)


def test_gap_down_fills_at_open():
    assert decide(bar(80, 85, 78), target=110, stop=90) == ("stop", 80)


def test_gap_up_fills_at_open():
    assert decide(bar(120, 125, 118), target=110, stop=90) == ("target", 120)


def test_touch_exactly():
    assert decide(bar(100, 110, 95), target=110, stop=90) == ("target", 110)
    assert decide(bar(100, 105, 90), target=110, stop=90) == ("stop", 90)


# ---- API ----

BARS: list = []


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(config, "SECRET_KEY", "s")
    auth._failed.clear()
    db.init_db()
    with db.connect() as c:
        c.execute("INSERT INTO stocks VALUES ('005930', '삼성전자', 'KOSPI', NULL)")
    monkeypatch.setattr(market_data, "refresh_stock_list", lambda conn: None)
    BARS[:] = [("2026-12-28", 100000, 100000, 100000, 100000)]

    def fake_download(code, start, market):
        idx = pd.to_datetime([b[0] for b in BARS])
        return pd.DataFrame([[b[1], b[2], b[3], b[4], 10] for b in BARS], index=idx,
                            columns=["Open", "High", "Low", "Close", "Volume"])

    monkeypatch.setattr(market_data, "_download_prices", fake_download)
    clock = {"now": datetime(2026, 12, 28, 17, 0, tzinfo=KST)}
    monkeypatch.setattr(market_data, "now_kst", lambda: clock["now"])
    fake_now_text = lambda: clock["now"].isoformat(timespec="seconds")  # noqa: E731
    from app.routers import auto_orders, mock
    for module in (db, auto_orders, mock):
        monkeypatch.setattr(module, "now_text", fake_now_text)
    with TestClient(main.app) as c:
        add_user("mom1")
        login(c, "mom1")
        c.clock = clock
        yield c


def next_day(client, day, o, h, l, c):
    BARS.append((day, o, h, l, c))
    client.clock["now"] = datetime.fromisoformat(f"{day}T17:00:00+09:00")


def setup_order(client, target=110000, stop=90000, qty=10):
    assert client.post("/api/mock/orders", json={"code": "005930", "side": "buy", "quantity": qty}).status_code == 201
    r = client.post("/api/mock/auto-orders",
                    json={"code": "005930", "quantity": qty, "target_price": target, "stop_price": stop})
    assert r.status_code == 201, r.text


def test_target_sells_next_day(client):
    setup_order(client)
    next_day(client, "2026-12-29", 100000, 105000, 99000, 104000)
    assert client.get("/api/mock/auto-orders").json()["items"][0]["status"] == "active"

    next_day(client, "2026-12-30", 104000, 111000, 103000, 109000)
    item = client.get("/api/mock/auto-orders").json()["items"][0]
    assert item["status"] == "done" and item["result"] == "target" and item["done_price"] == 110000
    a = client.get("/api/mock/account").json()
    assert a["positions"] == [] and a["cash"] == 10_000_000 + 10 * 10000
    t = client.get("/api/mock/trades").json()["items"][0]
    assert t["side"] == "sell" and t["reason"] == "auto_target" and t["traded_at"].startswith("2026-12-30")


def test_both_hit_same_day_sells_at_stop(client):
    setup_order(client)
    next_day(client, "2026-12-29", 100000, 115000, 85000, 100000)
    item = client.get("/api/mock/auto-orders").json()["items"][0]
    assert item["result"] == "stop" and item["done_price"] == 90000
    assert client.get("/api/mock/account").json()["cash"] == 10_000_000 - 10 * 10000


def test_unsettled_day_is_not_used(client):
    setup_order(client)
    BARS.append(("2026-12-29", 100000, 120000, 99000, 119000))
    client.clock["now"] = datetime(2026, 12, 29, 11, 0, tzinfo=KST)  # 장 중
    assert client.get("/api/mock/auto-orders").json()["items"][0]["status"] == "active"


def test_rules_on_create(client):
    r = client.post("/api/mock/auto-orders",
                    json={"code": "005930", "quantity": 1, "target_price": 110000, "stop_price": 90000})
    assert r.status_code == 400  # 가진 주식 없음
    client.post("/api/mock/orders", json={"code": "005930", "side": "buy", "quantity": 1})
    r = client.post("/api/mock/auto-orders",
                    json={"code": "005930", "quantity": 1, "target_price": 90000, "stop_price": 110000})
    assert r.status_code == 400 and r.json()["detail"] == "손절가는 목표가보다 낮아야 해요"
    r = client.post("/api/mock/auto-orders",
                    json={"code": "005930", "quantity": 2, "target_price": 110000, "stop_price": 90000})
    assert r.status_code == 400


def test_cancel(client):
    setup_order(client)
    oid = client.get("/api/mock/auto-orders").json()["items"][0]["id"]
    assert client.delete(f"/api/mock/auto-orders/{oid}").status_code == 204
    assert client.delete(f"/api/mock/auto-orders/{oid}").status_code == 404
    next_day(client, "2026-12-29", 100000, 120000, 99000, 119000)
    item = client.get("/api/mock/auto-orders").json()["items"][0]
    assert item["status"] == "stopped"
    assert len(client.get("/api/mock/account").json()["positions"]) == 1  # 팔리지 않음


def test_sold_by_hand_before_trigger(client):
    setup_order(client)
    client.post("/api/mock/orders", json={"code": "005930", "side": "sell", "quantity": 10})
    next_day(client, "2026-12-29", 100000, 120000, 99000, 119000)
    item = client.get("/api/mock/auto-orders").json()["items"][0]
    assert item["status"] == "stopped" and item["result"] == "no_shares"
