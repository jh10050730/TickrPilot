"""종목 검색."""

import sqlite3

from fastapi import APIRouter, Depends, Query

from .. import market_data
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
