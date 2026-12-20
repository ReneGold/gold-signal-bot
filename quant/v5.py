"""Research only. python v5.py gold.csv. No orders."""
import sys
import numpy as np
import pandas as pd
from bot import START, prepare
from pu_replay import regular_gold

HORIZONS=(2,4,8,16)
TARGETS=(1,1.5,2,2.5,3)


def paths(p,x,ids,n):
    # OHLC relative to first open, in units of initial stop distance.
    bars=p[ids[:,None]+np.arange(1,n+1)]
    return (bars-bars[:,:1,:1])/(1.5*x[ids,0,None,None])


def simulate(blocks,near,rng,count=10000):
    picks=rng.integers(len(blocks),size=(count,4))
    picks[:,0]=rng.choice(near,size=count)
    b=blocks[picks]
    b[:,1:]+=np.cumsum(b[:,:-1,-1,3],axis=1)[:,:,None,None]
    return b.reshape(count,16,4)


def score(bars,side):
    op,hi,lo,cl=(side*bars).transpose(2,0,1)
    if side<0:
        hi,lo=lo,hi
    def first(mask):
        return np.where(mask.any(axis=1),mask.argmax(axis=1),16)
    stop=first(lo<=-1)
    row=np.arange(len(stop))
    loss=np.minimum(-1,op[row,np.minimum(stop,15)])
    results={}
    for target in TARGETS:
        hit=first(hi>=target)
        win=(hit<stop)|((hit==stop)&(hit<16)&(op[row,np.minimum(hit,15)]>=target))
        for h in HORIZONS:
            tp=win & (hit<h)
            sl=~win & (stop<h)
            returns=np.where(tp,target,np.where(sl,loss,cl[:,h-1]))
            results[h,target]=np.array([tp.mean(),sl.mean(),returns.mean()])
    return results


def compare(df,cost=.50):
    _,p,x,g=prepare(regular_gold(df).reset_index(drop=True),pd.Timestamp.now(tz="UTC"))
    valid=np.isfinite(x).all(axis=1)
    ids=np.flatnonzero(valid[:-16] & (g[:-16]==g[16:]))
    train=ids[ids+16<START]
    if len(train)<200:
        raise ValueError("Too few complete training paths")
    ref=paths(p,x,train,16)
    base={s:score(ref,s) for s in (-1,1)}
    samples=[]
    free=START
    for i in ids[ids>=START]:
        atr,s,_,trend,vol=x[i]
        if i<free or abs(s)<.4 or s*trend<=0 or vol>1.8:
            continue
        free=i+16
        side=1 if s>0 else -1
        d=((x[train,1:]-x[i,1:])**2).sum(axis=1)
        near=np.argpartition(d,199)[:200]
        mc=score(simulate(ref[:,:4],near,np.random.default_rng(42+int(i))),side)
        actual=score(paths(p,x,np.array([i]),16),side)
        fee=cost/(1.5*atr)
        samples.append({k:[mc[k][0],*a[:2],mc[k][2]-fee,a[2]-fee,
                        (mc[k][0]-a[0])**2,(base[side][k][0]-a[0])**2]
                        for k,a in actual.items()})
    if not samples:
        raise ValueError("No complete test windows")
    print("V5 summary",len(train),len(samples),"train test; minutes target predictedTP TP SL predictedR actualR brier baseline")
    for h in HORIZONS:
        for target in TARGETS:
            a=np.array([s[h,target] for s in samples])
            line=a.mean(axis=0)
            line[1:3]=a[:,1:3].sum(axis=0)
            print("MC5",15*h,target,*line.round(5))


if __name__=="__main__":
    compare(pd.read_csv(sys.argv[1]))
