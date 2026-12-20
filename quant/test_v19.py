import unittest
import numpy as np
from v19 import exit19
from v17 import exit_price

class ExitStudy(unittest.TestCase):
    def test_conflict(self):
        self.assertEqual(exit19([(0,3,-2,0)],2),(0,-1))
        self.assertEqual(exit19([(0,-2,3,0)],2),(0,-1))
        self.assertEqual(exit19([(2.2,3,-2,0)],2),(0,2))

    def test_trail_next_bar_only(self):
        self.assertEqual(exit19([(0,1.5,-.4,1.2),(1.2,1.3,0,.2)],np.inf),(1,.5))
        self.assertEqual(exit19([(0,1.5,-.4,1.2),(-.2,.3,-1,0)],np.inf),(1,-.2))

    def test_reference(self):
        rng=np.random.default_rng(19)
        for side in (-1,1):
            for _ in range(500):
                x=rng.normal(size=16).cumsum()
                bars=np.column_stack([x,x+.4,x-.4,x+.1])
                ep=x[0]
                self.assertEqual(exit_price(bars,side,ep,1),
                                 exit19(side*(bars-ep),2))
