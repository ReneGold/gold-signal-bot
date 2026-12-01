"""Research reproduction of user-supplied Gold SIMPLE V1.
EMA seeded at first close, Wilder ATR seeded by SMA, assumed tick .01.
Indicator observation state is separate from cost-adjusted hypothetical P/L.
No orders, alerts or verified broker fills. No news/session gates in original.
"""
import argparse,json,math
from pathlib import Path
from .history_replay import load

def ema(values,n):
    out=[]
    for x in values:
        out.append(x if not out else out[-1]+2/(n+1)*(x-out[-1]))
    return out

def atr(rows,n=14):
    out=[]
    tr=[]
    for i,b in enumerate(rows):
        p=rows[i-1]["close"] if i else b["close"]
        tr.append(max(b["high"]-b["low"],abs(b["high"]-p),abs(b["low"]-p)))
        out.append(None if i+1<n else sum(tr[:n])/n if i+1==n else (out[-1]*(n-1)+tr[-1])/n)
    return out

def tick(x):
    return math.floor(x*100+.5)/100

def replay(rows,start,end,period):
    rows=[b for b in rows if b["timestamp"]<end]
    c=[b["close"] for b in rows]
    fast,slow,trend=ema(c,9),ema(c,21),ema(c,50)
    vol=atr(rows)
    pos=None
    trades=[]
    gaps=0
    signals=0
    carried_in=False
    for i,b in enumerate(rows):
        t=b["timestamp"]
        closed=False
        if pos is not None:
            sign=pos["sign"]
            if t-rows[i-1]["timestamp"]!=period:
                pos["gap"]=True
            stop=pos["stop"]
            target=pos["target"]
            hs=b["low"]<=stop if sign==1 else b["high"]>=stop
            ht=b["high"]>=target if sign==1 else b["low"]<=target
            if hs or ht:
                price=(min(stop,b["open"]) if sign==1 else max(stop,b["open"])) if hs else target
                if pos["timestamp"]>=start:
                    trades.append(dict(pos,exit_timestamp=t,exit=price,reason="STOP" if hs else "TARGET"))
                    gaps+=int(pos["gap"])
                pos=None
                closed=True
        if i and pos is None and not closed and vol[i] is not None:
            buy=fast[i]>slow[i] and fast[i-1]<=slow[i-1] and c[i]>trend[i]
            sell=fast[i]<slow[i] and fast[i-1]>=slow[i-1] and c[i]<trend[i]
            if buy or sell:
                sign=1 if buy else -1
                entry=tick(c[i])
                distance=1.5*vol[i]
                pos=dict(timestamp=t,sign=sign,entry=entry,stop=tick(entry-sign*distance),
                         target=tick(entry+sign*2*distance),gap=False)
                signals+=int(t>=start)
        if t>=start and i and rows[i-1]["timestamp"]<start:
            carried_in=pos is not None and pos["timestamp"]<start
    def metrics(cost):
        equity=peak=10000.
        dd=0.
        pnls=[]
        rs=[]
        for x in trades:
            risk=abs(x["entry"]-x["stop"])+cost
            if risk<=0: raise ValueError("invalid risk")
            r=(x["sign"]*(x["exit"]-x["entry"])-cost)/risk
            pnl=equity*.005*r
            equity+=pnl
            peak=max(peak,equity)
            dd=max(dd,(peak-equity)/peak)
            pnls.append(pnl)
            rs.append(r)
        n=len(pnls)
        loss=-sum(min(0,x) for x in pnls)
        return dict(n=n,wins=sum(x>0 for x in pnls),win_rate=sum(x>0 for x in pnls)/n if n else None,
                    net_pnl=equity-10000,ending_equity=equity,
                    profit_factor=sum(max(0,x) for x in pnls)/loss if loss else None,
                    expectancy_R=sum(rs)/n if n else None,realized_drawdown_pct=dd*100)
    return dict(signals=signals,buy_closed=sum(x["sign"]==1 for x in trades),
                sell_closed=sum(x["sign"]==-1 for x in trades),gap_affected_closed=gaps,
                carried_in=carried_in,open_at_end=pos,trades=trades,
                scenarios={str(cost):metrics(cost) for cost in (0,.4,.8,1.6)},
                limitations=["Original indicator allows overnight/weekend positions and has no daily risk/news filters.",
                "Indicative close entry, threshold exit with adverse stop gaps, fixed round-trip cost deduction; not executable bid/ask simulation.",
                "Gap-affected results provisional; OHLC source not verified against TradingView, unusual weekend bars included.",
                "0.5% simulated sizing added for research, no daily risk gate; .01 assumed mintick.",
                "No independent validation; not directly comparable to A/B/C execution gates."])

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,required=True)
    p.add_argument("--start",type=int,required=True)
    p.add_argument("--end",type=int,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    frames=load(a.data)
    result={tf:replay(frames[tf],a.start,a.end,period) for tf,period in (("m5",300),("m15",900))}
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False))
    print(json.dumps({tf:{k:v for k,v in x.items() if k not in ("trades","open_at_end")} for tf,x in result.items()},indent=2))
