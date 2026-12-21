"""V37 exploratory. V34 execution unchanged. New filters applied before slot allocation.
B high, C trend, D both. E 1.25/1.5/1.75 times mean TR, TP 3 stop distances.
Earlier interval separate with independent warmup. No live orders.
"""
from v31 import np,pd,STEP,trend,metrics,fetch,zones
from v34 import replay,candidates as original

def candidates(d,start):
    h,l,c=d.high,d.low,d.close
    vol=(np.maximum(h,c.shift())-np.minimum(l,c.shift())).rolling(14).mean()
    normal=vol/vol.rolling(96).median()
    clock=(d.index+STEP).tz_convert('Europe/Berlin')
    valid=(clock.year>=start)&(clock.dayofweek<5)&(clock.hour>=7)&(clock.hour<21)
    days=clock[valid].normalize().nunique()
    base=10*normal.between(.65,1.8).astype(int)+5*((clock.hour>=8)&(clock.hour<17))+5*(1.5*vol>=5)
    t1,t2=trend(c,60),trend(c,15)
    records=[]
    for side in [1,-1]:
        o,y=d.open*side,c*side
        u,b=(h,l) if side==1 else (-l,-h)
        ret=y.diff()
        rsi=100*ret.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()/ret.abs().ewm(alpha=1/14,adjust=False).mean()
        score=base+10*(t1==side)+10*(t2==side)+15*(y>u.shift().rolling(3).max())
        score+=15*(y-b>=.7*(u-b))+10*(rsi.between(50,70)&(rsi>rsi.shift()))
        for name,signal,strong in zones(o,u,b,y,vol):
            if name!='D': continue
            points=score+10+10*strong
            for i in np.flatnonzero(valid&signal&(points>=60)):
                if i>=36 and d.index[i]-d.index[i-36]==36*STEP:
                    records.append((i,side,int(points.iloc[i]),round(1.5*vol.iloc[i],2)))

    return sorted(records),clock


def choose(events,vol,ratio,m,mode):
    for i,side,n,risk in events:
        if mode in 'BD' and not ratio[i]>1.3: continue
        if mode in 'CD' and not m[i]*side>0: continue
        if mode=='E':
            k=1.75 if ratio[i]>1.3 else 1.25 if ratio[i]<.8 else 1.5
            risk=round(k*vol[i],2)
        yield i,side,n,risk

def report(df,start=2024):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.values).all()
    assert (d.low>0).all() and (d.high>=d.max(axis=1)).all() and (d.low<=d.min(axis=1)).all()
    assert d.index[0]<=pd.Timestamp(str(start-1)+'-12-25',tz='UTC')
    events,clock=candidates(d,start)
    if start==2024: assert events==original(d)[0]
    c=d.close
    vol=(np.maximum(d.high,c.shift())-np.minimum(d.low,c.shift())).rolling(14).mean()
    ratio=(vol/vol.rolling(96).median()).to_numpy()
    m=trend(c,15)
    print('Q37 source',len(d),d.index[0],d.index[-1])
    for mode in 'ABCDE':
        x,_=replay(d,choose(events,vol.to_numpy(),ratio,m,mode),clock,'PS')
        z=x[x.status=='closed']
        if mode=='A':
            prior=z.iloc[20:]
            idx=clock.get_indexer(pd.to_datetime(prior.time,utc=True).dt.tz_convert('Europe/Berlin'))
            assert (idx>=0).all()
            focus=set(prior[ratio[idx]>1.3].time) if start==2024 else set()
        print('Q37',start,mode,metrics(z),'severe',round(float(z.severe.sum()),2),'gaps',len(x)-len(z),'years',[(yr,len(w),round(float(w.net.sum()),2)) for yr,w in z.groupby(z.date.str[:4])])
        if mode=='B':
            print('Q37 B excluding V36 focus',len(focus),metrics(z[~z.time.isin(focus)]))
