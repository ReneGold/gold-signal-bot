"""V21, XAUUSD M15, UTC open stamps. Independent session experiments.
Range 00-06 UTC. First setup per model per window. No broker execution.
"""
import numpy as np
import pandas as pd
from v19 import exit19
from v18 import risk_stats
STEP=pd.Timedelta(minutes=15)

def signals(bars,lo,hi):
    found={}
    wait=None
    for i in range(24,len(bars)):
        op,h,l,c=bars[i]
        prev=bars[i-1,3]
        if lo<=prev<=hi and (c>hi or c<lo):
            found.setdefault('A',(i,1 if c>hi else -1))
        if wait:
            d,level,deadline,broken=wait
            if i>deadline or (c<lo if d==1 else c>hi):
                wait=None
            elif (c-level)*d>0:
                if broken and l<=level<=h:
                    found.setdefault('C',(i,d))
                    wait=None
                elif not broken:
                    wait=(d,level,i+4,True)
        if lo<=prev<=hi and lo<c<hi and ((h>hi)!=(l<lo)):
            d=1 if l<lo else -1
            found.setdefault('B',(i,d))
            if wait is None:
                level=bars[i-4:i,1].max() if d==1 else bars[i-4:i,2].min()
                wait=(d,level,i+4,False)
    return found

def run(df):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing
    assert np.isfinite(d.values).all() and (d.low>0).all()
    assert (d.high>=d[['open','close']].max(axis=1)).all()
    assert (d.low<=d[['open','close']].min(axis=1)).all()
    rows=[]
    counts={}
    for day,g in d.groupby(d.index.normalize()):
        if day.dayofweek>=5 or not '2024-12-19'<=str(day.date())<'2026-12-19': continue
        yr='first' if str(day.date())<'2025-12-19' else 'second'
        v=g.reindex(pd.date_range(day,periods=96,freq=STEP)).values
        if np.isnan(v[:24]).any(): continue
        lo,hi=v[:24,2].min(),v[:24,1].max()
        for name,zone in [('London','Europe/London'),('NY','America/New_York')]:
            start=(day.tz_localize(None)+pd.Timedelta(hours=8)).tz_localize(zone).tz_convert('UTC')
            a=int((start-day)/STEP)
            # Window includes 15 completed signal bars, last entry 11:45 local.
            if np.isnan(v[a-24:a+1]).any(): continue
            window=v[a-24:a+15]
            missing=np.flatnonzero(np.isnan(window).any(axis=1))
            if len(missing): window=window[:missing[0]]
            counts[yr,name]=counts.get((yr,name),0)+1
            for key,(j,side) in signals(window,lo,hi).items():
                i=a-24+j
                prev=v[i-14:i,3]
                atr=(np.maximum(v[i-13:i+1,1],prev)-np.minimum(v[i-13:i+1,2],prev)).mean()
                risk=max(.01,round(1.5*atr,2))
                path=side*(v[i+1:i+17]-v[i+1,0])/risk
                bad=np.flatnonzero(~np.isfinite(path).all(axis=1))
                if len(bad): path=path[:bad[0]]
                gross=np.nan
                if len(path):
                    _,gross=exit19(path,1.5)
                    if len(path)<16 and -1<gross<1.5: gross=np.nan
                fvg=v[i,2]>v[i-2,1] if side==1 else v[i,1]<v[i-2,2]
                rows.append([yr,name,key,side,gross-.5/risk,gross-1/risk,fvg])
    return pd.DataFrame(rows,columns='year session model side net stress fvg'.split()),counts

def compare(df):
    print('Q21 range',len(df),df.timestamp.min(),df.timestamp.max())
    assert df.timestamp.min()<=pd.Timestamp('2024-12-19',tz='UTC')
    data,counts=run(df)
    print('Q21 windows',counts)
    for (name,key),y in data.groupby(['session','model']):
        x=y.dropna()
        r=x.net.to_numpy()
        def group(mask):
            return [int(mask.sum()),round(float(r[mask].sum()),2)]
        print('Q21',name,key,len(r),len(y)-len(x),np.round([100*(r>0).mean(),r.sum(),x.stress.sum(),*risk_stats(r)],2).tolist(),
              'years/long/short/fvg',*[group(m) for m in (x.year=='first',x.year=='second',x.side==1,x.side==-1,x.fvg)])
