import unittest
from v9 import np, variants,bootstrap
from v8 import filters,pd


class TestRobustness(unittest.TestCase):
    def test_replication(self):
        for p in np.random.default_rng(7).integers(99,104,(100,25)):
            expected=filters(pd.Timestamp("2026-03-03",tz="UTC"),p,1)["entropy"]
            flags=variants(p)
            self.assertEqual(flags["V8"],expected)
            if not expected:
                self.assertFalse(any(flags.values()))
    def test_blocks(self):
        for n in (15,16):
            np.testing.assert_allclose(bootstrap(np.ones(n)),[n,n])
            np.testing.assert_allclose(bootstrap(np.zeros(n)),[0,0])
