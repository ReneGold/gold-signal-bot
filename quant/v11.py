"""Research filters. Original definitions mirrored in the Pine overlay."""
import numpy as np
from v10 import session,candidates,training,decide,paths,payoffs,variants,summary,costs


def context(p,x,g):
    result=[]
    zones={}
    for i,(op,hi,lo,cl) in enumerate(p):
        if not i or g[i]!=g[i-1]:
            start=i
            zones={}
            gain=loss=0.
        n=i-start
        if n:
            d=cl-p[i-1,3]
            gain=(gain*13+max(d,0))/14 if n>14 else gain+max(d,0)/14
            loss=(loss*13+max(-d,0))/14 if n>14 else loss+max(-d,0)/14
        rsi=100*gain/(gain+loss) if gain+loss else 50
        zones={k:v for k,v in zones.items() if not (lo<=v[0] if k[1]>0 else hi>=v[1])}
        if n>=2:
            if lo>p[i-2,1]:
                zones['FVG',1]=(p[i-2,1],lo)
            if hi<p[i-2,2]:
                zones['FVG',-1]=(hi,p[i-2,2])
        if n>=13 and abs(cl-op)>x[i,0]:
            prev=p[i-1]
            if cl>op and prev[3]<prev[0] and cl>prev[1]:
                zones['OB',1]=(prev[2],prev[1])
            if cl<op and prev[3]>prev[0] and cl<prev[2]:
                zones['OB',-1]=(prev[2],prev[1])
        if n<24:
            result.append({})
            continue
        side=1 if x[i,1]>0 else -1
        floor=p[i-20:i,2].min()
        ceiling=p[i-20:i,1].max()
        room=ceiling-cl if side==1 else cl-floor
        flags=dict(RSI=50<rsi<69 if side==1 else 31<rsi<50,
                   Trend=all(side*(cl-p[i-k,3])>0 for k in (4,16)),
                   SR=room<=0 or room>=x[i,0])
        for kind in ('OB','FVG'):
            zone=zones.get((kind,-side))
            distance=(zone[0]-cl if side==1 else cl-zone[1]) if zone else np.inf
            flags[kind]=distance>=x[i,0]
        flags['All']=all(flags.values())
        result.append(flags)
    return result


def compare(df):
    t,p,x,g,z=session(df)
    ids=candidates(x,g,z)
    flags=context(p,x,g)
    cut=len(t)*3//5
    a=ids[ids+16<cut]
    b=ids[ids>=cut]
    if len(b)<30:
        raise ValueError("Too few windows")
    train=training(p,x,z,a)
    j,keep,risk=decide(train,z[b],x[b,0])
    gross=payoffs(paths(p,x,b,16)*1.5,np.sign(x[b,1]),x[b,0],0)[np.arange(len(b)),j]
    spread,slip=costs(x[b,4])
    r=gross-(spread+2*slip)/risk
    print('Q11 split',str(t.iloc[cut]),str(t.iloc[-1]),len(b))
    for model in ('V8','Multi'):
        base=keep & np.array([variants(p[i-24:i+1,3])[model] for i in b])
        for name in ('Base','RSI','Trend','SR','OB','FVG','All'):
            ok=base & np.array([flags[i].get(name,True) for i in b])
            print('Q11 result',model,name,summary(r[ok]))
