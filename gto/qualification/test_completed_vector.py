import os,tempfile,unittest
from types import SimpleNamespace
import numpy as np
from gto.abstract import model
from gto.qualification import completed_vector as cv,active_chance as ac,stream_chance as sc,stream_sampling as ss,public_chance_solver as pcs,cf_refine as cf,aligned_policy,nut_completion,stream_measure


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class CompletedVector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        cls.rules,cls.native=load(os.environ['QUALIFICATION_BUILD'])
        cls.tmp=tempfile.TemporaryDirectory();lib=ac.build(cls.tmp.name)
        nodes=sc.expanded_tree(cls.rules,[0,1,102],(23,))
        cls.q=ss.Game(lib,nodes,[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum='test')])
        fallback=SimpleNamespace(native=cls.native,rules=cls.rules,policy_digest='test-only',row=lambda o,a=False:[1/len(o.actions)]*len(o.actions))
        parent_policy=SimpleNamespace(native=cls.native,rules=cls.rules,policy_digest='test-parent',fallback=SimpleNamespace(base=fallback),row=fallback.row)
        cls.parent=SimpleNamespace(p=parent_policy,values=lambda k,key:np.ones(len(nodes[k]['children']))/len(nodes[k]['children']))
        cls.p=nut_completion.Policy(aligned_policy.Policy(cf.Policy(cls.q,cls.parent,dict(test_only=True))),NativeGame([100,100]),native=cls.native)

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def test_served_rows_and_zero_sum_private_integration(self):
        rows=cv.Rows(self.q,self.p,self.rules)
        audit=rows.audit(stride=107)
        self.assertEqual(audit['outside_support_mass'],0)
        self.assertLess(audit['max_probability_error'],1e-12)
        self.assertGreater(audit['changed_rows'],0)
        raw=stream_measure.measure(self.q,True)
        completed=stream_measure.measure(self.q,True,probabilities=rows)
        self.assertTrue(np.isfinite(completed['NashConv_bb']))
        self.assertNotAlmostEqual(raw['EV_bb'],completed['EV_bb'],places=8)
        self.assertIsNone(completed['full_native_BR_upper'])

    def test_invalid_projected_rows_are_rejected(self):
        with self.assertRaisesRegex(ValueError,'normalized causal'):
            stream_measure.measure(self.q,True,probabilities=lambda k,p:p*.5)

    def test_public_observation_never_exposes_future_cards(self):
        for k,n in enumerate(self.q.nodes):
            if n['actor']<0:continue
            o=cv.observation(self.q.nodes,k,self.rules,[48,49],[0,5,10,15,20])
            self.assertEqual(len(o.board),(0,3,4,5)[n['round']])
            self.assertEqual(o.own,(48,49))

    def test_numpy_int32_cards_are_converted_before_python_bitmask(self):
        # NumPy2 strict scalar promotion rejects large Python mask & np.int32.
        # Test this ABI boundary even on a host with an older NumPy version.
        original=self.p.minimum_equity;seen=[]
        def checked(own,board):
            self.assertTrue(all(type(card) is int for card in own))
            seen.append(max(own));return original(own,board)
        self.p.minimum_equity=checked
        try:
            rows=cv.Rows(self.q,self.p,self.rules);pi=self.q.policy()
            for k,n in enumerate(self.q.nodes):
                if n['actor']>=0:
                    rows(k,pi[self.q.active[:,k,:,None]+np.arange(len(n['children']))])
            self.assertGreater(max(seen),31)
        finally:self.p.minimum_equity=original

    def test_conditional_action_EV_reconstructs_root_and_zero_own_reach(self):
        q=self.q
        targets=[k for k,n in enumerate(q.nodes) if k and n['actor']==0 and n['round']==0]
        self.assertTrue(targets)
        value=stream_measure.measure(q,True,action_nodes=[0])
        root=value['conditional_action_EV']['0'];ev=np.asarray(root['action_EV_bb']);mass=np.asarray(root['history_joint_mass'])
        np.testing.assert_allclose(ev[:,root['native_actions'].index(0)],-.5,atol=1e-12)
        self.assertAlmostEqual(mass.sum(),1.,places=12)
        self.assertAlmostEqual(float((mass[:,None]*ev).sum()/len(root['native_actions'])),value['EV_bb'],places=11)
        def forced(k,p):
            if k:return p
            out=np.zeros_like(p);out[:,:,0]=1.;return out
        blocked=stream_measure.measure(q,True,probabilities=forced,action_nodes=[targets[0]])['conditional_action_EV'][str(targets[0])]
        self.assertTrue(all(v==0 for v in blocked['history_joint_mass']))
        self.assertTrue(all(v is None for row in blocked['action_EV_bb'] for v in row))
        self.assertTrue(all(s=='ZERO_REACH_FINITE_LAW_TARGET_UNKNOWN' for s in blocked['status']))

    def test_EV_only_joint_components_match_dense_all_private_pair_oracle(self):
        q=self.q;block=q.blocks[0];H=len(block['holes']);pi=q.policy()
        target=next(k for k,n in enumerate(q.nodes) if k and n['actor']==0 and n['round']==0)
        def probabilities(k,p):
            if k:return p
            # Causal private-only nonuniform root behavior makes own reach
            # essential. Never use the opponent's actual private hand.
            out=p.copy();weight=(block['holes'][:,0]%7+1)/10
            out[0,:,0]=weight;out[0,:,1:]=(1-weight[:,None])/(p.shape[2]-1)
            return out
        full=stream_measure.measure(q,True,probabilities=probabilities,action_nodes=[0,target],conditional_components=True)
        ev=stream_measure.measure(q,True,probabilities=probabilities,action_nodes=[0,target],best_response=False,conditional_components=True)
        self.assertAlmostEqual(full['EV_bb'],ev['EV_bb'],places=12)
        self.assertIsNone(ev['BR_SB_bb']);self.assertIsNone(ev['NashConv_bb'])
        self.assertFalse(ev['best_response_evaluated'])
        h=block['holes'];r=block['ranks'];valid=~(h[:,None,:,None]==h[None,:,None,:]).any(axis=(2,3))
        equity=(r[:,None]>r[None,:])+.5*(r[:,None]==r[None,:]);oracle={}
        def dense(k,own,opp):
            n=q.nodes[k]
            if n['actor']<0:return n.get('c0',0)+n.get('c1',0)*equity
            count=len(n['children']);probs=pi[q.active[:,k,:,None]+np.arange(count)]
            p=probabilities(k,probs)[0]
            vals=[dense(c,own*p[:,a] if n['actor']==0 else own,opp*p[:,a] if n['actor']==1 else opp) for a,c in enumerate(n['children'])]
            if k in (0,target):
                joint=valid*own[:,None]*opp[None,:]/1070190.
                ids=np.array([model.CLASSES.index(model.hand_class([model.card_name(int(c)) for c in hand])) for hand in h])
                den=np.bincount(ids,weights=joint.sum(axis=1),minlength=169)
                nums=np.stack([np.bincount(ids,weights=(joint*v).sum(axis=1),minlength=169) for v in vals],axis=1)
                oracle[str(k)]=(den,nums)
            return sum(p[:,a,None]*v if n['actor']==0 else p[None,:,a]*v for a,v in enumerate(vals))
        value=dense(0,np.ones(H),np.ones(H))
        self.assertAlmostEqual(float((valid*value).sum()/1070190),ev['EV_bb'],places=11)
        for k,(den,num) in oracle.items():
            got=ev['conditional_action_EV'][k]
            np.testing.assert_allclose(got['history_joint_mass'],den,atol=1e-13)
            np.testing.assert_allclose(got['joint_action_value_bb'],num,atol=1e-12)

    def test_full52_rational_preflop_reach_integrates_compatible_private_hands(self):
        from fractions import Fraction as F
        from gto.qualification.conditional_ev import preflop_masses
        def row(o,average=True):
            p=[0.]*len(o.actions);p[o.actions.index(0)]=.25;p[o.actions.index(1)]=.25
            p[o.actions.index(8 if 8 in o.actions else 23)]=.5
            return p
        provider=SimpleNamespace(policy_digest='uniform-test',row=row)
        masses=preflop_masses(provider,self.rules,{'0':[],'open':[8],'3bet':[8,23]})
        self.assertEqual(masses['private_pairs'],1624350)
        for name,reach in [('0',F(1)),('open',F(1,2)),('3bet',F(1,4))]:
            r=masses['records'][name]
            for h,m in zip(r['classes'],r['vector_joint_mass_rational']):
                combos=6 if len(h)==2 else 4 if h.endswith('s') else 12
                self.assertEqual(F(m),F(combos,1326)*reach)
            self.assertEqual(r['vector_joint_mass_rational'],r['served53_joint_mass_rational'])
        self.assertFalse(masses['public_future_cards_used'])
