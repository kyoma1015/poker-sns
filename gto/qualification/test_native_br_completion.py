from fractions import Fraction as F
import math,unittest,os
from gto.qualification.native_br_completion import prefix_mass,complete_interval,evaluate

class PrefixCompletion(unittest.TestCase):
    def test_exact_effective_prefix_probability(self):
        a=list(range(52)); b=a.copy(); b[0],b[1]=b[1],b[0]
        self.assertEqual(prefix_mass([a,b],9),F(2,math.prod(range(30,53))))
        c=a.copy();c[-1],c[-2]=c[-2],c[-1]
        with self.assertRaisesRegex(ValueError,'duplicate effective'):prefix_mass([a,c],9)
    def test_nonzero_missing_mass_kept(self):
        lo,hi=complete_interval(F(1,4),[1.,2.],(F(-4),F(8)))
        self.assertLessEqual(lo,-2.75);self.assertGreaterEqual(hi,6.5)
        self.assertEqual(complete_interval(F(1),[1.,2.],(F(-4),F(8))),[1.,2.])
    def test_exact_nonbinary_physical_envelope(self):
        lo,hi=complete_interval(F(0),[0.,0.],(F(-1,3),F(2,3)))
        self.assertLessEqual(F.from_float(lo),F(-1,3));self.assertGreaterEqual(F.from_float(hi),F(2,3))
        with self.assertRaises(ValueError):complete_interval(.5,[0.,1.],(F(-1),F(1)))
        with self.assertRaises(ValueError):complete_interval(F(1,2),[2.,3.],(F(-1),F(1)))

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NativePrefixCompletion(unittest.TestCase):
    def test_complete_action_finite_bound_with_uncovered_mass(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        a=list(range(52));b=a.copy();b[0],b[2]=b[2],b[0]
        r=evaluate(native,NativeGame([4,4]),[a,b],lambda q:q.policy(),0,max_nodes=5000,max_seconds=20)
        self.assertEqual(r['covered_prefixes'],2)
        self.assertEqual(F(*r['prefix_probability'])+F(*r['missing_probability']),1)
        self.assertLessEqual(r['conditional_full_game_BR_interval'][0],r['covered']['BR_interval'][0])
        self.assertGreaterEqual(r['conditional_full_game_BR_interval'][1],r['covered']['BR_interval'][1])
        self.assertIsNone(r['full_native_BR_upper']);self.assertFalse(r['formal_pass'])
