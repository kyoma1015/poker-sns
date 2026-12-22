"""Pure exact orbit/reach regressions; no protected policy or native restore."""
import random
import unittest
from fractions import Fraction as F
from itertools import combinations, product
from math import comb, prod
from . import suit_orbit_rank as o, native_rank_order as order
from .allin_integer_kernel import Prepared
from .allin_board_math import rank_mass_ev

def rank7(cs):
    # Suit-equal fixture with both rank and flush comparisons, intentional
    # ties. Independent actual native rank7 oracle is in BoardBatch below.
    rs=sorted((v//4 for v in cs),reverse=True)
    ss=sorted((sum(v%4==s for v in cs) for s in range(4)),reverse=True)
    return [ss[0],sum(r*r for r in rs),*rs]

def direct(board):
    return order.order([(rank7(list(h)+list(board)),h) for h in combinations([c for c in range(52) if c not in board],2)])

def sparse():
    own={(0,8):F(2,3),(1,9):F(1,7),(6,47):F(1,11)}
    op={(2,10):F(3,5),(3,11):F(4,9),(0,8):F(1,3),(16,29):F(5,17)}
    return own,op,{'X':list(own)}

class OrbitRank(unittest.TestCase):
    def test_full_combinatorial_partition(self):
        ends,rows=o.layouts()
        self.assertEqual(ends[-1],comb(52,5))
        self.assertEqual(sum(len(r[2]) for r in rows),134459)
        # Enumerate the complete physical suit universe independently for
        # each multiplicity; every rank layout reuses that exact template.
        counts_set=set()
        from collections import Counter
        from itertools import combinations_with_replacement
        for rr in combinations_with_replacement(range(13),5):
            c=tuple(Counter(rr).values())
            if max(c)<=4:counts_set.add(c)
        for counts in counts_set:
            ends,templates=o.templates(counts)
            expected={tuple((i,s) for i,ss in enumerate(choice) for s in ss)
                for choice in product(*(combinations(range(4),c) for c in counts))}
            observed=[]
            for rep,perms in templates:
                observed.extend(tuple(sorted((r,p[s]) for r,s in rep)) for p in perms)
            self.assertEqual(len(observed),len(set(observed)))
            self.assertEqual(set(observed),expected)
            self.assertEqual(ends[-1],prod(comb(4,c) for c in counts))
    def test_random_physical_index_bijection(self):
        rr=random.Random(43);seen=set()
        for i in [0,o.TOTAL-1]+rr.sample(range(1,o.TOTAL-1),5000):
            b=o.board_at(i)
            self.assertEqual(tuple(sorted(set(b))),b);self.assertEqual(len(b),5)
            self.assertNotIn(b,seen);seen.add(b)
    def test_arbitrary_suit_weights_match_dense(self):
        h,p,g=sparse();k=Prepared(h,p,g,-50,100)
        self.assertFalse(o.invariant(k))
        stream=o.RankStream(rank7,lambda:True)
        start=100000
        # Cross orbit boundary, preserve asymmetric hole weights, ties/blockers.
        for i in range(start,start+29):
            hs,rs,count=stream.block(i,start+29-i)
            self.assertEqual(count,1)
            expected=rank_mass_ev(*direct(o.board_at(i)),h,p,g,-50,100)
            self.assertEqual(k.evaluate(hs,rs),expected)
        self.assertLess(stream.native_rank_calls,29*o.HANDS)
    def test_symmetric_weights_collapse_exact_partial_orbit(self):
        h={tuple(sorted((48+a,48+b))):F(2,7) for a,b in combinations(range(4),2)}
        p={tuple(sorted((40+a,44+b))):F(3,11) for a,b in product(range(4),repeat=2)}
        k=Prepared(h,p,{'AA':list(h)},-50,100)
        self.assertTrue(o.invariant(k))
        stream=o.RankStream(rank7,lambda:True)
        for i in (100000,100001,100002):
            hs,rs,n=stream.block(i,7,collapse=True)
            m,v=k.evaluate(hs,rs)
            ref=[k.evaluate(*direct(o.board_at(j))) for j in range(i,i+n)]
            self.assertEqual((m['AA']*n,v['AA']*n),(sum(x[0]['AA'] for x in ref),sum(x[1]['AA'] for x in ref)))
        self.assertEqual(stream.native_rank_calls,o.HANDS)
    def test_asymmetric_labels_or_opponent_refuse_collapse(self):
        h={tuple(sorted((48+a,48+b))):F(2,7) for a,b in combinations(range(4),2)}
        p={(40,44):F(3,11)}
        self.assertFalse(o.invariant(Prepared(h,p,{'AA':list(h)},-50,100)))
        self.assertFalse(o.invariant(Prepared(h,{}, {'A':[(48,49)],'B':[x for x in h if x!=(48,49)]},-50,100)))
    def test_bounds_and_witness(self):
        for i in (-1,o.TOTAL,True):
            with self.assertRaises(ValueError):o.board_at(i)
        stream=o.RankStream(rank7,lambda:False)
        with self.assertRaises(ValueError):stream.block(0,1)
        self.assertEqual(stream.native_rank_calls,0)
        with self.assertRaises(ValueError):o.RankStream(rank7,lambda:True).block(0,0)
    def test_interrupted_vector_not_cached(self):
        calls=0
        def guard():
            nonlocal calls
            calls+=1;return calls<12
        stream=o.RankStream(rank7,guard)
        with self.assertRaises(ValueError):stream.block(0,1)
        self.assertIsNone(stream.origin);self.assertEqual(stream.native_rank_calls,0)

if __name__=='__main__':unittest.main()
