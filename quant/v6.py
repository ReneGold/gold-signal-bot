"""Frozen historical experiment. python v6.py gold.csv. No live signals."""
import sys
import itertools
import numpy as np
import pandas as pd
from bot import prepare
from v5 import HORIZONS,TARGETS,paths
from pu_replay import regular_gold

GRID=list(itertools.product((.75,1,1.25,1.5,2,2.5),TARGETS,HORIZONS))
BASE=GRID.index((1.5,3,16))


def payoffs(bars,side,atr,cost=.5):
    op,hi,lo,cl=(bars*side[:,None,None]).transpose(2,0,1)
    hi,lo=np.maximum(hi,lo),np.minimum(hi,lo)
    def first(mask):
        return np.where(mask.any(axis=1),mask.argmax(axis=1),16)
    row=np.arange(len(op))
    values=[]
    for stop,target,h in GRID:
        sl=first(lo<=-stop)
        tp=first(hi>=target*stop)
        gap=op[row,np.minimum(sl,15)]/stop
        win=(tp<sl)|((tp==sl)&(gap>=target))
        gross=np.where(win & (tp<h),target,np.where(~win & (sl<h),
                       np.minimum(gap,-1),cl[:,h-1]/stop))
        values.append(gross-cost/(atr*stop))
    return np.array(values).T


def select(features,train_returns):
    n=len(train_returns)
    if n<100:
        raise ValueError("Need 100 training examples")
    avg=train_returns.mean(axis=0)
    fixed=int(avg.argmax())
    choices=[]
    for f in features[n:]:
        d=((features[:n]-f)**2).sum(axis=1)
        near=np.argpartition(d,99)[:100]
        choices.append(int((.5*avg+.5*train_returns[near].mean(axis=0)).argmax()))
    return fixed,np.array(choices)


def compare(df):
    t,p,x,g=prepare(regular_gold(df).reset_index(drop=True),pd.Timestamp.now(tz="UTC"))
    cut=len(t)*3//5
    ids=[]
    for i in range(len(t)-16):
        _,s,_,trend,v=x[i]
        if i<cut<=i+16 or g[i]!=g[i+16] or (ids and i<ids[-1]+16):
            continue
        if np.isfinite(x[i]).all() and abs(s)>=.4 and s*trend>0 and v<=1.8:
            ids.append(i)
    ids=np.array(ids,dtype=int)
    n=int(sum(ids<cut))
    if len(ids)-n<30 or n<100:
        raise ValueError(f"Too few windows: {n} train, {len(ids)-n} test")
    bars=paths(p,x,ids,16)*1.5
    side=np.sign(x[ids,1])
    atr=x[ids,0]
    train=payoffs(bars[:n],side[:n],atr[:n])
    fixed,choices=select(x[ids,1:],train)
    print("V6 split",str(t.iloc[0]),str(t.iloc[cut]),str(t.iloc[-1]),n,len(ids)-n,
          "fixed",GRID[fixed],"train mean",round(float(train[:,fixed].mean()),5),
          "dynamic variants",len(set(choices)))
    for cost in (.5,.25,1.):
        test=payoffs(bars[n:],side[n:],atr[n:],cost)
        for label,j in [('reference',BASE),('fixed',fixed),('dynamic',choices)]:
            r=test[np.arange(len(test)),j]
            eq=np.r_[0,r.cumsum()]
            print("V6 result",cost,label,"net mean drawdown positive",
                  np.round([r.sum(),r.mean(),max(np.maximum.accumulate(eq)-eq),(r>0).mean()],5).tolist())


if __name__=="__main__":
    compare(pd.read_csv(sys.argv[1]))
