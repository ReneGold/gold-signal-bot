import unittest
from v22 import retest,run,pd,np
from v21 import run as baseline

class V22(unittest.TestCase):
    def test_retest(self):
        v=np.array([[101,102,100,101],[101,103,101,102],[102,103,99,102]],float)
        self.assertEqual(retest(v,0,3,1,100),2)
        self.assertIsNone(retest(v,0,2,1,100))
        self.assertEqual(retest(200-v[:,[0,2,1,3]],0,3,-1,100),2)
        v[1]=[101,103,98,99]
        self.assertIsNone(retest(v,0,3,1,100))

    def test_baseline_and_future_bars(self):
        rng=np.random.default_rng(42)
        t=pd.date_range('2024-11-01','2025-05-01',freq='15min',tz='UTC')
        c=rng.normal(size=len(t)).cumsum()+3000
        df=pd.DataFrame(dict(timestamp=t,open=c-.1,close=c,high=c+1,low=c-1))
        a=run(df)
        b=baseline(df)[0]
        self.assertTrue(len(a)>0)
        np.testing.assert_allclose(a[a.key=='A1.5'].net,b[(b.model=='A')&(b.session=='NY')].net)
        short=run(df[df.timestamp<pd.Timestamp('2025-04-01',tz='UTC')])
        pd.testing.assert_frame_equal(short,a[a.date<'2025-04-01'])
