"""AURUM V10.2. Fixed research design, no orders. Primary quant/30 min.
Prior weeks only, one position per arm. Outcomes USD per ounce.
Signal at close, entry next open. No stops or intrabar modelling.
"""
import numpy as np
import pandas as pd
from aurum_m5 import fetch, samples
STEP=pd.Timedelta(minutes=5)
H=(1,3,6,12)

def design(d):
    d=d[['open','high','low','close']].astype(float).copy()
    d.index=pd.to_datetime(d.index,utc=True)
    samples(d)  # OHLC, order and grid validation
    weekend=d.index.weekday>=5
    print('AUDIT',len(d),'weekend',weekend.sum(),'flat',(d.high==d.low).sum())
    d=d[~weekend]
    # Do not silently drop observations ahead of unexpected gaps.
    groups=d.index.tz_localize(None).to_period('W')
    parts=[]
    for _,g in d.groupby(groups):
        if not (g.index.to_series().diff().iloc[1:]==STEP).all():
            raise ValueError('Missing weekday data; review calendar')
        c=g.close
        r=c.diff()
        tr=pd.concat([g.high-g.low,(g.high-c.shift()).abs(),(g.low-c.shift()).abs()],axis=1).max(axis=1)
        def smooth(x):
            return x.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
        atr=smooth(tr).replace(0,np.nan)
        u,v=g.high.diff(),-g.low.diff()
        plus=100*smooth(u.where((u>v)&(u>0),0))/atr
        minus=100*smooth(v.where((v>u)&(v>0),0))/atr
        adx=smooth(100*(plus-minus).abs()/(plus+minus).replace(0,np.nan))
        location=(c-c.ewm(span=20,adjust=False).mean())/atr
        z=pd.DataFrame(dict(momentum=r/atr,accel=r.diff()/atr,trend=c.diff(6)/(3*atr),
            extension=location/2,range_ratio=tr/atr-1,adx=(adx-20)/15,di=(plus-minus)/20))
        z['regime']=np.where(adx>=20,'trend','range')
        z['extended']=location.abs()>=2
        z['session']=np.select([g.index.hour<8,g.index.hour<14],['00-08','08-14'],default='14-20')
        for h in H:
            z[str(h)]=g.open.shift(-1-h)-g.open.shift(-1)
        # Common candidate set for all horizons; exclude rollover hours.
        z=z.iloc[60:]
        parts.append(z[(z.index.hour<20)&(z.index.hour>=1)].dropna())
    return pd.concat(parts)

def walk(s):
    weeks=s.index.tz_localize(None).to_period('W')
    x=np.tanh(s.iloc[:,:7].to_numpy()/2)
    m=s[[str(h) for h in H]].to_numpy()
    rows=[]
    for w in weeks.unique()[4:]:
        tr=np.where(weeks<w)[0][-2000:]
        te=np.where(weeks==w)[0]
        if len(tr)<100 or not len(te): raise ValueError('Insufficient sample')
        assert s.index[tr[-1]]+13*STEP<s.index[te[0]]
        for j in range(0,len(te),100):
            ids=te[j:j+100]
            a=(x[ids,None,:]-x[tr])*(np.pi/4)
            o=s.iloc[ids].copy()
            o['week']=str(w)
            for name,k in [('gauss',np.exp(-(a*a).sum(2))),('quant',(np.cos(a)**2).prod(2))]:
                # Two prior observations at zero move. No use of test returns.
                ev=k@m[tr]/(2+k.sum(1,keepdims=True))
                for i,h in enumerate(H): o[name+str(h)]=ev[:,i]
            rows.append(o)
    if not rows: raise ValueError('Need more than four weeks')
    return pd.concat(rows)

def trades(o,name,h,gate):
    free=o.index.min()
    keep=[]
    p=o[name+str(h)]
    for t,forecast in p.items():
        if t<free or abs(forecast)<=gate: continue
        keep.append(t)
        free=t+h*STEP
    a=o.loc[keep].copy()
    a['gross']=np.sign(p.loc[keep])*a[str(h)]
    a['net']=a.gross-.50
    return a

def summary(o):
    print('TEST',o.index.min(),o.index.max(),len(o),o.week.nunique())
    for name in ['gauss','quant']:
        for h in H:
            for gate in [0,.50]:
                z=trades(o,name,h,gate)
                eq=np.r_[0,z.net.cumsum()]
                print('RESULT',name,h*5,gate,len(z),round(z.gross.sum(),2),round(z.net.sum(),2),
                      round(z.net.sum()-.50*len(z),2),int((z.groupby('week').net.sum()>0).sum()),
                      round(float((np.maximum.accumulate(eq)-eq).max()),2))
                if (name,h,gate)==('quant',6,.50):
                    for key in ['week','regime','extended','session']:
                        for label,g in z.groupby(key):
                            print('PRIMARY',key,label,len(g),round(g.net.sum(),2))

if __name__=='__main__':
    data=fetch()
    print('VOLUME','present' if 'volume' in data else 'absent')
    if len(data)!=20000: raise ValueError('Unexpected coverage')
    summary(walk(design(data)))
