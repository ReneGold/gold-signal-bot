import unittest
from v11 import context,np


class TestContext(unittest.TestCase):
    def test_supply(self):
        p=np.tile([100.,101.,99.,100.],(35,1))
        x=np.ones((35,5))
        g=np.zeros(35)
        p[23]=[100,101,99,100.5]
        p[24]=[100.5,100.6,98,98.5]
        p[25]=[98.5,98.75,98,98.5]
        a=context(p,x,g)
        self.assertFalse(a[24]['OB'])
        self.assertFalse(a[25]['FVG'])
        self.assertTrue(a[26]['OB'] and a[26]['FVG'])
        p[30:,3]=99
        self.assertEqual(a[:30],context(p,x,g)[:30])
        g[26:]=1
        self.assertEqual(context(p,x,g)[26],{})
