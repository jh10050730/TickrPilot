from app.analysis import HORIZON, MIN_WINDOWS, analyze


def test_not_enough_data():
    assert analyze([100] * (HORIZON + MIN_WINDOWS - 1)) is None
    assert analyze([]) is None


def test_always_rising():
    closes = [1000 + i * 10 for i in range(200)]
    r = analyze(closes)
    assert r["up_chance"] == 100 and r["down_chance"] == 0
    assert r["range_low"] > closes[-1] and r["range_high"] > r["range_low"]


def test_always_falling():
    closes = [5000 - i * 10 for i in range(200)]
    r = analyze(closes)
    assert r["up_chance"] == 0 and r["down_chance"] == 100
    assert r["range_high"] < closes[-1]


def test_flat_is_neither():
    r = analyze([1000] * 200)
    assert r["up_chance"] == 0 and r["down_chance"] == 0
    assert r["range_low"] == r["range_high"] == 1000


def test_uses_only_last_year():
    old_rise = [100 + i for i in range(300)]
    recent_fall = [400 - i for i in range(270)]
    r = analyze(old_rise + recent_fall)
    assert r["down_chance"] == 100 and r["samples"] == 250
