"""V25 paper research. Frozen equal weights. No orders or notifications."""
from v24 import np,pd,STEP,metrics,interval,run,retest,signals,inputs,walk,estimate
NAMES=['Bayes','Logit','Forest','Boost','V25']

def kalman(df,base):
    bars=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    out=[]
    for date,side in zip(base.date,base.side):
        day=pd.Timestamp(date,tz='UTC')
        start=(day.tz_localize(None)+pd.Timedelta(hours=8)).tz_localize('America/New_York').tz_convert('UTC')
        a=int((start-day)/STEP)
        v=bars.reindex(pd.date_range(day,periods=96,freq=STEP)).values
        lo,hi=v[:24,2].min(),v[:24,1].max()
        j,d=signals(v[a-24:a+15],lo,hi)['A']
        assert d==side
        k=retest(v,a-24+j,a+15,d,hi if d>0 else lo)
        closes=v[k-24:k+1,3]
        state=closes[0]
        var=1.
        levels=[state]
        for c in closes[1:]:
            var+=.04
            gain=var/(var+1)
            state+=gain*(c-state)
            var*=1-gain
            levels.append(state)
        out.append(side*(state-levels[-5])/max(.01,np.std(np.diff(closes))))
    return np.asarray(out)

def predict(x,r,current):
    from sklearn.ensemble import RandomForestClassifier,GradientBoostingClassifier
    rate,mixed,_=estimate(x,r,current)
    logit=2*mixed-rate
    y=(r>0).astype(int)
    trees=[]
    for model in (RandomForestClassifier(n_estimators=64,max_depth=3,min_samples_leaf=8,random_state=25,n_jobs=1),
                  GradientBoostingClassifier(n_estimators=30,max_depth=1,min_samples_leaf=8,learning_rate=.05,random_state=25)):
        trees.append(model.fit(x,y).predict_proba(current[None,:])[0,1] if y.min()!=y.max() else rate)
    p=np.array([rate,logit,*trees])
    p=np.r_[p,p.mean()]
    win=(6.4+r[r>0].sum())/(4+y.sum())
    loss=(6-r[r<=0].sum())/(6+len(y)-y.sum())
    return p,p*win-(1-p)*loss

def score(base,x):
    assert base.date.is_unique and base.date.is_monotonic_increasing
    assert np.isfinite(x).all()
    hist={1:[],-1:[]}
    rows=[]
    for i,side in enumerate(base.side):
        ids=hist[side]
        if len(ids)>=30:
            p,ev=predict(x[ids],base.net.to_numpy()[ids],x[i])
            rows.append([i,*p,*ev])
        ids.append(i)
    return pd.DataFrame(rows,columns=['idx']+NAMES+[n+'EV' for n in NAMES]).set_index('idx')

def report(df):
    assert df.timestamp.min()<=pd.Timestamp('2021-12-19',tz='UTC')
    tr,days=run(df)
    a=tr[(tr.stop=='atr')&(tr.goal==2)].dropna().reset_index(drop=True)
    x=inputs(df,a)
    ref=walk(a,x)
    scores=score(a,np.column_stack([x,kalman(df,a)]))
    assert ref.index.equals(scores.index)
    b=ref.join(scores).rename(columns={'prob':'V24','ev':'V24EV'})
    days=[t for t in days if t>=b.date.min()]
    print('Q25 coverage',len(a),len(b),b.date.min(),b.date.max(),len(days))
    print('Q25 V23',metrics(b))
    y=(b.net>0).astype(float)
    for name in ['V24']+NAMES:
        mask=b[name+'EV']>0
        print('Q25',name,'Brier',round(float(((b[name]-y)**2).mean()),6),metrics(b[mask]))
    selected=b[b.V25EV>0]
    for side in [1,-1]:
        print('Q25 side',side,metrics(selected[selected.side==side]))
    for yr in range(2022,2027):
        z=b[(b.date>=str(yr-1)+'-12-19')&(b.date<str(yr)+'-12-19')]
        print('Q25 year',yr,metrics(z[z.V25EV>0]))
    print('Q25 interval',interval(selected,days))
    for label,mask in [('V23',np.ones(len(b),bool)),('V24',b.V24EV>0)]:
        change=b.copy()
        change['net']=b.net*((b.V25EV>0).astype(int)-np.asarray(mask,dtype=int))
        print('Q25 delta',label,interval(change,days))
    for lo,hi in [(0,.4),(.4,.5),(.5,1.01)]:
        z=b[(b.V25>=lo)&(b.V25<hi)]
        print('Q25 calibration',lo,len(z),np.round([z.V25.mean(),(z.net>0).mean()],4).tolist())
