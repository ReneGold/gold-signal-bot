"""V22. First NY breakout, no re-entry. Only chosen variant and baseline in older data."""
from v21 import signals, STEP, exit19, risk_stats, np, pd

def retest(v,i,last,side,wall):
    for k in range(i+1,min(last,i+5)):
        _,h,l,c=v[k]
        if (c-wall)*side<0: break
        if l<=wall<=h and (c-wall)*side>0: return k

def run(df,older=False):
    begin,end=('2021-06-22','2022-06-22') if older else ('2024-12-19','2026-12-19')
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    print('Q22 source',older,len(d),d.index[0],d.index[-1])
    assert d.index.is_unique and d.index.is_monotonic_increasing
    assert np.isfinite(d.values).all() and (d.low>0).all()
    assert (d.high>=d[['open','close']].max(axis=1)).all()
    assert (d.low<=d[['open','close']].min(axis=1)).all()
    h=d.close.resample('1h').agg(['last','count'])
    x=h['last'][h['count']==4]
    trend=np.sign(x.ewm(span=50,min_periods=50,adjust=False).mean()-x.ewm(span=200,min_periods=200,adjust=False).mean())
    trend.index=trend.index+4*STEP
    tr=pd.concat([d.high,d.close.shift()],axis=1).max(axis=1)-pd.concat([d.low,d.close.shift()],axis=1).min(axis=1)
    normal=tr.rolling(96).median().shift()
    rows=[]
    widths=[]
    days=0
    for day,g in d.groupby(d.index.normalize()):
        date=str(day.date())
        if day.dayofweek>=5 or date>=end: continue
        v=g.reindex(pd.date_range(day,periods=96,freq=STEP)).values
        if np.isnan(v[:24]).any(): continue
        lo,hi=v[:24,2].min(),v[:24,1].max()
        typical=np.median(widths[-20:]) if len(widths)>=20 else np.nan
        widths.append(hi-lo)
        if date<begin: continue
        start=(day.tz_localize(None)+pd.Timedelta(hours=8)).tz_localize('America/New_York').tz_convert('UTC')
        a=int((start-day)/STEP)
        window=v[a-24:a+15]
        missing=np.flatnonzero(np.isnan(window).any(axis=1))
        if len(missing): window=window[:missing[0]]
        if len(window)<25: continue
        days+=1
        sig=signals(window,lo,hi).get('A')
        if not sig: continue
        j,side=sig
        i=a-24+j
        ts=day+i*STEP
        def atr(k):
            prev=v[k-14:k,3]
            return (np.maximum(v[k-13:k+1,1],prev)-np.minimum(v[k-13:k+1,2],prev)).mean()
        vol=atr(i)
        hdir=trend.asof(ts+STEP)
        models={'A':i}
        if side==hdir: models['B']=i
        if side*(v[i,3]-v[i,0])>=.75*vol: models['C']=i
        k=retest(v,i,a-24+len(window),side,hi if side>0 else lo)
        if k is not None: models['D']=k
        if .8*normal[ts]<=vol<=1.8*normal[ts]: models['E']=i
        if hi-lo<=1.5*typical: models['F']=i
        for model,k in models.items():
            risk=max(.01,round(1.5*atr(k),2))
            path=side*(v[k+1:k+17]-v[k+1,0])/risk
            bad=np.flatnonzero(~np.isfinite(path).all(axis=1))
            if len(bad): path=path[:bad[0]]
            for goal in (1.25,1.5,2.):
                r=np.nan
                if len(path):
                    _,r=exit19(path,goal)
                    if len(path)<16 and -1<r<goal: r=np.nan
                rows.append([model+str(goal),date,side,r-.5/risk,r-1/risk])
    print('Q22 days',days)
    return pd.DataFrame(rows,columns=['key','date','side','net','stress'])

def report(data,older=False,chosen=None):
    ranked=[]
    for key,g in data.groupby('key'):
        if older and key not in ('A1.5',chosen): continue
        x=g.dropna()
        r=x.net.to_numpy()
        dd,loss=risk_stats(r)
        first=x.net[x.date<'2025-12-19'].sum()
        second=r.sum()-first
        stress=x.stress.sum()
        if len(r)>=100 and min(first,second,stress)>0 and dd<17.61 and loss<10:
            ranked.append((stress,key))
        print('Q22',key,len(r),len(g)-len(r),np.round([first,second,r.sum(),stress,dd,loss,100*(r>0).mean(),x.net[x.side==1].sum(),x.net[x.side==-1].sum()],2).tolist())
    if not older:
        choice=max(ranked)[1] if ranked else None
        print('Q22 selected by stress',choice)
        return choice
