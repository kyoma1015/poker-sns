import os, tempfile, unittest
from types import SimpleNamespace
from collections import Counter
import numpy as np
from gto.qualification import batch_release as study, stream_chance as sc, stream_sampling as ss, public_chance_solver as pcs, active_chance as ac


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'), 'native build required')
class BatchWarmOracle(unittest.TestCase):
    def test_batch_and_sequential_no_update_preserve_identical_common_history(self):
        from gto.qualification.build import load
        from gto.qualification import cf_refine as cf
        rules,native=load(os.environ['QUALIFICATION_BUILD'])
        with tempfile.TemporaryDirectory() as tmp:
            lib=ac.build(tmp);nodes=sc.expanded_tree(rules,[0,1,102],(23,));q=ss.Game(lib,nodes,[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,False,True))]);q.step();pi=q.policy()
            # Parent table/serving interface at the protected expansion boundary.
            class P:
                splits=q.splits
                def values(self,k,key):
                    n=len(q.nodes[k]['children']);j=q.keys[k].index(key);return pi[q.base[k]+j*n:q.base[k]+(j+1)*n]
            p=P();p.nodes=q.nodes;p.p=None
            n1,t1=__import__('gto.qualification.support_warm',fromlist=['expand']).expand(q,sc.expanded_tree(rules,[0,1,11,102],(23,)),p)
            def fake(n):
                v=n.policy();look=[None if x['actor']<0 else {key:n.base[k]+j*len(x['children']) for j,key in enumerate(n.keys[k])} for k,x in enumerate(n.nodes)]
                base=SimpleNamespace(q=n,pi=v,lookup=look,backoff=[{} for _ in n.nodes],fallback=None)
                return SimpleNamespace(base=base,native=native,rules=rules,stats={r:Counter() for r in range(4)},policy_digest='test-only',row=lambda o,a=False:[1/len(o.actions)]*len(o.actions))
            frozen=cf.Parent(study.Frozen(fake(n1)));n2,t2=__import__('gto.qualification.support_warm',fromlist=['expand']).expand(n1,sc.expanded_tree(rules,[0,1,11,13,102],(23,)),frozen)
            direct,teacher=__import__('gto.qualification.support_warm',fromlist=['expand']).expand(q,n2.nodes,p)
            for f in ('R','A','visits'):np.testing.assert_array_equal(getattr(n2,f),getattr(direct,f))
            frozen.slim();self.assertEqual(frozen.p.q.R.dtype,np.uint8)
