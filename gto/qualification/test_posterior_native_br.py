import os,unittest
from fractions import Fraction as F
from gto.qualification.build import load
from gto.native.training import NativeGame
from gto.qualification.public_policy_posterior import build
from gto.qualification.posterior_native_br import evaluate
from gto.qualification.residual_eval.posterior_math import public_events
from gto.qualification.test_public_policy_posterior import Provider

class NativePosteriorBR(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def model(self,p=None):
        p=p or Provider();g=NativeGame([4,4]);board=(8,21,30,39,40);prefix=(1,)*6
        events,_,_=public_events(self.native,g,prefix,board)
        post=build(self.native,g,p,events,policy_digest=p.policy_digest,verify=lambda:True,pairs=((48,49),(44,45),(0,1)))
        return g,p,post,board,prefix
    def bound(self,model,**kw):
        g,p,post,board,prefix=model
        args=dict(hero=0,own=[(48,49)],public_prefix=prefix,public_board=board,expected_digest=p.policy_digest,verify=lambda:True,max_nodes=200,seconds=5);args.update(kw)
        return evaluate(self.native,g,p,post,**args)
    def test_full_posterior_law_to_actual_provider_and_native_rational_bound(self):
        r=self.bound(self.model())
        self.assertEqual(r['status'],'COMPLETE_CONDITIONAL_NATIVE_BOUND');self.assertEqual(r['worlds'],2)
        hero=r['owners'][0];self.assertLessEqual(hero['BR_interval'][0],2);self.assertGreaterEqual(hero['BR_interval'][1],2)
        self.assertLessEqual(hero['EV_interval'][0],1);self.assertGreaterEqual(hero['EV_interval'][1],1)
        self.assertIsNone(r['full_native_BR_upper']);self.assertFalse(r['formal_pass'])
        self.assertNotIn('decks',str(r));self.assertNotIn('row_TV',str(r))
    def test_limits_and_false_witness_never_become_partial_br(self):
        model=self.model()
        for kwargs,status in (({'max_worlds':1},'PRIVATE_CHANCE_LAW_LIMIT'),({'max_nodes':1},'NATIVE_TREE_LIMIT')):
            r=self.bound(model,**kwargs);self.assertEqual(r['status'],status);self.assertIsNone(r['owners'])
        with self.assertRaises(ValueError):self.bound(model,verify=lambda:False)
        self.assertEqual(self.bound(model,own=[])['status'],'ZERO_ACTUAL_REACH')
    def test_positive_world_below_float_range_is_not_dropped(self):
        class Tiny(Provider):
            policy_digest='tiny-positive-posterior-fixture'
            def row(self,o,average=False):
                if o.round==0 and o.actor==1:
                    p=F(1,10**5000) if 44 in o.own else F(1)
                    return [p if a==1 else 1-p if a==max(o.actions) else F(0) for a in o.actions]
                return [F(int(a==1)) for a in o.actions]
        r=self.bound(self.model(Tiny()))
        self.assertEqual(r['worlds'],2);self.assertEqual(r['status'],'COMPLETE_CONDITIONAL_NATIVE_BOUND')
        from gto.qualification.residual_eval.rational_wire import parse
        self.assertGreater(parse(r['owners'][0]['chance_TV']),0)

    def test_actual_three_player_posterior_all_owner_br_matches_exact_recursive_oracle(self):
        from gto.qualification.residual_eval.posterior_math import evaluate as math_eval
        from gto.qualification.residual_eval.test_posterior_math import plan
        class Three:
            policy_digest='native-three-conditional-fixed-fixture'
            def row(self,o,average=False):
                v=int(tuple(o.own)==(4*o.actor,4*o.actor+1)) if o.round==0 else 1
                other=0 if 0 in o.actions else max(o.actions)
                return [F(v) if a==1 else F(1-v) if a==other else F(0) for a in o.actions]
        p=Three();g=NativeGame([4]*3);v=plan('both',labels=('22',));v['public_prefix']=[1]*9;v['public_board']=[20,25,30,35,40]
        r=math_eval(self.native,g,p,v,expected_digest=p.policy_digest,verify_unchanged=lambda:True)
        br=r['rows']['22']['BR'];self.assertEqual(br['status'],'COMPLETE_CONDITIONAL_NATIVE_BOUND');self.assertEqual(br['worlds'],1);self.assertEqual(len(br['owners']),3)
        # Complete information single-world native tree: exact rational recursion
        # is independent of interval propagation and its floating corrections.
        from gto.qualification.multiplayer_joint import Joint
        from gto.qualification.public_response import Observation
        import json
        board=v['public_board'];holes=[0,1,4,5,8,9];deck=holes+board+[c for c in range(52) if c not in holes+board]
        q=Joint(self.native,g,[deck],[1.],action_scope='native',public_prefix=v['public_prefix'],public_board=board,max_nodes=10000,max_seconds=10)
        for owner in range(3):
            def value(k):
                n=q.nodes[k]
                if n['actor']<0:return F(int(n['utility_chips'][0][owner]),q.identity['config']['rules']['bb'])
                values=[value(c) for c in n['children']]
                if n['actor']==owner:return max(values)
                row=json.loads(n['keys'][0])
                for field in ('own','board','remaining','street','live','dead','folded','actions'):row[field]=tuple(row[field])
                row['history']=tuple(tuple(h) for h in row['history'])
                weights=p.row(Observation(**row),True)
                return sum((w*x for w,x in zip(weights,values)),F(0))
            exact=value(0);lo,hi=map(F,br['owners'][owner]['BR_interval']);self.assertLessEqual(lo,exact);self.assertGreaterEqual(hi,exact)
        self.assertIsNone(r['full_native_NashConv_upper']);self.assertFalse(r['formal_pass'])
