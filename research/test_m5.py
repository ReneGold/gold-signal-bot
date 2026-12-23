from aurum_m5 import *
from contextlib import redirect_stdout
from io import StringIO
idx=pd.date_range('2026-09-07',periods=7,freq='7D',tz='UTC')
t=pd.DatetimeIndex([a+pd.Timedelta(minutes=5*i) for a in idx for i in range(120)])
rng=np.random.default_rng(42)
c=3500+rng.normal(size=len(t)).cumsum()
d=pd.DataFrame(dict(open=c-.1,close=c,high=c+1,low=c-1),index=t)
s=samples(d)
assert len(s)==7*94
p=predict(s)
assert len(p)==3*94
pd.testing.assert_frame_equal(p.iloc[:-94],predict(samples(d.iloc[:-120])))
for v,msg in [(None,'missing'),(0,'incomplete'),(rng.integers(1,100,len(t)),'Price and relative')]:
    with redirect_stdout(StringIO()) as buf: run(d if v is None else d.assign(volume=v))
    assert msg in buf.getvalue()
for bad in [pd.concat([d,d]),d.assign(high=0),d.iloc[::-1]]:
    try: samples(bad)
    except ValueError: pass
    else: raise AssertionError('invalid data accepted')
assert len(samples(d.drop(t[60])))==len(s)-27
print('Synthetic checks OK')

# Offline test of pagination and closed-bar boundary.
import json,os,urllib.parse
from unittest.mock import patch
from io import BytesIO
ends=[]
def fake(url,timeout):
    query=urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    end=pd.Timestamp(query['end_date'][0],tz='UTC')
    ends.append(end)
    bars=pd.date_range(end=end,periods=100,freq='5min')
    payload=dict(meta=dict(symbol='XAU/USD',interval='5min'),values=[
        dict(datetime=str(t),open='1',high='2',low='1',close='2') for t in bars])
    res=BytesIO(json.dumps(payload).encode())
    res.headers={}
    return res
with patch.dict(os.environ,TWELVE_DATA_API_KEY='mock'), patch('urllib.request.urlopen',fake), patch('time.sleep'):
    chunk=fetch()
assert chunk.index.is_unique and len(chunk)==400 and len(ends)==4
assert (chunk.index.to_series().diff().dropna()==pd.Timedelta(minutes=5)).all()
print('Pagination OK')
