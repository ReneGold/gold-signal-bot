"""V23. Primary: V22 D, 60 min, 1.5 ATR, 2R. Exploratory grid only.
Subsets BUY/SELL and rolling five-day bootstrap. No trading interface.
"""
from v21 import signals, STEP, exit19, risk_stats, np, pd

def retest(v,i,last,side,wall):
    for k in range(i+1,min(last,i+5)):
        _,h,l,c=v[k]
        if (c-wall)*side<0: break
        if l<=wall<=h and (c-wall)*side>0: return k

def run(df,older=False):
    begin,end=('2019-10-01','2020-10-01') if older else ('2021-12-19','2026-12-19')
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    print('Q23 source',older,len(d),d.index[0],d.index[-1])
    assert d.index.is_unique and d.index.is_monotonic_increasing
    assert np.isfinite(d.values).all() and (d.low>0).all()
    assert (d.high>=d[['open','close']].max(axis=1)).all()
    assert (d.low<=d[['open','close']].min(axis=1)).all()
    rows=[]
    days=[]
    for day,g in d.groupby(d.index.normalize()):
        date=str(day.date())
        if day.dayofweek>=5 or date>=end: continue
        v=g.reindex(pd.date_range(day,periods=96,freq=STEP)).values
        if np.isnan(v[:24]).any(): continue
        lo,hi=v[:24,2].min(),v[:24,1].max()
        if date<begin: continue
        start=(day.tz_localize(None)+pd.Timedelta(hours=8)).tz_localize('America/New_York').tz_convert('UTC')
        a=int((start-day)/STEP)
        window=v[a-24:a+15]
        missing=np.flatnonzero(np.isnan(window).any(axis=1))
        if len(missing): window=window[:missing[0]]
        if len(window)<25: continue
        days.append(date)
        sig=signals(window,lo,hi).get('A')
        if not sig: continue
        j,side=sig
        i=a-24+j
        ts=day+i*STEP
        def atr(k):
            prev=v[k-14:k,3]
            return (np.maximum(v[k-13:k+1,1],prev)-np.minimum(v[k-13:k+1,2],prev)).mean()
        wall=hi if side>0 else lo
        k=retest(v,i,a-24+len(window),side,wall)
        if k is None: continue
        ep=v[k+1,0]
        vol=atr(k)
        extreme=v[i+1:k+1,2].min() if side==1 else v[i+1:k+1,1].max()
        for stop,risk in [('atr',max(.01,round(1.5*vol,2))),
                          ('swing',round((ep-extreme)*side+.1*vol,2))]:
            if risk<=0: continue
            if older and stop!='atr': continue
            path=side*(v[k+1:k+17]-ep)/risk
            bad=np.flatnonzero(~np.isfinite(path).all(axis=1))
            if len(bad): path=path[:bad[0]]
            for goal in ([2.] if older else [1.25,1.5,2.]):
                r=np.nan
                if len(path):
                    _,r=exit19(path,goal)
                    if len(path)<16 and -1<r<goal: r=np.nan
                rows.append([date,side,(k-i)*15,stop,goal,r-.5/risk,r-1/risk])
    return pd.DataFrame(rows,columns='date side wait stop goal net stress'.split()),days

def metrics(x):
    r=x.net.to_numpy(dtype=float)
    dd,streak=risk_stats(r)
    return [len(r),*np.round([100*(r>0).mean() if len(r) else np.nan,
        r.sum(),x.stress.sum(),dd,streak,r[r>0].sum()/max(1e-9,-r[r<0].sum())],2).tolist()]

def interval(x,days):
    r=x.set_index('date').net.reindex(days,fill_value=0.).to_numpy()
    rng=np.random.default_rng(23)
    n=len(r)
    sums=[]
    for _ in range(50):
        starts=rng.integers(n,size=(100,(n+4)//5,1))
        idx=((starts+np.arange(5))%n).reshape(100,-1)[:,:n]
        sums.extend(r[idx].sum(axis=1))
    return np.round(np.percentile(sums,[2.5,97.5]),2).tolist()

def report(df,older=False):
    data,days=run(df,older)
    if not days:
        print('Q23 no days')
        return
    print('Q23 eligible',len(days),days[0],days[-1])
    years=np.array([str(y)+'-12-19' for y in range(2022,2027)])
    for (stop,goal),sub in data.groupby(['stop','goal']):
        for wait in ([60] if older else [15,30,45,60]):
            y=sub[sub.wait<=wait]
            x=y.dropna()
            bins=np.searchsorted(years,x.date.to_numpy(dtype=str),side='right')
            print('Q23',stop,goal,wait,metrics(x),'gap',len(y)-len(x),
                  np.round([x.net[bins==j].sum() for j in range(5)],2).tolist())
            if (stop,goal,wait)==('atr',2.,60):
                print('Q23 primary BUY SELL interval',metrics(x[x.side==1]),metrics(x[x.side==-1]),interval(x,days))
                if not older:
                    for j in range(5):
                        print('Q23 year',2022+j,metrics(x[bins==j]))
