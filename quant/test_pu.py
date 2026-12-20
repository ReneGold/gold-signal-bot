import unittest
import pandas as pd
from pu_replay import regular_gold


class TestWindow(unittest.TestCase):
    def test_dst_and_weekend(self):
        dates=["2026-07-05 23:00","2026-07-10 20:00","2026-12-13 23:45",
               "2026-12-14 00:00","2026-12-18 20:45","2026-12-18 21:00","2026-12-19 10:00"]
        self.assertEqual(list(regular_gold(pd.DataFrame(dict(timestamp=dates))).index),[0,3,4])
