"""FinanceDataReader에서 데이터를 받아 DB에 저장한다. 같은 데이터는 다시 받지 않는다."""

import sqlite3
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


def stock_list_status(conn: sqlite3.Connection) -> dict:
    """목록을 마지막으로 받은 날짜와 마지막 시도가 실패했는지."""
    log = conn.execute("SELECT * FROM fetch_log WHERE code = ?", (LIST_KEY,)).fetchone()
    success = _parse(log["last_success_at"]) if log else None
    return {
        "as_of": success.date().isoformat() if success else None,
        "stale": bool(log and log["last_error"]),
    }
