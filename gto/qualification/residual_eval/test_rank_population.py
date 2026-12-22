"""Independent exhaustive old kernel comparison on synthetic private deals."""
import ctypes as C
import random
import subprocess
import tempfile
import unittest
from pathlib import Path
from . import rank_population as pop, pair_orbit_credit as pair

class Population(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='population-reference-')
        cls.addClassCleanup(cls.temp.cleanup)
        path=Path(cls.temp.name)/'reference.so'
        subprocess.run(['c++','-O2','-std=c++20','-fno-fast-math','-ffp-contract=off','-shared','-fPIC',
                       str(pair.SOURCE),'-o',str(path)],check=True)
        cls.lib=C.CDLL(str(path));cls.lib.precision_exact.argtypes=[C.POINTER(C.c_int),C.POINTER(C.c_int),C.c_int,C.POINTER(C.c_uint64)]
        cls.lib.precision_exact.restype=C.c_int
        class Ref:
            def counts(self,private,board=()):
                out=(C.c_uint64*3)();h=(C.c_int*4)(*private);b=(C.c_int*3)(*board) if board else None
                if cls.lib.precision_exact(h,b,len(board),out)!=0:raise ValueError('reference')
                return tuple(out)
        cls.ref=Ref();cls.kernel=pop.Kernel(cls.ref)

    def test_rank_multiset_counts_match_exhaustive_physical_population(self):
        cases=[(48,49,50,51),(48,49,44,45),(0,4,8,12),(0,5,10,15),
               (48,44,49,45),(12,16,13,17),(0,1,2,4),(48,45,50,47)]
        rng=random.Random(2881);cases += [tuple(rng.sample(range(52),4)) for _ in range(8)]
        for cards in cases:
            with self.subTest(cards=cards):
                x=self.ref.counts(cards);self.assertEqual(self.kernel.counts(cards),x)
                self.assertEqual(sum(x),1712304)
                self.assertEqual(self.kernel.counts(cards[2:]+cards[:2]),x[::-1])
                self.assertEqual(self.kernel.counts(tuple(4*(c//4)+(c%4+1)%4 for c in cards)),x)

    def test_flop_reference_unchanged_and_bad_cards_rejected(self):
        h=(48,49,44,45);board=(0,5,10)
        self.assertEqual(self.kernel.counts(h,board),self.ref.counts(h,board))
        for c in ((1,1,2,3),(-1,2,3,4),(1,2,3,52),(1,2,3), (True,2,3,4)):
            with self.assertRaises(ValueError):self.kernel.counts(c)

    def test_mismatched_reference_fails_closed(self):
        class Bad:
            def counts(self,*args):return (0,1712304,0)
        with self.assertRaisesRegex(ValueError,'witness mismatch'):pop.Kernel(Bad())
