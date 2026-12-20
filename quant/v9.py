"""Offline entropy robustness study. No activation or broker connection."""
import sys
import numpy as np
import pandas as pd
from v7 import prepare,regular_gold,features,paths,payoffs,select,estimates,gate,summary
from bot import STEP


def entropy(r):
    q=np.bincount(np.sign(r).astype(int)+1,minlength=3)/len(r)
    q=q[q>0]
    return -np.sum(q*np.log2(q))


def variants(closes):
    r=np.diff(np.log(closes))
    base=entropy(r[-16:])<.95
    # Short-window variance scaling estimate, not evidence of long memory.
    lags=[1,2,4,8]
    path=np.log(closes)
    scales=np.array([np.std(path[k:]-path[:-k]) for k in lags])
    hurst=np.polyfit(np.log(lags),np.log(scales),1)[0] if min(scales)>0 else 0
    centered=r-r.mean()
    ac=np.dot(centered[1:],centered[:-1])
    # Standardized maximum CUSUM for a possible shift in mean return.
    change=np.max(np.abs(centered.cumsum()))/max(np.linalg.norm(centered),1e-14)
    return dict(V8=base,Hurst=base and hurst>.5,Auto=base and ac>0,
                Multi=base and entropy(r[-8:])<.95 and entropy(r)<.95,
                Stable=base and change<1.36)


def bootstrap(weekly):
    # Circular moving blocks of two adjacent weeks, same draws across filters.
    n=len(weekly)
    start=np.random.default_rng(91).integers(n,size=(10000,(n+1)//2))
    idx=((start[:,:,None]+np.arange(2))%n).reshape(10000,-1)[:,:n]
    return np.quantile(weekly[idx].sum(axis=1),[.025,.975])


def compare(df,year):
    t,p,x,g=prepare(regular_gold(df).reset_index(drop=True),pd.Timestamp.now(tz="UTC"))
    z=features(p,x,g)
    ids=[]
    for i in range(len(t)-16):
        _,s,_,trend,v=x[i]
        if g[i]!=g[i+16] or (ids and i<ids[-1]+16):
            continue
        if np.isfinite(z[i]).all() and abs(s)>=.4 and s*trend>0 and v<=1.8:
            ids.append(i)
    ids=np.array(ids,dtype=int)
    bars=paths(p,x,ids,16)*1.5
    atr=x[ids,0]
    side=np.sign(x[ids,1])
    gross=payoffs(bars,side,atr,0)
    net=payoffs(bars,side,atr)
    cuts=[t.searchsorted(pd.Timestamp(year,m,1,tz="UTC")) for m in ((1,4,7,9,11) if year==2026 else (1,3,5,7,8))]
    results=[]
    for low,high in zip(cuts,cuts[1:]):
        train=np.flatnonzero(ids+16<low)
        test=np.flatnonzero((ids>=low)&(ids+16<high))
        if len(train)<100 or len(test)<1:
            raise ValueError("Missing fold")
        both=np.r_[train,test]
        _,j=select(x[ids[both],1:],net[train])
        ml,mc,risk=estimates(z[ids[both]],bars[train],gross[train],j,atr[test])
        keep=gate(ml,mc,risk,.50)
        r=net[test,j]
        mask=pd.DataFrame([variants(p[i-24:i+1,3]) for i in ids[test]])
        mask["V7"]=True
        ret=mask.mul(keep*r,axis=0)
        ret.index=pd.DatetimeIndex(t.iloc[ids[test]]+STEP)
        results.append((ret,mask.mul(keep,axis=0)))
    ret=pd.concat([a for a,_ in results])
    active=pd.concat([b for _,b in results]).astype(bool)
    weeks=pd.date_range(t.iloc[cuts[0]].normalize(),t.iloc[min(cuts[-1]-1,len(t)-1)].normalize(),freq="D")
    weekly=ret.reindex(ret.index.union(weeks),fill_value=0).resample("W-SUN").sum()
    print("Q9 period",year,str(t.iloc[0]),str(t.iloc[-1]),"weeks",len(weekly))
    for k in ret:
        w=weekly[k].to_numpy()
        chosen=ret[k].to_numpy()[active[k].to_numpy()]
        print("Q9",year,k,summary(chosen),"CI",bootstrap(w).round(2).tolist(),
              "withoutBest",round(float(w.sum()-w.max()),3),
              "deltaV8",bootstrap(w-weekly.V8.to_numpy()).round(2).tolist(),
              "folds",[round(float(a[k].sum()),2) for a,_ in results])


if __name__=="__main__":
    compare(pd.read_csv(sys.argv[1]),int(sys.argv[2]))
