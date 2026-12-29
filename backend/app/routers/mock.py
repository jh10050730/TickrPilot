"""모의 투자: 연습용 돈으로 사고팔기. 실제 계좌·실제 주문과는 관계없다.

체결 가격은 DB에 있는 가장 최근 하루 가격의 종가(장중이면 그 시점 가격)다.
"""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import market_data
from ..auth import current_user
from ..db import get_db, now_text
from .stocks import get_stock, latest_quote

router = APIRouter(prefix="/api/mock", tags=["mock"])

START_CASH = 10_000_000  # 처음 1,000만 원


def ensure_account(conn: sqlite3.Connection, user_id: int) -> int:
    row = conn.execute("SELECT cash FROM mock_accounts WHERE user_id = ?", (user_id,)).fetchone()
    if row:
        return row["cash"]
    conn.execute(
        "INSERT INTO mock_accounts (user_id, cash, created_at) VALUES (?, ?, ?)",
        (user_id, START_CASH, now_text()),
    )
    return START_CASH


def execute_trade(conn: sqlite3.Connection, user_id: int, code: str, side: str,
                  quantity: int, price: int, reason: str = "manual", when: str | None = None) -> dict:
    """사기/팔기 한 건을 처리한다. 돈이나 주식이 모자라면 400."""
    cash = ensure_account(conn, user_id)
    pos = conn.execute(
        "SELECT quantity, avg_price FROM mock_positions WHERE user_id = ? AND code = ?", (user_id, code)
    ).fetchone()
    held = pos["quantity"] if pos else 0
    amount = price * quantity

    if side == "buy":
        if amount > cash:
            raise HTTPException(400, "연습용 돈이 모자라요")
        new_qty = held + quantity
        old_cost = pos["avg_price"] * held if pos else 0
        new_avg = round((old_cost + amount) / new_qty)  # 평균 산 가격
        conn.execute("UPDATE mock_accounts SET cash = cash - ? WHERE user_id = ?", (amount, user_id))
        conn.execute(
            """INSERT INTO mock_positions (user_id, code, quantity, avg_price) VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id, code) DO UPDATE SET quantity = excluded.quantity, avg_price = excluded.avg_price""",
            (user_id, code, new_qty, new_avg),
        )
    else:
        if quantity > held:
            raise HTTPException(400, "가진 주식보다 많이 팔 수 없어요")
        conn.execute("UPDATE mock_accounts SET cash = cash + ? WHERE user_id = ?", (amount, user_id))
        if quantity == held:
            conn.execute("DELETE FROM mock_positions WHERE user_id = ? AND code = ?", (user_id, code))
        else:
            conn.execute(
                "UPDATE mock_positions SET quantity = quantity - ? WHERE user_id = ? AND code = ?",
                (quantity, user_id, code),
            )

    cur = conn.execute(
        """INSERT INTO mock_trades (user_id, code, side, price, quantity, traded_at, reason)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (user_id, code, side, price, quantity, when or now_text(), reason),
    )
    return {"id": cur.lastrowid, "code": code, "side": side, "price": price, "quantity": quantity}


@router.get("/account")
def account(user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    from .auto_orders import process_user  # 서로 부르는 관계라 여기서 불러온다

    process_user(conn, user["id"])  # 확정된 가격으로 자동주문 먼저 처리
    cash = ensure_account(conn, user["id"])
    rows = conn.execute(
        """SELECT p.code, s.name, s.market, p.quantity, p.avg_price FROM mock_positions p
           JOIN stocks s ON s.code = p.code WHERE p.user_id = ? ORDER BY s.name""",
        (user["id"],),
    ).fetchall()
    positions = []
    stock_value = 0
    missing = 0
    for r in rows:
        market_data.refresh_prices(conn, r["code"])
        q = latest_quote(conn, r["code"])
        value = q["price"] * r["quantity"] if q["price"] is not None else None
        cost = r["avg_price"] * r["quantity"]
        if value is None:
            missing += 1
        else:
            stock_value += value
        positions.append({
            **dict(r), **q, "value": value,
            "pnl": None if value is None else value - cost,
            "pnl_rate": None if value is None else round((value - cost) / cost * 100, 2),
        })
    total = cash + stock_value
    return {
        "start_cash": START_CASH,
        "cash": cash,
        "stock_value": stock_value,
        "total": total,
        "pnl": total - START_CASH,
        "pnl_rate": round((total - START_CASH) / START_CASH * 100, 2),
        "missing": missing,
        "positions": positions,
    }


class OrderBody(BaseModel):
    code: str
    side: str = Field(pattern="^(buy|sell)$")
    quantity: int = Field(gt=0, lt=10**9)


@router.post("/orders", status_code=201)
def order(body: OrderBody, user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    get_stock(conn, body.code)
    market_data.refresh_prices(conn, body.code)
    q = latest_quote(conn, body.code)
    if q["price"] is None:
        raise HTTPException(400, "가격을 아직 못 받아서 지금은 주문할 수 없어요")
    trade = execute_trade(conn, user["id"], body.code, body.side, body.quantity, q["price"])
    return {**trade, "as_of": q["as_of"], "provisional": q["provisional"]}


@router.get("/trades")
def trades(user: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    rows = conn.execute(
        """SELECT t.id, t.code, s.name, t.side, t.price, t.quantity, t.traded_at, t.reason
           FROM mock_trades t JOIN stocks s ON s.code = t.code
           WHERE t.user_id = ? ORDER BY t.id DESC LIMIT 50""",
        (user["id"],),
    ).fetchall()
    return {"items": [dict(r) for r in rows]}
