import unittest
from v21 import np,pd,signals,run

class TestRange(unittest.TestCase):
    def test_patterns(self):
        bars=np.array([[100,101,99,100]]*24+[[100,101,96,100],[100,103,100,102],[102,103,101,102]])
        self.assertEqual(signals(bars[:26],97,103),{'B':(24,1)})
        self.assertEqual(signals(bars,97,103),{'B':(24,1),'C':(26,1)})
        rev=200-bars[:,[0,2,1,3]]
        self.assertEqual(signals(rev,97,103),{'B':(24,-1),'C':(26,-1)})
        bars[24]=[100,104,96,100]
        self.assertEqual(signals(bars,97,103),{})
        bars[24]=[100,105,99,104]
        self.assertEqual(signals(bars,97,103),{'A':(24,1)})

    def test_sessions(self):
        for day,i in [('2025-01-15',32),('2025-07-15',28)]:
            df=pd.DataFrame(dict(timestamp=pd.date_range(day,periods=96,freq='15min',tz='UTC'),
                                open=100.,high=101.,low=99.,close=100.))
            df.loc[i,['high','close']]=[104.,103.]
            df.loc[i+1,['open','high','low','close']]=[102.,112.,102.,110.]
            x,_=run(df)
            self.assertEqual(x.session.tolist(),['London'])
            self.assertGreater(x.net.iloc[0],1)
            df.loc[i+1,'low']=80.
            self.assertLess(run(df)[0].net.iloc[0],-1)
            self.assertTrue(run(df.drop(index=5))[0].empty)
