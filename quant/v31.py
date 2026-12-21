"""V31 independent simulated M5 books. Mirrored OHLC, one hour cooldown.
Zone scores are hypotheses, never probabilities. No order routing."""
from v30 import np,pd,STEP,trend,metrics,payoff,fetch
import os

def grade(n):
    return 'A+' if n>=90 else 'A' if n>=80 else 'B' if n>=70 else 'C' if n>=60 else '-'

def zones(o,h,l,c,v):
    floor=l.shift().rolling(36).min()
    touch=(l<=floor+.4*v)&(c>floor)&(c>o)
    yield 'A',touch&(l>=floor),l<=floor+.15*v
    impulse=(c>h.shift().rolling(6).max())&(c-o>v)&(c.shift()<o.shift())
    gap=(l>h.shift(2)+.1*v)&(c.shift()>o.shift())
    for name,event,lower,upper in [('B',impulse,l.shift(),h.shift()),('C',gap,h.shift(2),l)]:
        # Only first touch of latest confirmed zone within 24 bars.
        lo=lower.where(event).shift().ffill(limit=23)
        hi=upper.where(event).shift().ffill(limit=23)
        hit=l<=hi
        first=hit.groupby(event.shift(fill_value=False).cumsum()).cumsum()==1
        yield name,first&hit&(l>=lo-.25*v)&(c>hi)&(c>o),l>=(hi+lo)/2
    yield 'D',touch&(l<floor),floor-l>=.2*v

def simulate(d):
    h,l,c=d.high,d.low,d.close
    vol=(np.maximum(h,c.shift())-np.minimum(l,c.shift())).rolling(14).mean()
    normal=vol/vol.rolling(96).median()
    clock=(d.index+STEP).tz_convert('Europe/Berlin')
    valid=(clock.year>=2025)&(clock.dayofweek<5)&(clock.hour>=7)&(clock.hour<21)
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
            points=score+10+10*strong
            for i in np.flatnonzero(valid&signal&(points>=60)):
                if i>=36 and d.index[i]-d.index[i-36]==36*STEP:
                    records.append((i,name,side,int(points.iloc[i])))
    rows=[]
    free=dict.fromkeys('ABCD',0)
    gaps=dict.fromkeys('ABCD',0)
    values=d.values
    for i,name,side,n in sorted(records):
        if i<free[name]: continue
        free[name]=i+13
        if i+12>=len(d) or d.index[i+12]-d.index[i]!=12*STEP:
            gaps[name]+=1
            continue
        risk=max(.01,round(1.5*vol.iloc[i],2))
        entry=values[i+1,0]
        path=side*(values[i+1:i+13]-entry)/risk
        gross=payoff(path,[2])
        rows.append([str(clock[i].date()),name,side,n,grade(n),gross-.5/risk,gross-1/risk,entry,entry-side*risk,entry+side*2*risk,str(clock[i])])
    return pd.DataFrame(rows,columns='date model side score grade net stress entry sl tp berlin'.split()),days,gaps

def report(df):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.values).all()
    assert d.index[0]<=pd.Timestamp('2024-12-20',tz='UTC')
    assert (d.low>0).all() and (d.high>=d.max(axis=1)).all() and (d.low<=d.min(axis=1)).all()
    x,days,gaps=simulate(d)
    print('Q31 data',len(d),days,gaps,d.index[0],d.index[-1])
    dashboard=['### V31 · XAUUSD M5 · Simulation · '+str(days)+' Tage','|Modell|Trades|Positiv %|R|Stress R|Max DD R|Verlustserie|PF|Tage mit 3–5|','|---|---|---|---|---|---|---|---|---|']
    for name in 'ABCD':
        w=x[x.model==name]
        freq=int(w.groupby('date').size().between(3,5).sum())
        dashboard.append('|'+ '|'.join(map(str,[name,*metrics(w),freq]))+'|')
        print('Q31',name,metrics(w),freq,'BUY SELL 25 26',*[metrics(z)[:4] for z in [w[w.side==1],w[w.side==-1],w[w.date.str.startswith('2025')],w[w.date.str.startswith('2026')]]])
        print('Q31',name,'C B A A+',*[metrics(w[w.grade==g])[:4] for g in ['C','B','A','A+']])
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
            print(*dashboard,sep='\n',file=f)
