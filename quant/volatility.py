"""V3 research for PU Prime Standard / MT5 / regular XAUUSD.
python volatility.py gold.csv (M15 UTC). No orders or direction predictions.
"""
import sys
import numpy as np
import pandas as pd
from bot import prepare, START
from pu_replay import regular_gold


def forecast(r2):
    # Squared log returns. At i use only data through i. Fixed GARCH(1,1)
    # coefficients with variance target from first 24 contiguous returns.
    target=max(float(np.mean(r2[1:25])),1e-14)
    v=target
    result={}
    for i in range(24,len(r2)):
        if i>24:
            v=.05*target+.10*r2[i]+.85*v
        hourly=sum(target+(.95**k)*(v-target) for k in range(4))
        result[i]=[4*max(np.mean(r2[i-23:i+1]),1e-14),hourly]
    return result


def compare(df):
    sample=regular_gold(df).reset_index(drop=True)
    t,p,_,g=prepare(sample,pd.Timestamp.now(tz="UTC"))
    losses=[]
    for group in np.unique(g):
        idx=np.flatnonzero(g==group)
        if len(idx)<29:
            continue
        r2=np.diff(np.log(p[idx,3]),prepend=np.log(p[idx[0],3]))**2
        for i,pred in forecast(r2).items():
            if idx[i]<START or i%4 or i+4>=len(idx):
                continue
            realized=sum(r2[i+1:i+5])
            losses.append(np.log(pred)+realized/np.array(pred))
    if not losses:
        raise ValueError("No complete evaluation windows")
    a,b=np.mean(losses,axis=0)
    print("V3 PU Standard MT5 XAUUSD proxy windows",len(losses),
          "QLIKE rolling24",round(float(a),6),"GARCH",round(float(b),6),
          "delta",round(float(b-a),6))


if __name__=="__main__":
    compare(pd.read_csv(sys.argv[1]))
