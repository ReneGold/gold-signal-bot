"""Reference arithmetic and structure checks only. Does not execute Pine."""
import unittest
from pathlib import Path


def simulate(candles,adx=25,side=1,fee=.05):
    # unit risk, entry zero, quotes in risk units
    out=[None]*4
    stops=[-1.]*4
    goals=[2,2,float('inf'),1.5 if adx<20 else 2 if adx<30 else 3]
    for bar in candles:
        if bar is None:
            return ['gap' if val is None else val for val in out]
        op,hi,lo=[side*q for q in bar]
        hi,lo=max(hi,lo),min(hi,lo)
        for j,tp in enumerate(goals):
            if out[j] is not None:
                continue
            if op>=tp:
                out[j]=tp-fee
            elif lo<=stops[j]:
                out[j]=min(stops[j],op)-fee
            elif hi>=tp:
                out[j]=tp-fee
            elif hi>=1:
                if j==1:
                    stops[j]=0
                elif j==2:
                    stops[j]=max(stops[j],hi-1)
    return out


class ExitRules(unittest.TestCase):
    def test_next_bar(self):
        bar=(0,1.5,-.5)
        self.assertEqual(simulate([bar]),[None]*4)
        self.assertEqual(simulate([bar,(1,1,0)]),[None,-.05,.45,None])
    def test_mirror(self):
        b=[(0,1.75,0),(1.5,2.1,1.25),(1.5,3.2,1)]
        for direction in (1,-1):
            bars=[tuple(direction*q for q in x) for x in b]
            r=simulate(bars,30,direction)
            self.assertEqual(r[:2],[1.95,1.95])
            self.assertAlmostEqual(r[2],1.05)
            self.assertEqual(r[3],2.95)
    def test_target(self):
        for adx,value in [(19,1.45),(20,1.95),(29,1.95),(30,2.95)]:
            self.assertEqual(simulate([(0,3,-.25)],adx)[3],value)
    def test_gap(self):
        self.assertEqual(simulate([(0,2,0),None]),[1.95,1.95,'gap',1.95])
    def test_collision(self):
        self.assertEqual(simulate([(0,3,-1)]),[-1.05]*4)
        self.assertEqual(simulate([(2,3,-1)]),[1.95,1.95,-1.05,1.95])
    def test_structure(self):
        code=Path(__file__).with_name('QUANT_MASTER_V13.pine').read_text()
        self.assertEqual(code.count('indicator('),1)
        self.assertEqual(code.count('('),code.count(')'))
        self.assertIn('input.bool(true,"Nur Kandidaten der Stufe 9")',code)
        self.assertIn('for j = 0 to 3',code)
        self.assertLess(code.index('array.remove(active,k)'),code.index('array.push(active,latest)'))
        self.assertNotIn('strategy.entry',code)
        self.assertIn('if not missing',code)
        self.assertNotIn('request.security',code)


if __name__=='__main__':
    unittest.main()
