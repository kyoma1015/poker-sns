import os,tempfile,unittest
from types import SimpleNamespace
from collections import Counter
import numpy as np
from gto.qualification import aligned_policy,cf_refine as cf,active_chance as ac,stream_chance as sc,stream_sampling as ss,public_chance_solver as pcs


def observation(nodes,k,rules,own,board):
    from gto.qualification.native_mccfr import betting
    from gto.qualification.policy import act
    from gto.qualification.public_response import observe
    b=betting(rules)
    for h in nodes[k]['native_prefix']:
        while b.round<h[0]:b.next_round()
        act(b,h[2] if h[2] in (0,1) else 3 if h[2]==-3 else h[2]+2)
    while b.round<nodes[k]['round']:b.next_round()
    return observe(b,tuple(map(int,own)),board[:(0,3,4,5)[b.round]])


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class DecoderOracle(unittest.TestCase):
    def test_unknown_rows_equal_training_prior_without_peeking_or_retraining(self):
        from gto.qualification.build import load
        rules,native=load(os.environ['QUALIFICATION_BUILD'])
        fallback=SimpleNamespace(native=native,rules=rules,policy_digest='test-only',row=lambda o,a=False:[1/len(o.actions)]*len(o.actions))
        with tempfile.TemporaryDirectory() as tmp:
            lib=ac.build(tmp);nodes=sc.expanded_tree(rules,[0,1,102],(23,));q=ss.Game(lib,nodes,[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,False,True))]);q.step()
            class Parent:
                p=SimpleNamespace(native=native,rules=rules,fallback=SimpleNamespace(base=fallback),policy_digest='test-only-parent',row=fallback.row)
                def values(self,k,key):
                    n=len(nodes[k]['children']);x=np.arange(1,n+1,dtype=float);return x/x.sum()
            parent=Parent();base=cf.Policy(q,parent,dict(test_only=True));aligned=aligned_policy.Policy(base)
            board=[28,33,38,43,48];block=dict(pcs.block(lib,board,1.),stratum=(0,False,True));snap=cf.next_bank(q,[block],parent);pi=snap.policy();missing=0
            for k,n in enumerate(nodes):
                if n['actor']<0 or n['round']==0:continue
                for h in (0,540,1080):
                    o=observation(nodes,k,rules,block['holes'][h],board);row=aligned.row(o,True);at=snap.active[0,k,h];expected=pi[at:at+len(n['children'])]
                    np.testing.assert_allclose([row[o.actions.index(a)] for a in n['native_actions']],expected,atol=1e-13)
                    missing+=aligned_policy.key(base,o,k) not in base.base.lookup[k]
            self.assertGreater(missing,0);self.assertNotEqual(aligned.policy_digest,base.policy_digest)
