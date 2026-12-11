import unittest
from datetime import datetime,timedelta,timezone
from gold_simple_v1_outcomes import add_delivered_trade, settle, update_outcomes, stats

T=datetime(2026,12,11,15,0,tzinfo=timezone.utc)
def bar(i,h,l):
    return {"time":T+timedelta(minutes=15*i),"high":h,"low":l,"open":(h+l)/2,"close":(h+l)/2}
def fresh():
    return {"version":1,"trades":[]}
def seed(side="VERKAUFEN / SHORT"):
    j=fresh()
    ok=add_delivered_trade(j,{"last_sent_signal_close":T.isoformat(),"side":side,"entry":100.0,
                              "stop":110.0 if "SHORT" in side else 90.0,
                              "target":80.0 if "SHORT" in side else 120.0})
    assert ok
    return j
class OutcomesTest(unittest.TestCase):
    def test_stays_open(self):
        j=seed()
        self.assertEqual(settle(j["trades"][0],[bar(0,105,95),bar(1,104,92)])[0],"OPEN")
    def test_stop_short(self):
        j=seed()
        notes=[]
        self.assertTrue(update_outcomes(j,[bar(0,112,92)],notes.append))
        self.assertEqual(j["trades"][0]["status"],"STOP_LOSS")
        self.assertEqual(j["trades"][0]["result_r"],-1.0)
        self.assertEqual(len(notes),1)
        self.assertFalse(update_outcomes(j,[bar(0,112,92)],notes.append))
        self.assertEqual(len(notes),1)
    def test_target_short(self):
        j=seed()
        update_outcomes(j,[bar(0,105,79)],lambda m:None)
        self.assertEqual(j["trades"][0]["status"],"TAKE_PROFIT")
        self.assertEqual(stats(j)["sum_r"],2.0)
    def test_stop_long(self):
        j=seed("KAUFEN / LONG")
        update_outcomes(j,[bar(0,101,89)],lambda m:None)
        self.assertEqual(j["trades"][0]["status"],"STOP_LOSS")
    def test_target_long(self):
        j=seed("KAUFEN / LONG")
        update_outcomes(j,[bar(0,121,95)],lambda m:None)
        self.assertEqual(j["trades"][0]["status"],"TAKE_PROFIT")
    def test_both_ambiguous(self):
        j=seed()
        update_outcomes(j,[bar(0,111,79)],lambda m:None)
        self.assertEqual(j["trades"][0]["status"],"AMBIGUOUS_SAME_CANDLE")
        self.assertEqual(stats(j)["closed"],0)
    def test_gap_unverified(self):
        j=seed()
        update_outcomes(j,[bar(0,105,95),bar(2,111,89)],lambda m:None)
        self.assertEqual(j["trades"][0]["status"],"UNVERIFIABLE_GAP")
    def test_missing_first_bar(self):
        j=seed()
        self.assertEqual(settle(j["trades"][0],[bar(1,112,99)])[0],"UNVERIFIABLE_GAP")
    def test_no_duplicate_record(self):
        j=seed()
        s={"last_sent_signal_close":T.isoformat(),"side":"VERKAUFEN / SHORT","entry":100,"stop":110,"target":80}
        self.assertFalse(add_delivered_trade(j,s))
        self.assertEqual(len(j["trades"]),1)
    def test_legacy_state_cannot_guess_levels(self):
        j=fresh()
        self.assertFalse(add_delivered_trade(j,{"last_sent_signal_close":T.isoformat(),"side":"VERKAUFEN / SHORT"}))
if __name__=="__main__":unittest.main()
