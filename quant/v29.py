"""V29 exploratory independent SELL books, never pooled. Prior day = previous weekday UTC 00-21 complete."""
from v28 import first, run as baseline, process, initial, metrics, interval, retest, STEP, exit19, np, pd

def opening(day,zone):
    return int(((day.tz_localize(None)+pd.Timedelta(hours=8)).tz_localize(zone).tz_convert('UTC')-day)/STEP)

def run(df,name,begin="2020-01-01",end="2026-12-19"):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    print('Q29 source',len(d),d.index[0],d.index[-1])
    assert d.index.is_unique and d.index.is_monotonic_increasing
    assert np.isfinite(d.values).all() and (d.low>0).all()
    assert (d.high>=d[['open','close']].max(axis=1)).all()
    assert (d.low<=d[['open','close']].min(axis=1)).all()
    side=-1
    prior={}
    rows=[]
    days=[]
    for day,g in d.groupby(d.index.normalize()):
        date=str(day.date())
        if day.dayofweek>=5 or date>=end: continue
        v=g.reindex(pd.date_range(day,periods=96,freq=STEP)).values
        prior[day]=v[:84]
        london=opening(day,'Europe/London')
        ny=opening(day,'America/New_York')
        a=london if name in ('B','DL','EL','F') else ny
        stop=ny+15 if name=='F' else a+15
        if name in ('A','B'): region=v[:24]
        elif name=='C': region=v[london:ny]
        elif name in ('DL','DN'): region=v[a-16:a]
        elif name in ('EL','EN'): region=v[a-8:a]
        elif name=='F': region=prior.get(day-pd.Timedelta(days=3 if day.weekday()==0 else 1))
        else: raise ValueError(name)
        if date<begin or region is None or np.isnan(region).any(): continue
        lo,hi=region[:,2].min(),region[:,1].max()
        window=v[a-24:stop]
        missing=np.flatnonzero(np.isnan(window).any(axis=1))
        if len(missing): window=window[:missing[0]]
        if len(window)<25: continue
        days.append(date)
        j=first(window,lo,hi,side)
        if j is None: continue
        i=a-24+j
        ts=day+i*STEP
        def atr(k):
            prev=v[k-14:k,3]
            return (np.maximum(v[k-13:k+1,1],prev)-np.minimum(v[k-13:k+1,2],prev)).mean()
        wall=hi if side>0 else lo
        k=retest(v,i,a-24+len(window),side,wall)
        if k is None: continue
        entry=day+(k+1)*STEP
        confirmed=True
        ep=v[k+1,0]
        vol=atr(k)
        risk=max(.01,round(1.5*vol,2))
        path=side*(v[k+1:k+17]-ep)/risk
        bad=np.flatnonzero(~np.isfinite(path).all(axis=1))
        if len(bad): path=path[:bad[0]]
        r=np.nan
        if len(path):
            _,r=exit19(path,2.)
            if len(path)<16 and -1<r<2: r=np.nan
        rows.append([date,side,r-.5/risk,r-1/risk,confirmed,ep,ep-side*risk,ep+side*2*risk,str(entry)])
    return pd.DataFrame(rows,columns='date side net stress confirmed entry sl tp stamp'.split()),days



def report(df):
    assert df.timestamp.min()<=pd.Timestamp('2020-02-01',tz='UTC')
    for name in 'A B C DL DN EL EN F'.split():
        x,days=run(df,name)
        if name=='A':
            orig,calendar=baseline(df,-1)
            pd.testing.assert_frame_equal(x,orig)
            assert days==calendar
        z=process(x.dropna(),initial())
        short=initial()
        take=[]
        for i in range(len(z)):
            short['sell']=short['sell'][-40:]
            take.append(process(z.iloc[[i]][x.columns],short).B.iloc[0])
        b=z[z.B]
        print('Q29',name,len(days),'gaps',len(x)-len(z),'raw',metrics(z),'80',metrics(b),'40',metrics(z.loc[take]),'interval80',interval(b,days))
        print('Q29',name,'annual raw/80/40',[[len(t),round(float(t.net.sum()),2)] for year in range(2020,2027) for t in (w[w.date.str.startswith(str(year))] for w in (z,b,z.loc[take]))])
