import unittest,numpy as np
from gto.qualification import test_cf_refine as fixture
from gto.qualification import cf_refine as cf,br_refine as br,stream_measure as sm
class BRRefine(unittest.TestCase):
 @classmethod
 def setUpClass(cls):fixture.Refine.setUpClass();cls.fixture=fixture.Refine()
 @classmethod
 def tearDownClass(cls):fixture.Refine.tearDownClass()
 def test_BR_recursion_and_reset_behavior(self):
  q=self.fixture.game();q.nodes[4]['c0']=0.;d={};rows=br.scores(q,(3,),diagnostics=d);expected=sm.measure(q,True)['NashConv_bb']
  for row in rows:self.assertAlmostEqual(row['root_fine_BR_sum'],expected,places=10)
  self.assertAlmostEqual(d['root_fine_BR_sum'],expected,places=10)
  pi=q.policy()
  class Parent:
   def values(self,k,key):
    key=cf.project(key,k,q.nodes,q.splits);j=q.keys[k].index(key);n=len(q.nodes[k]['children']);return pi[q.base[k]+j*n:q.base[k]+(j+1)*n]
  selected=[(2,q.keys[2][0][0])];r=br.reset_only(q,selected,Parent());self.assertGreater(r.reset_rows,0);self.assertEqual(r.keys,q.keys);self.assertEqual(r.splits,q.splits);np.testing.assert_allclose(r.policy(),pi,atol=1e-14)
  for st,t,n,k in r.rows:
   for j,key in enumerate(r.keys[k]):
    at=st+j*n
    if (k,key[0]) in selected:np.testing.assert_array_equal(r.A[at:at+n],0);np.testing.assert_array_equal(r.R[at:at+n],0)
 def test_BR_continuation_differs_from_onpolicy(self):
  q=self.fixture.game();q.nodes[4]['c0']=0.;q.R.fill(0);q.A.fill(0);q.prior.fill(.5)
  a=br.scores(q,(3,));b=cf.scores(q,(3,));self.assertTrue(all(x['CF_gap']>=0 for x in a));self.assertEqual({(x['node'],x['coarse']) for x in a},{(x['node'],x['coarse']) for x in b})
  # At a last decision both continuation kernels must coincide exactly.
  for x,y in zip(sorted(a,key=lambda x:x['coarse']),sorted(b,key=lambda x:x['coarse'])):self.assertAlmostEqual(x['CF_gap'],y['CF_gap'],places=12)
 def test_two_stage_BR_continuation_matches_independent_oracle(self):
  from gto.qualification import stream_sampling as ss,public_chance_solver as pcs
  ns=[dict(actor=0,children=[1,2],round=1),dict(actor=-1,children=[],round=1,c0=-.5),dict(actor=0,children=[3,4],round=3),dict(actor=-1,children=[],round=3,c0=-3,c1=6),dict(actor=-1,children=[],round=3,c0=0)]
  lib=self.fixture.lib;q=ss.Game(lib,ns,[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,False,True))]);d={};rows=br.scores(q,(1,3),diagnostics=d)
  self.assertAlmostEqual(d['root_fine_BR_sum'],sm.measure(q,True)['NashConv_bb'],places=10)
  self.assertGreater(d['root_BR'][0],sm.measure(q)['EV_bb'])
