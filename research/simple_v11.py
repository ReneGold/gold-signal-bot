"""Five independent paper simulations. A both, B short, C long, D H1 both, E H1 short."""
from simple_v1 import signals, simulate, fetch, np, pd

def trend(c,idx):
    h=c.resample('1h').agg(['last','count'])
    x=h.loc[h['count']==12,'last']
    fast=x.ewm(span=20,adjust=False).mean()
    slow=x.ewm(span=50,adjust=False).mean()
    t=pd.Series(np.sign(fast-slow).where((fast-slow)*slow.diff()>0,0),index=x.index)
    return t.reindex((idx+pd.Timedelta(minutes=5)).floor('h')-pd.Timedelta(hours=1)).fillna(0).to_numpy()

def run(raw,first,last):
    d=raw[['open','high','low','close']].astype(float)
    d.index=pd.to_datetime(d.index,utc=True)
    if not (d.index.is_unique and d.index.is_monotonic_increasing and
            np.isfinite(d.values).all() and (d.values>0).all() and
            (d.high==d.max(axis=1)).all() and (d.low==d.min(axis=1)).all()
            and (d.index==d.index.floor('5min')).all()): raise ValueError('invalid bars')
    idx=pd.date_range(first,last,freq='5min',tz='UTC',inclusive='left')
    idx=idx[idx.weekday<5]
    print('DATA',first,last,len(raw),'weekend',sum(d.index.weekday>=5),'required',len(idx),'missing',len(idx.difference(d.index)))
    if len(idx.difference(d.index)): raise ValueError('weekday data incomplete')
    d=d[d.index.weekday<5]
    if (d.index<idx[0]).sum()<250: raise ValueError('warmup')
    bars=signals(d).loc[idx]
    h=trend(d.close,idx)
    s=bars.side
    for mode,mask in zip('ABCDE',[s!=0,s<0,s>0,s==h,(s==h)&(s<0)]):
        for cost in [.5,1.]:
            z=simulate(bars.assign(side=s.where(mask,0)),cost)
            x=z.net
            eq=np.r_[0,x.cumsum()]
            print('COMPARE',first,mode,cost,len(z),sum(x>0),round(x.sum(),2),round((np.maximum.accumulate(eq)-eq).max(),2))

if __name__=='__main__':
    import os,time
    key=os.environ.pop('TWELVE_DATA_API_KEY','')
    for i,(first,last) in enumerate([('2026-11-09','2026-12-19'),('2026-08-31','2026-10-10'),('2026-05-04','2026-06-13')]):
        if i: time.sleep(21)
        run(fetch(pd.Timestamp(last,tz='UTC')-pd.Timedelta(minutes=5),key),first,last)
