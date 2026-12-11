import json
import os
import unittest
from types import SimpleNamespace
import numpy as np
from gto.qualification.nonterminal_frontier import analyze


def fixture():
    # Opponent chooses left/right; owner cannot observe the two hidden worlds.
    nodes=[dict(actor=1,keys=['opp','opp'],children=[1,2]),
           dict(actor=0,keys=['shared','shared'],children=[3,4]),
           dict(actor=0,keys=['other','other'],children=[5,6])]
    nodes += [dict(actor=-1,utility=np.zeros((2,2)),children=[]) for _ in range(4)]
    q=SimpleNamespace(N=2,W=2,weights=[.5,.5],nodes=nodes)
    pi={'opp':[.25,.75],'shared':[.5,.5],'other':[.5,.5]}
    env={3:[[0,12],[0,0]],4:[[0,0],[0,12]],5:[[0,3],[0,3]],6:[[0,2],[0,2]]}
    tags={k:'omitted_raise' if k<5 else 'continuation' for k in env}
    return q,pi,env,tags


class Frontier(unittest.TestCase):
    def test_hidden_opponent_integration_and_budget_choice(self):
        q,pi,env,tags=fixture()
        r=analyze(q,pi,0,env,tags,refinements={3:[[0,0],[0,0]],5:[[0,0],[0,0]]},priority_limit=2)
        # Independent pure strategy enumeration, common action in both worlds.
        oracle=max(.25*.5*(env[3+a][0][1]+env[3+a][1][1])+.75*.5*(env[5+b][0][1]+env[5+b][1][1]) for a in range(2) for b in range(2))
        self.assertEqual(oracle,3.75)
        self.assertAlmostEqual(r['interval']['BR_interval'][1],oracle)
        self.assertLess(r['interval']['BR_interval'][1],.25*12+.75*3) # clairvoyant upper 5.25
        self.assertEqual(r['refinement_priorities'][0]['node'],5) # width 3 beats width 12
        self.assertAlmostEqual(r['refinement_priorities'][0]['BR_upper_decrease_interval'][0],.75)
        self.assertAlmostEqual(r['refinement_priorities'][1]['BR_upper_decrease_interval'][1],0)
        self.assertIsNone(r['full_native_BR_upper'])
        with self.assertRaises(ValueError):analyze(q,pi,0,env,tags,refinements={3:env[3],5:env[5]},priority_limit=1)
        with self.assertRaises(ValueError):analyze(q,pi,0,env,tags,refinements={3:[[0,13],[0,0]]})

    def test_root_response_decomposition_tag_joint_tighter_than_sum(self):
        q=SimpleNamespace(N=2,W=2,weights=[.5,.5],nodes=[dict(actor=0,keys=['root','root'],children=[1,2]),dict(actor=-1,utility=np.zeros((2,2))),dict(actor=-1,utility=np.zeros((2,2)))])
        r=analyze(q,{'root':[.5,.5]},0,{1:[[0,8],[0,0]],2:[[0,0],[0,6]]},{1:'omitted_raise',2:'continuation'})
        self.assertAlmostEqual(r['tagged_uncertainty']['joint_error_BR_upper'],4)
        self.assertAlmostEqual(r['tagged_uncertainty']['sum_component_BR_width_uppers'],7)
        self.assertEqual(len(r['root_responses']),2)
        self.assertAlmostEqual(max(v['BR_interval'][1] for v in r['root_responses']),4)

    @unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
    def test_native_fixture_no_training(self):
        from gto.qualification.build import load
        from gto.qualification.multiplayer_joint import Joint,path_br
        from gto.qualification.native_frontier_intervals import envelopes
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        a=list(range(52));b=a[2:4]+a[:2]+a[4:]
        q=Joint(native,NativeGame([5,4]),[a,b],[.25,.75],action_scope='native',max_nodes=10000)
        cuts=q.nodes[0]['children'];env=envelopes(q,0,cuts)
        r=analyze(q,q.policy(),0,env,{k:'omitted_raise' if i==1 else 'continuation' for i,k in enumerate(cuts)})
        exact=path_br(q,q.policy(),0)
        self.assertLessEqual(r['interval']['BR_interval'][0],exact)
        self.assertGreaterEqual(r['interval']['BR_interval'][1],exact)
        self.assertAlmostEqual(r['tagged_uncertainty']['joint_error_BR_upper'],2)
        self.assertAlmostEqual(r['tagged_uncertainty']['sum_component_BR_width_uppers'],3)

if __name__=='__main__':unittest.main()
