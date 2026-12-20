"""Quant Master V1. Local research only. No broker or messaging credentials."""
import argparse
import json
import numpy as np
import pandas as pd

STEP = pd.Timedelta(minutes=15)
H = 4
START = 2000


def prepare(df, now):
    t = pd.to_datetime(df.timestamp, utc=True, errors="raise")
    if t.isna().any() or not t.is_monotonic_increasing or t.duplicated().any() or (t != t.dt.floor("15min")).any():
        raise ValueError("Expected unique ordered UTC M15 opens")
    if (t + STEP > now).any():
        raise ValueError("Incomplete or future bar")
    p = df[["open","high","low","close"]].astype(float)
    o,h,l,c = p.to_numpy().T
    if not np.isfinite(p).all().all() or (l<=0).any() or (h<np.maximum(o,c)).any() or (l>np.minimum(o,c)).any():
        raise ValueError("Invalid OHLC")
    group = t.diff().ne(STEP).cumsum()
    # Restart all indicators after session breaks or missing bars.
    features = np.full((len(t),5), np.nan)
    for ids in df.groupby(group).indices.values():
        if len(ids)<25:
            continue
        close = p.close.iloc[ids].reset_index(drop=True)
        tr = np.maximum(h[ids],close.shift().fillna(close))-np.minimum(l[ids],close.shift().fillna(close))
        atr = tr.rolling(14).mean().replace(0,np.nan)
        level = close.iloc[0]
        variance = 1.
        filtered = []
        for price in close:
            variance += .04
            gain = variance/(variance+1)
            level += gain*(price-level)
            variance *= 1-gain
            filtered.append(level)
        features[ids] = np.column_stack([atr, pd.Series(filtered).diff(4)/atr,
            close.diff(4)/atr, close.diff(24)/atr/3, tr.rolling(4).mean()/atr])
    return t, p.to_numpy(), features, group.to_numpy()


def outcome(bars, side, risk):
    entry = bars[0,0]
    for j,(op,high,low,close) in enumerate(bars,1):
        gap = side*(op-entry)/risk
        if gap <= -1:
            return gap,j,"SL"
        worst,best = sorted([side*(high-entry),side*(low-entry)])
        if gap >= 2:
            return 2,j,"TP"
        if worst <= -risk:  # unknown intrabar order
            return -1,j,"SL"
        if best >= 2*risk:
            return 2,j,"TP"
    return side*(close-entry)/risk,j,"TIME"


def evaluate(df,symbol,cost,latest=False,now=None,regime=False):
    if not np.isfinite(cost) or cost<=0:
        raise ValueError("Positive round-trip cost in price units required")
    now = pd.Timestamp.now(tz="UTC") if now is None else now
    t,p,x,g = prepare(df.reset_index(drop=True),now)
    # Conservative sanity check, not a full venue calendar.
    if symbol == "XAUUSD" and (t.dt.dayofweek == 5).any():
        raise ValueError("Saturday UTC gold bars: verify data source before replay or signals")
    n = len(t)
    if n < START+H+1:
        raise ValueError("Need at least 2005 completed M15 bars")
    if latest and now-t.iloc[-1]-STEP > pd.Timedelta(minutes=5):
        return {"status":"WAIT","reason":"STALE"}
    if regime:
        from regime import phases
        probabilities = phases(p,x,g)
    valid = np.isfinite(x).all(axis=1)
    complete = np.flatnonzero(valid[:-H] & (g[:-H]==g[H:]))
    labels = {}
    for direction in (1,-1):
        labels[direction] = {i:outcome(p[i+1:i+H+1],direction,1.5*x[i,0]) for i in complete}
    trades = []
    skipped = 0
    free = 0
    decision = {"status":"WAIT","reason":"NO_EDGE_OR_WARMUP"}
    for i in ([n-1] if latest else range(START,n-H)):
        if i<free or not valid[i]:
            continue
        atr,slope,momentum,trend,vol = x[i]
        side = 1 if slope>0 else -1
        if abs(slope)<.4 or side*trend<=0 or vol>1.8:
            continue
        # Only outcomes already known by signal close, even during walk-forward.
        if regime and probabilities[i,side+1] < .55:
            continue
        past = complete[(complete+H<=i)&(complete>=i-20000)]
        if len(past)<800:
            continue
        distance = np.sum((x[past,1:]-x[i,1:])**2,axis=1)
        neighbors = past[np.argpartition(distance,199)[:200]]
        values = [labels[side][k] for k in neighbors]
        risk = 1.5*atr
        ev = np.mean([v[0] for v in values])-cost/risk
        if ev<.15:
            continue
        entry = p[i,3] if latest else p[i+1,0]
        decision = dict(status="PAPER",market=symbol,utc=str(t.iloc[i]+STEP),
                        side="LONG" if side==1 else "SHORT",entry=entry,
                        stop=entry-side*risk,target=entry+side*2*risk,
                        historical_tp_fraction=sum(v[2]=="TP" for v in values)/200,
                        estimated_net_R=ev)
        if latest:
            return decision
        if g[i]!=g[i+H]:
            skipped+=1
            continue
        gross,duration,reason = labels[side][i]
        free = i+H
        trades.append(dict(decision,net_R=gross-cost/risk,exit_reason=reason,bars=int(duration)))
    if latest:
        return decision
    results = np.array([a["net_R"] for a in trades])
    equity = np.r_[0,results.cumsum()]
    return dict(market=symbol,count=len(trades),excluded_gap_signals=skipped,
                breaks=int(g[-1]-1),net_R=equity[-1],
                max_drawdown_R=max(np.maximum.accumulate(equity)-equity),
                positive_fraction=float(np.mean(results>0)) if trades else None,trades=trades)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("market",choices=["XAUUSD","BTCUSD"])
    parser.add_argument("--cost",required=True,type=float)
    parser.add_argument("--latest",action="store_true")
    parser.add_argument("--regime",action="store_true")
    args=parser.parse_args()
    print(json.dumps(evaluate(pd.read_csv(args.csv),args.market,args.cost,args.latest,regime=args.regime),indent=2,allow_nan=False))
