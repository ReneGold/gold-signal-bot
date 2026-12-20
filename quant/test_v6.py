import unittest
import numpy as np
from v6 import GRID,BASE,payoffs,select
from v5 import score


class TestGrid(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len(set(GRID)),120)
        rng=np.random.default_rng(42)
        bars=rng.normal(size=(80,16,4))
        bars[:,:,1]=bars.max(axis=2)
        bars[:,:,2]=bars.min(axis=2)
        bars[:,0,0]=0
        sides=np.tile([-1,1],40)
        values=payoffs(bars,sides,np.ones(80),0)
        for side in (-1,1):
            ref=score(bars[sides==side]/1.5,side)
            self.assertAlmostEqual(values[sides==side,BASE].mean(),ref[16,3][2])
    def test_holdout(self):
        rng=np.random.default_rng(5)
        x=rng.normal(size=(160,4))
        r=rng.normal(size=(120,120))
        fixed,choices=select(x,r)
        x[-5:]*=-10
        other,c=select(x,r)
        self.assertEqual(fixed,other)
        np.testing.assert_array_equal(choices[:-5],c[:-5])
