"""Research only. python pu_replay.py gold.csv (M15 UTC, regular XAUUSD).
Conservative interior of PU Prime regular sessions. No holiday calendar.
No XAUUSD247, live signals, orders or broker credentials.
"""
import sys
import pandas as pd
from bot import evaluate


def regular_gold(df):
    t = pd.to_datetime(df.timestamp, utc=True, errors="raise")
    if t.isna().any() or t.duplicated().any() or not t.is_monotonic_increasing:
        raise ValueError("Invalid source timestamps")
    # Server midnight corresponds to New York 17:00 under US DST rules.
    server = t.dt.tz_convert("America/New_York").dt.tz_localize(None)+pd.Timedelta(hours=7)
    return df[(server.dt.dayofweek<5) & (server.dt.hour>=2) & (server.dt.hour<23)].copy()


def compare(df):
    sample=regular_gold(df)
    print("Research only: regular XAUUSD proxy; rows",len(sample))
    for cost in (.25,.50,1.00):
        for regime in (False,True):
            result=evaluate(sample,"XAUUSD",cost,regime=regime)
            result.pop("trades")
            print("PU proxy",cost,regime,result)


if __name__=="__main__":
    compare(pd.read_csv(sys.argv[1]))
