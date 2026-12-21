import unittest
from v24 import np,pd,walk,estimate,inputs,run

class TestV24(unittest.TestCase):
    def test_isolation(self):
        rng=np.random.default_rng(42)
        x=rng.normal(size=(100,5))
        a=pd.DataFrame(dict(side=[1,-1]*50,net=rng.choice([-1.,2.],100)))
        p=walk(a,x)
        self.assertEqual(len(p),40)
        a.loc[80:,'net']+=15
        np.testing.assert_allclose(p.loc[:80,'prob'],walk(a,x).loc[:80,'prob'])
        a.loc[1::2,'net']=-10
        np.testing.assert_allclose(p.loc[60:80:2,'ev'],walk(a,x).loc[60:80:2,'ev'])
        self.assertTrue(p.prob.between(0,1).all())

    def test_constant(self):
        for r in [-1,2]:
            rate,p,e=estimate(np.ones((30,5)),np.full(30,r),np.ones(5))
            self.assertTrue(0<p<1)
            self.assertEqual(e>0,r>0)

    def test_pre_entry(self):
        t=pd.date_range('2024-12-19','2025-12-19',freq='15min',tz='UTC')
        c=np.random.default_rng(42).normal(size=len(t)).cumsum()+3000
        df=pd.DataFrame(dict(timestamp=t,open=c-.1,close=c,high=c+1,low=c-1))
        z=run(df)[0]
        a=z[(z.stop=='atr')&(z.goal==2)].dropna()
        full=inputs(df,a)
        self.assertTrue(len(full)>10)
        before=df[df.timestamp<pd.Timestamp('2025-07-01',tz='UTC')]
        part=inputs(before,a[a.date<'2025-07-01'])
        np.testing.assert_allclose(full[:len(part)],part)
