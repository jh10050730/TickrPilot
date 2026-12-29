"""FinanceDataReader로 종목 목록과 삼성전자(005930) 주가가 실제로 받아지는지 확인한다.

실행: backend 폴더에서  .venv\\Scripts\\python scripts\\check_fdr.py
"""

import sys
from datetime import date, timedelta

import FinanceDataReader as fdr


def check(title, func):
    print(f"\n=== {title} ===")
    try:
        result = func()
        print("결과: 성공")
        return result
    except Exception as e:  # 실패 원인을 그대로 보여준다
        print(f"결과: 실패 — {type(e).__name__}: {e}")
        return None


def main():
    ok = True

    for market in ["KRX", "ETF/KR"]:
        df = check(f"종목 목록 ({market})", lambda m=market: fdr.StockListing(m))
        if df is None or df.empty:
            ok = False
            continue
        print(f"개수: {len(df)}")
        print(f"칸 이름: {list(df.columns)}")
        print(df.head(3).to_string())

    start = (date.today() - timedelta(days=30)).isoformat()
    df = check(f"삼성전자 005930 일봉 ({start} 부터)", lambda: fdr.DataReader("005930", start))
    if df is None or df.empty:
        ok = False
    else:
        print(f"행 수: {len(df)}")
        print(f"칸 이름: {list(df.columns)}")
        print(f"마지막 날짜: {df.index[-1].date()}")
        print(df.tail(3).to_string())

    print("\n전체:", "성공" if ok else "실패 있음")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
