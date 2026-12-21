"""V34 paper only. Primary combined. PREMIUM owns all overlaps even on pause.
STANDARD standalone uses all SELL >=60. Combined shares two slots/day and
one-hour lockout. Budget 0.25% equity per entry incl baseline costs.
"""
from v33 import np,pd,STEP,fetch,candidates,metrics,book,settle,mc
START='2026-12-22'

def replay(d,events,clock,mode):
    assert mode in ('P','S','PS')
    rows=[]
    bars=d.values
    free=losses=skipped=overlap=blocked=0
    count={}
    for i,side,n,risk in events:
        p='P' in mode and n>=80
        s='S' in mode and side==-1 and n>=60
        if not (p or s) or risk*.15<.5: continue
        day=str(clock[i].date())
        if i<free or count.get(day,0)>=2:
            blocked+=1
            continue
        overlap+=int(p and s)
        if p and losses>=2:
            losses=0
            skipped+=1
            continue
        free=i+13
        count[day]=count.get(day,0)+1
        entry=net=stress=severe=np.nan
        status='pending'
        if i+12<len(d):
            status='gap'
            if d.index[i+12]-d.index[i]==12*STEP:
                entry=bars[i+1,0]
                path=side*(bars[i+1:i+13]-entry)/risk
                gross=settle(path,p)*risk
                net,stress,severe=[(gross-c)/(risk+.5) for c in (.5,1,1.5)]
                if p: losses=losses+1 if net<0 else 0
                status='closed'
        rows.append((day,str(clock[i]),'P' if p else 'S',side,n,entry,entry-side*risk,entry+3*side*risk,net,stress,severe,status))
    x=pd.DataFrame(rows,columns='date time model side score entry initial_stop target net stress severe status'.split())
    return x,(overlap,skipped,blocked)

def report(df,forward=False):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.values).all()
    assert (d.low>0).all() and (d.high>=d.max(axis=1)).all() and (d.low<=d.min(axis=1)).all()
    if forward:
        d=d.loc[pd.Timestamp('2026-12-01',tz='UTC'):]
        assert d.index[0]<pd.Timestamp('2026-12-02',tz='UTC')
    else:
        assert d.index[0]<=pd.Timestamp('2023-12-25',tz='UTC') and d.index[-1]<pd.Timestamp(START,tz='UTC')
    events,clock=candidates(d)
    if forward: events=[r for r in events if str(clock[r[0]].date())>=START]
    print('Q34 source',len(d),d.index[0],d.index[-1])
    for mode in ('P','S','PS'):
        x,stats=replay(d,events,clock,mode)
        if forward: x.to_csv('forward34_'+mode+'.csv',index=False)
        z=x[x.status=='closed']
        if mode!='PS':
            old=book(d,events,clock,80,0,True,True) if mode=='P' else book(d,events,clock,60,-1)
            np.testing.assert_allclose(z.net.astype(float),old[0].net.astype(float))
        assert not x.time.duplicated().any() and (x.groupby('date').size()<=2).all()
        print('Q34',mode,metrics(z),round(float(z.severe.sum()),2),stats,x.status.value_counts().to_dict(),'days',x.date.nunique())
        if len(z):
            print('Q34',mode,'years P S',*[metrics(w)[:4] for w in [*[z[z.date.str.startswith(y)] for y in sorted(z.date.str[:4].unique())],z[z.model=='P'],z[z.model=='S']]])
            print('Q34',mode,'MC',mc(z.net),'equity%',round(float((np.prod(1+.0025*z.net)-1)*100),2))

if __name__=='__main__':
    # Manual replay of closed bars only, no orders or notifications.
    import time
    end=pd.Timestamp.now(tz='UTC').floor('5min')-STEP
    if end<pd.Timestamp(START,tz='Europe/Berlin'): raise SystemExit('Not started')
    pages=[]
    while end>=pd.Timestamp('2026-12-01',tz='UTC'):
        if pages and len(pages)%8==0: time.sleep(62)
        pages.append(fetch(end))
        end=pages[-1].timestamp.min()-STEP
    report(pd.concat(pages).sort_values('timestamp'),True)
