"""관심 종목: 사람마다 따로 보기, 추가, 삭제."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from .. import market_data
from ..auth import current_user
from ..db import get_db, now_text
from .stocks import get_stock, latest_quote

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


class AddBody(BaseModel):
    code: str


@router.get("")
def list_watchlist(user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    rows = conn.execute(
        """SELECT w.code, s.name, s.market FROM watchlist w
           JOIN stocks s ON s.code = w.code
           WHERE w.user_id = ? ORDER BY w.added_at, w.rowid""",
        (user["id"],),
    ).fetchall()
    items = []
    for r in rows:
        market_data.refresh_prices(conn, r["code"])
        items.append({**dict(r), **latest_quote(conn, r["code"])})
    return {"items": items}


@router.post("", status_code=201)
def add(body: AddBody, user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    stock = get_stock(conn, body.code)
    exists = conn.execute(
        "SELECT 1 FROM watchlist WHERE user_id = ? AND code = ?", (user["id"], body.code)
    ).fetchone()
    if exists:
        raise HTTPException(409, "이미 관심 종목에 있어요")
    conn.execute(
        "INSERT INTO watchlist (user_id, code, added_at) VALUES (?, ?, ?)",
        (user["id"], body.code, now_text()),
    )
    return dict(stock)


@router.delete("/{code}", status_code=204)
def remove(code: str, user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    cur = conn.execute("DELETE FROM watchlist WHERE user_id = ? AND code = ?", (user["id"], code))
    if cur.rowcount == 0:
        raise HTTPException(404, "관심 종목에 없어요")
    return Response(status_code=204)
