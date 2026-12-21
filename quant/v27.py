"""V27 NY paper only. Primary C. One skipped qualifying signal per three losses.
Stress reprices the identical fills. State stores past NY outcomes by direction.
"""
import json
from v18 import accept
from v23 import metrics,interval,retest
from v21 import signals, STEP, exit19, risk_stats, np, pd

def run(df,begin="2020-01-01",end="2026-12-19"):
    d=df.set_index('timestamp')[['open','high','low','close']].astype(float)
    print('Q27 source',len(d),d.index[0],d.index[-1])
    assert d.index.is_unique and d.index.is_monotonic_increasing
    assert np.isfinite(d.values).all() and (d.low>0).all()
    assert (d.high>=d[['open','close']].max(axis=1)).all()
    assert (d.low<=d[['open','close']].min(axis=1)).all()
    rows=[]
    days=[]
    for day,g in d.groupby(d.index.normalize()):
        date=str(day.date())
        if day.dayofweek>=5 or date>=end: continue
        v=g.reindex(pd.date_range(day,periods=96,freq=STEP)).values
        if np.isnan(v[:24]).any(): continue
        lo,hi=v[:24,2].min(),v[:24,1].max()
        if date<begin: continue
        start=(day.tz_localize(None)+pd.Timedelta(hours=8)).tz_localize('America/New_York').tz_convert('UTC')
        a=int((start-day)/STEP)
        window=v[a-24:a+15]
        missing=np.flatnonzero(np.isnan(window).any(axis=1))
        if len(missing): window=window[:missing[0]]
        if len(window)<25: continue
        days.append(date)
        sig=signals(window,lo,hi).get('A')
        if not sig: continue
        j,side=sig
        i=a-24+j
        ts=day+i*STEP
        def atr(k):
            prev=v[k-14:k,3]
            return (np.maximum(v[k-13:k+1,1],prev)-np.minimum(v[k-13:k+1,2],prev)).mean()
        wall=hi if side>0 else lo
        k=retest(v,i,a-24+len(window),side,wall)
        if k is None: continue
        ep=v[k+1,0]
        vol=atr(k)
        risk=max(.01,round(1.5*vol,2))
        path=side*(v[k+1:k+17]-ep)/risk
        bad=np.flatnonzero(~np.isfinite(path).all(axis=1))
        if len(bad): path=path[:bad[0]]
        r=np.nan
        if len(path):
            _,r=exit19(path,2.)
            if len(path)<16 and -1<r<2: r=np.nan
        rows.append([date,side,r-.5/risk,r-1/risk])
    return pd.DataFrame(rows,columns=['date','side','net','stress']),days

RULES={'A':0,'B':2,'C':3,'D':4}
def initial():
    return dict(last='',buy=[],sell=[],count=dict.fromkeys(RULES,0))

def decide(state,side):
    eligible=accept(state['buy' if side==1 else 'sell'])
    return {name:eligible and (not n or state['count'][name]<n) for name,n in RULES.items()}

def process(x,state):
    flags=[]
    for row in x.itertuples():
        assert row.date>state['last'] and np.isfinite(row.net)
        takes=decide(state,row.side)
        flags.append(takes)
        if takes['A']:
            for name in RULES:
                state['count'][name]=state['count'][name]+1 if takes[name] and row.net<0 else 0
        key='buy' if row.side==1 else 'sell'
        state[key]=(state[key]+[float(row.net)])[-80:]
        state['last']=row.date
    return pd.concat([x.reset_index(drop=True),pd.DataFrame(flags,columns=list(RULES),dtype=bool)],axis=1)

def compare(x,days,label):
    state=initial()
    data=process(x.dropna(),state)
    print('Q27',label,'dates',days[0],days[-1],len(days),'all',len(x),'gaps',int(x.net.isna().sum()))
    for name in RULES:
        z=data[data[name]]
        print('Q27',label,name,metrics(z),'BUY',metrics(z[z.side==1]),'SELL',metrics(z[z.side==-1]))
        if name=='C':
            delta=data[data.A].copy()
            delta['net']=np.where(delta.C,0.,-delta.net)
            print('Q27',label,'C interval, delta vs A',interval(z,days),interval(delta,days))
            if label=='full':
                for year in range(2020,2027):
                    print('Q27 year',year,metrics(z[z.date.str.startswith(str(year))]))
    return state

def report(df):
    assert df.timestamp.min()<=pd.Timestamp('2021-12-19',tz='UTC')
    x,days=run(df)
    frozen=compare(x,days,'full')
    with open('v27_seed.json','w') as f:
        json.dump({'through':'2026-12-18','state':frozen},f,allow_nan=False)
    sub=x[x.date>='2021-12-19']
    same=process(sub.dropna(),initial())
    same=same[same.date>='2022-12-19']
    for name in RULES:
        print('Q27 aligned',name,metrics(same[same[name]]))
