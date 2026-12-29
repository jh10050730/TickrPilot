"""FinanceDataReader에서 데이터를 받아 DB에 저장한다. 같은 데이터는 다시 받지 않는다."""

import sqlite3
import threading
from datetime import datetime, timedelta, timezone

import FinanceDataReader as fdr

KST = timezone(timedelta(hours=9))  # 한국은 서머타임이 없어 고정 +9시간
LIST_KEY = "__LIST__"  # fetch_log에서 종목 목록을 가리키는 이름
RETRY_AFTER_FAIL = timedelta(minutes=10)  # 실패 뒤 다시 시도할 때까지 기다리는 시간

MARKET_NAMES = {"KOSPI": "KOSPI", "KOSDAQ": "KOSDAQ", "KOSDAQ GLOBAL": "KOSDAQ"}


def now_kst() -> datetime:
    return datetime.now(KST)


def _parse(ts: str | None) -> datetime | None:
    return datetime.fromisoformat(ts) if ts else None


def _log_attempt(conn: sqlite3.Connection, key: str, error: str | None) -> None:
    now = now_kst().isoformat(timespec="seconds")
    if error is None:
        conn.execute(
            """INSERT INTO fetch_log (code, last_attempt_at, last_success_at, last_error)
               VALUES (?, ?, ?, NULL)
               ON CONFLICT(code) DO UPDATE SET last_attempt_at=excluded.last_attempt_at,
                   last_success_at=excluded.last_success_at, last_error=NULL""",
            (key, now, now),
        )
    else:
        conn.execute(
            """INSERT INTO fetch_log (code, last_attempt_at, last_error) VALUES (?, ?, ?)
               ON CONFLICT(code) DO UPDATE SET last_attempt_at=excluded.last_attempt_at,
                   last_error=excluded.last_error""",
            (key, now, error[:500]),
        )


def _download_stock_list() -> list[tuple[str, str, str]]:
    """(코드, 이름, 시장) 목록. 코스피·코스닥 주식 + ETF."""
    rows: list[tuple[str, str, str]] = []
    krx = fdr.StockListing("KRX")
    for code, name, market in zip(krx["Code"], krx["Name"], krx["Market"]):
        if market in MARKET_NAMES:
            rows.append((str(code), str(name), MARKET_NAMES[market]))
    etf = fdr.StockListing("ETF/KR")
    for code, name in zip(etf["Symbol"], etf["Name"]):
        rows.append((str(code), str(name), "ETF"))
    if len(rows) < 1000:  # 목록이 비정상적으로 짧으면 저장하지 않는다
        raise ValueError(f"종목 목록이 너무 짧아요 ({len(rows)}개)")
    return rows


def refresh_stock_list(conn: sqlite3.Connection) -> None:
    """종목 목록을 하루에 한 번만 새로 받는다. 실패하면 기록만 남기고 기존 목록을 그대로 둔다."""
    log = conn.execute("SELECT * FROM fetch_log WHERE code = ?", (LIST_KEY,)).fetchone()
    now = now_kst()
    if log:
        success = _parse(log["last_success_at"])
        attempt = _parse(log["last_attempt_at"])
        if success and success.date() == now.date():
            return  # 오늘 이미 받음
        if log["last_error"] and attempt and now - attempt < RETRY_AFTER_FAIL:
            return  # 방금 실패했으니 잠시 기다림

    try:
        rows = _download_stock_list()
    except Exception as e:
        _log_attempt(conn, LIST_KEY, f"{type(e).__name__}: {e}")
        conn.commit()
        return

    stamp = now.isoformat(timespec="seconds")
    conn.executemany(
        """INSERT INTO stocks (code, name, market, updated_at) VALUES (?, ?, ?, ?)
           ON CONFLICT(code) DO UPDATE SET name=excluded.name, market=excluded.market,
               updated_at=excluded.updated_at""",
        [(c, n, m, stamp) for c, n, m in rows],
    )
    _log_attempt(conn, LIST_KEY, None)
    conn.commit()


# ---------------------------------------------------------------- 일별 주가

MARKET_OPEN = (9, 0)
SETTLED_AT = (16, 0)  # 장 마감(15:30) 뒤 데이터가 확정되는 시각으로 본다
INTRADAY_REFRESH = timedelta(minutes=30)  # 장 중에는 30분에 한 번만 새로 받는다
FIRST_FETCH_DAYS = 400  # 처음 받을 때 1년치 + 여유


def _at(day: datetime, hm: tuple[int, int]) -> datetime:
    return day.replace(hour=hm[0], minute=hm[1], second=0, microsecond=0)


def needs_price_fetch(last_success: datetime | None, now: datetime) -> bool:
    """이미 받은 데이터로 충분한지 판단한다."""
    if last_success is None:
        return True
    today_settle = _at(now, SETTLED_AT)
    settle_point = today_settle if now >= today_settle else today_settle - timedelta(days=1)
    if last_success < settle_point:
        return True  # 확정된 날의 데이터를 아직 못 받음
    is_market_hours = now.weekday() < 5 and _at(now, MARKET_OPEN) <= now < today_settle
    return is_market_hours and now - last_success >= INTRADAY_REFRESH


PYKRX_COLUMNS = {"시가": "Open", "고가": "High", "저가": "Low", "종가": "Close", "거래량": "Volume"}


def _download_prices(code: str, start: str, market: str):
    """공식 종가(한국거래소 기준)를 받는다.

    FinanceDataReader 기본 출처는 종가가 공식값과 자주 달라서 쓰지 않는다 (2026-12-29 확인).
    - 주식: FinanceDataReader의 KRX 출처
    - ETF: KRX 출처가 지원하지 않아 pykrx
    """
    if market == "ETF":
        from pykrx import stock as pykrx_stock

        end = now_kst().strftime("%Y%m%d")
        df = pykrx_stock.get_etf_ohlcv_by_date(start.replace("-", ""), end, code)
        return df.rename(columns=PYKRX_COLUMNS)
    return fdr.DataReader(f"KRX:{code}", start)


# 같은 종목을 동시에 두 번 받지 않도록 (상세와 그래프 요청이 함께 들어온다)
_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def _lock_for(code: str) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(code, threading.Lock())


def refresh_prices(conn: sqlite3.Connection, code: str) -> None:
    """필요할 때만 주가를 받는다. 저장된 마지막 날짜부터 받아서(확정 전 값 덮어쓰기) 새 날짜를 더한다."""
    with _lock_for(code):
        _refresh_prices(conn, code)


def _refresh_prices(conn: sqlite3.Connection, code: str) -> None:
    conn.commit()  # 다른 요청이 방금 저장한 내용을 보기 위해 읽기 상태를 새로 시작
    log = conn.execute("SELECT * FROM fetch_log WHERE code = ?", (code,)).fetchone()
    now = now_kst()
    last_success = _parse(log["last_success_at"]) if log else None
    if log and log["last_error"]:
        attempt = _parse(log["last_attempt_at"])
        if attempt and now - attempt < RETRY_AFTER_FAIL:
            return
    if not needs_price_fetch(last_success, now):
        return

    row = conn.execute("SELECT MAX(date) AS d FROM daily_prices WHERE code = ?", (code,)).fetchone()
    start = row["d"] or (now - timedelta(days=FIRST_FETCH_DAYS)).date().isoformat()
    stock = conn.execute("SELECT market FROM stocks WHERE code = ?", (code,)).fetchone()
    market = stock["market"] if stock else ""

    try:
        df = _download_prices(code, start, market)
        rows = []
        for idx, r in df.iterrows():
            if any(r[k] != r[k] for k in ("Open", "High", "Low", "Close")):  # NaN 은 건너뜀
                continue
            vol = r["Volume"] if r["Volume"] == r["Volume"] else 0
            rows.append(
                (code, idx.date().isoformat(), int(r["Open"]), int(r["High"]), int(r["Low"]),
                 int(r["Close"]), int(vol))
            )
        if not rows:
            # 받은 것이 하나도 없으면(출처 오류) 성공으로 치지 않는다 → 10분 뒤 다시 시도
            raise ValueError("빈 데이터")
    except Exception as e:
        _log_attempt(conn, code, f"{type(e).__name__}: {e}")
        conn.commit()
        return

    conn.executemany(
        """INSERT INTO daily_prices (code, date, open, high, low, close, volume)
           VALUES (?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(code, date) DO UPDATE SET open=excluded.open, high=excluded.high,
               low=excluded.low, close=excluded.close, volume=excluded.volume""",
        rows,
    )
    _log_attempt(conn, code, None)
    conn.commit()


def price_status(conn: sqlite3.Connection, code: str, last_date: str | None) -> dict:
    """기준 날짜, 업데이트 실패 여부, 오늘 값이 확정 전인지."""
    log = conn.execute("SELECT * FROM fetch_log WHERE code = ?", (code,)).fetchone()
    now = now_kst()
    provisional = False
    if last_date == now.date().isoformat() and log and log["last_success_at"]:
        provisional = _parse(log["last_success_at"]) < _at(now, SETTLED_AT)
    return {
        "as_of": last_date,
        "stale": bool(log and log["last_error"]),
        "provisional": provisional,
    }


def stock_list_status(conn: sqlite3.Connection) -> dict:
    """목록을 마지막으로 받은 날짜와 마지막 시도가 실패했는지."""
    log = conn.execute("SELECT * FROM fetch_log WHERE code = ?", (LIST_KEY,)).fetchone()
    success = _parse(log["last_success_at"]) if log else None
    return {
        "as_of": success.date().isoformat() if success else None,
        "stale": bool(log and log["last_error"]),
    }


# ---------------------------------------------------------------- 전체 종목 시세 (순위용)

MARKET_KEY = "__MARKET__"  # fetch_log에서 전체 종목 시세를 가리키는 이름


def _download_market() -> tuple[str, list[tuple]]:
    """한국거래소 전체 종목 하루 시세 (기준 날짜, 행 목록). 코스피·코스닥 주식만 (ETF 제외)."""
    from FinanceDataReader.krx._http import krx_last_trading_date

    as_of = krx_last_trading_date().date().isoformat()
    df = fdr.StockListing("KRX")
    rows = []
    for r in df.itertuples(index=False):
        if r.Market not in MARKET_NAMES:
            continue
        values = (r.Close, r.Changes, r.ChangesRatio, r.Volume, r.Amount, r.Marcap)
        if any(v != v for v in values):  # NaN
            continue
        rows.append((str(r.Code), int(r.Close), int(r.Changes), float(r.ChangesRatio),
                     int(r.Volume), int(r.Amount), int(r.Marcap)))
    if len(rows) < 1000:
        raise ValueError(f"시세 목록이 너무 짧아요 ({len(rows)}개)")
    return as_of, rows


def refresh_market(conn: sqlite3.Connection) -> None:
    """전체 시세를 필요할 때만 받는다 (장 중 30분마다, 장 끝난 뒤 한 번). 실패하면 기존 값을 둔다."""
    with _lock_for(MARKET_KEY):
        conn.commit()
        log = conn.execute("SELECT * FROM fetch_log WHERE code = ?", (MARKET_KEY,)).fetchone()
        now = now_kst()
        if log and log["last_error"]:
            attempt = _parse(log["last_attempt_at"])
            if attempt and now - attempt < RETRY_AFTER_FAIL:
                return
        if not needs_price_fetch(_parse(log["last_success_at"]) if log else None, now):
            return
        try:
            as_of, rows = _download_market()
        except Exception as e:
            _log_attempt(conn, MARKET_KEY, f"{type(e).__name__}: {e}")
            conn.commit()
            return
        conn.execute("DELETE FROM market_quotes")
        conn.executemany(
            """INSERT INTO market_quotes (code, close, change, change_rate, volume, amount, marcap, as_of)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [(*r, as_of) for r in rows],
        )
        _log_attempt(conn, MARKET_KEY, None)
        conn.commit()
