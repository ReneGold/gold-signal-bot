from v33 import *
from unittest import TestCase

class Test33(TestCase):
    def test_stop(self):
        self.assertEqual(settle([[0,3,-1,1]],True),-1)
        self.assertEqual(settle([[0,2,-.5,1.9],[1.9,2,.8,1.1]],True),1)
        self.assertEqual(settle([[0,1.1,-.5,.9],[-.2,0,-.6,-.4]],True),-.2)
    def test_books(self):
        t=pd.date_range('2026-01-05',periods=400,freq='5min',tz='UTC')
        d=pd.DataFrame(dict(open=100.,high=105.,low=95.,close=99.),index=t)
        events=[(i,1,80,5) for i in [30,45,300,315]]
        x,g,k=book(d,events,t,pause=True)
        self.assertEqual((len(x),g,k),(3,0,1))
        self.assertEqual(len(book(d,events,t,direction=-1)[0]),0)
    def test_mc(self):
        self.assertEqual(mc([-1]*8),[100.,1.98,8.])
        self.assertEqual(mc([1]*9),[0.,0.,0.])
