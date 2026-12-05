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
