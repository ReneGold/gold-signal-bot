"""Research-only OHLC execution model for A/B/C candidate artifacts.
No live approval, orders, or calendar/VWAP attestations.
Assumes OHLC represents mid prices, which is not verified.
"""
import argparse,json
from bisect import bisect_right
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from .history_replay import load,PERIODS
from .structure import multi_timeframe
from .indicators import features

def session_end(t):
    ends=[]
    for name in ("Europe/London","America/New_York"):
        local=datetime.fromtimestamp(t,ZoneInfo(name))
        end=int(local.replace(hour=16,minute=0,second=0,microsecond=0).timestamp())
        if local.weekday()<5 and local.hour>=8 and t+1860<=end:
            ends.append(end)
    return max(ends,default=None)

def outcome(bars,index,end,side,entry,stop,target,half,slip):
    """Stop first if both thresholds touch; adverse opening gaps honored."""
    sign=1 if side=="BUY" else -1
    prev=bars[index]["timestamp"]-300
    for b in bars[index:]:
        t=b["timestamp"]
        if t!=prev+300 or t>end:
            return None
        o,h,l,c=(b[k]-sign*half for k in ("open","high","low","close"))
        hit_stop=l<=stop if sign==1 else h>=stop
        hit_target=h>=target if sign==1 else l<=target
        if hit_stop:
            return t,(min(o,stop) if sign==1 else max(o,stop))-sign*slip,"STOP"
        if hit_target:
            return t,target-sign*slip,"TARGET"
        if t==end:
            return t,c-sign*slip,"SESSION_CLOSE"
        prev=t
    return None

def simulate(frames,report,half,slip,fee):
    from math import isfinite
    if not all(isfinite(x) and x>=0 for x in (half,slip,fee)):
        raise ValueError("invalid modeled costs")
    stamps={tf:[b["timestamp"] for b in rows] for tf,rows in frames.items()}
    bars=frames["m5"]
    equity=peak=10000.0
    dd=0.0
    day=None
    used=losses=0
    free=0
    trades=[]
    rejected=Counter()
    unresolved=[]
    diagnostics=[]
    for candidate in sorted(report["candidates"],key=lambda x:x["timestamp"]):
        t=candidate["timestamp"]
        if not report["start"]<=t<report["end_exclusive"] or candidate["score"]<80:
            raise ValueError("candidate outside frozen report")
        if t<free:
            rejected["position_open"]+=1
            continue
        date=datetime.fromtimestamp(t,timezone.utc).date()
        if date!=day:
            day=date
            used=losses=0
        end=session_end(t)
        if end is None:
            rejected["outside_modeled_session"]+=1
            continue
        if losses>=3 or used>=equity*.015:
            rejected["daily_risk"]+=1
            continue
        window={}
        for tf in PERIODS:
            j=bisect_right(stamps[tf],t)
            window[tf]=frames[tf][max(0,j-320):j]
        m=features(window["m5"])
        atr=m["atr14"]
        side=candidate["side"]
        if side not in ("BUY","SELL"): raise ValueError("side")
        sign=1 if side=="BUY" else -1
        z=candidate["zone"]
        recent=[b for b in window["m5"] if b["timestamp"]>z["confirmed_at"]]
        if not recent:
            rejected["zone_history"]+=1
            continue
        stop=(min(z["lower"],min(b["low"] for b in recent))-.25*atr if sign==1
              else max(z["upper"],max(b["high"] for b in recent))+.25*atr)
        trend=multi_timeframe(window)["frames"]
        # Target must be known at signal close, not chosen with future price data.
        quote=m["close"]+sign*half
        targets=[s["price"] for tf in trend for s in trend[tf]["swing_highs" if sign==1 else "swing_lows"]
                 if sign*(s["price"]-quote)>0]
        if not targets:
            rejected["no_target"]+=1
            continue
        target=min(targets) if sign==1 else max(targets)
        i=bisect_right(stamps["m5"],t)
        if i>=len(bars) or bars[i]["timestamp"]!=t+300:
            rejected["entry_gap"]+=1
            continue
        entry=bars[i]["open"]+sign*(half+slip)
        if 2*half>.2*atr or abs(entry-m["close"])>.25*atr:
            rejected["spread_or_displacement"]+=1
            continue
        # Exit slippage plus extra round-trip fee; entry already includes costs.
        risk=sign*(entry-stop)+slip+fee
        reward=sign*(target-entry)-slip-fee
        geometry_ok=sign*(entry-stop)>0 and sign*(target-entry)>0 and risk>0
        rr=reward/risk if risk>0 else None
        diagnostics.append(dict(timestamp=t,side=side,score=candidate["score"],entry=entry,stop=stop,target=target,atr=atr,stop_distance=sign*(entry-stop),target_distance=sign*(target-entry),net_rr=rr,geometry_ok=geometry_ok,stop_atr=sign*(entry-stop)/atr if atr>0 else None,target_atr=sign*(target-entry)/atr if atr>0 else None,reason="PASS" if geometry_ok and rr>=2 else "INVALID_GEOMETRY" if not geometry_ok else "RR_BELOW_2"))
        if sign*(entry-stop)<=0 or risk<=0 or reward/risk<2:
            rejected["geometry_or_rr"]+=1
            continue
        budget=min(equity*.005,equity*.015-used)
        if budget<=0:
            rejected["daily_risk"]+=1
            continue
        qty=budget/risk
        used+=budget
        result=outcome(bars,i,min(end,report["end_exclusive"]),side,entry,stop,target,half,slip)
        if result is None:
            unresolved.append(t)
            # Abort rather than omit unknown outcomes and bias the result.
            break
        exit_t,price,reason=result
        pnl=qty*(sign*(price-entry)-fee)
        equity+=pnl
        peak=max(peak,equity)
        dd=max(dd,(peak-equity)/peak)
        losses+=pnl<0
        free=exit_t
        trades.append(dict(timestamp=t,exit_timestamp=exit_t,side=side,entry=entry,
            stop=stop,target=target,exit=price,reason=reason,pnl=pnl,R=pnl/budget,score=candidate["score"]))
    wins=sum(x["pnl"]>0 for x in trades)
    gross_win=sum(max(0,x["pnl"]) for x in trades)
    gross_loss=sum(max(0,-x["pnl"]) for x in trades)
    n=len(trades)
    return dict(status="INCOMPLETE_UNKNOWN_EXIT" if unresolved else "RESEARCH_ONLY",
        unresolved=unresolved,rejected=dict(rejected),trades=trades,diagnostics=diagnostics,
        summary=dict(n=n,wins=wins,win_rate=wins/n if n else None,
            net_pnl=equity-10000,profit_factor=gross_win/gross_loss if gross_loss else None,
            expectancy_R=sum(x["R"] for x in trades)/n if n else None,realized_drawdown_pct=dd*100),
        assumptions=dict(half_spread_usd=half,slippage_each_side_usd=slip,extra_roundtrip_fee_usd_per_ounce=fee),
        limitations=["Unverified OHLC mid-price assumption and modeled costs",
            "No verified historical VWAP/news/broker hours; not production-equivalent",
            "London/New York weekday windows approximated; holidays not verified",
            "Next-bar open execution proxy; intrabar stop first, realized drawdown only",
            "Previously inspected sample; not independent validation"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,required=True)
    p.add_argument("--candidates",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    frames=load(a.data)
    reports=json.loads(a.candidates.read_text())
    # Explicit illustrative scenarios, not broker quotes or calibrated fees.
    scenarios={"low":(.10,.05,.10),"base":(.20,.10,.20),"stress":(.40,.20,.40)}
    out={v:{s:simulate(frames,reports[v],*cost) for s,cost in scenarios.items()} for v in ("A","B","C")}
    a.out.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
