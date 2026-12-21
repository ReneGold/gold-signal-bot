import unittest
from v27 import initial,process,run,metrics,np,pd
from forward27 import forward
import v23

class TestV27(unittest.TestCase):
    def test_skip(self):
        state=initial()
        state['buy']=[2.]*60
        x=pd.DataFrame(dict(date=list('abcdef'),side=1,net=-1.,stress=-1.1))
        z=process(x,state)
        self.assertEqual(z[z.B].date.tolist(),list('abde'))
        self.assertEqual(z[z.C].date.tolist(),list('abcef'))
        self.assertEqual(z[z.D].date.tolist(),list('abcdf'))
        self.assertEqual(metrics(z[z.C])[5],5)
        self.assertEqual(len(state['buy']),66)
        self.assertFalse(state['sell'])

    def test_reference(self):
        t=pd.date_range('2024-12-19','2025-12-19',freq='15min',tz='UTC')
        c=np.random.default_rng(42).normal(size=len(t)).cumsum()+3000
        df=pd.DataFrame(dict(timestamp=t,open=c-.1,close=c,high=c+1,low=c-1))
        x=run(df)[0]
        y=v23.run(df)[0]
        np.testing.assert_allclose(x.net,y[(y.stop=='atr')&(y.goal==2)].net)
        self.assertGreater(len(x),10)

    def test_forward(self):
        t=pd.date_range('2026-12-21','2026-12-21 23:45',freq='15min',tz='UTC')
        df=pd.DataFrame(dict(timestamp=t,open=100.,high=101.,low=99.,close=100.))
        df.loc[52,['high','close']]=[103,102]
        df.loc[53]=[t[53],102,103,101,102]
        seed=dict(through='2026-12-18',state=initial())
        x,_=forward(seed,df,'2026-12-22')
        self.assertEqual(len(x),1)
        self.assertFalse(x.A.any())
        self.assertEqual(seed['state'],initial())
        with self.assertRaises(ValueError):
            forward(seed,df.iloc[:50],'2026-12-22')
