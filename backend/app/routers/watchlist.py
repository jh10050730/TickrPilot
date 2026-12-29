"""관심 종목: 보기, 추가, 삭제."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from .. import market_data
from ..db import get_db
from .stocks import get_stock, latest_quote

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


class AddBody(BaseModel):
    code: str


@router.get("")
def list_watchlist(conn: sqlite3.Connection = Depends(get_db)):
    rows = conn.execute(
        """SELECT w.code, s.name, s.market FROM watchlist w
           JOIN stocks s ON s.code = w.code ORDER BY w.added_at"""
    ).fetchall()
    items = []
    for r in rows:
        market_data.refresh_prices(conn, r["code"])
        items.append({**dict(r), **latest_quote(conn, r["code"])})
    return {"items": items}


@router.post("", status_code=201)
def add(body: AddBody, conn: sqlite3.Connection = Depends(get_db)):
    stock = get_stock(conn, body.code)
    exists = conn.execute("SELECT 1 FROM watchlist WHERE code = ?", (body.code,)).fetchone()
    if exists:
        raise HTTPException(409, "이미 관심 종목에 있어요")
    conn.execute(
        "INSERT INTO watchlist (code, added_at) VALUES (?, ?)",
        (body.code, market_data.now_kst().isoformat(timespec="seconds")),
    )
    return dict(stock)


@router.delete("/{code}", status_code=204)
def remove(code: str, conn: sqlite3.Connection = Depends(get_db)):
    cur = conn.execute("DELETE FROM watchlist WHERE code = ?", (code,))
    if cur.rowcount == 0:
        raise HTTPException(404, "관심 종목에 없어요")
    return Response(status_code=204)
