"""모의 자동주문: 목표가(이만큼 오르면 팔기)·손절가(이만큼 내리면 팔기).

장이 끝나 확정된 하루 가격(고가·저가)을 보고 처리한다.
- 그날 저가가 손절가 이하이면 손절가로 판다.
- 그날 고가가 목표가 이상이면 목표가로 판다.
- 하루에 둘 다 닿으면 어느 쪽이 먼저였는지 알 수 없으므로 손절가로 처리한다.
- 시작가부터 이미 넘어서 있었다면(갭) 그날 시작가로 판다.
주문을 만든 다음 날의 가격부터 본다.
"""

import sqlite3
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from .. import market_data
from ..auth import current_user
from ..db import get_db, now_text
from .mock import execute_trade
from .stocks import get_stock

router = APIRouter(prefix="/api/mock/auto-orders", tags=["auto-orders"])


def decide(bar: dict, target: int, stop: int) -> tuple[str, int] | None:
    """하루 가격 하나로 처리 여부를 정한다. (이유, 체결가) 또는 None."""
    if bar["low"] <= stop:
        return "stop", bar["open"] if bar["open"] <= stop else stop
    if bar["high"] >= target:
        return "target", bar["open"] if bar["open"] >= target else target
    return None


def _settled(conn: sqlite3.Connection, code: str, date: str) -> bool:
    now = market_data.now_kst()
    today = now.date().isoformat()
    if date < today:
        return True
    if date > today:
        return False
    log = conn.execute("SELECT last_success_at FROM fetch_log WHERE code = ?", (code,)).fetchone()
    if not log or not log["last_success_at"]:
        return False
    settle = now.replace(hour=market_data.SETTLED_AT[0], minute=market_data.SETTLED_AT[1],
                         second=0, microsecond=0)
    return datetime.fromisoformat(log["last_success_at"]) >= settle


def process_user(conn: sqlite3.Connection, user_id: int) -> None:
    orders = conn.execute(
        "SELECT * FROM auto_orders WHERE user_id = ? AND status = 'active' ORDER BY id", (user_id,)
    ).fetchall()
    for o in orders:
        market_data.refresh_prices(conn, o["code"])
        bars = conn.execute(
            "SELECT date, open, high, low, close FROM daily_prices WHERE code = ? AND date > ? ORDER BY date",
            (o["code"], o["created_at"][:10]),
        ).fetchall()
        for bar in bars:
            if not _settled(conn, o["code"], bar["date"]):
                break
            result = decide(dict(bar), o["target_price"], o["stop_price"])
            if not result:
                continue
            reason, price = result
            held = conn.execute(
                "SELECT quantity FROM mock_positions WHERE user_id = ? AND code = ?", (user_id, o["code"])
            ).fetchone()
            qty = min(o["quantity"], held["quantity"] if held else 0)
            if qty > 0:
                execute_trade(conn, user_id, o["code"], "sell", qty, price,
                              reason=f"auto_{reason}", when=f"{bar['date']}T15:30:00+09:00")
                status, note = "done", reason
            else:
                status, note = "stopped", "no_shares"
            conn.execute(
                "UPDATE auto_orders SET status = ?, result = ?, done_at = ?, done_price = ? WHERE id = ?",
                (status, note, bar["date"], price if qty > 0 else None, o["id"]),
            )
            break


class AutoOrderBody(BaseModel):
    code: str
    quantity: int = Field(gt=0, lt=10**9)
    target_price: int = Field(gt=0, lt=10**12)
    stop_price: int = Field(gt=0, lt=10**12)


def _list(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = conn.execute(
        """SELECT a.*, s.name FROM auto_orders a JOIN stocks s ON s.code = a.code
           WHERE a.user_id = ? ORDER BY a.status = 'active' DESC, a.id DESC LIMIT 50""",
        (user_id,),
    ).fetchall()
    return [{k: r[k] for k in r.keys() if k != "user_id"} for r in rows]


@router.get("")
def list_auto_orders(user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    process_user(conn, user["id"])
    return {"items": _list(conn, user["id"])}


@router.post("", status_code=201)
def create(body: AutoOrderBody, user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    get_stock(conn, body.code)
    if body.stop_price >= body.target_price:
        raise HTTPException(400, "손절가는 목표가보다 낮아야 해요")
    held = conn.execute(
        "SELECT quantity FROM mock_positions WHERE user_id = ? AND code = ?", (user["id"], body.code)
    ).fetchone()
    if not held or held["quantity"] < body.quantity:
        raise HTTPException(400, "연습으로 가진 주식만큼만 자동주문을 걸 수 있어요")
    cur = conn.execute(
        """INSERT INTO auto_orders (user_id, code, quantity, target_price, stop_price, status, created_at)
           VALUES (?, ?, ?, ?, ?, 'active', ?)""",
        (user["id"], body.code, body.quantity, body.target_price, body.stop_price, now_text()),
    )
    return {"id": cur.lastrowid}


@router.delete("/{order_id}", status_code=204)
def cancel(order_id: int, user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    cur = conn.execute(
        "UPDATE auto_orders SET status = 'stopped', result = 'cancelled', done_at = ?"
        " WHERE id = ? AND user_id = ? AND status = 'active'",
        (now_text()[:10], order_id, user["id"]),
    )
    if cur.rowcount == 0:
        raise HTTPException(404, "멈출 자동주문이 없어요")
    return Response(status_code=204)
