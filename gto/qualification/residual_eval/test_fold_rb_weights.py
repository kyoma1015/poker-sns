"""Exact conversion regression; no training, snapshots, or policy simulation."""
import math
import unittest
from fractions import Fraction as F
from gto.qualification.residual_eval.fold_rb_weights import checked_weights,WeightCache


class WeightTests(unittest.TestCase):
    def test_exact_ratio_and_order(self):
        for row in ((.1,.2,.7),(F(1,3),F(2,3),0),(0,1),(F(1,2),F(1,2))):
            weights,mass=checked_weights(row)
            exact=tuple(F(x) for x in row)
            self.assertEqual(tuple(F(w,mass) for w in weights),tuple(x/sum(exact) for x in exact))
            self.assertEqual(math.gcd(*weights),1)

    def test_cache_hit_and_eviction(self):
        c=WeightCache(1)
        a=c.weights((.25,.75))
        self.assertIs(a,c.weights((F(1,4),F(3,4))))
        c.weights((.5,.5))
        self.assertNotIn((.25,.75),c.rows)
        self.assertEqual(len(c.rows),1)

    def test_oversized_valid_row_bypasses_cache(self):
        c=WeightCache()
        x=F(1,2**300)
        self.assertEqual(c.weights((x,1-x)),((1,2**300-1),2**300))
        self.assertFalse(c.rows)

    def test_reject_invalid_and_oversized(self):
        c=WeightCache()
        for row in ((),(0,0),(-1,2),(.2,.3),(float('nan'),1),(F(1,2**16384),1)):
            with self.assertRaises((ValueError,OverflowError)):
                c.weights(row)
        self.assertFalse(c.rows)


if __name__=='__main__':unittest.main()
