"""AURUM V10.1 XAU/USD M5 research. UTC open times. One bar next-open to next-open. No orders."""
import sys
import pandas as pd
import numpy as np

def samples(d, minutes=5):
    d=d.copy()
    d.index=pd.to_datetime(d.index,utc=True)
    a=d[['open','high','low','close']].to_numpy(float)
    if not (np.isfinite(a).all() and (a>0).all() and
            (a[:,1]==a.max(axis=1)).all() and (a[:,2]==a.min(axis=1)).all()
            and d.index.is_unique and d.index.is_monotonic_increasing):
        raise ValueError('Check OHLC and timestamp order')
    step=pd.Timedelta(minutes=minutes)
    if not (d.index.floor(step)==d.index).all(): raise ValueError('Interval')
    d=d[d.index.weekday<5]
    group=d.index.to_series().diff().ne(step).cumsum()
    frames=[]
    for _,g in d.groupby(group):
        if len(g)<27: continue
        c=g.close
        r=c.diff()
        v=r.rolling(24).std().replace(0,np.nan)
        x=pd.DataFrame(dict(momentum=r/v,trend=c.diff(6)/(v*np.sqrt(6)),
           location=(c-c.rolling(24).mean())/(v*np.sqrt(24)),
           volatility=r.rolling(6).std()/v-1,
           body=(c-g.open)/(g.high-g.low).replace(0,np.nan)))
        if "volume" in g:
            x["activity"]=np.log((1+g.volume)/(1+g.volume.shift().rolling(24).mean()))
        x['move']=g.open.shift(-2)-g.open.shift(-1)
        x['exit']=g.index.to_series().shift(-2)
        frames.append(x.dropna())
    if not frames: raise ValueError('No contiguous data')
    return pd.concat(frames)

def predict(s,minutes=5):
    X=np.tanh(s.iloc[:,:-2].to_numpy()/2)
    y=(s.move.to_numpy()>0).astype(float)
    weeks=s.index.tz_localize(None).to_period('W')
    preds=[]
    for w in weeks.unique()[4:]:
        test=np.where(weeks==w)[0]
        train=np.where((weeks<w)&(s.exit<s.index[test[0]]))[0][-2000:]
        if len(train)<100: continue
        for ids in np.array_split(test,max(1,int(np.ceil(len(test)/128)))):
            delta=(X[ids,None,:]-X[train])*(np.pi/4)
            # Product of squared overlaps of single-qubit angle states.
            # Matched Gaussian kernel has same local quadratic expansion.
            out=s.iloc[ids][['move','exit']].copy()
            out['week']=str(w)
            out['base']=(y[train].sum()+1)/(len(train)+2)
            for name,K in [('gauss',np.exp(-(delta**2).sum(2))),
                           ('quant',np.prod(np.cos(delta)**2,axis=2))]:
                out[name]=(K@y[train]+1)/(K.sum(1)+2)
            preds.append(out)
    if not preds: raise ValueError('Need more weeks of training data')
    return pd.concat(preds)

def report(o):
    print('Test',o.index.min(),o.index.max(),len(o),'observations')
    for name in ['base','gauss','quant']:
        p=o[name]
        brier=(p-(o.move>0).astype(float))**2
        side=(p>.55).astype(int)-(p<.45).astype(int)
        print(name,'Brier',round(brier.mean(),6),'signals',side.abs().sum())
        if not side.abs().sum(): continue
        for cost in [.5,1.0]:
            net=side*o.move-side.abs()*cost
            print('cost',cost,'net per oz',round(net.sum(),2),'positive weeks',
                  int((net.groupby(o.week).sum()>0).sum()),'/',o.week.nunique())

def fetch():
    import os,json,time,urllib.request,urllib.parse
    key=os.environ.pop("TWELVE_DATA_API_KEY", "")
    if not key: raise SystemExit("Missing Twelve Data credential")
    end=pd.Timestamp('2026-12-18 23:55',tz='UTC')
    pages=[]
    for page in range(4):
        if page: time.sleep(20)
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

def run(d):
    d=d.copy()
    d.index=pd.to_datetime(d.index,utc=True)
    for k in ['open','high','low','close']: d[k]=pd.to_numeric(d[k])
    print('M5 UTC',d.index.min(),d.index.max(),'bars',len(d),
          'weekend',int((d.index.weekday>=5).sum()),
          'gaps including breaks',int((d.index.to_series().diff()>pd.Timedelta(minutes=5)).sum()))
    v=pd.to_numeric(d.pop('volume'),errors='coerce') if 'volume' in d else None
    use=v is not None and np.isfinite(v).all() and (v>=0).all() and v.nunique()>1
    print('Volume', 'missing' if v is None else 'usable' if use else 'incomplete or constant')
    s=samples(d)
    if use:
        z=samples(d.assign(volume=v))
        if not s.index.equals(z.index): raise ValueError('Different timestamps')
    print('Price only')
    report(predict(s))
    if use:
        print('Price and relative activity')
        report(predict(z))

if __name__=='__main__':
    run(pd.read_csv(sys.argv[1],index_col=0) if len(sys.argv)>1 else fetch())
