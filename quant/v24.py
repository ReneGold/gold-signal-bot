"""V24. Same entries and exits as V23 ATR 60/2. Paper research only."""
from v23 import np,pd,STEP,metrics,interval,run,retest,signals

def inputs(df,base):
    bars=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    features=[]
    for date,side in zip(base.date,base.side):
        day=pd.Timestamp(date,tz='UTC')
        start=(day.tz_localize(None)+pd.Timedelta(hours=8)).tz_localize('America/New_York').tz_convert('UTC')
        a=int((start-day)/STEP)
        v=bars.reindex(pd.date_range(day,periods=96,freq=STEP)).values
        lo,hi=v[:24,2].min(),v[:24,1].max()
        j,d=signals(v[a-24:a+15],lo,hi)['A']
        assert d==side
        i=a-24+j
        wall=hi if side>0 else lo
        k=retest(v,i,a+15,side,wall)
        c=v[k-16:k+1,3]
        p=np.bincount(np.sign(np.diff(c)).astype(int)+1,minlength=3)/16
        h=-sum(q*np.log2(q) for q in p if q)
        atr=(np.maximum(v[k-13:k+1,1],c[-15:-1])-np.minimum(v[k-13:k+1,2],c[-15:-1])).mean()
        atr=max(.01,atr)
        features.append([h,np.log(atr/c[-1]),(hi-lo)/atr,(k-i),side*(c[-1]-wall)/atr])
    return np.array(features)

def estimate(x,r,current):
    # Prior Beta(4,6), L2 logit regularized toward a 40% base probability.
    y=(r>0).astype(float)
    rate=(4+y.sum())/(10+len(y))
    def scale(a):
        return np.clip((a-x.mean(axis=0))/np.maximum(x.std(axis=0),1e-6),-3,3)
    z=np.column_stack([np.ones(len(r)),scale(x)])
    prior=np.r_[np.log(4/6),np.zeros(x.shape[1])]
    penalty=np.diag([2.4]+[12.]*x.shape[1])
    b=prior.copy()
    for _ in range(12):
        p=1/(1+np.exp(-z@b))
        grad=z.T@(p-y)+penalty@(b-prior)
        b-=np.linalg.solve(z.T@((p*(1-p))[:,None]*z)+penalty,grad)
    model=1/(1+np.exp(-np.r_[1,scale(current)]@b))
    prob=(model+rate)/2
    win=(r[r>0].sum()+6.4)/(4+y.sum())
    loss=(6-r[r<=0].sum())/(6+len(y)-y.sum())
    return rate,prob,prob*win-(1-prob)*loss

def walk(base,x):
    hist={1:[],-1:[]}
    pred=[]
    net=base.net.to_numpy()
    for i,side in enumerate(base.side):
        ids=hist[side]
        pred.append(estimate(x[ids],net[ids],x[i]) if len(ids)>=30 else (np.nan,)*3)
        ids.append(i)
    b=base.copy()
    b[['rate','prob','ev']]=np.array(pred)
    return b.dropna().copy()

def report(df):
    alltr,days=run(df)
    base=alltr[(alltr.stop=='atr')&(alltr.goal==2)].dropna().reset_index(drop=True)
    assert base.date.is_unique and base.date.is_monotonic_increasing
    assert df.timestamp.min()<=pd.Timestamp('2021-12-19',tz='UTC')
    b=walk(base,inputs(df,base))
    assert len(b)>0
    print('Q24 full',metrics(base),'rated',b.date.min(),b.date.max())
    for name,g in [('All',b),('Buy',b[b.side==1]),('Sell',b[b.side==-1])]:
        target=(g.net>0).astype(float)
        print('Q24 probability',name,np.round([g.prob.mean(),target.mean(),((g.rate-target)**2).mean(),((g.prob-target)**2).mean()],5).tolist())
        for label,sample in [('reference',g),('filter',g[g.ev>0])]:
            print('Q24',name,label,metrics(sample))
    for cut in ('2022','2023','2024','2025','2026'):
        a=b[(b.date>=str(int(cut)-1)+'-12-19')&(b.date<cut+'-12-19')]
        print('Q24 year',cut,metrics(a),metrics(a[a.ev>0]))
    td=[day for day in days if day>=b.date.min()]
    change=b.copy()
    change['net']=np.where(b.ev>0,0.,-b.net)
    print('Q24 interval and paired delta',interval(b[b.ev>0],td),interval(change,td))
    for lo,hi in [(0,.4),(.4,.5),(.5,1)]:
        a=b[(b.prob>=lo)&(b.prob<hi)]
        print('Q24 bin',lo,len(a),np.round([a.prob.mean(),(a.net>0).mean()],4).tolist())
