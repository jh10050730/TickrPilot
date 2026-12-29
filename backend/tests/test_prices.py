import threading
import time
from datetime import datetime

import pandas as pd
import pytest

from app import config, db, market_data
from app.market_data import KST, needs_price_fetch
from app.routers.stocks import latest_quote


def kst(y, m, d, hh=0, mm=0):
    return datetime(y, m, d, hh, mm, tzinfo=KST)


# 2026-12-28 월, 12-29 화, 2027-01-02 토
class TestNeedsFetch:
    def test_first_time(self):
        assert needs_price_fetch(None, kst(2026, 12, 29, 10))

    def test_after_close_fetched_once(self):
        assert not needs_price_fetch(kst(2026, 12, 29, 16, 5), kst(2026, 12, 29, 20))

    def test_after_close_with_only_intraday_data(self):
        assert needs_price_fetch(kst(2026, 12, 29, 15, 0), kst(2026, 12, 29, 16, 1))

    def test_before_open_uses_yesterday_settled(self):
        assert not needs_price_fetch(kst(2026, 12, 28, 17), kst(2026, 12, 29, 8))
        assert needs_price_fetch(kst(2026, 12, 28, 15), kst(2026, 12, 29, 8))

    def test_intraday_every_30_minutes(self):
        assert not needs_price_fetch(kst(2026, 12, 29, 10, 0), kst(2026, 12, 29, 10, 29))
        assert needs_price_fetch(kst(2026, 12, 29, 10, 0), kst(2026, 12, 29, 10, 30))

    def test_weekend_no_repeat(self):
        assert not needs_price_fetch(kst(2027, 1, 2, 16, 30), kst(2027, 1, 3, 11))


@pytest.fixture
def conn(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    db.init_db()
    c = db.connect()
    c.execute("INSERT INTO stocks VALUES ('005930', '삼성전자', 'KOSPI', NULL)")
    c.commit()
    yield c
    c.close()


def frame(rows):
    idx = pd.to_datetime([r[0] for r in rows])
    return pd.DataFrame(
        [r[1:] for r in rows], index=idx, columns=["Open", "High", "Low", "Close", "Volume"]
    )


@pytest.fixture
def fake(monkeypatch):
    state = {"calls": [], "data": None, "fail": False, "now": kst(2026, 12, 29, 15, 0)}

    def download(code, start, market):
        state["calls"].append(start)
        state["market"] = market
        if state.get("slow"):
            time.sleep(0.3)
        if state["fail"]:
            raise ConnectionError("끊김")
        return state["data"]

    monkeypatch.setattr(market_data, "_download_prices", download)
    monkeypatch.setattr(market_data, "now_kst", lambda: state["now"])
    return state


def test_provisional_then_settled(conn, fake):
    fake["data"] = frame([("2026-12-28", 180800, 182600, 178500, 179100, 100),
                          ("2026-12-29", 179000, 181800, 178300, 180600, 50)])
    market_data.refresh_prices(conn, "005930")
    q = latest_quote(conn, "005930")
    assert q["price"] == 180600 and q["as_of"] == "2026-12-29"
    assert q["provisional"] is True
    assert q["change"] == 1500 and q["change_rate"] == 0.84

    # 장 마감 뒤: 마지막 저장 날짜부터 다시 받아 확정값으로 덮어씀
    fake["now"] = kst(2026, 12, 29, 16, 10)
    fake["data"] = frame([("2026-12-29", 179000, 181800, 178300, 181100, 60)])
    market_data.refresh_prices(conn, "005930")
    assert fake["calls"][-1] == "2026-12-29"
    q = latest_quote(conn, "005930")
    assert q["price"] == 181100 and q["provisional"] is False
    assert conn.execute("SELECT COUNT(*) FROM daily_prices").fetchone()[0] == 2

    # 같은 날 다시 열어도 다시 받지 않음
    market_data.refresh_prices(conn, "005930")
    assert len(fake["calls"]) == 2


def test_failure_keeps_last_value(conn, fake):
    fake["data"] = frame([("2026-12-28", 1, 1, 1, 179100, 1)])
    fake["now"] = kst(2026, 12, 28, 17)
    market_data.refresh_prices(conn, "005930")

    fake["now"] = kst(2026, 12, 29, 17)
    fake["fail"] = True
    market_data.refresh_prices(conn, "005930")
    q = latest_quote(conn, "005930")
    assert q["price"] == 179100 and q["as_of"] == "2026-12-28"
    assert q["stale"] is True


def test_no_data_means_no_price(conn, fake):
    fake["fail"] = True
    market_data.refresh_prices(conn, "005930")
    q = latest_quote(conn, "005930")
    assert q["price"] is None and q["change"] is None and q["as_of"] is None
    assert q["stale"] is True


def test_empty_download_counts_as_failure(conn, fake):
    """출처가 오류 대신 빈 표를 줄 때도 실패로 보고 10분 뒤 다시 시도한다 (실제로 있었던 일)."""
    fake["data"] = frame([])
    market_data.refresh_prices(conn, "005930")
    assert latest_quote(conn, "005930")["stale"] is True
    log = conn.execute("SELECT last_success_at, last_error FROM fetch_log").fetchone()
    assert log["last_success_at"] is None and log["last_error"]


def test_nan_rows_skipped(conn, fake):
    fake["data"] = frame([("2026-12-28", float("nan"), 1, 1, 1, 1),
                          ("2026-12-29", 2, 2, 2, 2, float("nan"))])
    market_data.refresh_prices(conn, "005930")
    rows = conn.execute("SELECT date, volume FROM daily_prices").fetchall()
    assert [tuple(r) for r in rows] == [("2026-12-29", 0)]


def test_detail_api_many_requests(conn, fake, monkeypatch):
    """요청이 여러 스레드에서 처리돼도 DB 오류가 나지 않아야 한다 (실제로 났던 버그)."""
    from fastapi.testclient import TestClient

    from app import auth, main
    from conftest import add_user, login

    monkeypatch.setattr(config, "SECRET_KEY", "s")
    auth._failed.clear()
    fake["data"] = frame([("2026-12-28", 1, 1, 1, 179100, 1), ("2026-12-29", 1, 1, 1, 181100, 1)])
    with TestClient(main.app) as client:
        add_user("mom1")
        login(client, "mom1")
        for _ in range(20):
            r = client.get("/api/stocks/005930")
            assert r.status_code == 200, r.text
            assert r.json()["price"] == 181100
        r = client.get("/api/stocks/005930/prices?period=1m")
        assert r.status_code == 200 and len(r.json()["candles"]) == 2


def test_market_passed_to_download(conn, fake):
    fake["data"] = frame([("2026-12-29", 1, 1, 1, 1, 1)])
    market_data.refresh_prices(conn, "005930")
    assert fake["market"] == "KOSPI"


def test_same_stock_downloaded_once_when_requests_overlap(conn, fake, tmp_path):
    """상세와 그래프 요청이 동시에 와도 한 번만 받는다."""
    fake["data"] = frame([("2026-12-29", 1, 1, 1, 1, 1)])
    fake["slow"] = True

    def worker():
        c = db.connect()
        market_data.refresh_prices(c, "005930")
        c.close()

    threads = [threading.Thread(target=worker) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(fake["calls"]) == 1


class TestRealSources:
    """실제 다운로드 함수가 출처를 맞게 고르고 칸 이름을 맞추는지 (인터넷 없이)."""

    def test_stock_uses_krx_source(self, monkeypatch):
        seen = {}

        def fake_reader(symbol, start):
            seen["symbol"] = symbol
            return frame([("2026-12-29", 1, 2, 3, 4, 5)])

        monkeypatch.setattr(market_data.fdr, "DataReader", fake_reader)
        df = market_data._download_prices("005930", "2026-12-01", "KOSPI")
        assert seen["symbol"] == "KRX:005930"
        assert int(df["Close"].iloc[-1]) == 4

    def test_etf_uses_pykrx_and_renames_columns(self, monkeypatch):
        from pykrx import stock as pykrx_stock

        seen = {}

        def fake_etf(start, end, code):
            seen.update(start=start, code=code)
            idx = pd.to_datetime(["2026-12-29"])
            return pd.DataFrame(
                [[81110.4, 79920, 81155, 79920, 81115, 17722051]], index=idx,
                columns=["NAV", "시가", "고가", "저가", "종가", "거래량"],
            )

        monkeypatch.setattr(pykrx_stock, "get_etf_ohlcv_by_date", fake_etf)
        df = market_data._download_prices("069500", "2026-12-01", "ETF")
        assert seen == {"start": "20261201", "code": "069500"}
        assert int(df["Close"].iloc[-1]) == 81115 and int(df["Volume"].iloc[-1]) == 17722051
