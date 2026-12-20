from v14 import select_times,STEP,pd
import unittest


class TestDelay(unittest.TestCase):
    def test_no_phantom_lock(self):
        t=pd.Timestamp("2026-01-01",tz="UTC")
        rows=[(t+i*STEP,1,l,1) for i,l in enumerate([8,9,9,9,9,9,0,9])]
        def picks(*args):
            return [(s-t)//STEP for s,_,_ in select_times(rows,*args)]
        self.assertEqual(picks(True,True,17,False),[])
        self.assertEqual(picks(False,True,4,False),[1,5])
        self.assertEqual(picks(False,False,2,True),[0,7])
        self.assertEqual(picks(False,False,2,False),[0,2,4,7])
