import os,unittest,itertools
from fractions import Fraction as F
from gto.qualification.rational_policy_envelope import enclose,normalize
class Rational(unittest.TestCase):
    def test_normalization_rejects_invalid(self):
        for row in ([0,0],[-1,2],[float('nan'),1],[]):
            with self.assertRaises(ValueError):normalize(row)
    def test_native_fraction_pure_strategy_oracle(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint
        _,native=load(os.environ['QUALIFICATION_BUILD']);deck=list(range(52))
        q=Joint(native,NativeGame([4,4]),[deck],[1.],action_scope='native',public_prefix=[1,1,1,1,1,1],public_board=[4,5,6,7,8])
        pi={k:([F(1,10),F(9,10)] if len(v)==2 else [F(1,len(v))]*len(v)) for k,v in q.actions.items()}
        def value(owner,strategy=None):
            def visit(k):
                n=q.nodes[k]
                if n['actor']<0:return F(int(n['utility_chips'][0,owner]),2)
                if strategy is not None and n['actor']==owner:return visit(n['children'][strategy[n['keys'][0]]])
                return sum((p*visit(c) for p,c in zip(pi[n['keys'][0]],n['children'])),F(0))
            return visit(0)
        for owner in (0,1):
            keys=[k for k in q.actions if q.owners[k]==owner]
            pure=[dict(zip(keys,a)) for a in itertools.product(*(range(len(q.actions[k])) for k in keys))]
            exact=max(value(owner,p) for p in pure);ev=value(owner);r=enclose(q,pi,owner)
            self.assertLessEqual(F(r['BR_interval'][0]),exact);self.assertGreaterEqual(F(r['BR_interval'][1]),exact)
            self.assertLessEqual(F(r['EV_interval'][0]),ev);self.assertGreaterEqual(F(r['EV_interval'][1]),ev)
            self.assertGreater(F(r['row_conversion_error']['max_TV']),0)
            self.assertNotIn('row_TV',r)
            self.assertIsNone(r['full_native_BR_upper'])
            gain=exact-ev
            self.assertLessEqual(F(r['gain_interval'][0]),gain);self.assertGreaterEqual(F(r['gain_interval'][1]),gain)

    def test_large_wire_zero_conversion_and_finite_gain_sum(self):
        from gto.qualification.residual_eval.rational_wire import text,parse
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint
        from gto.qualification.rational_policy_envelope import all_owners
        big=10**5000
        self.assertEqual(normalize([text(F(big+1,big)),text(F(1,big))])[0],F(big+1,big+2))
        _,native=load(os.environ['QUALIFICATION_BUILD']);d=list(range(52));d2=d[:4]+d[5:6]+d[4:5]+d[6:]
        q=Joint(native,NativeGame([4,4]),[d,d2],[.5,.5],action_scope='native')
        pi={k:[F(1,len(v))]*len(v) for k,v in q.actions.items()}
        r=all_owners(q,pi,desired_chance=[F(1,3),F(2,3)])
        self.assertGreater(parse(r['owners'][0]['chance_TV']),0)
        self.assertGreaterEqual(r['finite_unilateral_gain_sum_interval'][1],0)
        self.assertEqual(enclose(q,pi,0)['chance_TV'],'0')
        tiny={k:[F(1,big)]*len(v) for k,v in q.actions.items()}
        with self.assertRaises(ValueError):enclose(q,tiny,0)

    def test_target_provenance_order_change_and_single_row_read(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint
        from gto.qualification.rational_policy_envelope import all_owners
        _,native=load(os.environ['QUALIFICATION_BUILD']);q=Joint(native,NativeGame([4,4]),[list(range(52))],[1.],action_scope='native')
        pi={k:tuple(F(1,len(v)) for _ in v) for k,v in q.actions.items()}
        r=enclose(q,pi,0);reordered=dict(reversed(list(pi.items())))
        self.assertEqual(r['target_identity_sha256'],enclose(q,reordered,0)['target_identity_sha256'])
        changed=dict(pi);key=next(k for k,v in pi.items() if len(v)>1);changed[key]=[F(int(i==0)) for i in range(len(pi[key]))]
        self.assertNotEqual(r['target_identity_sha256'],enclose(q,changed,0)['target_identity_sha256'])
        class Once:
            def items(self):return iter(pi.items())
            def __getitem__(self,key):raise AssertionError('caller dictionary reread')
        self.assertEqual(r['target_identity_sha256'],enclose(q,Once(),0)['target_identity_sha256'])
        total=all_owners(q,pi)
        self.assertTrue(all(x['target_identity_sha256']==total['target_identity_sha256'] for x in total['owners']))
        self.assertIn('rational_policy_envelope.py',r['proof_source_SHA256'])
        self.assertNotIn('desired_rows',r);self.assertNotIn('decks',r)
