from aurum102 import *
rng=np.random.default_rng(102)
t=pd.date_range('2026-09-07',periods=7*7*288,freq='5min',tz='UTC')
c=3500+rng.normal(size=len(t)).cumsum()
d=pd.DataFrame(dict(open=c-.1,close=c,high=c+1,low=c-1),index=t)
s=design(d)
o=walk(s)
prefix=walk(design(d.iloc[:-7*288]))
pd.testing.assert_frame_equal(prefix,o.loc[prefix.index])
t0=o.index[100]
d.loc[d.index>t0,:]+=10
changed=walk(design(d))
for h in H:
    assert abs(o.loc[t0,str(h)]-(d.loc[t0+(h+1)*STEP,'open']-d.loc[t0+STEP,'open']))<1e-8
    for name in ['quant','gauss']:
        assert o.loc[t0,name+str(h)]==changed.loc[t0,name+str(h)]
        z=trades(o,name,h,.5)
        assert (z.index.to_series().diff().dropna()>=h*STEP).all()
        assert (z[name+str(h)].abs()>.5).all()
assert trades(o,'quant',6,1e8).empty
try: design(d.drop(t0))
except ValueError: pass
else: raise AssertionError('gap')
print('Checks passed')
