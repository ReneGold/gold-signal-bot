"""Approximate local M15 Pine A exits using Twelve Data, no orders."""
import numpy as np
import pandas as pd
from bot import prepare,STEP
from pu_replay import regular_gold
from v9 import variants


def select_times(rows,legacy,nine,wait,fresh):
    free=pd.Timestamp("1970-01-01",tz="UTC")
    previous=None
    for ts,side,level,risk in rows:
        qualifies=level>=(9 if nine else 8)
        repeat=previous==(ts-STEP,side)
        previous=(ts,side) if qualifies else None
        if ts<free:
            continue
        if legacy:
            free=ts+17*STEP
        if not qualifies or (fresh and repeat):
            continue
        free=ts+wait*STEP
        yield ts,side,risk


def compare(df):
    now=pd.Timestamp.now(tz="UTC")
    df=df.reset_index(drop=True)
    full,bars,_,_=prepare(df,now)
    loc={t:i for i,t in enumerate(full)}
    t,p,x,g=prepare(regular_gold(df).reset_index(drop=True),now)
    srv=t.dt.tz_convert('America/New_York').dt.tz_localize(None)+pd.Timedelta(hours=7)
    days={}
    rows=[]
    for i,(atr,s,_,trend,v) in enumerate(x):
        if not np.isfinite(x[i]).all() or srv.iloc[i].hour*60+srv.iloc[i].minute>1110:
            continue
        ts=t.iloc[i]
        days[ts]=srv.iloc[i].date()
        if abs(s)>=.4 and s*trend>0 and v<=1.8:
            f=variants(p[i-24:i+1,3])
            rows.append((ts,np.sign(s),9 if f['Multi'] else 8 if f['V8'] else 0,max(.01,round(1.5*atr,2))))
    print("Q14 range",str(t.iloc[0]),str(t.iloc[-1]),len(set(days.values())))
    for name,args in dict(V13=(1,1,17,0),D17=(0,1,17,0),D9=(0,1,4,0),
                          D89=(0,0,4,0),Fast=(0,0,2,0),Fresh=(0,0,2,1)).items():
        counts=dict.fromkeys(days.values(),0)
        results=[]
        for ts,side,risk in select_times(rows,*args):
            counts[days[ts]]+=1
            i=loc[ts]
            ep=bars[i,3]
            for k in range(i+1,len(full)):
                if full.iloc[k]-full.iloc[k-1]!=STEP:
                    break
                op,hi,lo,_=side*(bars[k]-ep)/risk
                if op>=2-1e-9:
                    gross=2
                elif min(hi,lo)<=-1+1e-9:
                    gross=min(-1,op)
                elif max(hi,lo)>=2-1e-9:
                    gross=2
                else:
                    continue
                results.append((k,-i,gross-.5/risk))
                break
        r=np.array([v for _,_,v in sorted(results)])
        eq=np.r_[0,r.cumsum()]
        print('Q14 model',name,sum(counts.values()),sum(3<=v<=5 for v in counts.values()),len(r),
              round(float(r.sum()),2),round(float(max(np.maximum.accumulate(eq)-eq)),2))
