from v37 import *
from unittest import TestCase

class Test37(TestCase):
    def test_rules(self):
        def pick(mode):
            return list(choose([(0,1,80,6),(1,-1,90,6),(2,1,70,6)],[4]*3,[1.3,1.31,.79],[1,-1,-1],mode))
        self.assertEqual(pick('A')[:2],pick('C'))
        self.assertEqual(pick('D'),pick('B'))
        self.assertEqual(len(pick('B')),1)
        self.assertEqual([x[-1] for x in pick('E')],[6,7,5])
