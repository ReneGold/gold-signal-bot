import unittest
import numpy as np
import pandas as pd
from v4 import dataset, H, START


class TestSplit(unittest.TestCase):
    def test_isolation(self):
        t=pd.date_range("2025-01-01",periods=5000,freq="15min",tz="UTC")
        p=2000+np.arange(len(t))*.5
        df=pd.DataFrame(dict(timestamp=t,open=p,high=p+.6,low=p-.1,close=p+.5))
        z,y,train,test=dataset(df)
        self.assertGreater(len(test),5)
        self.assertLess(train.max()+H,START)
        self.assertGreaterEqual(test.min(),START)
        self.assertTrue((np.diff(test)>=H).all())
        df.loc[4500:,"high"]+=50
        changed,labels,other,_=dataset(df)
        np.testing.assert_array_equal(train,other)
        np.testing.assert_allclose(z[train],changed[train])
        np.testing.assert_array_equal(y[train],labels[train])
