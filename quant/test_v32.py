from v32 import *
from unittest import TestCase
from unittest.mock import patch

class Test32(TestCase):
    def test_size(self):
        self.assertEqual(lots(10000,550,.01,.01,100),.04)
        self.assertEqual(lots(1000,550,.01,.01,100),0)
    def test_limits(self):
        t=pd.date_range('2025-01-02 07:00',periods=120,freq='5min',tz='UTC')
        d=pd.DataFrame(dict(open=100.,high=112.,low=95.,close=99.),index=t)
        with patch('v32.candidates',return_value=([(i,1,80,r) for i,r in [(36,3),(37,5),(38,5),(50,5),(65,5)]],t)):
            x,g=simulate(d)
            self.assertEqual(len(x),8)
            self.assertTrue((x.net==-1).all())
            self.assertEqual(x.berlin.iloc[0],str(t[37]))
