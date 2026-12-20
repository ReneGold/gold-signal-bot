"""Research only. python v4.py gold.csv. Requires xgboost-cpu==3.0.4."""
import sys
import numpy as np
import pandas as pd
from bot import H, START, prepare, outcome
from pu_replay import regular_gold
from regime import phases
from volatility import forecast


def dataset(df):
    t,p,x,g=prepare(regular_gold(df).reset_index(drop=True),pd.Timestamp.now(tz="UTC"))
    prob=phases(p,x,g)
    sigma=np.full(len(p),np.nan)
    for group in np.unique(g):
        idx=np.flatnonzero(g==group)
        if len(idx)<=24:
            continue
        prices=np.log(p[idx,3])
        for j,(_,v) in forecast(np.diff(prices,prepend=prices[0])**2).items():
            sigma[idx[j]]=np.sqrt(v)
    z=np.column_stack([x[:,1:],x[:,0]/p[:,3],prob,sigma])
    valid=np.isfinite(z).all(axis=1)
    ids=np.flatnonzero(valid[:-H] & (g[:-H]==g[H:]))
    labels=np.zeros((len(p),2),dtype=int)
    for i in ids:
        for j,side in enumerate((-1,1)):
            labels[i,j]=int(outcome(p[i+1:i+H+1],side,1.5*x[i,0])[2]=="TP")
    # Direction and eligibility depend only on the closed signal bar.
    test=[]
    for i in ids[ids>=START]:
        if test and i<test[-1]+H:
            continue
        _,s,_,trend,vol=x[i]
        if abs(s)>=.4 and s*trend>0 and vol<=1.8:
            test.append(int(i))
    return z,labels,ids[ids+H<START],np.array(test,dtype=int)


def compare(df):
    import xgboost as xgb
    z,y,train,test=dataset(df)
    if len(train)<800 or not len(test):
        raise ValueError("Insufficient complete windows")
    pred=np.zeros((len(test),3))
    directions=(z[test,0]>0).astype(int)
    for j in (0,1):
        target=y[train,j]
        if len(np.unique(target))<2:
            raise ValueError("Single training class")
        mask=directions==j
        if not mask.any():
            continue
        model=xgb.train(dict(objective="binary:logistic",max_depth=2,eta=.05,
            min_child_weight=10,seed=42,nthread=1),xgb.DMatrix(z[train],label=target),num_boost_round=40)
        pred[mask,0]=target.mean()
        pred[mask,2]=model.predict(xgb.DMatrix(z[test[mask]]))
        for row in np.flatnonzero(mask):
            d=((z[train,:4]-z[test[row],:4])**2).sum(axis=1)
            pred[row,1]=target[np.argpartition(d,199)[:200]].mean()
    actual=y[test,directions]
    print("V4 results train per side",len(train),"test",len(test),"TP",int(actual.sum()),
          "observed",round(float(actual.mean()),5),"mean forecasts base knn xgb",pred.mean(axis=0).round(6).tolist(),
          "Brier base knn xgb",((pred-actual[:,None])**2).mean(axis=0).round(6).tolist())


if __name__=="__main__":
    compare(pd.read_csv(sys.argv[1]))
