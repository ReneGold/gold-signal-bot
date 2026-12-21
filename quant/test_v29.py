import unittest
from v29 import run,baseline,opening,pd

class Test29(unittest.TestCase):
    def test_hours(self):
        for date,h in [('2026-03-16',(32,48)),('2026-06-01',(28,48)),('2026-12-01',(32,52))]:
            self.assertEqual(tuple(opening(pd.Timestamp(date,tz='UTC'),zone) for zone in ['Europe/London','America/New_York']),h)

    def test_range(self):
        df=pd.DataFrame(dict(timestamp=pd.date_range('2026-12-01',periods=192,freq='15min',tz='UTC'),open=100.,high=101.,low=99.,close=100.))
        df.loc[148:149,['low','close']]=[97.,98.]
        a,d=run(df,'A')
        self.assertEqual(len(a),1)
        pd.testing.assert_frame_equal(a,baseline(df,-1)[0])
        self.assertEqual(len(run(df,'F')[0]),1)
        self.assertEqual(len(run(df.drop(30),'F')[0]),0)
