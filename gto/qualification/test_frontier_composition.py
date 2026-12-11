"""Independent tiny exact oracle for public-frontier composition constraints."""
import unittest
from fractions import Fraction
from types import SimpleNamespace
import numpy as np
from gto.qualification.interval_br import enclose

class FrontierComposition(unittest.TestCase):
    def test_hidden_chance_and_opponent_reach_before_infoset_max(self):
        # Owner sees only one shared infoset. Opponent public branch may reveal
        # information, but private world cannot be used to choose the action.
        q=SimpleNamespace(N=2,W=2,weights=[.25,.75],nodes=[
            dict(actor=1,keys=['O0','O1'],children=[1,2]),
            dict(actor=0,keys=['I','I'],children=[3,4]),
            dict(actor=-1,utility=np.array([[2.,-2.],[-1.,1.]])),
            dict(actor=-1,utility=np.array([[8.,-8.],[-2.,2.]])),
            dict(actor=-1,utility=np.array([[-4.,4.],[4.,-4.]]))])
        pi={'O0':np.array([.75,.25]),'O1':np.array([.25,.75]),'I':np.array([.5,.5])}
        # Independently enumerate two pure owner sequence plans with rational
        # weights. The prefix .375 reach changes the posterior from the prior.
        exact=max(Fraction(1,4)*(Fraction(3,4)*a+Fraction(1,4)*2)+
                  Fraction(3,4)*(Fraction(1,4)*b-Fraction(3,4)) for a,b in ((8,-2),(-4,4)))
        r=enclose(q,pi,0)
        self.assertLessEqual(r['BR_interval'][0],exact);self.assertGreaterEqual(r['BR_interval'][1],exact)
        # Uniform world-specific terminal intervals compose through the actual
        # opponent reach, not an unweighted sum of local best-response values.
        frontier={3:np.array([[7.,9.],[-3.,-1.]]),4:np.array([[-5.,-3.],[3.,5.]])}
        bound=enclose(q,pi,0,frontier)
        self.assertLessEqual(bound['BR_interval'][0],exact);self.assertGreaterEqual(bound['BR_interval'][1],exact)
        self.assertAlmostEqual(bound['BR_interval'][1]-r['BR_interval'][1],.375,places=12)
        # Maximizing separately in hidden worlds is a clairvoyant relaxation,
        # strictly different from this information-constrained exact BR.
        clairvoyant=Fraction(1,4)*(Fraction(3,4)*8+Fraction(1,4)*2)+Fraction(3,4)*(Fraction(1,4)*4-Fraction(3,4))
        self.assertGreater(clairvoyant,exact)

    def test_joint_error_BR_keeps_hidden_information_and_avoids_sum_of_cuts(self):
        from gto.qualification.native_frontier_intervals import uncertainty
        q=SimpleNamespace(N=2,W=2,weights=[.5,.5],nodes=[
            dict(actor=0,keys=['I','I'],children=[1,2]),
            dict(actor=-1,utility=np.zeros((2,2))),dict(actor=-1,utility=np.zeros((2,2)))])
        pi={'I':np.array([.5,.5])}
        frontier={1:np.array([[0.,10.],[0.,0.]]),2:np.array([[0.,0.],[0.,10.]])}
        parts={'first_cut':{1:[10.,0.],2:[0.,0.]},'second_cut':{1:[0.,0.],2:[0.,10.]}}
        r=uncertainty(q,pi,0,frontier,parts,priority_cuts=(1,2))
        # Independent enumeration of the two pure legal information-set plans.
        exact=max(sum(Fraction(1,2)*Fraction(int(frontier[1+a][w,1])) for w in range(2)) for a in (0,1))
        self.assertEqual(exact,Fraction(5))
        self.assertGreaterEqual(r['frontier_BR_width_upper'],exact)
        self.assertAlmostEqual(r['frontier_BR_width_upper'],5.)
        self.assertAlmostEqual(r['sum_component_BR_width_uppers'],10.)
        self.assertAlmostEqual(r['cut_resolution_decrease_intervals']['1'][1],0.,places=12)
        self.assertIsNone(r['full_native_BR_upper'])
        # Separate per-hidden-world maximization would incorrectly report10 as
        # the exact information-constrained objective (it is only a relaxation).
        self.assertLess(r['frontier_BR_width_upper'],10.)

    def test_opponent_reach_weights_uniform_error_before_infoset_max(self):
        from gto.qualification.native_frontier_intervals import uncertainty
        q=SimpleNamespace(N=2,W=2,weights=[.25,.75],nodes=[
            dict(actor=1,keys=['O0','O1'],children=[1,2]),
            dict(actor=0,keys=['I','I'],children=[3,4]),
            dict(actor=-1,utility=np.zeros((2,2))),
            dict(actor=-1,utility=np.zeros((2,2))),dict(actor=-1,utility=np.zeros((2,2)))])
        pi={'O0':np.array([.75,.25]),'O1':np.array([.25,.75]),'I':np.array([.5,.5])}
        frontier={3:np.array([[7.,9.],[-3.,-1.]]),4:np.array([[-5.,-3.],[3.,5.]])}
        r=uncertainty(q,pi,0,frontier)
        independent=(Fraction(1,4)*Fraction(3,4)+Fraction(3,4)*Fraction(1,4))*2
        self.assertEqual(independent,Fraction(3,4))
        self.assertAlmostEqual(r['frontier_BR_width_upper'],float(independent))
        self.assertAlmostEqual(r['frontier_EV_width_upper'],float(independent))

    def test_component_coverage_and_overlap_fail_closed(self):
        from gto.qualification.native_frontier_intervals import uncertainty
        q=SimpleNamespace(N=2,W=1,weights=[1.],nodes=[
            dict(actor=0,keys=['I'],children=[1]),dict(actor=-1,utility=np.zeros((1,2)))])
        pi={'I':np.array([1.])};frontier={1:np.array([[1.,np.nextafter(1.,np.inf)]])}
        with self.assertRaisesRegex(ValueError,'do not cover'):
            uncertainty(q,pi,0,frontier,{'missing':{1:[0.]}})
        with self.assertRaisesRegex(ValueError,'every frontier'):
            uncertainty(q,pi,0,frontier,{'missing':{}})
        with self.assertRaisesRegex(ValueError,'nonnegative'):
            uncertainty(q,pi,0,frontier,{'invalid':{1:[-1.]}})
        with self.assertRaisesRegex(ValueError,'overlapping'):
            uncertainty(q,pi,0,{0:np.array([[0.,1.]]),1:np.array([[0.,1.]])})

    def test_zero_mathematical_width_still_covers_outward_export_rounding(self):
        from gto.qualification.native_frontier_intervals import uncertainty
        q=SimpleNamespace(N=2,W=1,weights=[1.],nodes=[dict(actor=-1,utility=np.array([[100.,-100.]]))])
        frontier={0:np.array([[100.,100.]])}
        original=enclose(q,{},0,frontier)
        r=uncertainty(q,{},0,frontier)
        displayed_width=original['BR_interval'][1]-original['BR_interval'][0]
        self.assertGreater(displayed_width,0.)
        self.assertGreaterEqual(r['frontier_BR_width_upper'],displayed_width)
        self.assertEqual(r['interval_export_width_excess_upper']['BR'],displayed_width)
        self.assertLess(r['frontier_BR_width_upper'],1e-12)
