import unittest
from v26 import gate,pause,london,daily,pd,np

class TestV26(unittest.TestCase):
    def test_skip(self):
        x=pd.DataFrame(dict(net=[-1,-1,-1,2,-1,-1,-1,-1,2]))
        self.assertEqual(pause(x).index.tolist(),[0,1,2,4,5,6,8])
    def test_history(self):
        x=pd.DataFrame(dict(side=[1,-1]*25,kind='NY',net=[2.,-1.]*25))
        self.assertEqual(gate(x).index.tolist(),[40,42,44,46,48])
        x.loc[40,'net']=-10
        self.assertEqual(gate(x).index[0],40)
    def test_days(self):
        a=pd.DataFrame(dict(date=['a','a','c'],net=[1,-2,3]))
        self.assertEqual(daily(a,['a','b','c']).tolist(),[-1,0,3])
    def test_morning(self):
        t=pd.date_range('2024-12-19','2025-12-19',freq='15min',tz='UTC')
        c=np.random.default_rng(42).normal(size=len(t)).cumsum()+3000
        df=pd.DataFrame(dict(timestamp=t,open=c-.1,close=c,high=c+1,low=c-1))
        days=pd.bdate_range('2024-12-19','2025-12-18').strftime('%Y-%m-%d').tolist()
        a=london(df,days)[0]
        self.assertGreater(len(a),10)
        self.assertTrue(a.date.is_unique)
        before=df[df.timestamp<pd.Timestamp('2025-07-01',tz='UTC')]
        pd.testing.assert_frame_equal(london(before,days)[0],a[a.date<'2025-07-01'])
