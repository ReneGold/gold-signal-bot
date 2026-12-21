import unittest
from v30 import np,pd,trend,payoff

class Test30(unittest.TestCase):
    def test_closed(self):
        c=pd.Series(np.arange(1000.)**2,index=pd.date_range('2025-01-01',periods=1000,freq='5min',tz='UTC'))
        for m in [15,60]:
            np.testing.assert_equal(trend(c,m)[:853],trend(c.iloc[:853],m))
    def test_targets(self):
        self.assertEqual(payoff([[0,2,-1,1]],[.5,1,1.5]),-1)
        self.assertEqual(payoff([[0,2,0,1]],[.5,1,1.5]),1)
