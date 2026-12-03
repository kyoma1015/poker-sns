import os, unittest
import numpy as np
from gto.qualification.interval_br import enclose, chance_completion


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'), 'native build required')
class IntervalOracle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.multiplayer_joint import Joint, expanded_decks
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _, native = load(os.environ['QUALIFICATION_BUILD'])
        cls.q = Joint(native, NativeGame([24,22,20]), expanded_decks(3), [.25]*4, max_nodes=5000, action_scope='preflop')

    def test_exact_bounds_equal_independent_path_and_vector_oracles(self):
        from gto.qualification.multiplayer_joint import path_br
        q=self.q
        for t in range(3):
            if t:q.step()
            pi=q.policy()
            for owner in range(3):
                r=enclose(q,pi,owner)
                self.assertAlmostEqual(r['BR_interval'][0],q.br(pi,owner),places=11)
                self.assertAlmostEqual(r['BR_interval'][1],path_br(q,pi,owner),places=11)
                self.assertIsNone(r['full_native_BR_upper'])

    def test_uniform_subtree_envelopes_shrink_to_exact_BR(self):
        q=self.q;pi=q.policy()
        def leaves(k,p):
            n=q.nodes[k]
            if n['actor']<0:return [n['utility'][:,p]]
            return [v for c in n['children'] for v in leaves(c,p)]
        for p in range(3):
            frontier={}
            for c in q.nodes[0]['children']:
                a=np.array(leaves(c,p));frontier[c]=np.stack((a.min(axis=0),a.max(axis=0)),axis=1)
            r=enclose(q,pi,p,frontier);exact=q.br(pi,p)
            self.assertLessEqual(r['BR_interval'][0],exact+1e-10)
            self.assertGreaterEqual(r['BR_interval'][1],exact-1e-10)
            widths=[r['BR_interval'][1]-r['BR_interval'][0]]
            for k in list(frontier):
                frontier.pop(k)
                r=enclose(q,pi,p,frontier);widths.append(r['BR_interval'][1]-r['BR_interval'][0])
            self.assertTrue(all(b<=a+1e-10 for a,b in zip(widths,widths[1:])))
            self.assertAlmostEqual(widths[-1],0,places=11)


class Completion(unittest.TestCase):
    def test_BR_Jensen_McDiarmid_against_exact_sampling_distribution(self):
        import math
        from fractions import Fraction
        from gto.qualification.interval_br import chance_br_upper
        # Hidden fair bit; actions A=(3,-1),B=(0,0). True BR=1. Catalog BR
        # adapts to empirical chance and is max(0,4*k/n-1), not a sample mean.
        for n in range(1,13):
            expectation=sum(Fraction(math.comb(n,k),2**n)*max(0,Fraction(4*k,n)-1) for k in range(n+1))
            self.assertGreaterEqual(expectation,1)
            for delta in (.1,.25,.5):
                failure=Fraction(0)
                for k in range(n+1):
                    exact=max(0,Fraction(4*k,n)-1);upper=math.nextafter(float(exact),math.inf)
                    r=chance_br_upper(upper,[1/n]*n,4.,delta,numeric_error_upper=0.)
                    if r['restricted_action_target_BR_upper']<1:failure+=Fraction(math.comb(n,k),2**n)
                    self.assertIsNone(r['full_native_BR_upper'])
                self.assertLessEqual(float(failure),delta)
        r=chance_br_upper(1.,[.5,.5],100.,.0005)
        self.assertIsNone(r['restricted_action_target_BR_upper'])

    def test_chance_radius_requires_millions_not_a_small_catalog(self):
        from gto.qualification.interval_br import iid_board_requirement
        self.assertEqual(iid_board_requirement(100.,.05,.0005),15201805)
        with self.assertRaises(ValueError):iid_board_requirement(100.,0.,.001)

    def test_missing_chance_mass_cannot_be_certified_zero(self):
        lo,hi=chance_completion(.25,[1,2],[-4,8]);self.assertLessEqual(lo,-2.75);self.assertGreaterEqual(hi,6.5)
        with self.assertRaises(ValueError):chance_completion(1.1,[1,2],[0,1])

    def test_hidden_worlds_integrated_before_max_and_imperfect_recall_rejected(self):
        from types import SimpleNamespace
        q=SimpleNamespace(N=2,W=2,weights=[.5,.5],nodes=[dict(actor=0,keys=['I','I'],children=[1,2]),dict(actor=-1,utility=np.array([[1,-1],[-1,1]])),dict(actor=-1,utility=np.array([[-1,1],[1,-1]]))])
        r=enclose(q,{'I':np.array([.5,.5])},0)
        self.assertAlmostEqual(r['BR_interval'][1],0,places=14) # clairvoyant max would be1
        q.nodes[1]=dict(actor=0,keys=['I','I'],children=[2,3]);q.nodes.append(dict(actor=-1,utility=np.zeros((2,2))))
        with self.assertRaisesRegex(ValueError,'imperfect recall'):enclose(q,{'I':np.array([.5,.5])},0)
