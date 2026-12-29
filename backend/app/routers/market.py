"""시장 순위: 거래대금·시가총액·많이 오른·많이 내린 종목 (한국거래소 공식 하루 시세)."""

import sqlite3

from fastapi import APIRouter, Depends, Query

from .. import market_data
from ..db import get_db

router = APIRouter(prefix="/api/market", tags=["market"])

ORDER = {
    "amount": "q.amount DESC",  # 거래대금 (많이 거래된)
    "marcap": "q.marcap DESC",  # 시가총액 (큰 회사)
    "up": "q.change_rate DESC",  # 많이 오른
    "down": "q.change_rate ASC",  # 많이 내린
}


@router.get("/rankings")
def rankings(
    sort: str = Query("amount", pattern="^(amount|marcap|up|down)$"),
    limit: int = Query(20, ge=1, le=100),
    conn: sqlite3.Connection = Depends(get_db),
):
    market_data.refresh_stock_list(conn)
    market_data.refresh_market(conn)
    where = "q.volume > 0"
    if sort == "up":
        where += " AND q.change_rate > 0"
    elif sort == "down":
        where += " AND q.change_rate < 0"
    rows = conn.execute(
        f"""SELECT q.code, s.name, s.market, q.close AS price, q.change, q.change_rate,
                   q.volume, q.amount, q.marcap, q.as_of
            FROM market_quotes q JOIN stocks s ON s.code = q.code
            WHERE {where} ORDER BY {ORDER[sort]}, q.code LIMIT ?""",
        (limit,),
    ).fetchall()
    as_of = rows[0]["as_of"] if rows else None
    items = [{k: r[k] for k in r.keys() if k != "as_of"} for r in rows]
    for i in items:
        i["change_rate"] = round(i["change_rate"], 2)
    return {"sort": sort, "items": items, **market_data.price_status(conn, market_data.MARKET_KEY, as_of)}
