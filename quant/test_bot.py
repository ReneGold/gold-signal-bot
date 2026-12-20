import unittest
import pandas as pd
import numpy as np
from bot import evaluate, outcome, STEP

class TestPaper(unittest.TestCase):
    def test_execution(self):
        for side in (-1,1):
            self.assertEqual(outcome(np.array([[100,103,97,100]]),side,1)[2],"SL")
            self.assertEqual(outcome(np.array([[100,102,100,102]]) if side==1 else np.array([[100,100,98,98]]),side,1)[2],"TP")
        self.assertEqual(outcome(np.array([[100,100,100,100],[97,98,95,96]]),1,1)[0],-3)
        self.assertEqual(outcome(np.array([[100,100,100,100]]),1,1)[2],"TIME")

    def test_replay(self):
        t=pd.date_range("2024-01-01",periods=2400,freq=STEP,tz="UTC")
        p=2000+np.arange(len(t))*.5
        df=pd.DataFrame(dict(timestamp=t,open=p,high=p+.6,low=p-.1,close=p+.5))
        def run(data,latest=False,now=t[-1]+STEP):
            return evaluate(data,"BTCUSD",.1,latest,now)
        with self.assertRaisesRegex(ValueError,"Saturday"):
            evaluate(df,"XAUUSD",.1,now=t[-1]+STEP)
        a=run(df)
        self.assertGreater(a["count"],0)
        self.assertEqual(a["trades"][:10],run(df.iloc[:2100])["trades"][:10])
        self.assertEqual(run(df,True)["status"],"PAPER")
        self.assertEqual(run(df,True,t[-1]+2*STEP)["reason"],"STALE")
        self.assertEqual(run(df.drop(2395),True)["status"],"WAIT")
        with self.assertRaises(ValueError):
            run(df,True,t[-1])
        with self.assertRaises(ValueError):
            run(df.assign(low=-1))
        with self.assertRaises(ValueError):
            run(pd.concat([df,df.tail(1)]))

    def test_feed(self):
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        import os
        from observe import observe
        t=pd.date_range(end=pd.Timestamp.now(tz="UTC").floor("15min"),periods=2200,freq=STEP)
        payload=dict(meta=dict(symbol="BTC/USD",interval="15min"),
                     values=[dict(datetime=str(d),open=2000+i,high=2001+i,low=1999.9+i,close=2001+i) for i,d in enumerate(t)])
        with TemporaryDirectory() as tmp, patch.dict(os.environ,TWELVE_DATA_API_KEY="dummy"), patch("observe.request",return_value=payload) as api, patch("observe.pd.Timestamp.now",return_value=t[-1]+pd.Timedelta(minutes=1)):
            cwd=os.getcwd()
            try:
                os.chdir(tmp)
                self.assertEqual(observe("BTCUSD",.1)["status"],"PAPER")
                self.assertEqual(observe("BTCUSD",.1)["reason"],"COOLDOWN")
                self.assertEqual(api.call_count,2)
            finally:
                os.chdir(cwd)

    def test_regime(self):
        from regime import phases
        p=np.zeros((100,4))
        p[:,3]=np.r_[np.arange(50),np.arange(50)[::-1]]
        x=np.ones((100,5))
        g=np.arange(100)//50
        proba=phases(p,x,g)
        np.testing.assert_allclose(proba.sum(axis=1),1)
        np.testing.assert_allclose(proba[:40],phases(p[:40],x[:40],g[:40]))
        np.testing.assert_allclose(proba[50],1/3)
        self.assertGreater(proba[49,2],.55)
        self.assertGreater(proba[-1,0],.55)
