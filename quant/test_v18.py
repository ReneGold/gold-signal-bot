import unittest
import numpy as np
import pandas as pd
import v18

class Research18(unittest.TestCase):
    def test_prefix(self):
        t=pd.date_range("2025-01-01",periods=4400,freq="15min",tz="UTC")
        rng=np.random.default_rng(42)
        c=3000+rng.normal(size=len(t)).cumsum()
        d=pd.DataFrame(dict(timestamp=t,open=c-.1,close=c,high=c+1,low=c-1))
        full=v18.setup(d)
        pd.testing.assert_frame_equal(full.iloc[:3701],v18.setup(d.iloc[:3701]))
        self.assertTrue(full.signal.ne(0).any())
        short=v18.replay(full.iloc[:3701])[0]
        long=v18.replay(full)[0]
        day=full.date.iat[3700]
        pd.testing.assert_frame_equal(short[short.date<day],long[long.date<day])

    def test_bayes(self):
        self.assertFalse(v18.accept([2]*19))
        self.assertTrue(v18.accept([2]*20))
        self.assertFalse(v18.accept([-1]*30))
        self.assertFalse(v18.accept([.1,-1]*15))

    def test_filter(self):
        p=v18.states([0,1,-1,np.nan,1,1,1,1])
        np.testing.assert_allclose(p.sum(axis=1),1)
        self.assertGreater(p[-1,2],p[-1,0])

    def test_risk(self):
        self.assertEqual(v18.risk_stats([1,-1,-1,2]),(2,2))
        for sign in (-1,1):
            self.assertEqual(v18.exit_price([(100,105,95,100)],sign,100,1),(0,-1))
            self.assertEqual(v18.exit_price([(100-2*sign,102,98,100)],sign,100,1),(0,-2))
        days=np.array(["a","b","c","d","e"])
        sample=pd.DataFrame(dict(date=["a","c"],net=[1.,-1.]))
        self.assertEqual(v18.mc(sample,days),[[0.,1.,1.],[0.,1.,1.]])
