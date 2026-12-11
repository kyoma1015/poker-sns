import os,unittest
import numpy as np
from gto.qualification.multiplayer_joint import Joint,path_br,observation,scoped_actions
from gto.qualification import native_frontier_intervals as nf
from gto.qualification.interval_br import enclose


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NativeFrontier(unittest.TestCase):
    def test_all_legal_streets_short_allin_and_reach_composition(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        first=list(range(52));second=first[2:4]+first[:2]+first[4:]
        q=Joint(native,NativeGame([5,4]),[first,second],[.25,.75],action_scope='native',max_nodes=10000)
        rounds=set();short=False
        import json
        for key,actions in q.actions.items():
            d=json.loads(key);rounds.add(d['round']);short|=d['round']==0 and len(actions)>=4
            self.assertEqual(tuple(d['actions']),actions)
        self.assertEqual(rounds,{0,1,2,3});self.assertTrue(short)
        pi=q.policy()
        for owner in (0,1):
            exact=path_br(q,pi,owner)
            frontier=nf.bound(q,pi,owner,q.nodes[0]['children'])
            self.assertLessEqual(frontier['BR_interval'][0],exact)
            self.assertGreaterEqual(frontier['BR_interval'][1],exact)
            closed=nf.bound(q,pi,owner,[])
            np.testing.assert_allclose(closed['BR_interval'],[exact,exact],atol=1e-12)
            self.assertIsNone(closed['full_native_BR_upper'])
            self.assertIsNone(closed['all_chance_error_upper'])
        for _ in range(32):q.step()
        self.assertLess(sum(q.br(q.policy(),p) for p in (0,1)),sum(q.br(pi,p) for p in (0,1)))

    def test_restricted_action_game_cannot_claim_complete_frontier(self):
        from types import SimpleNamespace
        with self.assertRaisesRegex(ValueError,'all native'):
            nf.envelopes(SimpleNamespace(action_scope='preflop'),0,[])

    def test_nonbinary_chip_division_is_outward_even_without_cuts(self):
        from types import SimpleNamespace
        from fractions import Fraction
        q=SimpleNamespace(action_scope='native',N=2,W=1,weights=[1.],identity={'config':{'rules':{'bb':6}}},
            nodes=[dict(actor=-1,children=[],utility=np.array([[1/6,-1/6]]),utility_chips=np.array([[1,-1]]))])
        for owner in (0,1):
            result=nf.bound(q,{},owner,[])
            exact=Fraction(1 if owner==0 else -1,6)
            self.assertLessEqual(Fraction.from_float(result['BR_interval'][0]),exact)
            self.assertGreaterEqual(Fraction.from_float(result['BR_interval'][1]),exact)

    def test_three_owner_full_action_regret_average_matches_path_oracle(self):
        from gto.qualification.build import load
        from gto.qualification.multiplayer_joint import path_oracle
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        deck=list(range(52))
        q=Joint(native,NativeGame([5,4,3]),[deck],[1.],action_scope='native',max_nodes=10000)
        expected=path_oracle(q,q.policy(False))
        q.step()
        for key in q.R:
            np.testing.assert_allclose(q.R[key],np.maximum(0,expected['grad'][key]),atol=1e-12)
            np.testing.assert_allclose(q.A[key],expected['avg'][key],atol=1e-12)

    def test_native_error_BR_closes_hidden_reach_without_summing_all_cuts(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        a=list(range(52));b=a[2:4]+a[:2]+a[4:]
        q=Joint(native,NativeGame([5,4]),[a,b],[.25,.75],action_scope='native',max_nodes=10000)
        cuts=q.nodes[0]['children'];pi=q.policy()
        env=nf.envelopes(q,0,cuts)
        parts={f'cut-{k}':{j:(env[j][:,1]-env[j][:,0]).tolist() if j==k else [0.]*q.W for j in cuts} for k in cuts}
        result=nf.uncertainty(q,pi,0,env,parts,priority_cuts=cuts)
        interval=nf.bound(q,pi,0,cuts,quantify_uncertainty=True)
        self.assertAlmostEqual(interval['uniform_frontier_uncertainty']['frontier_BR_width_upper'],2.)
        exact=path_br(q,pi,0)
        self.assertLessEqual(interval['BR_interval'][0],exact)
        self.assertGreaterEqual(interval['BR_interval'][1],exact)
        self.assertLessEqual(interval['BR_interval'][1]-interval['BR_interval'][0],result['frontier_BR_width_upper'])
        self.assertAlmostEqual(result['frontier_BR_width_upper'],2.)
        self.assertAlmostEqual(result['sum_component_BR_width_uppers'],4.)
        self.assertEqual(set(result['cut_resolution_decrease_intervals']),set(map(str,cuts)))
        self.assertIsNone(result['full_native_BR_upper'])
