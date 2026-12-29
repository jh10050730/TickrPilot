"""내 종목: 산 가격과 수량을 넣고 손익을 본다 (사람별)."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from .. import market_data
from ..auth import current_user
from ..db import get_db, now_text
from ..pnl import holding_pnl, total_pnl
from .stocks import get_stock, latest_quote

router = APIRouter(prefix="/api", tags=["holdings"])

MAX_NUMBER = 10**12


class HoldingBody(BaseModel):
    code: str
    buy_price: int = Field(gt=0, lt=MAX_NUMBER)
    quantity: int = Field(gt=0, lt=MAX_NUMBER)


class HoldingUpdate(BaseModel):
    buy_price: int = Field(gt=0, lt=MAX_NUMBER)
    quantity: int = Field(gt=0, lt=MAX_NUMBER)


def _holdings_with_pnl(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = conn.execute(
        """SELECT h.id, h.code, s.name, s.market, h.buy_price, h.quantity
           FROM holdings h JOIN stocks s ON s.code = h.code
           WHERE h.user_id = ? ORDER BY h.created_at, h.id""",
        (user_id,),
    ).fetchall()
    items = []
    for r in rows:
        market_data.refresh_prices(conn, r["code"])
        quote = latest_quote(conn, r["code"])
        items.append({**dict(r), **quote, **holding_pnl(r["buy_price"], r["quantity"], quote["price"])})
    return items


@router.get("/holdings")
def list_holdings(user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    return {"items": _holdings_with_pnl(conn, user["id"])}


@router.post("/holdings", status_code=201)
def add_holding(body: HoldingBody, user: dict = Depends(current_user),
                conn: sqlite3.Connection = Depends(get_db)):
    get_stock(conn, body.code)
    now = now_text()
    try:
        cur = conn.execute(
            """INSERT INTO holdings (user_id, code, buy_price, quantity, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user["id"], body.code, body.buy_price, body.quantity, now, now),
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "이미 내 종목에 있어요. 목록에서 고쳐 주세요")
    return {"id": cur.lastrowid}


@router.put("/holdings/{holding_id}")
def update_holding(holding_id: int, body: HoldingUpdate, user: dict = Depends(current_user),
                   conn: sqlite3.Connection = Depends(get_db)):
    cur = conn.execute(
        "UPDATE holdings SET buy_price = ?, quantity = ?, updated_at = ? WHERE id = ? AND user_id = ?",
        (body.buy_price, body.quantity, now_text(), holding_id, user["id"]),
    )
    if cur.rowcount == 0:
        raise HTTPException(404, "내 종목에 없어요")
    return {"ok": True}


@router.delete("/holdings/{holding_id}", status_code=204)
def delete_holding(holding_id: int, user: dict = Depends(current_user),
                   conn: sqlite3.Connection = Depends(get_db)):
    cur = conn.execute("DELETE FROM holdings WHERE id = ? AND user_id = ?", (holding_id, user["id"]))
    if cur.rowcount == 0:
        raise HTTPException(404, "내 종목에 없어요")
    return Response(status_code=204)


@router.get("/summary")
def summary(user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    """홈 화면: 전체 손익과 종목별 상태."""
    items = _holdings_with_pnl(conn, user["id"])
    dates = [i["as_of"] for i in items if i["as_of"]]
    return {
        "total": total_pnl(items),
        "items": items,
        "as_of": min(dates) if dates else None,  # 가장 오래된 기준 날짜
        "stale": any(i["stale"] for i in items),
    }
