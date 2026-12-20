"""Offline 2026 walk-forward ablation. No signals."""
import sys
import numpy as np
import pandas as pd
from v7 import prepare,regular_gold,features,paths,payoffs,select,estimates,gate,summary
from bot import STEP

# NY event days through October, see bls.gov/schedule/2026/home.htm
# and federalreserve.gov/monetarypolicy/fomccalendars.htm
EVENTS=set("""0109 0113 0128 0211 0213 0306 0311 0318 0403 0410 0429
0508 0512 0605 0610 0617 0702 0714 0729 0807 0812 0904 0911 0916 1002 1014 1028""".split())


def filters(entry,closes,side):
    ny=entry.tz_convert("America/New_York")
    london=entry.tz_convert("Europe/London")
    if ny.year!=2026 or ny.month>10:
        raise ValueError("Outside calendar")
    freq=np.bincount(np.sign(np.diff(closes[-17:])).astype(int)+1,minlength=3)/16
    q=freq[freq>0]
    entropy=-sum(q*np.log2(q))
    return dict(trend=all(side*(closes[-1]-closes[-1-k])>0 for k in (4,16)),
                entropy=entropy<.95,London=8<=london.hour<17,
                NY=8<=ny.hour<17,calendar=ny.strftime("%m%d") not in EVENTS)


def bayes(history,returns):
    # Beta(2,2) prior. Update only after each nonoverlapping outcome.
    wins=2+int((history>0).sum())
    n=4+len(history)
    for r in returns:
        yield wins/n>.5
        wins+=int(r>0)
        n+=1


def compare(df):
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
    cuts=[t.searchsorted(pd.Timestamp(2026,m,1,tz="UTC")) for m in (1,4,7,9,11)]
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
        masks=pd.DataFrame([filters(t.iloc[i]+STEP,p[i-16:i+1,3],side[k])
                            for k,i in zip(test,ids[test])])
        # Each candidate variant learns from its own prior paper outcomes.
        masks["Bayes"]=False
        for a in np.unique(j):
            masks.loc[j==a,"Bayes"]=list(bayes(net[train,a],r[j==a]))
        masks["V7"]=True
        fold={name:np.column_stack([gross[test,j],risk])[keep & masks[name].to_numpy()]
              for name in masks}
        results.append(fold)
        print("Q8 fold",str(t.iloc[low].date()),len(train),len(test),
              {k:summary(v[:,0]-.5/v[:,1])[:2] for k,v in fold.items()})
    for k in results[0]:
        a=np.concatenate([f[k] for f in results])
        print("Q8 total",k,summary(a[:,0]-.5/a[:,1]),
              np.round([(a[:,0]-fee/a[:,1]).sum() for fee in (.25,1.)],3).tolist())


if __name__=="__main__":
    compare(pd.read_csv(sys.argv[1]))
