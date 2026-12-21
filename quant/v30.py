"""V30 exploratory M5. Fixed one-hour slots from each trigger, including skipped
signals. Historical OHLC simulation only. Equal thirds, unchanged stop.
"""
import numpy as np
import pandas as pd
from v18 import states,accept
from v19 import exit19
from v23 import metrics
from observe import request,urlencode
import os
STEP=pd.Timedelta(minutes=5)

def fetch(end):
    args=dict(symbol="XAU/USD",interval="5min",timezone="UTC",outputsize=5000,
              apikey=os.environ["TWELVE_DATA_API_KEY"],end_date=end.strftime("%Y-%m-%d %H:%M:%S"))
    obj=request("https://api.twelvedata.com/time_series?"+urlencode(args))
    meta=obj.get('meta',{})
    if meta.get('symbol')!='XAU/USD' or meta.get('interval')!='5min': raise ValueError('feed')
    d=pd.DataFrame(obj['values']).rename(columns={'datetime':'timestamp'})
    d.timestamp=pd.to_datetime(d.timestamp,utc=True)
    assert d.timestamp.max()<=end
    return d

def trend(c,m):
    r=c.resample(str(m)+'min').agg(['last','count'])
    x=r['last'][r['count']==m//5]
    level=x.iloc[0]
    p=1.
    levels=[]
    for price in x:
        p+=.06
        k=p/(1+p)
        level+=k*(price-level)
        p*=1-k
        levels.append(level)
    slope=np.sign(pd.Series(levels,index=x.index).diff())
    if m==60:
        ret=x.diff()
        probs=states((ret/ret.rolling(48).std().shift().replace(0,np.nan)).values)
        phase=np.argmax(probs,axis=1)-1
        slope=slope.where((phase==slope)&(np.arange(len(x))>=50),0)
    duration=pd.Timedelta(minutes=m)
    slope.index+=duration
    return slope.reindex(c.index+STEP,method='ffill',tolerance=duration-STEP).to_numpy()

def payoff(path,targets):
    return float(np.mean([exit19(path,t)[1] for t in targets]))

def report(df):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.values).all()
    assert d.index[0]<=pd.Timestamp('2024-12-20',tz='UTC')
    assert (d.low>0).all() and (d.high>=d.max(axis=1)).all() and (d.low<=d.min(axis=1)).all()
    h,l,c=d.high,d.low,d.close
    vol=(np.maximum(h,c.shift())-np.minimum(l,c.shift())).rolling(14).mean()
    top=h.shift().rolling(36).max()
    bottom=l.shift().rolling(36).min()
    ma=c.ewm(span=9,adjust=False).mean()
    direction=trend(c,60)
    ok=direction==trend(c,15)
    clock=(d.index+STEP).tz_convert('Europe/Berlin')
    valid=(clock.year>=2025)&(clock.dayofweek<5)&(clock.hour>=7)&(clock.hour<21)
    days=clock[valid].normalize().nunique()
    cross=np.sign(c-ma)
    trigger=valid & ok & (direction!=0) & (cross==direction) & (cross.shift()!=cross)
    free=0
    rows=[]
    gaps=0
    for i in np.flatnonzero(trigger):
        if i<free or i<36: continue
        free=i+13
        if i+12>=len(d) or d.index[i+12]-d.index[i-36]!=48*STEP:
            gaps+=1
            continue
        side=int(direction[i])
        zone=(l.iloc[i-2:i+1].min()<=bottom.iloc[i-2]+vol.iloc[i]*.5 and c.iloc[i]>bottom.iloc[i-2]) if side>0 else (h.iloc[i-2:i+1].max()>=top.iloc[i-2]-vol.iloc[i]*.5 and c.iloc[i]<top.iloc[i-2])
        risk=max(.01,round(1.5*vol.iloc[i],2))
        path=side*(d.values[i+1:i+13]-d.open.iloc[i+1])/risk
        rows.append([str(clock[i].date()),side,zone,risk,payoff(path,[2]),payoff(path,[.5,1,1.5])])
    x=pd.DataFrame(rows,columns='date side zone risk single split'.split())
    print('Q30 data',d.index[0],d.index[-1],len(d),days,gaps)
    for zone in (False,True):
        for target in ('single','split'):
            z=x[x.zone].copy() if zone else x.copy()
            z['net']=z[target]-.5/z.risk
            z['stress']=z[target]-1/z.risk
            hist={1:[],-1:[]}
            flags=[]
            for row in z.itertuples():
                buf=hist[row.side]
                flags.append(accept(buf[-80:]))
                buf.append(row.net)
            for mode,w in [('raw',z),('bayes',z.loc[flags])]:
                freq=w.groupby('date').size()
                print('Q30',zone,target,mode,metrics(w),'3-5 days',freq.between(3,5).sum(),'buy/sell/25/26',*[metrics(y)[:4] for y in (w[w.side==1],w[w.side==-1],w[w.date.str.startswith('2025')],w[w.date.str.startswith('2026')])])
