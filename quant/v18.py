"""V18 research only. Fixed Gaussian HMM, scalar Kalman filter, daily walk-forward.
No parameter fitting to the test windows. V17 year already explored.
"""
import numpy as np
import pandas as pd
from v17 import STEP,features,exit_price

def states(obs):
    # Hourly move in units of lagged hourly volatility. Forward filter only.
    p=np.ones(3)/3
    transition=np.full((3,3),.04)+np.eye(3)*.88
    mu=np.array([-.65,0.,.65])
    out=[]
    for z in obs:
        p=p@transition
        if np.isfinite(z):
            p*=np.exp(-.5*(np.clip(z,-4,4)-mu)**2)
            p/=p.sum()
        out.append(p.copy())
    return np.array(out)

def setup(df):
    d=features(df)
    h=d.close.resample('1h').agg(['last','count'])
    x=h['last'][h['count']==4]
    diff=x.diff()
    vol=diff.rolling(48).std().shift().replace(0,np.nan)
    p=states((diff/vol).values)
    level=x.iloc[0]
    var=1.
    smooth=[]
    for v in x:
        var+=.04
        gain=var/(var+1)
        level+=gain*(v-level)
        var*=1-gain
        smooth.append(level)
    slope=pd.Series(smooth,index=x.index).diff(4)/vol
    phase=np.select([(p[:,2]>.50)&(slope>0),(p[:,0]>.50)&(slope<0),p[:,1]>.45],[1,-1,0],default=2)
    closed=pd.Series(phase,index=x.index+4*STEP)
    f=closed.reindex(d.index+STEP,method='ffill',tolerance=3*STEP).to_numpy()
    c=d.close
    mid=c.ewm(span=20,adjust=False).mean()
    long=(f==1)&(d.low<=mid)&(c>mid)&(c>d.open)
    short=(f==-1)&(d.high>=mid)&(c<mid)&(c<d.open)
    d['signal']=np.select([long,short,f==0],[1,-1,d.D],default=0)
    d['phase']=f
    d['ratio']=(d.atr/d.atr.rolling(96).median().replace(0,np.nan)).clip(.65,1.6)
    return d

def accept(hist):
    # Beta(4,6) prior on positive net returns. Shrink payoff sizes too.
    if len(hist)<20: return False
    r=np.asarray(hist)
    pos=r[r>0]
    neg=r[r<=0]
    prob=(len(pos)+4)/(len(r)+10)
    win=(pos.sum()+4*1.6)/(len(pos)+4)
    loss=(-neg.sum()+6)/(len(neg)+6)
    return prob*win-(1-prob)*loss>0

def replay(d):
    bars=d[['open','high','low','close']].values
    t=d.index
    free=0
    history={}
    out=[]
    gaps=0
    for i in np.flatnonzero(d.ok&(d.signal!=0)&d.ratio.notna()):
        if i<free: continue
        row=d.iloc[i]
        side=int(row.signal)
        risk=max(.01,round(row.atr*(1.25+.25*row.ratio),2))
        key=(int(row.phase!=0),side)
        past=history.setdefault(key,[])
        use=accept([r for day,r in past if day<row.date][-80:])
        stop=i+1
        while stop<len(t) and stop<=i+16 and t[stop]-t[stop-1]==STEP:
            stop+=1
        if stop==i+1:
            gaps+=1
            continue
        j,r=exit_price(bars[i+1:stop],side,bars[i+1,0],risk)
        free=i+1+j
        if free==stop-1 and stop<=i+16 and -1<r<2:
            gaps+=1
            continue
        net=r-.5/risk
        past.append((row.date,net))
        out.append((row.date,side,key[0],use,net,r-1/risk))
    return pd.DataFrame(out,columns=['date','side','trend','use','net','stress']),gaps

def risk_stats(r):
    eq=np.r_[0,np.cumsum(r)]
    run=worst=0
    for x in r:
        run=run+1 if x<0 else 0
        worst=max(run,worst)
    return max(np.maximum.accumulate(eq)-eq),worst

def mc(sub,days):
    # Resample five consecutive eligible trading days, including idle days.
    rng=np.random.default_rng(1801)
    groups=sub.groupby('date').net.apply(list).to_dict()
    paths=[groups.get(day,[]) for day in days]
    sims=[]
    for k in range(3000):
        ids=(rng.integers(len(days),size=(len(days)//5+1,1))+np.arange(5))%len(days)
        r=[v for i in ids.flatten()[:len(days)] for v in paths[i]]
        sims.append([sum(r),*risk_stats(r)])
    return np.round(np.percentile(sims,[5,95],axis=0),2).tolist()

def compare(df):
    d=setup(df)
    result,gaps=replay(d)
    print("Q18 source",d.index[0],d.index[-1],len(d),"gaps",gaps)
    for name,start,end in [('older','2024-12-19','2025-12-19'),('known','2025-12-19','2026-12-19')]:
        days=d.date[d.ok&(d.date>=start)&(d.date<end)].unique()
        if len(days)<240:
            print("Q18 incomplete",name,len(days))
            continue
        for filt in [False,True]:
            x=result[result.date.isin(days)]
            if filt: x=x[x.use]
            r=x.net.to_numpy()
            if not len(r):
                print("Q18 empty",name,filt)
                continue
            def group(mask):
                return [int(mask.sum()),round(float(r[mask].sum()),2)]
            print("Q18",name,filt,len(days),len(r),np.round([(r>0).mean()*100,r.sum(),x.stress.sum(),r[r>0].sum()/max(1e-9,-r[r<0].sum()),*risk_stats(r)],2).tolist(),
                "buy sell trend flat",*[group(mask) for mask in [x.side==1,x.side==-1,x.trend==1,x.trend==0]],
                "folds",[round(float(x.net[x.date.isin(chunk)].sum()),2) for chunk in np.array_split(days,4)],
                "mc",mc(x,days))
