import unittest
from v8 import filters,bayes,pd,np


class TestFilters(unittest.TestCase):
    def test_calendar(self):
        a=filters(pd.Timestamp("2026-03-18 12:00Z"),np.arange(17),1)
        self.assertFalse(a["calendar"])
        self.assertTrue(a["NY"] and a["London"] and a["entropy"] and a["trend"])
        b=filters(pd.Timestamp("2026-01-08 12:00Z"),np.arange(17)%2,1)
        self.assertFalse(b["NY"] or b["entropy"] or b["trend"])
        self.assertTrue(b["calendar"])

    def test_prior_only(self):
        self.assertEqual(list(bayes(np.array([]),[1,-1,1])),[False,True,False])
