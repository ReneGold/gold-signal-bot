"""PU Standard XAUUSD proxy only. Never sends messages or orders."""
import json
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from v7 import prepare,regular_gold,features,paths,payoffs,select,estimates,gate,summary
from v9 import variants
from v6 import GRID
from bot import STEP


def costs(stress):
    # Hypothetical spread + two adverse fills, in USD/oz. No separate commission.
    s=np.clip(np.asarray(stress),.5,2.)
    return .35*s,.075*s


def session(df):
    t,p,x,g=prepare(regular_gold(df).reset_index(drop=True),pd.Timestamp.now(tz="UTC"))
    z=features(p,x,g)
    return t,p,x,g,z


def eligible(row):
    _,s,_,trend,v=row
    return abs(s)>=.4 and s*trend>0 and v<=1.8


def candidates(x,g,z):
    ids=[]
    for i in range(len(x)-16):
        if g[i]==g[i+16] and (not ids or i>=ids[-1]+16) and np.isfinite(z[i]).all() and eligible(x[i]):
            ids.append(i)
    return np.array(ids,dtype=int)


def training(p,x,z,ids):
    if len(ids)<100:
        raise ValueError("Insufficient training")
    bars=paths(p,x,ids,16)*1.5
    side=np.sign(x[ids,1])
    atr=x[ids,0]
    return dict(z=z[ids],bars=bars,gross=payoffs(bars,side,atr,0),net=payoffs(bars,side,atr))


def decide(train,current,atr):
    both=np.vstack([train['z'],current])
    _,j=select(both[:,:4],train['net'])
    ml,mc,risk=estimates(both,train['bars'],train['gross'],j,atr)
    return j,gate(ml,mc,risk,.50),risk


def compare(df):
    t,p,x,g,z=session(df)
    ids=candidates(x,g,z)
    cut=len(t)*3//5
    a=ids[ids+16<cut]
    b=ids[ids>=cut]
    if len(b)<30:
        raise ValueError("Test too short")
    train=training(p,x,z,a)
    j,keep,risk=decide(train,z[b],x[b,0])
    gross=payoffs(paths(p,x,b,16)*1.5,np.sign(x[b,1]),x[b,0],0)[np.arange(len(b)),j]
    spread,slip=costs(x[b,4])
    print("Q10 split",str(t.iloc[0]),str(t.iloc[cut]),str(t.iloc[-1]),len(a),len(b))
    for name in ('V8','Multi'):
        mask=keep & np.array([variants(p[i-24:i+1,3])[name] for i in b])
        for label,fee in [('fixed',.5),('variable',spread+2*slip),('double',2*(spread+2*slip))]:
            print("Q10 result",name,label,summary((gross-fee/risk)[mask]))
