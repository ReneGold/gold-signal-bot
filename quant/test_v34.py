from v34 import *
from unittest import TestCase

class Test34(TestCase):
    def test_priority_pause_and_limit(self):
        t=pd.date_range('2026-01-05',periods=400,freq='5min',tz='UTC')
        d=pd.DataFrame(dict(open=100.,high=105.,low=95.,close=99.),index=t)
        events=[(i,-1,n,5) for i,n in [(30,80),(31,60),(45,90),(60,60),(300,90),(315,60),(330,80)]]
        x,stats=replay(d,events,t,'PS')
        self.assertEqual(list(x.model),'P P S P'.split())
        self.assertEqual(stats,(4,1,2))
        self.assertEqual(x.time.nunique(),4)
        self.assertEqual(len(replay(d,[(399,-1,90,5)],t,'PS')[0].query("status=='pending'")),1)
