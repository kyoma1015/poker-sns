import itertools,unittest
from fractions import Fraction as F
from gto.qualification.chance_allocation import allocate,diagnostic
from gto.qualification.stream_chance import strata


class Allocation(unittest.TestCase):
    def test_exact_optimum_against_all_small_integer_designs(self):
        for weights in ([.1,.2,.7],[.25,.25,.5]):
            w=list(map(F.from_float,weights))
            for total in range(3,12):
                actual=allocate(weights,total)
                score=sum(x*x/n for x,n in zip(w,actual))
                oracle=min(sum(x*x/n for x,n in zip(w,ns)) for ns in itertools.product(range(1,total),repeat=3) if sum(ns)==total)
                self.assertEqual(score,oracle)
    def test_smaller_radius_is_not_native_or_arithmetic_proof(self):
        w=list(strata().values());baseline=diagnostic(w,13);next_design=diagnostic(w,52)
        self.assertLess(next_design['prospective_statistical_radius'],baseline['prospective_statistical_radius'])
        self.assertEqual(sum(next_design['counts']),52)
        self.assertEqual(next_design['sampled_boards'],0)
        self.assertIsNone(next_design['full_native_BR_upper'])
        with self.assertRaises(ValueError):allocate(w,12)
