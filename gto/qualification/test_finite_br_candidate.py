import os
import unittest
from types import SimpleNamespace
import numpy as np
from gto.qualification.finite_br_candidate import enclose_streaming


class StreamingFinite(unittest.TestCase):
    def fixture(self):
        q=SimpleNamespace(N=3,W=2,weights=[.5,.5],nodes=[
            dict(actor=0,keys=['I','I'],children=[1,2]),
            dict(actor=1,keys=['J','K'],children=[3,4]),
            dict(actor=-1,utility=np.array([[0,0,0],[0,0,0]])),
            dict(actor=-1,utility=np.array([[4,-4,0],[-2,2,0]])),
            dict(actor=-1,utility=np.array([[-2,2,0],[4,-4,0]]))])
        pi={'I':[.5,.5],'J':[.75,.25],'K':[.25,.75]}
        return q,pi
    def test_exact_hidden_world_and_all_seat_values(self):
        q,pi=self.fixture()
        for owner,ev,br in [(0,1.25,2.5),(1,-1.25,1.),(2,0.,0.)]:
            r=enclose_streaming(q,pi,owner)
            self.assertLessEqual(r['EV_interval'][0],ev);self.assertGreaterEqual(r['EV_interval'][1],ev)
            self.assertLessEqual(r['BR_interval'][0],br);self.assertGreaterEqual(r['BR_interval'][1],br)
            self.assertAlmostEqual(r['BR_interval'][1],br,places=14)
            self.assertEqual(r['terminal_paths'],6);self.assertIsNone(r['full_native_BR_upper'])
            self.assertFalse(r['formal_pass'])
    def test_frontier_enclosure_and_missing_evidence(self):
        q,pi=self.fixture();exact=enclose_streaming(q,pi,0)
        r=enclose_streaming(q,pi,0,{1:np.array([[-2,4],[-2,4]])})
        self.assertLessEqual(r['BR_interval'][0],exact['BR_interval'][0]);self.assertGreaterEqual(r['BR_interval'][1],exact['BR_interval'][1])
        with self.assertRaisesRegex(ValueError,'unreachable/overlapping'):
            enclose_streaming(q,pi,0,{1:np.array([[-2,4],[-2,4]]),3:np.zeros((2,2))})
    def test_cycle_and_infoset_mismatch_rejected(self):
        q,pi=self.fixture();q.nodes[1]['children']=[0,4]
        with self.assertRaisesRegex(ValueError,'invalid finite tree edge'):enclose_streaming(q,pi,0)
        q,pi=self.fixture();q.nodes[1]['keys']=['I','K']
        with self.assertRaisesRegex(ValueError,'actor/action identity'):enclose_streaming(q,pi,0)


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NativeStreamingOracle(unittest.TestCase):
    def test_three_seat_finite_native_all_owner_and_frontier(self):
        from gto.qualification.build import load
        from gto.qualification.multiplayer_joint import Joint,expanded_decks,path_br
        from gto.qualification.interval_br import enclose
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        q=Joint(native,NativeGame([24,22,20]),expanded_decks(3),[.25]*4,max_nodes=5000,action_scope='preflop')
        # Fixed fresh policy; no historical training run or saved output changed.
        pi=q.policy()
        def leaves(k,p):
            n=q.nodes[k]
            return [n['utility'][:,p]] if n['actor']<0 else [v for c in n['children'] for v in leaves(c,p)]
        for owner in range(3):
            exact=enclose_streaming(q,pi,owner)
            self.assertAlmostEqual(exact['BR_interval'][1],path_br(q,pi,owner),places=11)
            frontier={}
            for k in q.nodes[0]['children']:
                a=np.array(leaves(k,owner));frontier[k]=np.stack((a.min(axis=0),a.max(axis=0)),axis=1)
            for bounds in ({},frontier):
                old=enclose(q,pi,owner,bounds);new=enclose_streaming(q,pi,owner,bounds)
                for field in ('EV_interval','BR_interval','gain_interval','visited_public_nodes','frontier_nodes'):
                    self.assertEqual(old[field],new[field])
                self.assertIsNone(new['full_native_BR_upper'])
