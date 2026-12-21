from v38 import *
from unittest import TestCase

class Test38(TestCase):
    def test_future(self):
        f=np.zeros((25,6))
        r=np.ones(25)
        a=estimate(f,r,20)
        r[20:]=-1
        f[21:]=2
        np.testing.assert_allclose(a,estimate(f,r,20))
        self.assertTrue(a[1]<a[0]<a[2] and 0<a[4]<a[3])
    def test_reject(self):
        self.assertLess(estimate(np.zeros((21,6)),-np.ones(21),20)[4],0)
        self.assertAlmostEqual(score(np.array([.5,.5]),np.array([0,1])),.25)
