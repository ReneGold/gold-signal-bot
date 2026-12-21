"""V38 exploratory shadow filter, fixed V34 opportunities. No orders.
Fractional likelihood with 40-trade half-life and similarity kernel.
Dirichlet prior masses 4 at +1.5 and 6 at -1 R. Primary gate after 20
settlements: lower 10% quantile of conditional mean net R above zero.
Model intervals assume exchangeable weighted observations, not guarantees.
"""
from v34 import np,pd,STEP,fetch,candidates,metrics,replay
from v30 import trend
from scipy.stats import beta

def estimate(features,r,i):
    # never use the current outcome
    past=np.array(r[:i],dtype=float)
    dist=np.abs(features[:i]-features[i]).mean(axis=1)
    w=np.exp(-dist)*2.**(-np.arange(i-1,-1,-1)/40)
    mass=np.r_[4.,6.,w]
    pay=np.r_[1.5,-1.,past]
    wins=mass[pay>0].sum()
    p=wins/mass.sum()
    lo,hi=beta.ppf([.05,.95],wins,mass.sum()-wins)
    ev=mass@pay/mass.sum()
    draws=np.random.default_rng(38000+i).dirichlet(mass,4000)@pay
    q=np.quantile(draws,.1)
    return p,lo,hi,ev,q,(4+(past>0).sum())/(10+i),float((past>0).mean())

def score(p,y):
    return float(np.mean((p-y)**2))

def report(df):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.values).all()
    assert (d.low>0).all() and (d.high>=d.max(axis=1)).all() and (d.low<=d.min(axis=1)).all()
    assert d.index[0]<=pd.Timestamp('2023-12-25',tz='UTC')
    events,clock=candidates(d)
    x,_=replay(d,events,clock,'PS')
    x=x[x.status=='closed'].reset_index(drop=True)
    i=clock.get_indexer(pd.to_datetime(x.time,utc=True).dt.tz_convert('Europe/Berlin'))
    assert (i>=0).all() and (np.diff(i)>12).all()
    c=d.close
    vol=(np.maximum(d.high,c.shift())-np.minimum(d.low,c.shift())).rolling(14).mean()
    ratio=(vol/vol.rolling(96).median()).to_numpy()[i]
    strength=((c-c.shift(12))/vol).to_numpy()[i]*x.side.to_numpy()
    f=np.column_stack([x.side,(x.model=='P').astype(float),trend(c,60)[i]*x.side,
        trend(c,15)[i]*x.side,np.clip(np.log2(ratio),-2,2),np.clip(strength/3,-2,2)])
    assert np.isfinite(f).all()
    z=x.iloc[20:].copy().reset_index(drop=True)
    z[['p','lo','hi','ev','q','base','simple']]=pd.DataFrame([estimate(f,x.net.to_numpy(),j) for j in range(20,len(x))])
    y=(z.net>0).to_numpy(float)
    print('Q38 source',len(d),len(x),z.date.min(),z.date.max())
    print('Q38 Brier adaptive/prior/simple',*[round(score(z[k].values,y),5) for k in ['p','base','simple']])
    delta=(z.p.to_numpy()-y)**2-(z.simple.to_numpy()-y)**2
    n=len(z)
    starts=np.random.default_rng(38).integers(n,size=(10000,(n+4)//5,1))
    idx=((starts+np.arange(5))%n).reshape(10000,-1)[:,:n]
    print('Q38 paired delta 95%',np.quantile(delta[idx].mean(axis=1),[.025,.975]))
    for name,w in [('reference',z),('gate',z[z.q>0]),('skip',z[z.q<=0]),('evOnly',z[z.ev>0])]:
        print('Q38',name,metrics(w),'years',[(a,len(b),round(float(b.net.sum()),2)) for a,b in w.groupby(w.date.str[:4])])
    print('Q38 mean p hit width ev realized',np.round([z.p.mean(),y.mean(),(z.hi-z.lo).mean(),z.ev.mean(),z.net.mean()],4))
    for k,g in z.groupby(np.floor(z.p*10)):
        print('Q38 calibration',k,len(g),round(float(g.p.mean()),3),round(float((g.net>0).mean()),3))
