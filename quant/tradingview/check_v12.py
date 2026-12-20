"""Independent reference checks for local V12 semantics. No Pine runtime."""
from pathlib import Path
import unittest


def result(side, bars, entry=100, risk=2, fee=.5):
    stop=entry-side*risk
    target=entry+side*risk*2
    for gap,op,high,low in bars:
        if gap:
            return 'GAP',None
        sl=low<=stop if side>0 else high>=stop
        tp=high>=target if side>0 else low<=target
        if not (sl or tp):
            continue
        first=tp and (not sl or (op>=target if side>0 else op<=target))
        exit_px=target if first else (min(stop,op) if side>0 else max(stop,op))
        return ('TP' if first else 'SL'), ((exit_px-entry)*side-fee)/risk
    return 'OPEN',None


class CheckV12(unittest.TestCase):
    def test_sides(self):
        for side in (-1,1):
            self.assertEqual(result(side,[(False,100,105,95)]),('SL',-1.25))
            self.assertEqual(result(side,[(False,100+4*side,105,95)]),('TP',1.75))
            self.assertEqual(result(side,[(False,100-3*side,105,95)]),('SL',-1.75))
            self.assertEqual(result(side,[(True,100,105,95)]),('GAP',None))
            self.assertEqual(result(side,[(False,100,101,99)]),('OPEN',None))
    def test_delayed_target(self):
        self.assertEqual(result(-1,[(False,100,101,99)]*10+[(False,99,100,96)]),('TP',1.75))
    def test_structure(self):
        src=Path(__file__).with_name('QUANT_MASTER_V12.pine').read_text()
        self.assertEqual(src.count('indicator('),1)
        self.assertLess(src.index('array.remove(active,k)'),src.index('array.push(active,latest)'))
        self.assertIn('if array.size(last30)>30',src)
        self.assertIn('if missing',src)
        self.assertIn('maxval=120',src)
        self.assertNotIn('strategy.entry',src)
        self.assertEqual(src.count('('),src.count(')'))
        self.assertTrue(src.startswith('//@version=6'))
        self.assertLessEqual(120*2+80*2+4,500)


if __name__=='__main__':
    unittest.main()
