"""New read-only native fixtures, not the original 52-unit cells or learning."""
import os,random,unittest,json
from fractions import Fraction as F
from gto.qualification import omitted_raise_audit as a

class Uniform:
    policy_digest='new-omitted-raise-independent-fixture'
    def row(self,o,average=False):return [F(1,len(o.actions))]*len(o.actions)

class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        _,cls.native=load(os.environ['QUALIFICATION_BUILD'])

    def test_same_tree_existing_pair_direct_and_independent_exact_oracle(self):
        from gto.native.training import NativeGame
        from gto.qualification import paired_native_br as p,direct_regret_br as d
        from gto.qualification.multiplayer_joint import Joint,path_br
        from gto.qualification.test_direct_regret_br import profile_oracle
        from gto.qualification.clairvoyant_deal_dp import deal_upper
        game=NativeGame([4,4]);policy=Uniform();deck=random.Random(9212026121201).sample(range(52),52)
        calls=[]
        r=a.conditional_deal(self.native,game,policy,deck,0,expected_digest=policy.policy_digest,support=[0,1],
            max_expansions=5000,max_edges=10000,max_seconds=10,verify_unchanged=lambda:calls.append(True))
        q=Joint(self.native,game,[deck],[1.],max_nodes=5000,max_seconds=10,action_scope='native')
        gain=deal_upper(q,0,{})-profile_oracle(q,0)
        oldp=p.envelope(self.native,game,policy,deck,0,max_expansions=5000,max_edges=10000)
        oldd=d.envelope(self.native,game,policy,deck,0,max_expansions=5000,max_edges=10000)
        self.assertEqual(r['paired_gain_upper'],float(oldp['gain_upper']))
        self.assertEqual(r['direct_gain_upper'],float(oldd['gain_upper']))
        self.assertEqual(r['combined_gain_upper'],float(gain));self.assertEqual(len(calls),2)
        self.assertEqual(len(r['rows']),len(q.nodes[0]['actions']))
        self.assertFalse(r['formal_pass']);self.assertIsNone(r['full_native_BR_upper'])

    def test_native_hu50_full_root_rows_zero_weight_actions_and_budgets(self):
        from gto.native.training import NativeGame
        class CallOnly(Uniform):
            def row(self,o,average=False):return [int(k==1) for k in o.actions]
        game=NativeGame([100,100]);p=CallOnly();deck=random.Random(9212026121202).sample(range(52),52)
        legal=a.prepare_state(self.native,game,deck,()).legal_actions();support=list(legal[:14])+[legal[-1]]
        r=a.conditional_deal(self.native,game,p,deck,0,expected_digest=p.policy_digest,support=support,
            max_expansions=3,max_edges=400,max_seconds=2,verify_unchanged=lambda:None)
        self.assertEqual(len(r['native_legal_actions']),99)
        self.assertEqual(len(r['rows']),99);self.assertEqual(len(r['support']),15);self.assertEqual(len(r['omitted_actions']),84)
        self.assertTrue(any(x['profile_probability']=='0' for x in r['omitted_priorities']))
        self.assertLessEqual(r['counts']['expanded'],3);self.assertLessEqual(r['counts']['edges'],400)
        self.assertGreaterEqual(r['root_omission_gap_interval'][1],0)
        self.assertTrue(all(x['root_omission_opportunity_upper'] is not None for x in r['omitted_priorities']))
        print('OMITTED_RAISE_QA='+json.dumps({k:r[k] for k in ('counts','root_omission_gap_interval','combined_gain_upper','cpu_seconds','wall_seconds')},sort_keys=True),flush=True)

    def test_information_constrained_finite_native_bridge_encloses_exact_gap(self):
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint,path_br
        from types import SimpleNamespace
        game=NativeGame([5,4]);deck=random.Random(9212026121203).sample(range(52),52)
        deck2=deck[:2]+deck[4:6]+deck[2:4]+deck[6:]
        q=Joint(self.native,game,[deck,deck2],[.25,.75],max_nodes=10000,max_seconds=10,action_scope='native')
        self.assertEqual(len(set(q.nodes[0]['keys'])),1)
        pi=q.policy();support=[0,1];omitted=[v for v in q.nodes[0]['actions'] if v not in support]
        r=a.finite_native(q,pi,0,support=support,priority_actions=omitted[:1])
        restricted_root=dict(q.nodes[0]);indices=[i for i,v in enumerate(restricted_root['actions']) if v in support]
        restricted_root['children']=[restricted_root['children'][i] for i in indices]
        restricted_root['actions']=tuple(support);nodes=list(q.nodes);nodes[0]=restricted_root
        z=SimpleNamespace(N=q.N,W=q.W,weights=q.weights,nodes=nodes)
        # BR does not use the owner's own root mixing probabilities.
        pol=dict(pi)
        for key in set(restricted_root['keys']):pol[key]=[1.,0.]
        truegap=path_br(q,pi,0)-path_br(z,pol,0)
        self.assertLessEqual(r['root_omission_gap_interval'][0],truegap)
        self.assertGreaterEqual(r['root_omission_gap_interval'][1],truegap)
        self.assertIn('omitted_raise',r['tagged_uncertainty']['component_BR_width_uppers'])
        self.assertIsNotNone(r['priority_error_BR']);self.assertFalse(r['formal_pass'])
        self.assertIsNone(r['all_chance_error_upper']);self.assertIsNone(r['full_native_NashConv_upper'])

    def test_caps_and_no_fake_zero_when_root_cannot_expand(self):
        from gto.native.training import NativeGame
        g=NativeGame([100,100]);p=Uniform();deck=list(range(52))
        r=a.conditional_deal(self.native,g,p,deck,0,expected_digest=p.policy_digest,support=[0,1],
            max_expansions=1,max_edges=1,max_seconds=1,verify_unchanged=lambda:None)
        self.assertFalse(r['root_expanded']);self.assertIsNone(r['root_omission_gap_interval']);self.assertEqual(r['rows'],[])
        with self.assertRaises(ValueError):a.conditional_deal(self.native,g,p,deck,0,expected_digest='wrong',support=[0,1],verify_unchanged=lambda:None)
        with self.assertRaises(ValueError):a.conditional_deal(self.native,g,p,deck,0,expected_digest=p.policy_digest,support=[1],verify_unchanged=lambda:None)
        with self.assertRaises(ValueError):a.conditional_deal(self.native,g,p,deck,1,expected_digest=p.policy_digest,support=[0,1],verify_unchanged=lambda:None)

if __name__=='__main__':unittest.main()
