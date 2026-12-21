"""V33 historical paper study. Primary score >=80, both sides, fixed 3D.
Independent books; filters BEFORE cooldown. Skip next eligible signal after
two losses. Stress reprices identical trades with fixed R denominator.
Monte Carlo resamples circular blocks of five realized trades, not forecasts.
"""
from v32 import np,pd,STEP,fetch,candidates,metrics,simulate

def settle(path,secure):
    stop=-1.
    for op,a,b,c in path:
        if op>=3: return 3.
        if min(a,b)<=stop: return min(op,stop)
        if max(a,b)>=3: return 3.
        if secure:
            if max(a,b)>=2: stop=max(stop,1.)
            elif max(a,b)>=1: stop=max(stop,0.)
    return c

def book(d,records,clock,threshold=80,direction=0,secure=False,pause=False):
    bars=d.values
    rows=[]
    free=losses=gaps=skips=0
    count={}
    for i,side,n,risk in records:
        day=str(clock[i].date())
        if n<threshold or (direction and side!=direction): continue
        if i<free or count.get(day,0)>=2 or risk*.15<.5: continue
        if pause and losses>=2:
            skips+=1
            losses=0
            continue
        free=i+13
        count[day]=count.get(day,0)+1
        if i+12>=len(d) or d.index[i+12]-d.index[i]!=12*STEP:
            gaps+=1
            continue
        entry=bars[i+1,0]
        path=side*(bars[i+1:i+13]-entry)/risk
        gross=settle(path,secure)*risk
        net=(gross-.5)/(risk+.5)
        losses=losses+1 if net<0 else 0
        rows.append((day,side,n,net,(gross-1)/(risk+.5),(gross-1.5)/(risk+.5)))
    return pd.DataFrame(rows,columns='date side points net stress severe'.split()),gaps,skips

def mc(r):
    n=len(r)
    if not n: return []
    starts=np.random.default_rng(33).integers(n,size=(10000,(n+4)//5,1))
    idx=((starts+np.arange(5))%n).reshape(10000,-1)[:,:n]
    z=np.asarray(r)[idx]
    curve=np.cumprod(1+.0025*z,axis=1)
    peak=np.maximum.accumulate(np.maximum(1,curve),axis=1)
    dd=(1-curve/peak).max(axis=1)
    seq=np.arange(1,n+1)
    streak=(seq-np.maximum.accumulate(np.where(z>=0,seq,0),axis=1)).max(axis=1)
    return np.round([100*(curve[:,-1]<1).mean(),100*np.quantile(dd,.95),np.quantile(streak,.95)],2).tolist()

def report(df):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.values).all()
    assert d.index[0]<=pd.Timestamp('2023-12-25',tz='UTC')
    assert (d.low>0).all() and (d.high>=d.max(axis=1)).all() and (d.low<=d.min(axis=1)).all()
    records,clock=candidates(d)
    old,_=simulate(d)
    print('Q33 source',len(d),d.index[0],d.index[-1])
    for cutoff in (60,80):
        for label,side,secure,pause in [('fixed',0,False,False),('buy',1,False,False),('sell',-1,False,False),('lock',0,True,False),('pause',0,False,True),('both',0,True,True)]:
            x,gaps,skips=book(d,records,clock,cutoff,side,secure,pause)
            if cutoff==60 and label=='fixed':
                np.testing.assert_allclose(x.net,old[old.target==3].net)
            years=[round(float(x[x.date.str.startswith(y)].net.sum()),2) for y in ['2024','2025','2026']]
            print('Q33',cutoff,label,metrics(x),round(float(x.severe.sum()),2),years,'gap skip',gaps,skips,'MC',mc(x.net))
