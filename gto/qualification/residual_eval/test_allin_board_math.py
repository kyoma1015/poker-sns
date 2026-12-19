import itertools
import random
import unittest
from fractions import Fraction as F
from math import comb
from .allin_board_math import rank_mass_ev, combine


class BoardMath(unittest.TestCase):
    def test_exact_random_rational_against_dense_oracle(self):
        rng=random.Random(741)
        for _ in range(80):
            hs=list(itertools.combinations(range(12),2)); ranks={h:rng.randrange(9) for h in hs}
            hs.sort(key=ranks.get)
            own={h:F(rng.randrange(4),rng.randrange(1,8)) for h in hs}
            op={h:F(rng.randrange(4),rng.randrange(1,8)) for h in hs}
            groups={'A':hs[::2],'B':hs[1::2]}
            m,v=rank_mass_ev(hs,[ranks[h] for h in hs],own,op,groups,-7,14)
            for k,group in groups.items():
                mm=vv=F(0)
                for h,o in itertools.product(group,hs):
                    if set(h)&set(o):continue
                    w=own[h]*op[o];mm+=w
                    vv+=w*(7 if ranks[h]>ranks[o] else -7 if ranks[h]<ranks[o] else 0)
                self.assertEqual((m[k],v[k]),(mm,vv))

    def test_board_first_full_mass_toy_deck(self):
        # Nine cards: two hole pairs plus five board cards, exactly one board
        # per compatible private world. Every unordered board counted once.
        hs=list(itertools.combinations(range(9),2));groups={'X':hs}
        own={h:F(1,3) for h in hs};op={h:F(1,7) for h in hs}
        mass=ev=F(0)
        for board in itertools.combinations(range(9),5):
            avail=[h for h in hs if not set(h)&set(board)]
            ranks={h:sum(h) for h in avail};avail.sort(key=ranks.get)
            m,v=rank_mass_ev(avail,[ranks[h] for h in avail],own,op,groups,-1,2)
            mass+=m['X'];ev+=v['X']
        self.assertEqual(mass,F(comb(9,2)*comb(7,2),21));self.assertEqual(ev,0)

    def test_partial_board_bounds_and_full(self):
        args=({'A':F(1)},{'A':F(1,2)},{'A':F(1,4)})
        a=combine(*args,{'A':F(0)},{'A':F(0)},(-50,50))['A']
        b=combine(*args,{'A':F(1,2)},{'A':F(3,2)},(-50,50))['A']
        c=combine(*args,{'A':F(3,4)},{'A':F(2)},(-50,50))['A']
        self.assertEqual(a['interval'],(F(-37),F(38)))
        self.assertEqual(b['interval'],(F(-21,2),F(29,2)))
        self.assertEqual(c['interval'],(F(5,2),F(5,2)))
        self.assertEqual(b['residual'],F(1,4))

    def test_reject_invalid_partition(self):
        for m,v in ((F(2),0),(F(1,2),F(100)),(F(-1),0)):
            with self.assertRaises(ValueError):combine({'X':1},{'X':0},{'X':0},{'X':m},{'X':v},(-50,50))
        self.assertIsNone(combine({'X':0},{'X':0},{'X':0},{'X':0},{'X':0},(-50,50))['X'])

    def test_invalid_ranks_and_duplicate_groups(self):
        hs=[(0,1),(2,3)]
        with self.assertRaises(ValueError):rank_mass_ev(hs,[2,1],{}, {},{'A':hs},-1,2)
        with self.assertRaises(ValueError):rank_mass_ev(hs,[1,2],{}, {},{'A':hs,'B':hs},-1,2)

if __name__=='__main__':unittest.main()
