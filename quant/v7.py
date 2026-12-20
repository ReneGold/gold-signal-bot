"""XAUUSD offline research. Run python v7.py gold.csv. No orders."""
import sys
import numpy as np
import pandas as pd
from bot import prepare
from regime import phases
from volatility import forecast
from pu_replay import regular_gold
from v5 import paths, simulate, score
from v6 import GRID, select, payoffs


def features(p,x,g):
    sigma=np.full(len(p),np.nan)
    for group in np.unique(g):
        idx=np.flatnonzero(g==group)
        if len(idx)<=24:
            continue
        prices=np.log(p[idx,3])
        for j,(_,v) in forecast(np.diff(prices,prepend=prices[0])**2).items():
            sigma[idx[j]]=np.sqrt(v)
    return np.column_stack([x[:,1:],x[:,0]/p[:,3],phases(p,x,g),sigma])


def estimates(z,train_bars,train_gross,choices,atr):
    import xgboost as xgb
    n=len(train_bars)
    model_ev=np.empty(len(choices))
    mc_ev=np.empty(len(choices))
    for j in np.unique(choices):
        mask=choices==j
        model=xgb.train(dict(objective="reg:squarederror",max_depth=2,eta=.05,
            min_child_weight=10,seed=42,nthread=1),
            xgb.DMatrix(z[:n],label=train_gross[:,j]),num_boost_round=40)
        model_ev[mask]=model.predict(xgb.DMatrix(z[n:][mask]))
    for k,j in enumerate(choices):
        stop,target,h=GRID[j]
        d=((z[:n,:4]-z[n+k,:4])**2).sum(axis=1)
        near=np.argsort(d)[:100]
        sim=simulate(train_bars[:,:4],near,np.random.default_rng(42+k))
        mc_ev[k]=score(sim/stop,np.sign(z[n+k,0]))[h,target][2]
    risk=atr*np.array([GRID[j][0] for j in choices])
    return model_ev,mc_ev,risk


def gate(ml,mc,risk,cost):
    return (ml>cost/risk) & (mc>cost/risk)


def summary(r):
    eq=np.r_[0,r.cumsum()]
    return [len(r),round(float(r.sum()),4),round(float(max(np.maximum.accumulate(eq)-eq)),4),int((r>0).sum())]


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
    z=features(p,x,g)[ids]
    if not np.isfinite(z).all():
        raise ValueError("Incomplete features")
    gross=payoffs(bars[:n],side[:n],atr[:n],0)
    ml,mc,risk=estimates(z,bars[:n],gross,choices,atr[n:])
    realized=payoffs(bars[n:],side[n:],atr[n:],0)[np.arange(len(choices)),choices]
    print("Q7 split",str(t.iloc[0]),str(t.iloc[cut]),str(t.iloc[-1]),n,len(choices))
    keep=gate(ml,mc,risk,.50)
    for fee in (.50,.25,1.):
        r=realized-fee/risk
        print("Q7 costs",fee,"V6",summary(r),"V7",summary(r[keep]),"skipped",summary(r[~keep]))
    if 0<keep.sum()<len(keep):
        r=realized-.50/risk
        rng=np.random.default_rng(102)
        draws=np.array([rng.choice(r,int(keep.sum()),replace=False).sum() for _ in range(5000)])
        print("Q7 random fraction matching or exceeding",round(float((draws>=r[keep].sum()).mean()),4))


if __name__=="__main__":
    compare(pd.read_csv(sys.argv[1]))
