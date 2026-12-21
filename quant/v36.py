"""V36 shadow filter on unchanged V34 slots. No replacement entries.
Primary: after 20 closed outcomes, positive posterior expected net R.
Ten pseudo observations centred at zero. Similar states double weighted.
"""
from v34 import np,pd,STEP,fetch,candidates,metrics,replay,mc
from v30 import trend

def forecast(history,state):
    # Beta(4,6), prior mean win 1.5R and loss 1R. Costs already included.
    pos,neg,gain,loss=4,6,6.,6.
    for key,r in history[-80:]:
        w=2 if key==state else 1
        if r>0:
            pos+=w
            gain+=w*r
        else:
            neg+=w
            loss-=w*r
    p=pos/(pos+neg)
    return p,p*gain/pos-(1-p)*loss/neg

def select(keys,returns):
    history=[]
    flags=[]
    for key,r in zip(keys,returns):
        p,ev=forecast(history,key)
        flags.append((p,ev,len(history)>=20 and ev>0))
        history.append((key,r))
    return flags

def report(df):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.values).all()
    assert (d.low>0).all() and (d.high>=d.max(axis=1)).all() and (d.low<=d.min(axis=1)).all()
    assert d.index[0]<=pd.Timestamp('2023-12-25',tz='UTC')
    events,clock=candidates(d)
    x,_=replay(d,events,clock,'PS')
    x=x[x.status=='closed'].reset_index(drop=True)
    i=clock.get_indexer(pd.to_datetime(x.time,utc=True).dt.tz_convert('Europe/Berlin'))
    assert (i>=0).all()
    c=d.close
    vol=(np.maximum(d.high,c.shift())-np.minimum(d.low,c.shift())).rolling(14).mean()
    ratio=(vol/vol.rolling(96).median()).to_numpy()[i]
    x['phase']=np.sign(trend(c,60)[i]*x.side)
    x['aligned']=trend(c,15)[i]*x.side>0
    x['vol']=np.where(ratio<.8,'low',np.where(ratio>1.3,'high','normal'))
    keys=list(zip(x.model,x.side,x.phase,x.aligned,x.vol))
    x[['p','ev','go']]=pd.DataFrame(select(keys,x.net))
    test=x.iloc[20:]
    print('Q36',len(d),'all',metrics(x))
    for label,z in [('matched',test),('V36',test[test.go]),('skipped',test[~test.go])]:
        print('Q36',label,metrics(z),'MC',mc(z.net),'years',[(y,len(g),round(float(g.net.sum()),2)) for y,g in z.groupby(z.date.str[:4])])
    for key in ['phase','aligned','vol','model','side']:
        print('Q36',key,[(k,metrics(g)[:4]) for k,g in test.groupby(key)])
    print('Q36 Brier vs fixed .4',round(float(((test.p-(test.net>0).astype(float))**2).mean()),4),round(float(((.4-(test.net>0).astype(float))**2).mean()),4))
