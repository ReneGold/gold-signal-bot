"""V32 paper only. Primary D score >=60, TP 2, costs <=15% stop.
Independent yearly resets. Bayes shadow learns all settled primary candidates.
Fixed target comparisons reprice the same entries. Future validation starts 2027.
"""
from v31 import np,pd,STEP,trend,metrics,payoff,fetch,grade,zones
from v18 import accept
from decimal import Decimal as D

def lots(equity,loss_per_lot,minimum,step,maximum):
    # account currency, loss includes modeled round trip costs
    e,l,m,s,x=map(lambda a:D(str(a)),(equity,loss_per_lot,minimum,step,maximum))
    if min(e,l,m,s,x)<=0 or x<m: return 0.
    cap=min(x,e*D('0.0025')/l)
    return 0. if cap<m else float(m+((cap-m)//s)*s)

def candidates(d):
    h,l,c=d.high,d.low,d.close
    vol=(np.maximum(h,c.shift())-np.minimum(l,c.shift())).rolling(14).mean()
    normal=vol/vol.rolling(96).median()
    clock=(d.index+STEP).tz_convert('Europe/Berlin')
    valid=(clock.year>=2024)&(clock.dayofweek<5)&(clock.hour>=7)&(clock.hour<21)
    days=clock[valid].normalize().nunique()
    base=10*normal.between(.65,1.8).astype(int)+5*((clock.hour>=8)&(clock.hour<17))+5*(1.5*vol>=5)
    t1,t2=trend(c,60),trend(c,15)
    records=[]
    for side in [1,-1]:
        o,y=d.open*side,c*side
        u,b=(h,l) if side==1 else (-l,-h)
        ret=y.diff()
        rsi=100*ret.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()/ret.abs().ewm(alpha=1/14,adjust=False).mean()
        score=base+10*(t1==side)+10*(t2==side)+15*(y>u.shift().rolling(3).max())
        score+=15*(y-b>=.7*(u-b))+10*(rsi.between(50,70)&(rsi>rsi.shift()))
        for name,signal,strong in zones(o,u,b,y,vol):
            if name!='D': continue
            points=score+10+10*strong
            for i in np.flatnonzero(valid&signal&(points>=60)):
                if i>=36 and d.index[i]-d.index[i-36]==36*STEP:
                    records.append((i,side,int(points.iloc[i]),round(1.5*vol.iloc[i],2)))

    return sorted(records),clock

def simulate(d):
    records,clock=candidates(d)
    rows=[]
    free=0
    count={}
    histories={}
    gaps=0
    bars=d.values
    for i,side,n,risk in records:
        day=str(clock[i].date())
        if i<free or count.get(day,0)>=2 or risk*.15<.5: continue
        free=i+13
        count[day]=count.get(day,0)+1
        if i+12>=len(d) or d.index[i+12]-d.index[i]!=12*STEP:
            gaps+=1
            continue
        hist=histories.setdefault((clock[i].year,side),[])
        ok=accept(hist[-80:])
        entry=bars[i+1,0]
        path=side*(bars[i+1:i+13]-entry)/risk
        for tp in [1.5,2.,2.5,3.]:
            gross=payoff(path,[tp])*risk
            net=(gross-.5)/(risk+.5)
            if tp==2: hist.append(net)
            rows.append([day,side,grade(n),tp,ok,net,(gross-1)/(risk+.5),entry,entry-side*risk,entry+side*tp*risk,str(clock[i])])
    return pd.DataFrame(rows,columns='date side grade target bayes net stress entry sl tp berlin'.split()),gaps

def report(df):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.values).all()
    assert d.index[0]<=pd.Timestamp('2023-12-25',tz='UTC')
    assert (d.low>0).all() and (d.high>=d.max(axis=1)).all() and (d.low<=d.min(axis=1)).all()
    x,gaps=simulate(d)
    print('Q32 data',len(d),d.index[0],d.index[-1],gaps)
    for yr in ['2024','2025','2026','all']:
        a=x if yr=='all' else x[x.date.str.startswith(yr)]
        for t in [1.5,2.,2.5,3.]:
            w=a[a.target==t]
            print('Q32',yr,t,metrics(w))
            if t==2:
                print('Q32',yr,'BUY SELL Bayes C B A A+',*[metrics(z)[:4] for z in [w[w.side==1],w[w.side==-1],w[w.bayes],*[w[w.grade==g] for g in ['C','B','A','A+']]]])
