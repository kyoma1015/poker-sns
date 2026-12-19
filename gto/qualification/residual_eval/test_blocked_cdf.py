"""Exact conditional collision fallback regression; no assets or native restore."""
import unittest
from bisect import bisect_right
from fractions import Fraction as F
from gto.qualification.residual_eval.blocked_cdf import FilteredCDF,CollisionFallback


class Source:
    items=((0,1),(2,3),(0,4),(5,6),(7,8))
    cdf=(1000,1002,2002,2005,2005)
    total=2005
    def draw(self,rng):return self.items[bisect_right(self.cdf,rng.randrange(self.total))]


class At:
    def __init__(self,i=0):self.i=i;self.calls=0
    def randrange(self,n):self.calls+=1;return min(self.i,n-1)


class CollisionTest(unittest.TestCase):
    def test_exact_conditional_integer_boundaries(self):
        c=FilteredCDF(Source(),(0,1),lambda:None)
        self.assertEqual(c.total,5)
        self.assertEqual([c.draw(At(i)) for i in range(5)],[(2,3)]*2+[(5,6)]*3)
        self.assertEqual(F(c.cdf[0],c.total),F(2,5))

    def test_high_collision_fallback_and_cache(self):
        s=Source();c=CollisionFallback();r=At()
        self.assertEqual(c.draw(s,(0,1),r,lambda:None),(2,3))
        self.assertEqual(r.calls,17)
        r=At(4)
        self.assertEqual(c.draw(s,(0,1),r,lambda:None),(5,6))
        self.assertEqual(r.calls,1)

    def test_guard_failure_no_result(self):
        class Stop:
            n=0
            def __call__(self):
                self.n+=1
                if self.n==4:raise TimeoutError('deadline')
        with self.assertRaises(TimeoutError):CollisionFallback().draw(Source(),(0,1),At(),Stop())

    def test_cache_identity_and_bound(self):
        c=CollisionFallback(max_entries=1,attempts=1)
        a,b=Source(),Source()
        c.draw(a,(0,1),At(),lambda:None)
        c.draw(b,(0,1),At(),lambda:None)
        self.assertEqual(len(c.rows),1)
        self.assertIs(next(iter(c.rows.values()))[0],b)

if __name__=='__main__':unittest.main()
