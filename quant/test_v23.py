import unittest
import v22
from v23 import run,interval,np,pd

class TestV23(unittest.TestCase):
    def test_reference(self):
        t=pd.date_range('2024-12-19','2025-12-19',freq='15min',tz='UTC')
        c=np.random.default_rng(42).normal(size=len(t)).cumsum()+3000
        df=pd.DataFrame(dict(timestamp=t,open=c-.1,close=c,high=c+1,low=c-1))
        a,days=run(df)
        b=v22.run(df)
        for goal in (1.25,1.5,2.0):
            x=a[(a.stop=='atr')&(a.goal==goal)]
            self.assertGreater(len(x),0)
            np.testing.assert_allclose(x.net,b[b.key=='D'+str(goal)].net)
            self.assertTrue(x.date.is_unique)
            self.assertTrue(x.wait.isin([15,30,45,60]).all())
        prior=run(df[df.timestamp<pd.Timestamp('2025-06-01',tz='UTC')])[0]
        pd.testing.assert_frame_equal(prior,a[a.date<'2025-06-01'])

    def test_block(self):
        x=pd.DataFrame(dict(date=['a','b'],net=[1.,-2.]))
        self.assertEqual(interval(x,list('abcde')),[-1.,-1.])
