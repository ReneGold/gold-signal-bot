import unittest
from v31 import *

class Test31(unittest.TestCase):
    def test_grade(self):
        self.assertEqual(list(map(grade,[59,60,70,80,90,100])),['-','C','B','A','A+','A+'])
    def test_causal(self):
        t=pd.date_range('2025-01-01',periods=4000,freq='5min',tz='UTC')
        c=2600+np.random.default_rng(42).normal(size=len(t)).cumsum()
        d=pd.DataFrame(dict(open=c-.3,high=c+.1,low=c-1,close=c),index=t)
        a=simulate(d.iloc[:3000])[0]
        b=simulate(d)[0]
        self.assertGreater(len(a),0)
        pd.testing.assert_frame_equal(a,b.iloc[:len(a)])
        self.assertTrue(np.allclose(a.tp-a.entry,2*(a.entry-a.sl)))
    def test_sweep(self):
        o=pd.Series([10.]*40)
        l=o-1
        l.iloc[-1]=8
        z={n:bool(s.iloc[-1]) for n,s,_ in zones(o,o+1,l,o+.5,o*.1)}
        self.assertTrue(z['D'])
        self.assertFalse(z['A'])
