import unittest
from unittest.mock import patch
import pandas as pd
import numpy as np
from paper10 import tick,STEP,settle


class TestForward(unittest.TestCase):
    def test_paper(self):
        now=pd.Timestamp("2026-03-03 12:00Z")
        t=pd.date_range(end=now-STEP,periods=40,freq=STEP)
        p=2000+np.arange(len(t))*.5
        df=pd.DataFrame(dict(timestamp=t,open=p,high=p+.6,low=p-.1,close=p+.5))
        s={}
        with patch("paper10.decide",return_value=([0],[True],[1.])):
            self.assertEqual(tick(df,now,s,None),"PENDING")
            self.assertEqual(tick(df,now,s,None),"DUPLICATE")
        a=s["trades"][0]
        self.assertEqual(a["models"],["V8","V9"])
        self.assertEqual(pd.Timestamp(a["start"]),now+STEP)
        settle(a,pd.Series([now+STEP]),np.array([[2000,2002,1998,2000]]))
        self.assertEqual(a["status"],"SL")
        self.assertLess(a["net_R"],-1)
        self.assertEqual(tick(df,now+STEP,{},None),"STALE_OR_GAP")
    def test_gap(self):
        a=dict(start="2026-03-03 12:00Z",limit=4)
        settle(a,pd.Series([pd.Timestamp(a['start'])+STEP]),None)
        self.assertEqual(a['status'],'GAP')
