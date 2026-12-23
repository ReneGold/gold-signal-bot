"""AURUM SIMPLE V1. XAU/USD M5, historical simulation only.
Fixed $25 budget including round trip cost, $50 daily realised loss budget.
Weekdays UTC 01:00-20:00, flat at session end. No orders or notifications.
"""
import numpy as np
import pandas as pd

def wilder(x):
    a=x.to_numpy(dtype=float)
    y=np.full(len(a),np.nan)
    start=np.flatnonzero(np.isfinite(a))
    if len(start)>=14:
        k=start[0]+13
        y[k]=a[k-13:k+1].mean()
        for i in range(k+1,len(a)):
            y[i]=(13*y[i-1]+a[i])/14
    return pd.Series(y,index=x.index)

def signals(d):
    c=d.close
    fast=c.ewm(span=20,adjust=False).mean()
    slow=c.ewm(span=50,adjust=False).mean()
    u,v=d.high.diff(),-d.low.diff()
    p=wilder(u.where((u>v)&(u>0),0))
    m=wilder(v.where((v>u)&(v>0),0))
    adx=wilder((100*(p-m).abs()/(p+m).replace(0,np.nan)).where(p+m!=0,0))
    atr=wilder(pd.concat([d.high-d.low,(d.high-c.shift()).abs(),(d.low-c.shift()).abs()],axis=1).max(axis=1))
    long=(fast>slow)&(slow>slow.shift())&(d.low<=fast)&(c>fast)&(c>d.open)
    short=(fast<slow)&(slow<slow.shift())&(d.high>=fast)&(c<fast)&(c<d.open)
    side=pd.Series(np.select([long,short],[1,-1],default=0),index=d.index)
    return d.assign(side=side.where((adx>20)&(atr>0),0),dist=np.ceil(150*atr)/100)

def exit_price(b,side,stop,target):
    if side*(b.open-stop)<=0: return b.open,'open_stop'
    if side*(b.open-target)>=0: return target,'target'
    bad,good=(b.low,b.high) if side==1 else (b.high,b.low)
    if side*(bad-stop)<=0: return stop,'stop' if side*(good-target)<0 else 'both'
    if side*(good-target)>=0: return target,'target'
    return None,''

def simulate(bars,cost):
    ledger=[]
    for date,day in bars.groupby(bars.index.normalize()):
        day=day[(day.index.hour>=1)&(day.index.hour<20)]
        if len(day)!=228: raise ValueError('incomplete session')
        prev=None
        pnl=0.
        side=0
        for i,b in enumerate(day.itertuples()):
            if not side and prev and prev.side and pnl>=-25-1e-8:
                side=prev.side
                entry=b.open
                size=25/(prev.dist+cost)
                stop=entry-side*prev.dist
                target=entry+side*2*prev.dist
                start=b.Index
            if side:
                px,why=exit_price(b,side,stop,target)
                if px is None and i==len(day)-1: px,why=b.close,'session'
                if px is not None:
                    net=size*((px-entry)*side-cost)
                    pnl+=net
                    ledger.append((start,b.Index,side,why,net,cost*size))
                    side=0
            prev=b
    return pd.DataFrame(ledger,columns=['start','end','side','reason','net','fees'])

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
    for cost in [.5,1.]:
        z=simulate(bars,cost)
        if z.empty:
            print('NO TRADES',cost)
            continue
        x=z.net
        eq=np.r_[0,x.cumsum()]
        weeks=z.groupby(z.start.dt.isocalendar().week).net.sum()
        print('RESULT',first,cost,'N',len(z),'wins',sum(x>0),'net',round(x.sum(),2),
              'costs',round(z.fees.sum(),2),'PF',round(x[x>0].sum()/-x[x<0].sum(),3) if (x<0).any() else None,
              'DD',round((np.maximum.accumulate(eq)-eq).max(),2),'weeks+',sum(weeks>0),
              'worst_day',round(z.groupby(z.start.dt.date).net.sum().min(),2))
        print('DETAIL',z.reason.value_counts().to_dict(),z.groupby('side').net.sum().round(2).to_dict())
        print('WEEK',weeks.round(2).to_dict())

def fetch(end,key):
    import os,json,time,urllib.request,urllib.parse
    if not key: raise SystemExit("Missing Twelve Data credential")
    pages=[]
    for page in range(4):
        if page: time.sleep(21)
        query=urllib.parse.urlencode(dict(symbol='XAU/USD',interval='5min',timezone='UTC',
              end_date=end.strftime('%Y-%m-%d %H:%M:%S'),outputsize=5000,apikey=key))
        try:
            with urllib.request.urlopen('https://api.twelvedata.com/time_series?'+query,timeout=40) as res:
                obj=json.load(res)
                print('page',page+1,'credit cost',res.headers.get('api-credits-used','unknown'),
                      'remaining',res.headers.get('api-credits-left','unknown'))
        except Exception:
            raise SystemExit('Data request failed') from None
        meta=obj.get('meta',{})
        if meta.get('symbol')!='XAU/USD' or meta.get('interval')!='5min':
            raise SystemExit('Invalid or unavailable M5 feed')
        g=pd.DataFrame(obj['values']).set_index('datetime')
        g.index=pd.to_datetime(g.index,utc=True)
        if g.index.max()>end or len(g)<100: raise SystemExit('Page bounds')
        pages.append(g)
        end=g.index.min()-pd.Timedelta(minutes=5)
    return pd.concat(pages).sort_index()

if __name__=='__main__':
    import os,time
    key=os.environ.pop('TWELVE_DATA_API_KEY','')
    # Both slices predeclared, no training or selection.
    run(fetch(pd.Timestamp('2026-12-18 23:55',tz='UTC'),key),'2026-11-09','2026-12-19')
    time.sleep(21)
    run(fetch(pd.Timestamp('2026-10-09 23:55',tz='UTC'),key),'2026-08-31','2026-10-10')
