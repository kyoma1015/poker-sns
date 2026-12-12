import os,unittest,random
import numpy as np
from gto.qualification.fold_baseline import IntegratedBaseline
from gto.qualification.multiplayer_joint import Joint,expanded_decks,path_oracle
from gto.qualification.build import load
from gto.native.training import NativeGame
@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class BaselineOracle(unittest.TestCase):
 def test_three_owner_audit_gradient_and_average_and_resume(self):
  _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([24,22,20]);decks=expanded_decks(3);joint=Joint(native,game,decks,[.25]*4,max_nodes=5000,action_scope='preflop');pi=joint.policy(False);expect=path_oracle(joint,pi)
  q=IntegratedBaseline(native,game,decks=decks,weights=[.25]*4,seed=17161101,chance_batch=4,average_mode='lazy',max_nodes=20000,max_seconds=10);q._draw();g={};a={}
  for owner in range(3):
   z=q.collect(owner,decks[0],random.Random(owner),pi,audit=True)
   for k,v in z['grad'].items():g[k]=g.get(k,np.zeros(len(v)))+v
   for k,v in z['avg'].items():a[k]=a.get(k,np.zeros(len(v)))+v/2
  for k,v in expect['grad'].items():np.testing.assert_allclose(g[k],v,atol=1e-10)
  for k,v in expect['avg'].items():np.testing.assert_allclose(a[k],v,atol=1e-10)
  state=q.state();r=IntegratedBaseline(native,game,decks=decks,weights=[.25]*4,seed=17161101,chance_batch=4,average_mode='lazy',max_nodes=20000,max_seconds=10);r.restore(state);q.step();r.step();self.assertEqual(q.state(),r.state())
 def test_budget_rollback_keeps_RNG_and_accumulators(self):
  _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([24,22,20]);decks=expanded_decks(3)
  q=IntegratedBaseline(native,game,decks=decks,weights=[.25]*4,seed=17171111,chance_batch=4,average_mode='lazy',max_nodes=20000,max_seconds=10,max_infosets=1);before=q.state()
  with self.assertRaises(ValueError):q.step()
  self.assertEqual(before,q.state())
