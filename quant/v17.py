"""V17 research. UTC open stamps. No orders. One position per model."""
import numpy as np
import pandas as pd

STEP=pd.Timedelta(minutes=15)
START="2025-12-19"
SPLIT="2026-09-19"
END="2026-12-19"

def ema(x,n):
    return x.ewm(span=n,adjust=False,min_periods=n).mean()

def features(df):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing
    assert np.isfinite(d.values).all() and (d.low>0).all()
    assert (d.high>=d[['open','close','low']].max(axis=1)).all()
    assert (d.low<=d[['open','close']].min(axis=1)).all()
    c=d.close
    tr=pd.concat([d.high,c.shift()],axis=1).max(axis=1)-pd.concat([d.low,c.shift()],axis=1).min(axis=1)
    atr=tr.rolling(14).mean()
    h=c.resample('1h').agg(['last','count'])
    hc=h['last'][h['count']==4]
    fast,slow=ema(hc,50),ema(hc,200)
    # Map hourly features only after the hour has closed.
    def align(x):
        return x.shift(freq='1h').reindex(d.index+STEP,method='ffill').set_axis(d.index)
    er=align((hc-hc.shift(12)).abs()/hc.diff().abs().rolling(12).sum().replace(0,np.nan))
    trend=align(np.sign(fast-slow))
    mode=trend.where(er>=.30,0)
    mid=ema(c,20)
    up=d.high.shift().rolling(20).max()
    dn=d.low.shift().rolling(20).min()
    mean=c.rolling(20).mean()
    std=c.rolling(20).std()
    z=(c-mean)/std.replace(0,np.nan)
    def sign(a,b):
        return np.select([a,b],[1,-1],default=0)
    a=sign((mode==1)&(c>up),(mode==-1)&(c<dn))
    b=sign((mode==1)&(d.low<=mid)&(c>mid)&(c>d.open),
           (mode==-1)&(d.high>=mid)&(c<mid)&(c<d.open))
    box=(er.shift()<.30)&((up-dn)<5*atr.shift())
    k=sign(box&(c>up),box&(c<dn))
    m=sign((mode==0)&(z.shift()<-2)&(z>=-2)&(z<0),
           (mode==0)&(z.shift()>2)&(z<=2)&(z>0))
    d['atr']=atr
    d['mode']=mode
    for name,x in zip('ABCD',[a,b,k,m]):
        d[name]=x
    local=(d.index+STEP).tz_convert('Europe/Berlin')
    d['date']=local.strftime('%Y-%m-%d')
    d['hour']=local.hour
    d['ok']=(local.dayofweek<5)&(local.hour>=8)&(local.hour<18)&(atr>0)&trend.notna()&er.notna()
    return d

def exit_price(rows,side,ep,risk):
    for j,(op,hi,lo,cl) in enumerate(rows):
        start,high,low=side*(np.array([op,hi,lo])-ep)/risk
        if start>=2:
            return j,2.
        if min(high,low)<=-1:
            return j,min(start,-1.)
        if max(high,low)>=2:
            return j,2.
    return j,side*(cl-ep)/risk

def replay(d,name):
    bars=d[['open','high','low','close']].values
    t=d.index
    free=0
    out=[]
    for i in np.flatnonzero(d.ok & (d[name]!=0)):
        if i<free: continue
        row=d.iloc[i]
        side=int(row[name])
        risk=max(.01,round(1.5*row.atr,2))
        stop=i+1
        while stop<len(t) and stop<=i+16 and t[stop]-t[stop-1]==STEP and d.hour.iat[stop]<=20:
            stop+=1
        if stop==i+1:
            out.append((row.date,side,row['mode'],np.nan,risk))
            continue
        j,r=exit_price(bars[i+1:stop],side,bars[i+1,0],risk)
        free=i+1+j
        if free==stop-1 and stop<=i+16 and (stop==len(t) or t[stop]-t[stop-1]!=STEP) and -1<r<2:
            r=np.nan
        out.append((row.date,side,row['mode'],r,risk))
    return pd.DataFrame(out,columns=['date','side','phase','gross','risk'])

def compare(df):
    d=features(df)
    print("Q17 source",d.index[0],d.index[-1],len(d))
    assert d.index[0]<pd.Timestamp(START,tz='UTC')-pd.Timedelta(days=20)
    assert d.index[-1]>=pd.Timestamp('2026-12-18 17:00',tz='UTC')
    for name in 'ABCD':
        alltr=replay(d,name)
        for label,start,end in [('base',START,SPLIT),('check',SPLIT,END),('year',START,END)]:
            days=d.date[d.ok&(d.date>=start)&(d.date<end)].unique()
            sub=alltr[(alltr.date>=start)&(alltr.date<end)]
            x=sub.dropna()
            r=x.gross-.50/x.risk
            eq=np.r_[0,r.cumsum()]
            dd=max(np.maximum.accumulate(eq)-eq)
            pf=r[r>0].sum()/max(1e-10,-r[r<0].sum())
            def group(mask):
                return (int(mask.sum()),round(float(r[mask].sum()),2))
            print('Q17',name,label,len(days),len(x),len(sub)-len(x),round(float((r>0).mean()*100),1),
                  *[round(float(v),2) for v in [r.sum(),r.mean(),pf,dd,(x.gross-1/x.risk).sum()]],
                  'buy/sell',group(x.side==1),group(x.side==-1),'up/down/flat',*[group(x.phase==m) for m in [1,-1,0]],
                  'days3-5',int(x.date.value_counts().between(3,5).sum()))
