import unittest
from itertools import product
from .native_rank_order import order

class RankOrder(unittest.TestCase):
    def test_exact_native_lex_order_and_ties(self):
        vectors=[[1,14,9],[2,2],[1,14,9],[1,14,10],[1,14],[0,14,13,12]]
        holes=[(0,i+1) for i in range(len(vectors))]
        h,r=order(zip(vectors,holes));mapping=dict(zip(h,r));original=dict(zip(holes,map(tuple,vectors)))
        for a,b in product(holes,repeat=2):
            self.assertEqual((mapping[a]>mapping[b],mapping[a]==mapping[b]),(original[a]>original[b],original[a]==original[b]))
    def test_malformed_rank_refused(self):
        for rank in (1,[],[True],[1.0],[1,'2'],[0]*17,None):
            with self.assertRaises(ValueError):order([(rank,(0,1))])
    def test_empty_and_oversized_refused(self):
        for pairs in ([],[([1],(0,1))]*1082):
            with self.assertRaises(ValueError):order(pairs)
    def test_tuple_and_list_same_tie(self):
        self.assertEqual(order([([2,4],(0,2)),((2,4),(0,1))]),(((0,1),(0,2)),(0,0)))
