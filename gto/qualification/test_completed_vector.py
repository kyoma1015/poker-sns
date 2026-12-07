import os,tempfile,unittest
from types import SimpleNamespace
import numpy as np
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
