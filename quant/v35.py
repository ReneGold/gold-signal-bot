"""V35 exploratory, reference V34 commit 15a438bc7640cd924a2abc290117e85a235f9058.
Primary PS+TBLN. Same-bar priority PS then T,B,L,N. Fixed exits for additions.
"""
from v34 import np,pd,STEP,fetch,candidates,metrics,settle,mc,replay as reference
from v30 import trend

def extra(d,clock):
    c,h,l=d.close,d.high,d.low
    v=(np.maximum(h,c.shift())-np.minimum(l,c.shift())).rolling(14).mean()
    ok=(clock.year>=2024)&(clock.dayofweek<5)&(clock.hour>=7)&(clock.hour<21)&(d.index.to_series().diff(36)==36*STEP)&(v/v.rolling(96).median()).between(.65,1.8)
    ma=c.ewm(span=20,adjust=False).mean()
    t=trend(c,60)
    m=trend(c,15)
    out={}
    def add(key,signal,side):
        for i in np.flatnonzero(ok&signal):
            out.setdefault(i,[]).append((key,side,round(1.5*v.iloc[i],2)))
    for side in (1,-1):
        add('T',(t==side)&(m==side)&((c-ma)*side>.1*v)&((c-ma).shift()*side<=0)&((c-d.open)*side>0),side)
    # First close through the prior 12-bar high plus volatility buffer.
    level=h.shift().rolling(12).max()+.15*v
    add('B',(c>level)&(c.shift()<=level.shift())&(c>ma)&(ma>ma.shift(3)),1)
    for key,zone in [('L','Europe/London'),('N','America/New_York')]:
        local=d.index.tz_convert(zone)
        idx=local.normalize()
        minutes=local.hour*60+local.minute
        start=(minutes>=480)&(minutes<510)
        # publish only after all six opening candles are closed
        high=h.where(start).groupby(idx).cummax().groupby(idx).ffill()
        low=l.where(start).groupby(idx).cummin().groupby(idx).ffill()
        valid=(minutes>=510)&(minutes<660)&(pd.Series(start,index=d.index).groupby(idx).cumsum()==6)
        for side,wall in [(1,high),(-1,low)]:
            hit=valid&((c-wall)*side>.1*v)
            add(key,hit&(hit.groupby(idx).cumsum()==1),side)
    return out

def merge(events,out,mode):
    chosen={}
    for i,side,n,risk in events:
        if 'P' in mode and (n>=80 or side==-1):
            chosen[i]=(side,n,risk,'P' if n>=80 else 'S')
    for i,items in out.items():
        for key,side,risk in items:
            if key in mode: chosen.setdefault(i,(side,0,risk,key))
    return [(i,*chosen[i]) for i in sorted(chosen)]


def replay(d,events,clock,mode):

    rows=[]
    bars=d.values
    free=losses=skipped=overlap=blocked=0
    count={}
    for i,side,n,risk,key in events:
        p='P' in mode and n>=80
        s='S' in mode and side==-1 and n>=60
        if risk*.15<.5: continue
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
        rows.append((day,str(clock[i]),key,side,n,entry,entry-side*risk,entry+3*side*risk,net,stress,severe,status))
    x=pd.DataFrame(rows,columns='date time model side score entry initial_stop target net stress severe status'.split())
    return x,(overlap,skipped,blocked)

def report(df):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.values).all()
    assert (d.low>0).all() and (d.high>=d.max(axis=1)).all() and (d.low<=d.min(axis=1)).all()
    assert d.index[0]<=pd.Timestamp('2023-12-25',tz='UTC')
    events,clock=candidates(d)
    out=extra(d,clock)
    old=reference(d,events,clock,'PS')[0]
    print('Q35 source',len(d),d.index[0],d.index[-1])
    for mode in ['PS','T','B','L','N','PST','PSB','PSL','PSN','PSTBLN']:
        x,_=replay(d,merge(events,out,mode),clock,mode)
        if mode=='PS': pd.testing.assert_frame_equal(x,old)
        assert not x.time.duplicated().any() and (x.groupby('date').size()<=2).all()
        z=x[x.status=='closed']
        print('Q35',mode,metrics(z),round(float(z.severe.sum()),2),'gaps',len(x)-len(z),'days',z.date.nunique(),'years',[round(float(z[z.date.str.startswith(y)].net.sum()),2) for y in ['2024','2025','2026']])
        if mode in ('PS','PSTBLN'):
            print('Q35',mode,'MC',mc(z.net),'equity%',round(float((np.prod(1+.0025*z.net)-1)*100),2),'parts',[(k,len(g),round(float(g.net.sum()),2)) for k,g in z.groupby('model')])
