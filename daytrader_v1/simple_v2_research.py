"""Research only. No live signals or orders. OHLC mid-price assumption unverified."""
import argparse,json
from pathlib import Path
from bisect import bisect_right
from datetime import datetime,timezone
from collections import Counter
from .history_replay import load
from .simple_research import ema,atr,tick
from .history_execution import session_end,outcome

def run(frames,tf,variant,start,end,half=.2,slip=.1,fee=.2):
    bars=frames[tf]; period=300 if tf=="m5" else 900
    c=[b["close"] for b in bars]
    f,s,tr=ema(c,9),ema(c,21),ema(c,50)
    a=atr(bars)
    h=frames["h1"]; ht=[b["timestamp"] for b in h]
    hc=[b["close"] for b in h]; h50=ema(hc,50)
    fine=frames["m5"]; ft=[b["timestamp"] for b in fine]
    equity=peak=10000.; dd=0.; trades=[]; rejected=Counter()
    free=0; day=None; used=0.; losses=0; pending=None; unresolved=None
    for i,b in enumerate(bars):
        t=b["timestamp"]
        if not start<=t<end or i<200: continue
        up=f[i]>s[i] and f[i-1]<=s[i-1] and c[i]>tr[i]
        dn=f[i]<s[i] and f[i-1]>=s[i-1] and c[i]<tr[i]
        sign=1 if up else -1 if dn else 0
        if variant=="V2.4":
            if sign:
                pending=(sign,i)
                continue
            if pending is None: continue
            sign,k=pending
            if i-k>6 or sign*(f[i]-s[i])<=0 or sign*(c[i]-tr[i])<=0:
                pending=None; continue
            prev=bars[i-1]
            touch=prev["low"]<=f[i-1] if sign==1 else prev["high"]>=f[i-1]
            confirm=c[i]>prev["high"] and c[i]>b["open"] if sign==1 else c[i]<prev["low"] and c[i]<b["open"]
            if not (touch and confirm): continue
            pending=None
        if not sign: continue
        rejected["raw_candidates"]+=1
        if t<free: rejected["position_open"]+=1; continue
        d=datetime.fromtimestamp(t,timezone.utc).date()
        if d!=day: day=d; used=0.; losses=0
        if losses>=3 or used>=equity*.015:
            rejected["daily_risk"]+=1; continue
        # All variants flatten intraday. Only session variants restrict entry to London/NY.
        close=int(datetime.fromtimestamp(t,timezone.utc).replace(hour=22,minute=0,second=0,microsecond=0).timestamp())
        if datetime.fromtimestamp(t,timezone.utc).weekday()>=5 or t+1860>close:
            rejected["common_hours"]+=1; continue
        if variant in ("V2.1","V2.3","V2.4"):
            close=session_end(t)
            if close is None: rejected["session"]+=1; continue
        if variant in ("V2.2","V2.3","V2.4"):
            j=bisect_right(ht,t)-1
            if j<200 or t-ht[j]>=3600 or sign*(hc[j]-h50[j])<=0:
                rejected["h1_trend"]+=1; continue
        if a[i] is None or a[i]<=0 or 2*half>.2*a[i]:
            rejected["spread"]+=1; continue
        j=bisect_right(ft,t)
        if j>=len(fine) or ft[j]!=t+300:
            rejected["entry_gap"]+=1; continue
        entry=fine[j]["open"]+sign*(half+slip)
        if abs(entry-c[i])>.25*a[i]:
            rejected["entry_displacement"]+=1; continue
        # Risk distance fixed from signal ATR; target explicitly includes modeled costs.
        stop=tick(c[i]-sign*1.5*a[i])
        risk=sign*(entry-stop)+slip+fee
        if risk<=0 or sign*(entry-stop)<=0:
            rejected["geometry"]+=1; continue
        import math
        raw=entry+sign*(2*risk+slip+fee)
        target=(math.ceil(raw*100) if sign==1 else math.floor(raw*100))/100
        budget=min(equity*.005,equity*.015-used)
        if budget<=0: continue
        qty=budget/risk
        result=outcome(fine,j,min(close,end), "BUY" if sign==1 else "SELL",entry,stop,target,half,slip)
        if result is None:
            unresolved=t; break
        exit_t,price,reason=result
        pnl=qty*(sign*(price-entry)-fee)
        used+=budget; losses+=pnl<0; free=exit_t
        equity+=pnl; peak=max(peak,equity); dd=max(dd,(peak-equity)/peak)
        trades.append(dict(timestamp=t,exit_timestamp=exit_t,side="BUY" if sign==1 else "SELL",entry=entry,stop=stop,target=target,exit=price,reason=reason,pnl=pnl,R=pnl/budget))
    n=len(trades); wins=sum(x["pnl"]>0 for x in trades); loss=-sum(min(0,x["pnl"]) for x in trades)
    return dict(status="INCOMPLETE" if unresolved is not None else "RESEARCH_ONLY",unresolved=unresolved,
        summary=dict(n=n,wins=wins,win_rate=wins/n if n else None,net_pnl=equity-10000,ending_equity=equity,
        profit_factor=sum(max(0,x["pnl"]) for x in trades)/loss if loss else None,
        expectancy_R=sum(x["R"] for x in trades)/n if n else None,realized_drawdown_pct=dd*100),
        rejected=dict(rejected),trades=trades)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    frames=load(args.data)
    # Previously inspected year: development sample, not out-of-sample validation.
    results={tf:{v:run(frames,tf,v,1764115200,1795651200) for v in ("BASE","V2.1","V2.2","V2.3","V2.4")} for tf in ("m5","m15")}
    report=dict(results=results,assumptions=["0.4 USD spread, 0.1 USD slippage per fill, 0.2 USD roundtrip fee per ounce",
        "All variants use common 22 UTC flatten and weekday entry, session variants use earlier session close",
        "V2.4 combines V2.3 filters with pullback within six bars",
        "ATR stop from signal close; target computed to achieve 2R after modeled costs, not structural target",
        "Unverified OHLC and sessions; no verified news/VWAP; no independent sample; research only"])
    args.out.write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({tf:{v:{k:r[k] for k in ("status","summary","rejected")} for v,r in x.items()} for tf,x in results.items()},indent=2))
