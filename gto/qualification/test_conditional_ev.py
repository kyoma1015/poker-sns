import copy,math,unittest
from fractions import Fraction
import numpy as np
from gto.abstract import model
from gto.qualification.conditional_ev import Accumulator


def report(mass,value,digest='frozen-test'):
    bound=np.array([6 if len(s)==2 else 4 if s.endswith('s') else 12 for s in model.CLASSES])/1081.
    den=bound*mass;num=den[:,None]*np.broadcast_to(np.asarray(value),(169,2))
    return dict(policy_digest=digest,conditional_action_EV={'0':dict(owner=0,classes=list(model.CLASSES),native_actions=[0,1],history_joint_mass=den.tolist(),joint_action_value_bb=num.tolist())})


class ConditionalEV(unittest.TestCase):
    def test_uniform52_board_first_private_first_factorization_exact(self):
        # Native deals holes first. Public-vector integration deals a uniform
        # board first, then unordered compatible holes. Same complete joint law.
        a=Fraction(1,math.perm(52,5)*math.comb(47,2)*math.comb(45,2))
        b=Fraction(1,math.comb(52,2)*math.comb(50,2)*math.perm(48,5))
        self.assertEqual(a,b)
        self.assertEqual(math.comb(47,2),1081)
        self.assertEqual(math.comb(47,2)*math.comb(45,2),1070190)

    def test_ratio_of_joint_moments_not_mean_of_board_conditionals(self):
        a=Accumulator('frozen-test');a.update(report(.9,[.5,.5]),batch_id=1);a.update(report(.1,[10.,10.]),batch_id=2)
        r=a.report()['records']['0'];self.assertAlmostEqual(r['action_EV_bb'][0][0],1.45)
        self.assertNotAlmostEqual(r['action_EV_bb'][0][0],5.25)
        self.assertFalse(a.law_proved)

    def test_zero_mass_is_unknown_and_never_invented_EV(self):
        a=Accumulator('frozen-test');a.update(report(0.,[0.,0.]),batch_id=1)
        r=a.report()['records']['0'];self.assertTrue(all(v is None for row in r['action_EV_bb'] for v in row))
        self.assertTrue(all(not v for v in r['positive_denominator_proved']))
        self.assertEqual(r['statistical_interval_bb'][0],[[-50.,50.],[-50.,50.]])

    def test_complete_batch_validation_and_identity_before_update(self):
        a=Accumulator('frozen-test');a.update(report(.5,[1.,2.]),batch_id=1)
        for bad in (report(.5,[1.,2.],digest='changed'),report(1.1,[1.,2.]),report(.5,[51.,2.])):
            with self.assertRaises(ValueError):a.update(bad,batch_id=2)
            self.assertEqual(a.n,1)
        with self.assertRaises(ValueError):a.update(report(.5,[1.,2.]),batch_id=1)
        bad=report(.5,[1.,2.]);bad['conditional_action_EV']['0']['native_actions']=[1,0]
        with self.assertRaises(ValueError):a.update(bad,batch_id=2)
        self.assertEqual(a.n,1)
        a.report()
        with self.assertRaisesRegex(ValueError,'looks exhausted'):a.report()

    def test_independent_batch_count_and_family_intervals(self):
        a=Accumulator('frozen-test',family=.99,max_looks=2,law_proved=True)
        for n in range(2000):a.update(report(1.,[-.5,2.]),batch_id=n)
        r=a.report();v=r['records']['0'];self.assertEqual(r['independent_batches'],2000)
        self.assertTrue(all(v['positive_denominator_proved']))
        for actual,interval in zip((-.5,2.),v['statistical_interval_bb'][0]):self.assertLessEqual(interval[0],actual);self.assertGreaterEqual(interval[1],actual)
        self.assertEqual(r['formal_precision_cells'],0);self.assertIsNone(r['full_native_BR_upper'])
        self.assertIsNone(r['floating_arithmetic_error_upper'])

    def test_known_full_private_mass_removes_denominator_sampling_noise(self):
        from fractions import Fraction as F
        a=Accumulator('frozen-test');b=Accumulator('frozen-test',known_masses=dict(policy_digest='frozen-test',records={'0':dict(owner=0,classes=list(model.CLASSES),native_prefix=None,legal_native_actions=[0,1],vector_joint_mass_rational=[str(F(6 if len(s)==2 else 4 if s.endswith('s') else 12,1081)) for s in model.CLASSES])}))
        for n in range(100):
            r=report(1.,[-.5,2.]);a.update(r,batch_id=n);b.update(r,batch_id=n)
        raw=a.report()['records']['0'];known=b.report()['records']['0']
        self.assertTrue(known['positive_denominator_proved'][0])
        self.assertLess(known['statistical_interval_bb'][0][1][1]-known['statistical_interval_bb'][0][1][0],raw['statistical_interval_bb'][0][1][1]-raw['statistical_interval_bb'][0][1][0])

    def test_existing13_stratum_sampler_against_combinatorial_oracle(self):
        from gto.qualification.conditional_law import verify
        p=verify(13)
        self.assertEqual(p['strata'],13);self.assertEqual(p['flops_enumerated'],22100)
        self.assertTrue(p['ideal_systematic_marginals_exact'])
        self.assertLess(p['float_cdf_grid53_marginal_TV_upper_float'],2e-14)
        self.assertFalse(p['PRNG_security_or_independence_proved'])
        self.assertEqual(p['formal_precision_cells'],0)
