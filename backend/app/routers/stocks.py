"""종목 검색, 종목 상세, 그래프용 주가."""

import sqlite3
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import market_data
from ..auth import current_user
from ..db import get_db

router = APIRouter(prefix="/api/stocks", tags=["stocks"])

SEARCH_LIMIT = 30


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_stocks(conn: sqlite3.Connection, q: str) -> list[dict]:
    """종목코드 앞부분 또는 종목명 일부로 찾는다. 정확히 맞는 것, 앞부분이 맞는 것 순서."""
    q = q.strip()
    if not q:
        return []
    like = _escape_like(q)
    rows = conn.execute(
        r"""SELECT code, name, market FROM stocks
            WHERE code LIKE ? ESCAPE '\' OR name LIKE ? ESCAPE '\'
            ORDER BY
              CASE
                WHEN code = ? OR name = ? COLLATE NOCASE THEN 0
                WHEN name LIKE ? ESCAPE '\' THEN 1
                WHEN code LIKE ? ESCAPE '\' THEN 2
                ELSE 3
              END,
              CASE market WHEN 'ETF' THEN 1 ELSE 0 END,
              length(name), name
            LIMIT ?""",
        (f"{like}%", f"%{like}%", q, q, f"{like}%", f"{like}%", SEARCH_LIMIT),
    ).fetchall()
    return [dict(r) for r in rows]


@router.get("/search")
def search(q: str = Query("", max_length=50), conn: sqlite3.Connection = Depends(get_db)):
    market_data.refresh_stock_list(conn)
    return {"items": search_stocks(conn, q), **market_data.stock_list_status(conn)}


PERIOD_DAYS = {"1m": 31, "3m": 92, "1y": 366}


def get_stock(conn: sqlite3.Connection, code: str) -> sqlite3.Row:
    stock = conn.execute("SELECT code, name, market FROM stocks WHERE code = ?", (code,)).fetchone()
    if stock is None:
        market_data.refresh_stock_list(conn)
        stock = conn.execute("SELECT code, name, market FROM stocks WHERE code = ?", (code,)).fetchone()
    if stock is None:
        raise HTTPException(404, "없는 종목이에요")
    return stock


def latest_quote(conn: sqlite3.Connection, code: str) -> dict:
    """최근 가격과 그 전 거래일 대비 변화. 데이터가 없으면 가격은 None (가짜 값을 넣지 않는다)."""
    last_two = conn.execute(
        "SELECT date, close FROM daily_prices WHERE code = ? ORDER BY date DESC LIMIT 2", (code,)
    ).fetchall()
    price = last_two[0]["close"] if last_two else None
    change = change_rate = None
    if len(last_two) == 2 and last_two[1]["close"]:
        prev = last_two[1]["close"]
        change = price - prev
        change_rate = round(change / prev * 100, 2)
    last_date = last_two[0]["date"] if last_two else None
    return {
        "price": price,
        "change": change,
        "change_rate": change_rate,
        **market_data.price_status(conn, code, last_date),
    }


@router.get("/{code}")
def stock_detail(code: str, user: dict = Depends(current_user),
                 conn: sqlite3.Connection = Depends(get_db)):
    stock = get_stock(conn, code)
    market_data.refresh_prices(conn, code)
    in_watchlist = conn.execute(
        "SELECT 1 FROM watchlist WHERE user_id = ? AND code = ?", (user["id"], code)
    ).fetchone()
    return {**dict(stock), **latest_quote(conn, code), "in_watchlist": in_watchlist is not None}


@router.get("/{code}/prices")
def stock_prices(
    code: str,
    period: str = Query("3m", pattern="^(1m|3m|1y)$"),
    conn: sqlite3.Connection = Depends(get_db),
):
    get_stock(conn, code)
    market_data.refresh_prices(conn, code)
    since = (market_data.now_kst() - timedelta(days=PERIOD_DAYS[period])).date().isoformat()
    rows = conn.execute(
        """SELECT date, open, high, low, close, volume FROM daily_prices
           WHERE code = ? AND date >= ? ORDER BY date""",
        (code, since),
    ).fetchall()
    last = conn.execute("SELECT MAX(date) AS d FROM daily_prices WHERE code = ?", (code,)).fetchone()
    return {
        "code": code,
        "period": period,
        "candles": [dict(r) for r in rows],
        **market_data.price_status(conn, code, last["d"]),
    }


@router.get("/{code}/analysis")
def stock_analysis(code: str, conn: sqlite3.Connection = Depends(get_db)):
    """가격 흐름 분석 (참고용). 데이터가 모자라면 result가 null."""
    from ..analysis import analyze

    get_stock(conn, code)
    market_data.refresh_prices(conn, code)
    rows = conn.execute(
        "SELECT date, close FROM daily_prices WHERE code = ? ORDER BY date", (code,)
    ).fetchall()
    last_date = rows[-1]["date"] if rows else None
    return {
        "code": code,
        "result": analyze([r["close"] for r in rows]),
        **market_data.price_status(conn, code, last_date),
    }
