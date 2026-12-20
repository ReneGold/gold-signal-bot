import unittest
import numpy as np
from v7 import features, gate, summary


class TestGate(unittest.TestCase):
    def test_both_positive(self):
        a,b=np.array([1,.5,1,-1]),np.array([.6,1,.4,1])
        np.testing.assert_array_equal(gate(a,b,np.ones(4),.5),[True,False,False,False])
        self.assertEqual(summary(np.array([])),[0,0,0,0])
        self.assertEqual(summary(np.array([-1,2,-3])),[3,-2,3,1])
    def test_features(self):
        p=np.ones((80,4))*100
        x=np.ones((80,5))
        g=np.arange(80)//40
        z=features(p,x,g)
        p[70:,3]+=1
        np.testing.assert_allclose(z[:70],features(p,x,g)[:70])
        self.assertTrue(np.isnan(z[40,-1]))
