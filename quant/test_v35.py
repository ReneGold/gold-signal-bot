from v35 import *
from unittest import TestCase

class Test35(TestCase):
    def test_priority(self):
        self.assertEqual(merge([(1,-1,88,5)],{1:[('T',1,5)]},'PST'),[(1,-1,88,5,'P')])
    def test_prefix(self):
        t=pd.date_range('2025-01-01',periods=4000,freq='5min',tz='UTC')
        c=2600+np.random.default_rng(42).normal(size=len(t)).cumsum()*3
        d=pd.DataFrame(dict(open=c-.4,high=c+1,low=c-1,close=c),index=t)
        clock=(t+STEP).tz_convert('Europe/Berlin')
        a=extra(d,clock)
        self.assertEqual({i:r for i,r in a.items() if i<2981},extra(d.iloc[:2981],clock[:2981]))
        self.assertEqual({r[0] for rows in a.values() for r in rows},set('TBLN'))
