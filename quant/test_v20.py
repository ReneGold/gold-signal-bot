import unittest
from v20 import london, simulate, pd, np

class TestLondon(unittest.TestCase):
    def test_dst(self):
        for day,start,end in [('2023-03-08',8,13),('2023-03-15',8,12),('2023-07-12',7,12)]:
            actual=[i for i in range(24) if london(pd.Timestamp(day,tz='UTC')+pd.Timedelta(hours=i))]
            self.assertEqual(actual,list(range(start,end)))

    def test_timeout_and_cost(self):
        t=pd.date_range('2023-04-04 08:00',periods=33,freq='15min',tz='UTC')
        d=pd.DataFrame(dict(ok=True,signal=1,ratio=1.,atr=2.,phase=1,date='2023-04-04',
                            open=100.,high=101.,low=99.,close=100.),index=t)
        self.assertEqual(len(simulate(d,True,.75)[0]),1)
        x,g=simulate(d,False,.75)
        self.assertEqual((len(x),g),(2,0))
        np.testing.assert_allclose(x.net,-.5/3)
        self.assertFalse(x['take'].any())
        self.assertTrue(simulate(d.iloc[:12],True,.75)[0].empty)
