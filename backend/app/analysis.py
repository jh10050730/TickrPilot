"""가격 흐름 분석 (참고용). AI나 외부 서비스 없이 지난 가격만으로 계산한다.

방법: 지난 1년(최대 250거래일) 동안 "어느 날 사서 20거래일(약 한 달) 뒤에 봤다면"을
모든 날에 대해 계산해 본다.
- 오를 가능성 = 그중 올랐던 비율
- 예상 범위 = 그 변화율의 아래 10%·위 10%를 빼고 남은 범위를 지금 가격에 적용
미래를 맞히는 것이 아니라 과거에 어땠는지를 보여 준다.
"""

HORIZON = 20  # 약 한 달
LOOKBACK = 250  # 약 1년
MIN_WINDOWS = 60  # 이보다 적으면 계산하지 않는다


def _percentile(sorted_values: list[float], p: float) -> float:
    """정렬된 값에서 p(0~1) 위치 값 (선형 보간)."""
    k = (len(sorted_values) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (k - lo)


def analyze(closes: list[int]) -> dict | None:
    """closes: 오래된 날부터 순서대로 종가. 데이터가 모자라면 None."""
    closes = closes[-(LOOKBACK + HORIZON):]
    changes = [closes[i + HORIZON] / closes[i] - 1 for i in range(len(closes) - HORIZON) if closes[i] > 0]
    if len(changes) < MIN_WINDOWS:
        return None
    ups = sum(1 for c in changes if c > 0)
    downs = sum(1 for c in changes if c < 0)
    ordered = sorted(changes)
    low, high = _percentile(ordered, 0.1), _percentile(ordered, 0.9)
    price = closes[-1]
    return {
        "samples": len(changes),
        "horizon_days": HORIZON,
        "up_chance": round(ups / len(changes) * 100),
        "down_chance": round(downs / len(changes) * 100),
        "range_low": round(price * (1 + low)),
        "range_high": round(price * (1 + high)),
        "range_low_rate": round(low * 100, 1),
        "range_high_rate": round(high * 100, 1),
    }
