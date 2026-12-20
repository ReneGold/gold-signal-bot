"""Paired V18 filtered entries. Counterfactual exits may overlap."""
from v18 import setup, STEP, accept, exit_price, risk_stats
import pandas as pd
import numpy as np

def exit19(path,target):
    sl=-1.
    for j,(op,h,l,c) in enumerate(path):
        hi,lo=max(h,l),min(h,l)
        if op>=target: return j,target
        if lo<=sl: return j,min(op,sl)
        if hi>=target: return j,target
        if np.isinf(target) and hi>=1:
            sl=max(sl,hi-1)
    return j,c

def paired(d):
    bars=d[['open','high','low','close']].values
    t=d.index
    free=0
    history={}
    out=[]
    gaps=0
    dropped=0
    samples=[]
    for i in np.flatnonzero(d.ok&(d.signal!=0)&d.ratio.notna()):
        if i<free: continue
        row=d.iloc[i]
        side=int(row.signal)
        risk=max(.01,round(row.atr*(1.25+.25*row.ratio),2))
        key=(int(row.phase!=0),side)
        past=history.setdefault(key,[])
        use=accept([r for day,r in past if day<row.date][-80:])
        stop=i+1
        while stop<len(t) and stop<=i+16 and t[stop]-t[stop-1]==STEP:
            stop+=1
        if stop==i+1:
            gaps+=1
            continue
        j,r=exit_price(bars[i+1:stop],side,bars[i+1,0],risk)
        free=i+1+j
        if free==stop-1 and stop<=i+16 and -1<r<2:
            gaps+=1
            continue
        net=r-.5/risk
        past.append((row.date,net))
        out.append((row.date,side,key[0],use,net,r-1/risk))
        if not use or not '2024-12-19'<=row.date<'2026-12-19':
            continue
        if stop-i-1<16:
            dropped+=1
            continue
        stamp=t[i+1]
        lon=8<=stamp.tz_convert('Europe/London').hour<17
        ny=8<=stamp.tz_convert('America/New_York').hour<17
        session='both' if lon and ny else 'London' if lon else 'NY' if ny else 'other'
        path=side*(bars[i+1:stop]-bars[i+1,0])/risk
        assert np.isclose(exit19(path,2)[1],r)
        for n in (4,8,12,16):
            p=path[:n]
            for label,target in zip('ABCDEFG',[.75,1,1.25,1.5,2,2.5,np.inf]):
                k,g=exit19(p,target)
                samples.append([stamp,row.date,side,session,n,label,g-.5/risk,g-1/risk,
                                p[:,1:3].max(),-p[:,1:3].min(),k+1])
    return pd.DataFrame(samples,columns='stamp date side session n label net stress mfe mae bars'.split()),out,dropped

def compare(df):
    from v18 import replay
    d=setup(df)
    x,out,dropped=paired(d)
    assert out==list(replay(d)[0].itertuples(index=False,name=None))
    print("Q19 source",len(df),d.index[0],d.index[-1],dropped)
    assert d.index[0]<pd.Timestamp('2024-12-01',tz='UTC')
    for tag,z in [('old',x[x.date<'2025-12-19']),('new',x[x.date>='2025-12-19'])]:
        print('Q19',tag,'4h: N win net stress PF exitDD streak; net at 1/2/3/4h')
        for label,y in z.groupby('label'):
            a=y[y.n==16].copy()
            a['end']=a.stamp+a.bars*STEP
            r=a.sort_values(['end','stamp']).net.to_numpy()
            print('Q19',label,len(a),np.round([100*(r>0).mean(),r.sum(),a.stress.sum(),
                r[r>0].sum()/max(1e-8,-r[r<0].sum()),*risk_stats(r)],2).tolist(),
                y.groupby('n').net.sum().round(2).tolist())
        e=z[(z.label=='E')&(z.n==16)]
        print('Q19',tag,'4h window median',e[['mfe','mae']].median().round(2).tolist())
        for col in ['session','side']:
            print('Q19',tag,col,e.groupby(col).net.agg(['size','sum']).round(2).to_json())
        pivot=z.groupby(['n','label']).net.sum()
        if tag=='old':
            choice=pivot.idxmax()
        print('Q19 fixed choice',int(choice[0]),choice[1],round(float(pivot.loc[choice]),2))
