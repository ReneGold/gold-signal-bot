import unittest
import numpy as np
from v5 import simulate,score
from bot import outcome


class TestSimulation(unittest.TestCase):
    def test_fill(self):
        bars=np.zeros((4,16,4))
        bars[0,0]=[0,3,-2,0]
        bars[1,1]=[2,3,-2,0]
        bars[2,1]=[-2,3,-2,0]
        bars[3,3]=[0,2,0,1]
        for side in (-1,1):
            b=bars.copy()
            if side<0:
                b=-b[:,:,[0,2,1,3]]
            np.testing.assert_allclose(score(b,side)[2,2],[.25,.5,-.25])
            for path in b:
                self.assertEqual(score(path[None],side)[4,2][2],outcome(path[:4],side,1)[0])

    def test_blocks(self):
        b=np.zeros((3,4,4))
        b[:,:,[1,3]]=1
        sim=simulate(b,[0,1],np.random.default_rng(42))
        self.assertEqual(sim.shape,(10000,16,4))
        np.testing.assert_allclose(sim[0,::4,0],np.arange(4))
        self.assertEqual(score(sim,1)[16,3][0],1)
