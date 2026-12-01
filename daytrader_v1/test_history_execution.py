import unittest
from datetime import datetime,timezone
from .history_execution import outcome,session_end,simulate

class HistoricalExecutionTests(unittest.TestCase):
    def bar(self,t,o,h,l,c):
        return dict(timestamp=t,open=o,high=h,low=l,close=c)
    def test_stop_first_long(self):
        self.assertEqual(outcome([self.bar(300,100,111,94,105)],0,600,"BUY",100,95,110,0,0),(300,95,"STOP"))
    def test_stop_first_short(self):
        self.assertEqual(outcome([self.bar(300,100,106,89,95)],0,600,"SELL",100,105,90,0,0),(300,105,"STOP"))
    def test_adverse_gap_and_cost(self):
        self.assertEqual(outcome([self.bar(300,92,94,91,93)],0,600,"BUY",100,95,110,.25,.25),(300,91.5,"STOP"))
    def test_target_short(self):
        self.assertEqual(outcome([self.bar(300,100,101,88,89)],0,600,"SELL",100,105,90,.25,.25),(300,90.25,"TARGET"))
    def test_missing_bar(self):
        self.assertIsNone(outcome([self.bar(300,100,101,99,100),self.bar(900,100,111,99,110)],0,1200,"BUY",100,95,110,0,0))
    def test_session_close(self):
        self.assertEqual(outcome([self.bar(300,100,101,99,100)],0,300,"BUY",100,95,110,0,.25),(300,99.75,"SESSION_CLOSE"))
    def test_weekend(self):
        self.assertIsNone(session_end(int(datetime(2026,11,28,12,tzinfo=timezone.utc).timestamp())))
    def test_empty_sample(self):
        r=simulate({k:[] for k in ("h4","h1","m15","m5")},{"candidates":[]},.2,.1,.2)
        self.assertEqual(r["summary"]["n"],0)
        self.assertEqual(r["summary"]["net_pnl"],0)
        self.assertIsNone(r["summary"]["win_rate"])
    def test_negative_cost(self):
        with self.assertRaises(ValueError):
            simulate({}, {}, -.1,0,0)

if __name__=="__main__":
    unittest.main()
