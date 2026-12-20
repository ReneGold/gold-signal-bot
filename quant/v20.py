"""V20. Fixed historical holdout 2023-03-07 to 2024-03-06.
Primary London before NY, 0.75R, prior-days Bayes. Other cells exploratory.
"""
from v18 import setup, STEP, accept, risk_stats
from v19 import exit19
import numpy as np
import pandas as pd

START='2023-03-07'
END='2024-03-07'

def london(t):
    return 8<=t.tz_convert('Europe/London').hour<17 and t.tz_convert('America/New_York').hour<8

def simulate(d,only,goal):
    bars=d[['open','high','low','close']].values
    t=d.index
    hist={}
    out=[]
    free=0
    gaps=0
    for i in np.flatnonzero(d.ok & d.signal.ne(0) & d.ratio.notna()):
        if i<free or i+1>=len(t): continue
        row=d.iloc[i]
        start=t[i]+STEP
        if only and not london(start): continue
        side=int(row.signal)
        risk=max(.01,round(row.atr*(1.25+.25*row.ratio),2))
        past=hist.setdefault((side,int(row.phase!=0)),[])
        take=accept([r for day,r in past if day<row.date][-80:])
        stop=i+1
        while stop<len(t) and stop<=i+16 and t[stop]-t[stop-1]==STEP:
            stop+=1
        if stop==i+1:
            gaps+=1
            continue
        path=side*(bars[i+1:stop]-bars[i+1,0])/risk
        j,r=exit19(path,goal)
        free=i+1+j
        if free==stop-1 and stop<=i+16 and -1<r<goal:
            gaps+=1
            continue
        net=r-.5/risk
        past.append((row.date,net))
        # Filter shadows skipped trades so comparison uses the same opportunities.
        if START<=row.date<END:
            out.append((row.date,side,take,net,r-1/risk))
    return pd.DataFrame(out,columns=['date','side','take','net','stress']),gaps

def compare(df):
    assert df.timestamp.max()<pd.Timestamp(END,tz='UTC')
    print("Q20 raw",df.timestamp.min(),df.timestamp.max(),len(df))
    d=setup(df)
    days=d.date[d.ok & (d.date>=START)&(d.date<END)].unique()
    print("Q20 days",len(days),days[0],days[-1])
    for only in (True,False):
        for goal in (.75,1.,1.25,1.5):
            data,gaps=simulate(d,only,goal)
            for gate in (True,False):
                a=data[data['take']==True] if gate else data
                r=a.net.to_numpy(dtype=float)
                def grp(mask):
                    return [int(mask.sum()),round(float(r[mask].sum()),2)]
                print('Q20','L' if only else 'All',goal,int(gate),len(r),
                      np.round([100*(r>0).mean() if len(r) else np.nan,r.sum(),a.stress.sum(),
                          *risk_stats(r)],2).tolist(),grp(a.side==1),grp(a.side==-1),
                      int(a.date.value_counts().between(3,5).sum()),gaps)
