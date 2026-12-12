import os, tempfile, unittest
import numpy as np
from gto.qualification import expanded_average as fresh, active_chance as ac, stream_chance as sc, stream_sampling as ss, public_chance_solver as pcs


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NewGameAverageOracle(unittest.TestCase):
    def test_local_average_matches_exact_new_game_clock_and_keeps_historical_RA(self):
        from gto.qualification.build import load
        rules,_=load(os.environ['QUALIFICATION_BUILD'])
        with tempfile.TemporaryDirectory() as tmp:
            lib=ac.build(tmp);nodes=sc.expanded_tree(rules,[0,1,102],(23,));blocks=[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,False,True))]
            q=ss.Game(lib,nodes,blocks);q.step();q.t=74;q.A+=10
            reference=ss.Game(lib,nodes,blocks,previous=q);reference.t=0;reference.A.fill(0)
            pi=q.policy()
            class Parent:
                def values(self,k,key):
                    c=len(q.nodes[k]['children']);j=q.keys[k].index(key);return pi[q.base[k]+j*c:q.base[k]+(j+1)*c]
            average=None
            for t in (1,2,3):
                old=q;expected=ss.Game(lib,nodes,blocks,previous=old);expected.step()
                q,average=fresh.step(q,Parent(),blocks,average,t);reference.step()
                np.testing.assert_array_equal(q.R,expected.R);np.testing.assert_array_equal(q.A,expected.A)
                np.testing.assert_array_equal(q.R,reference.R);np.testing.assert_allclose(average,reference.A,atol=1e-12)
                np.testing.assert_allclose(fresh.View(q,average).policy(),reference.policy(),atol=1e-13)
