"""V26 historical comparison only. Frozen 2022-12-19 to 2026-12-18.
London first signal 08:15-09:45 local, 8 bars max. NY V23, 16 bars.
"""
from v24 import run,walk,inputs,metrics,interval,np,pd,STEP
from v18 import setup,accept
from v19 import exit19
START='2022-12-19'
END='2026-12-19'

def london(df,days):
    d=setup(df)
    t=d.index
    local=(t+STEP).tz_convert('Europe/London')
    mask=d.ok & d.date.isin(days) & (d.signal!=0) & d.ratio.notna()
    mask &= (local.hour>=8)&(local.hour<10)&((local.hour>8)|(local.minute>0))
    bars=d[['open','high','low','close']].values
    rows=[]
    seen=set()
    gaps=0
    for i in np.flatnonzero(mask):
        z=d.iloc[i]
        if z.date in seen: continue
        seen.add(z.date)
        side=int(z.signal)
        risk=max(.01,round(1.5*z.atr,2))
        kind='trend' if z.phase!=0 else 'range'
        target=(2. if kind=='trend' else 1.25) if z.ratio<=1.25 else (1.5 if kind=='trend' else 1.)
        k=i+1
        while k<len(t) and t[k]-t[k-1]==STEP and k<=i+8:
            k+=1
        if k==i+1:
            gaps+=1
            continue
        path=(bars[i+1:k]-bars[i+1,0])*side/risk
        values=[]
        for goal in [2.,target]:
            _,r=exit19(path,goal)
            if len(path)<8 and -1<r<goal: break
            values.extend([r-.5/risk,r-1/risk])
        if len(values)!=4:
            gaps+=1
            continue
        rows.append([z.date,side,kind,*values])
    return pd.DataFrame(rows,columns=['date','side','kind','fixed','fixedStress','net','stress']),gaps

def gate(data):
    hist={}
    keep=[]
    for row in data.itertuples():
        prior=hist.setdefault((row.side,row.kind),[])
        keep.append(accept(prior[-80:]))
        prior.append(row.net)
    return data.loc[keep].copy()

def pause(data):
    keep=[]
    streak=0
    for r in data.net:
        if streak==3:
            keep.append(False)
            streak=0
        else:
            keep.append(True)
            streak=streak+1 if r<0 else 0
    return data.loc[keep].copy()

def daily(x,days):
    return x.groupby('date').net.sum().reindex(days,fill_value=0.)

def report(df):
    assert df.timestamp.min()<=pd.Timestamp('2021-12-19',tz='UTC')
    tr,days=run(df)
    b=tr[(tr.stop=='atr')&(tr.goal==2)].dropna().reset_index(drop=True)
    ref=walk(b,inputs(df,b))
    b=b[['date','side','net','stress']].assign(kind='NY')
    b['fixed']=b.net
    b['fixedStress']=b.stress
    # Do not gate London on availability of later NY candles.
    days=pd.bdate_range('2021-12-19','2026-12-18').strftime('%Y-%m-%d').tolist()
    l,gaps=london(df,days)
    data=pd.concat([l,b],ignore_index=True).sort_values('date',kind='stable')
    assert not data.duplicated(['date','kind']).any()
    td=[t for t in days if START<=t<END]
    def test(x): return x[(x.date>=START)&(x.date<END)].copy()
    dyn=test(data)
    fixed=dyn.assign(net=dyn.fixed,stress=dyn.fixedStress)
    bayes=test(gate(data))
    main=pause(bayes)
    models={'V23':test(b),'V24':test(ref[ref.ev>0]),'expanded':fixed,
            'dynamic':dyn,'Bayes':bayes,'V26':main}
    print('Q26 weekdays gaps',len(td),gaps)
    for name,x in models.items():
        print('Q26',name,metrics(x),'annual',np.round([x.net[(x.date>=str(y-1)+'-12-19')&(x.date<str(y)+'-12-19')].sum() for y in range(2023,2027)],2).tolist())
    for k in ('trend','range','NY'):
        print('Q26',k,'raw',metrics(dyn[dyn.kind==k]),'selected',metrics(main[main.kind==k]))
    for side in [1,-1]:
        print('Q26 side',side,metrics(main[main.side==side]))
    for name in ['zero','V23','V24','Bayes']:
        diff=daily(main,td)-(0 if name=='zero' else daily(models[name],td))
        print('Q26 CI vs',name,interval(diff.rename('net').reset_index(),td))
