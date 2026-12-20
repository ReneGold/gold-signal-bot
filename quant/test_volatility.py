import unittest
import numpy as np
from volatility import forecast


class TestVariance(unittest.TestCase):
    def test_constant(self):
        np.testing.assert_allclose(forecast(np.ones(40))[39],[4,4])
    def test_causal(self):
        x=np.ones(60)
        before=forecast(x)
        x[35]=10
        after=forecast(x)
        self.assertEqual(before[34],after[34])
        self.assertGreater(after[35][1],after[34][1])
        self.assertLess(after[36][1],after[35][1])
