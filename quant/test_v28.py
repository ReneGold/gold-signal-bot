import unittest
from v28 import first, initial, module, run, bullish, np, pd

class V28(unittest.TestCase):
    def test_two_sides(self):
        v=np.array([[10,11,9,10]]*24+[[10,13,9,12],[12,13,10,10],[10,10,7,8]])
        self.assertEqual(first(v,9,11,1),24)
        self.assertEqual(first(v,9,11,-1),26)

    def test_separate_pauses(self):
        x=pd.DataFrame(dict(date=list('abcdef'),side=[1,-1]*3,confirmed=True,net=-1.))
        def evaluate(z):
            results=[]
            for side in [1,-1]:
                st=initial()
                st['buy' if side==1 else 'sell']=[2.]*60
                b=module(z[z.side==side],st)
                results.append(list(b[b.B].date))
            return results
        self.assertEqual(evaluate(x),[list('ac'),list('bd')])
        x.loc[x.side==-1,'net']=1.
        self.assertEqual(evaluate(x),[list('ac'),list('bdf')])

    def test_closed(self):
        t=pd.date_range('2024-01-01',periods=4400,freq='15min',tz='UTC')
        x=pd.Series(np.arange(len(t),dtype=float),index=t)
        for h in [1,4]:
            n=4*h*200
            self.assertEqual(bullish(x,h).iloc[n-1],0)
            self.assertEqual(bullish(x,h).iloc[n],1)
            y=x.copy()
            y.iloc[n:]=-1e8
            np.testing.assert_array_equal(bullish(x,h).iloc[:n+4*h],bullish(y,h).iloc[:n+4*h])

    def test_prefix(self):
        t=pd.date_range('2024-01-01','2025-01-02',freq='15min',tz='UTC')
        c=np.random.default_rng(42).normal(size=len(t)).cumsum()+3000
        df=pd.DataFrame(dict(timestamp=t,open=c-.1,close=c,high=c+1,low=c-1))
        for side in [-1,1]:
            a=run(df,side)[0]
            self.assertGreater(len(a),5)
            self.assertTrue(((a.tp-a.entry)*side>0).all())
            self.assertTrue(((a.entry-a.sl)*side>0).all())
            short=run(df[df.timestamp<pd.Timestamp('2024-09-01',tz='UTC')],side)[0]
            pd.testing.assert_frame_equal(short,a[a.date<'2024-09-01'])
