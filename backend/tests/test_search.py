from datetime import timedelta

import pytest

from app import config, db, market_data
from app.routers.stocks import search_stocks

SAMPLE = [
    ("005930", "삼성전자", "KOSPI"),
    ("005935", "삼성전자우", "KOSPI"),
    ("028260", "삼성물산", "KOSPI"),
    ("000660", "SK하이닉스", "KOSPI"),
    ("069500", "KODEX 200", "ETF"),
    ("102780", "KODEX 삼성그룹", "ETF"),
    ("123456", "100%테스트", "KOSDAQ"),
] + [(f"9{i:05d}", f"기타{i}", "KOSDAQ") for i in range(1000)]


@pytest.fixture
def conn(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    db.init_db()
    c = db.connect()
    yield c
    c.close()


@pytest.fixture
def downloads(monkeypatch):
    calls = {"n": 0, "fail": False}

    def fake():
        calls["n"] += 1
        if calls["fail"]:
            raise ConnectionError("인터넷 끊김")
        return SAMPLE

    monkeypatch.setattr(market_data, "_download_stock_list", fake)
    return calls


def test_search_by_name_and_code(conn, downloads):
    market_data.refresh_stock_list(conn)
    names = [r["name"] for r in search_stocks(conn, "삼성")]
    assert names[:3] == ["삼성물산", "삼성전자", "삼성전자우"]  # 이름이 '삼성'으로 시작하는 주식 먼저
    assert "KODEX 삼성그룹" in names  # 이름 중간에 있어도 찾음
    assert search_stocks(conn, "005930")[0]["name"] == "삼성전자"
    assert [r["code"] for r in search_stocks(conn, "0059")] == ["005930", "005935"]


def test_exact_name_first_and_case_insensitive(conn, downloads):
    market_data.refresh_stock_list(conn)
    assert search_stocks(conn, "삼성전자")[0]["code"] == "005930"
    assert search_stocks(conn, "sk하이닉스")[0]["code"] == "000660"
    assert search_stocks(conn, "kodex")[0]["market"] == "ETF"


def test_special_characters_are_literal(conn, downloads):
    market_data.refresh_stock_list(conn)
    assert [r["code"] for r in search_stocks(conn, "%")] == ["123456"]
    assert search_stocks(conn, "_") == []
    assert search_stocks(conn, "   ") == []


def test_list_downloaded_once_per_day(conn, downloads):
    market_data.refresh_stock_list(conn)
    market_data.refresh_stock_list(conn)
    assert downloads["n"] == 1
    status = market_data.stock_list_status(conn)
    assert status["stale"] is False
    assert status["as_of"] == market_data.now_kst().date().isoformat()


def test_downloads_again_next_day(conn, downloads, monkeypatch):
    market_data.refresh_stock_list(conn)
    tomorrow = market_data.now_kst() + timedelta(days=1)
    monkeypatch.setattr(market_data, "now_kst", lambda: tomorrow)
    market_data.refresh_stock_list(conn)
    assert downloads["n"] == 2


def test_failure_keeps_old_list_and_marks_stale(conn, downloads, monkeypatch):
    market_data.refresh_stock_list(conn)
    tomorrow = market_data.now_kst() + timedelta(days=1)
    monkeypatch.setattr(market_data, "now_kst", lambda: tomorrow)
    downloads["fail"] = True
    market_data.refresh_stock_list(conn)

    assert search_stocks(conn, "삼성전자")[0]["code"] == "005930"  # 예전 목록으로 계속 검색됨
    status = market_data.stock_list_status(conn)
    assert status["stale"] is True
    assert status["as_of"] != tomorrow.date().isoformat()  # 기준 날짜는 마지막 성공한 날

    market_data.refresh_stock_list(conn)  # 10분 안에는 다시 시도하지 않음
    assert downloads["n"] == 2
