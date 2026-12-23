from simple_v1 import *
from types import SimpleNamespace
b=SimpleNamespace(open=100,high=103,low=97)
assert exit_price(b,1,99,102)==(99,'both')
assert exit_price(b,-1,101,98)==(101,'both')
b.open=97
assert exit_price(b,1,99,102)==(97,'open_stop')
idx=pd.date_range('2026-09-01 01:00',periods=228,freq='5min',tz='UTC')
d=pd.DataFrame(dict(open=100.,close=100.,low=98.,high=100.,dist=1.,side=1),index=idx)
z=simulate(d,.5)
assert len(z)==2 and np.isclose(z.net.sum(),-50) and z.start.iloc[0]==idx[1]
g=simulate(d.assign(low=100.,high=102.,side=[1]+[0]*227),.5)
assert len(g)==1 and g.net.iloc[0]==25
assert simulate(d.assign(low=100.),.5).reason.tolist()==['session']
rng=np.random.default_rng(42)
c=3500+rng.normal(size=228).cumsum()
q=d.assign(open=c-.4,close=c,high=c+1,low=c-1)
pd.testing.assert_frame_equal(signals(q).iloc[:180],signals(q.iloc[:180]))
assert signals(q).side.abs().sum()>0
print('Synthetic checks OK')
