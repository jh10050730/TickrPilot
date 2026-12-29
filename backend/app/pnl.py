"""손익 계산. 세금·수수료는 빼지 않은 값이다."""


def holding_pnl(buy_price: int, quantity: int, price: int | None) -> dict:
    """한 종목의 손익. 현재가를 모르면 금액은 None."""
    cost = buy_price * quantity
    if price is None:
        return {"cost": cost, "value": None, "pnl": None, "pnl_rate": None}
    value = price * quantity
    pnl = value - cost
    return {"cost": cost, "value": value, "pnl": pnl, "pnl_rate": round(pnl / cost * 100, 2)}


def total_pnl(items: list[dict]) -> dict:
    """여러 종목 합계. 현재가를 모르는 종목은 합계에서 빼고 개수를 알려 준다."""
    known = [i for i in items if i["value"] is not None]
    cost = sum(i["cost"] for i in known)
    value = sum(i["value"] for i in known)
    pnl = value - cost
    return {
        "cost": cost,
        "value": value,
        "pnl": pnl,
        "pnl_rate": round(pnl / cost * 100, 2) if cost else None,
        "missing": len(items) - len(known),
    }
