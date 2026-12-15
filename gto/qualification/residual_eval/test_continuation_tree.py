import unittest
from fractions import Fraction as F
from .continuation_tree import enclose,Terminal


class Tree(unittest.TestCase):
    def fixture(self,state):
        return {'root':[(F(3,4),'a'),(F(1,4),'b')], 'a':Terminal(F(2)), 'b':[(F(1,3),'c'),(F(2,3),'d')], 'c':Terminal(F(-4)), 'd':Terminal(F(1))}[state]

    def run_tree(self,**kw):
        return enclose('root',self.fixture,support=(-5,5),**kw)

    def test_exact_complete(self):
        r=self.run_tree();self.assertEqual(r['interval'],(F(4,3),F(4,3)));self.assertEqual(r['unresolved'],0)

    def test_all_budgets_enclose_and_monotone(self):
        prev=(-5,5)
        for n in range(1,6):
            r=self.run_tree(max_nodes=n);lo,hi=r['interval'];self.assertLessEqual(lo,F(4,3));self.assertGreaterEqual(hi,F(4,3));self.assertLessEqual(prev[0],lo);self.assertGreaterEqual(prev[1],hi);prev=(lo,hi)
            self.assertEqual(r['resolved']+r['unresolved'],1)

    def test_depth_priority_same_exact_law(self):
        self.assertEqual(self.run_tree(priority='depth_mass')['interval'],(F(4,3),F(4,3)))
        for n in range(1,6):
            lo,hi=self.run_tree(priority='depth_mass',max_nodes=n)['interval'];self.assertLessEqual(lo,F(4,3));self.assertGreaterEqual(hi,F(4,3))

    def test_frontier_limit_preserves_parent(self):
        r=self.run_tree(max_frontier=1);self.assertEqual(r['interval'],(-5,5));self.assertEqual(r['unresolved'],1);self.assertEqual(r['stop_reason'],'frontier_limit')

    def test_invalid_or_incomplete_rows(self):
        for row in ([],[(F(1,2),'x')],[(1,'x'),(1,'y')],[(0,'x'),(1,'y')],[(1.0,'x')]):
            with self.assertRaises(ValueError):enclose('r',lambda _:row,support=(-5,5))

    def test_witness_and_terminal_fail_closed(self):
        with self.assertRaises(ValueError):self.run_tree(check=lambda:False)
        with self.assertRaises(ValueError):enclose('r',lambda _:Terminal(F(6)),support=(-5,5))

    def test_stop_preserves_exact_mass(self):
        calls=iter([False,False,True]);r=self.run_tree(stop=lambda:next(calls));self.assertEqual(r['resolved'],F(3,4));self.assertEqual(r['interval'],(F(1,4),F(11,4)))

    def test_chance_card_removal_and_action_tree(self):
        # Two private cards removed from a six-card toy law; ordered draws.
        def expand(s):
            if len(s)<2:
                left=set(range(6))-{0,1}-set(s)
                return [(F(1,len(left)),s+(c,)) for c in sorted(left)]
            return Terminal(F(s[0]-s[1]))
        r=enclose((),expand,support=(-5,5));self.assertEqual(r['interval'],(0,0));self.assertEqual(r['resolved'],1)

if __name__=='__main__':unittest.main()
