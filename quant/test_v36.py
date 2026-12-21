from v36 import *
from unittest import TestCase

class Test36(TestCase):
    def test_prior(self):
        self.assertAlmostEqual(forecast([],1)[1],0)
        self.assertAlmostEqual(forecast([(1,1),(2,-1)],1)[1],1/13)
    def test_no_future(self):
        a=select([1]*22,[1]*20+[-1,-1])
        b=select([1]*22,[1]*22)
        self.assertEqual(a[:21],b[:21])
        self.assertFalse(any(row[2] for row in a[:20]))
        self.assertTrue(a[20][2])
