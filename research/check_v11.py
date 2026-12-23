from simple_v11 import trend,np,pd
idx=pd.date_range('2026-05-04',periods=1200,freq='5min',tz='UTC')
c=pd.Series(np.arange(len(idx))+100.,index=idx)
t=trend(c,idx)
assert t[-1]==1 and trend(-c,idx)[-1]==-1
for n in [900,901,910,911,912]:
    assert np.array_equal(t[:n],trend(c.iloc[:n],idx[:n]))
c.iloc[-1]=-100000
assert trend(c,idx)[-2:].tolist()==[1,-1]
