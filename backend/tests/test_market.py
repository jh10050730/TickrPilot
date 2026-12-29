from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app import auth, config, db, main, market_data
from conftest import add_user, login

KST = market_data.KST
ROWS = [
    # code, close, change, rate, volume, amount, marcap
    ("005930", 181100, 2400, 1.34, 100, 9_000, 1_000_000),
    ("000660", 1157000, 23000, 2.03, 100, 5_000, 800_000),
    ("035420", 157700, -3100, -1.93, 100, 1_000, 25_000),
    ("999990", 1000, 300, 30.0, 0, 0, 10),  # 거래 없음 → 빠짐
]


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(config, "SECRET_KEY", "s")
    auth._failed.clear()
    db.init_db()
    with db.connect() as c:
        for code, name in [("005930", "삼성전자"), ("000660", "SK하이닉스"), ("035420", "NAVER"), ("999990", "거래없음")]:
            c.execute("INSERT INTO stocks VALUES (?, ?, 'KOSPI', NULL)", (code, name))
    monkeypatch.setattr(market_data, "refresh_stock_list", lambda conn: None)
    calls = {"n": 0, "fail": False}

    def fake_download():
        calls["n"] += 1
        if calls["fail"]:
            raise ConnectionError("KRX 응답 없음")
        return "2026-12-29", ROWS

    monkeypatch.setattr(market_data, "_download_market", fake_download)
    clock = {"now": datetime(2026, 12, 30, 8, 0, tzinfo=KST)}
    monkeypatch.setattr(market_data, "now_kst", lambda: clock["now"])
    with TestClient(main.app) as c:
        add_user("mom1")
        login(c, "mom1")
        c.calls, c.clock = calls, clock
        yield c


def names(r):
    return [i["name"] for i in r.json()["items"]]


def test_rankings(client):
    assert names(client.get("/api/market/rankings?sort=amount")) == ["삼성전자", "SK하이닉스", "NAVER"]
    assert names(client.get("/api/market/rankings?sort=marcap")) == ["삼성전자", "SK하이닉스", "NAVER"]
    assert names(client.get("/api/market/rankings?sort=up")) == ["SK하이닉스", "삼성전자"]
    assert names(client.get("/api/market/rankings?sort=down")) == ["NAVER"]
    r = client.get("/api/market/rankings?sort=amount&limit=1").json()
    assert r["items"][0] == {"code": "005930", "name": "삼성전자", "market": "KOSPI", "price": 181100,
                             "change": 2400, "change_rate": 1.34, "volume": 100, "amount": 9000,
                             "marcap": 1000000}
    assert r["as_of"] == "2026-12-29" and r["stale"] is False


def test_downloaded_once(client):
    for _ in range(3):
        client.get("/api/market/rankings")
    assert client.calls["n"] == 1


def test_failure_keeps_last_and_marks_stale(client):
    client.get("/api/market/rankings")
    client.calls["fail"] = True
    client.clock["now"] = datetime(2026, 12, 30, 17, 0, tzinfo=KST)  # 새로 받아야 할 때
    r = client.get("/api/market/rankings").json()
    assert r["stale"] is True and r["as_of"] == "2026-12-29" and len(r["items"]) == 3


def test_bad_sort_and_login(client):
    assert client.get("/api/market/rankings?sort=hot").status_code == 422
    client.cookies.clear()
    assert client.get("/api/market/rankings").status_code == 401
