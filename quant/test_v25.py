import unittest
from importlib.util import find_spec
from v25 import np,pd,score,kalman,run,NAMES

class TestV25(unittest.TestCase):
    @unittest.skipUnless(find_spec('sklearn'),'V25 extra scikit-learn')
    def test_isolation(self):
        rng=np.random.default_rng(42)
        x=rng.normal(size=(70,6))
        a=pd.DataFrame(dict(date=np.arange(70),side=[1,-1]*35,net=rng.choice([-1.,2.],70)))
        p=score(a,x)
        self.assertEqual(len(p),10)
        np.testing.assert_allclose(p.V25,p[NAMES[:4]].mean(axis=1))
        a.loc[66:,'net']+=10
        pd.testing.assert_frame_equal(p.loc[:66],score(a,x).loc[:66])
        a.loc[1::2,'net']=-1
        np.testing.assert_allclose(p.loc[60:66:2],score(a,x).loc[60:66:2])

    def test_kalman(self):
        t=pd.date_range('2024-12-19','2025-12-19',freq='15min',tz='UTC')
        c=np.random.default_rng(42).normal(size=len(t)).cumsum()+3000
        df=pd.DataFrame(dict(timestamp=t,open=c-.1,close=c,high=c+1,low=c-1))
        tr=run(df)[0]
        a=tr[(tr.stop=='atr')&(tr.goal==2)].dropna()
        full=kalman(df,a)
        self.assertGreater(len(full),10)
        before=df[df.timestamp<pd.Timestamp('2025-07-01',tz='UTC')]
        part=kalman(before,a[a.date<'2025-07-01'])
        np.testing.assert_allclose(full[:len(part)],part)
