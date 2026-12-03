import os, random, unittest
import numpy as np
from gto.qualification.reach_sparse import ReachSparse
from gto.qualification.multiplayer_joint import Joint, expanded_decks, path_oracle
from gto.qualification.build import load
from gto.native.training import NativeGame


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'), 'native build required')
class ReachOracle(unittest.TestCase):
    def test_target_zeros_CF_and_lazy_average_match_path_oracle(self):
        _, native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([24,22,20]);decks=expanded_decks(3)
        j=Joint(native,game,decks,[.25]*4,max_nodes=5000,action_scope='preflop')
        q=ReachSparse(native,game,decks=decks,weights=[.25]*4,average_mode='lazy',max_seconds=30,max_infosets=20000)
        for _ in range(6):j.step()
        pi=j.policy(False);expect=path_oracle(j,pi);g={}
        for deck in decks:
            for p in range(3):
                r=q.collect(p,deck,random.Random(p),pi,audit=True)
                for key,v in r['grad'].items():g[key]=g.get(key,np.zeros(len(v)))+.25*v
        for key,v in expect['grad'].items():np.testing.assert_allclose(g.get(key,np.zeros(len(v))),v,atol=1e-10)
        # Lazy averaging is exact independently of whether/when a row is sampled.
        q.step();state=q.state();other=ReachSparse(native,game,decks=decks,weights=[.25]*4,average_mode='lazy',max_seconds=30,max_infosets=20000);other.restore(state)
        q.step();other.step();self.assertEqual(q.state(),other.state())
        for key,value in q.A.items():
            mass=q.lazy_info[key]['mass'];parent=q.lazy_info[key]['parent']
            if parent is None:
                uniform=np.ones(len(value))/len(value)
                at1=uniform;hist=q.behavior_history.get(key,[])
                at2=next((np.array(p) for t,p in reversed(hist) if t<=2),uniform)
                np.testing.assert_allclose(value,mass*(at1+2*at2),atol=1e-14)

    def test_rollback_and_no_sampled_average_mode(self):
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([12]*3)
        with self.assertRaises(ValueError):ReachSparse(native,game)
        q=ReachSparse(native,game,average_mode='lazy',max_infosets=1);before=q.state()
        with self.assertRaises(ValueError):q.step()
        self.assertEqual(q.state(),before)
