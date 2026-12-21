"""V28 independent NY shadow books. B fixed before testing.
BUY requires rising EMA alignment 50 > 200 on closed UTC H1 and H4.
SELL unfiltered. Candidate histories and pauses isolated. No live execution.
"""
import json
from v27 import process,initial,run as reference

def bullish(c,hours):
    bars=c.resample(str(hours)+'h').agg(['last','count'])
    x=bars['last'][bars['count']==4*hours]
    def ema(n): return x.ewm(span=n,min_periods=n,adjust=False).mean()
    z=(ema(50)>ema(200)).astype(int)
    z.index=z.index+pd.Timedelta(hours=hours)
    return z.reindex(c.index,method='ffill',tolerance=pd.Timedelta(hours=hours)-pd.Timedelta(minutes=15)).fillna(0)

def first(window,lo,hi,side):
    for j in range(24,len(window)):
        if lo<=window[j-1,3]<=hi and (window[j,3]-(hi if side>0 else lo))*side>0:
            return j

from v23 import metrics,interval,retest
from v21 import signals, STEP, exit19, risk_stats, np, pd

def run(df,side,begin="2020-01-01",end="2026-12-19"):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    print('Q28 source',len(d),d.index[0],d.index[-1])
    assert d.index.is_unique and d.index.is_monotonic_increasing
    assert np.isfinite(d.values).all() and (d.low>0).all()
    assert (d.high>=d[['open','close']].max(axis=1)).all()
    assert (d.low<=d[['open','close']].min(axis=1)).all()
    up=(bullish(d.close,1)*bullish(d.close,4)) if side==1 else None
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
        confirmed=bool(up.get(entry,0)) if side==1 else True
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


def module(x,state):
    return process(x[x.confirmed].dropna(),state)

def report(df):
    assert df.timestamp.min()<=pd.Timestamp('2020-02-01',tz='UTC')
    raw,days=reference(df)
    shared=process(raw.dropna(),initial())
    frozen={}
    active=[]
    for side in (-1,1):
        orig=shared[(shared.side==side)&shared.B]
        solo=process(raw[raw.side==side].dropna(),initial())
        x,_=run(df,side)
        unfiltered=process(x.dropna(),initial())
        st=initial()
        b=module(x,st)
        frozen[str(side)]=st
        choice=b[b.B]
        active.append(choice)
        print('Q28',side,'raw/gaps/confirmed',len(x),int(x.net.isna().sum()),len(b))
        for label,z in [('shared',orig),('solo',solo[solo.B]),('own',unfiltered[unfiltered.B]),('preBayes',b),('noPause',b[b.A]),('V28',choice)]:
            print('Q28',side,label,metrics(z))
        delta=pd.DataFrame({'date':days})
        delta['net']=delta.date.map(choice.set_index('date').net).fillna(0)-delta.date.map(orig.set_index('date').net).fillna(0)
        print('Q28',side,'interval and delta',interval(choice,days),interval(delta,days))
        for yr in range(2020,2027):
            print('Q28',side,yr,metrics(choice[choice.date.str.startswith(str(yr))]))
    print('Q28 common entry days',len(set(active[0].date)&set(active[1].date)))
    with open('v28_seed.json','w') as f:
        json.dump({'through':'2026-12-18','states':frozen},f,allow_nan=False)
