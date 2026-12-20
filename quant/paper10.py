"""One local tick per invocation. No Telegram transport, no orders."""
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
from observe import request,urlencode
from v10 import STEP,GRID,session,candidates,training,eligible,decide,variants,costs,regular_gold


def fetch(end=None):
    args=dict(symbol="XAU/USD",interval="15min",timezone="UTC",outputsize=5000,
              apikey=os.environ["TWELVE_DATA_API_KEY"])
    if end is not None:
        args["end_date"]=end.strftime("%Y-%m-%d %H:%M:%S")
    data=request("https://api.twelvedata.com/time_series?"+urlencode(args))
    meta=data.get("meta",{})
    if meta.get("symbol")!="XAU/USD" or meta.get("interval")!="15min":
        raise ValueError("Invalid source")
    df=pd.DataFrame(data["values"]).rename(columns={"datetime":"timestamp"})
    df.timestamp=pd.to_datetime(df.timestamp,utc=True)
    if end is not None and df.timestamp.max()>end:
        raise ValueError("Date bound ignored")
    return df.sort_values("timestamp")


def freeze(file):
    end=pd.Timestamp("2026-10-28 23:45",tz="UTC")
    pages=[]
    for _ in range(7):
        pages.append(fetch(end))
        end=pages[-1].timestamp.min()-STEP
    t,p,x,g,z=session(pd.concat(pages).sort_values("timestamp"))
    train=training(p,x,z,candidates(x,g,z))
    with file.open("xb") as f:
        np.savez_compressed(f,**train)
    print("Q10 frozen",len(train['z']),str(t.iloc[-1]))


def settle(a,t,p):
    start=pd.Timestamp(a['start'])
    entry=None
    for k in range(a['limit']):
        ts=start+k*STEP
        if ts>t.iloc[-1]:
            return
        i=t.searchsorted(ts)
        if t.iloc[i]!=ts:
            a.update(status="GAP")
            return
        op,hi,lo,cl=p[i]
        side=a['side']
        if k==0:
            entry=op
            a.update(status="OPEN",entry=entry,sl=entry-side*a['risk'],
                     tp=entry+side*a['risk']*a['target'])
        worst,best=sorted((side*(hi-entry),side*(lo-entry)))
        gap=side*(op-entry)
        if gap>=a['target']*a['risk']:
            reason,gross="TP",a['target']
        elif worst<=-a['risk']:
            reason,gross="SL",min(-1,gap/a['risk'])
        elif best>=a['target']*a['risk']:
            reason,gross="TP",a['target']
        elif k==a['limit']-1:
            reason,gross="TIME",side*(cl-entry)/a['risk']
        else:
            continue
        a.update(status=reason,exit_bar=str(ts),net_R=gross-(a['spread']+2*a['slip'])/a['risk'])
        return


def tick(df,now,state,model):
    closed=now.floor("15min")
    if df.timestamp.max()>now:
        raise ValueError("Clock mismatch")
    t,p,x,g,z=session(df[df.timestamp<closed])
    trades=state.setdefault("trades",[])
    for a in trades:
        if a["status"] in ("PENDING","OPEN"):
            settle(a,t,p)
    if state.get("checked")==str(closed):
        return "DUPLICATE"
    state["checked"]=str(closed)
    if now-closed>pd.Timedelta(minutes=5):
        return "LATE"
    start=closed+STEP
    window=pd.DataFrame(dict(timestamp=pd.date_range(closed-STEP,periods=18,freq=STEP)))
    if len(regular_gold(window))!=18:
        return "OUTSIDE"
    if t.iloc[-1]+STEP!=closed or not np.isfinite(z[-1]).all():
        return "STALE_OR_GAP"
    if closed<pd.Timestamp(state.get("free","2000-01-01T00:00Z")) or not eligible(x[-1]):
        return "WAIT"
    state["free"]=str(start+16*STEP)
    masks=variants(p[-25:,3])
    if not masks["V8"]:
        return "ENTROPY"
    j,ok,risk=decide(model,z[-1:],x[-1:,0])
    if not ok[0]:
        return "EV"
    _,target,h=GRID[j[0]]
    side=1 if x[-1,1]>0 else -1
    spread,slip=costs(x[-1,4])
    names=["V8","V9"] if masks["Multi"] else ["V8"]
    ref=p[-1,3]
    preview=(f"PAPIERTEST XAUUSD {'/'.join(names)} {'LONG' if side>0 else 'SHORT'} "
             f"ab {start} | Referenz {ref:.2f} SL {ref-side*risk[0]:.2f} "
             f"TP {ref+side*target*risk[0]:.2f} | {15*h} min")
    trades.append(dict(models=names,seen=str(now),start=str(start),status="PENDING",
                       side=side,risk=float(risk[0]),target=target,limit=h,
                       spread=float(spread),slip=float(slip),preview=preview))
    return "PENDING"


def main():
    directory=Path(os.environ.get("PAPER_HOME",str(Path.home()/".quant10")))
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    model=directory/"frozen.npz"
    journal=directory/"paper.json"
    if not model.exists():
        if journal.exists():
            raise ValueError("Training file missing")
        freeze(model)
    state=json.loads(journal.read_text()) if journal.exists() else {}
    df=fetch()
    now=pd.Timestamp.now(tz="UTC")
    with np.load(model,allow_pickle=False) as train:
        status=tick(df,now,state,train)
    if status=="PENDING" and pd.Timestamp.now(tz="UTC")>=pd.Timestamp(state["trades"][-1]["start"]):
        state["trades"].pop()
        status="LATE"
    state.setdefault("checks",[]).append([str(now),status])
    tmp=journal.with_suffix(".tmp")
    tmp.write_text(json.dumps(state,allow_nan=False))
    tmp.replace(journal)
    print("Q10 check",status,len(state["trades"]))


if __name__=="__main__":
    main()
