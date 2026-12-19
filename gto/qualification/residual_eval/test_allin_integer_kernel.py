import itertools
import random
import unittest
from fractions import Fraction as F
from .allin_integer_kernel import Prepared,scaled
from .allin_board_math import rank_mass_ev


class IntegerKernel(unittest.TestCase):
    def test_exact_across_multiple_boards_and_rational_vectors(self):
        rng=random.Random(741);hs=list(itertools.combinations(range(16),2))
        groups={str(i):hs[i::7] for i in range(7)}
        for _ in range(20):
            own={h:F(rng.randrange(9),rng.randrange(1,11)) for h in hs}
            op={h:F(rng.randrange(9),rng.randrange(1,11)) for h in hs}
            p=Prepared(own,op,groups,F(-7,3),F(14,3))
            for _ in range(4):
                board=set(rng.sample(range(16),5));ranks={h:rng.randrange(9) for h in hs if not set(h)&board}
                holes=sorted(ranks,key=ranks.get);r=[ranks[h] for h in holes]
                self.assertEqual(p.evaluate(holes,r),rank_mass_ev(holes,r,own,op,groups,F(-7,3),F(14,3)))

    def test_large_exact_binary_reach_and_no_mutation(self):
        h=(0,1);o=(2,3);own={h:F(1,(1<<16000)+1)};op={o:F(1,7)}
        p=Prepared(own,op,{'AA':[h]},-3,6);want=own[h]*op[o]
        self.assertEqual(p.evaluate([o,h],[1,2]),({'AA':want},{'AA':3*want}))
        own[h]=F(1);op[o]=F(1)
        self.assertEqual(p.evaluate([o,h],[1,2]),({'AA':want},{'AA':3*want}))

    def test_ties_blockers_and_zero_reach(self):
        h=(0,1);o=(2,3);x=(0,3)
        p=Prepared({h:F(1,2)},{h:F(100),o:F(1,3),x:F(100)},{'AA':[h],'KK':[(4,5)]},-4,8)
        self.assertEqual(p.evaluate([h,o,x],[7,7,7]),({'AA':F(1,6),'KK':F(0)},{'AA':F(0),'KK':F(0)}))

    def test_invalid_input_rejected(self):
        for w in ({(0,1):F(-1)},{(0,1):0.5},{(0,0):1},{(0,52):1},{(0,1):F(1,1<<65536)}):
            with self.assertRaises(ValueError):scaled(w)
        p=Prepared({(0,1):1},{(2,3):1},{'AA':[(0,1)]},-1,2)
        for hs,r in (([(0,1),(0,1)],[1,1]), ([(0,1),(2,3)],[2,1]), ([(0,1)],[True])):
            with self.assertRaises(ValueError):p.evaluate(hs,r)

if __name__=='__main__':unittest.main()
