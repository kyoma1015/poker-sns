import unittest,numpy as np
from types import SimpleNamespace
from gto.qualification import br_support as s
class Support(unittest.TestCase):
 def test_history_mapping_reordered_nodes_and_no_probability_loss(self):
  old=[dict(round=0,actor=0,native_prefix=[],native_actions=[0,1,8],children=[1,2,3]),dict(round=1,actor=1,native_prefix=[[0,0,6]],native_actions=[1,20],children=[4,5])]
  class Parent:
   p=None;nodes=old;splits={(1,9)}
   def values(self,k,key):return np.array([.2,.3,.5]) if k==0 else np.array([.7,.3])
  ns=[dict(old[1]),dict(old[0],native_actions=[0,1,8,11],children=[2,3,4,5]),dict(round=1,actor=1,native_prefix=[[0,0,9]],native_actions=[0,1,102],children=[6,7,8])]
  t=s.Teacher(Parent(),ns);np.testing.assert_allclose(t.values(1,(1,())),[.2,.3,.5,0]);np.testing.assert_allclose(t.values(0,(9,((0,'f'),))),[.7,.3]);np.testing.assert_allclose(t.values(2,(1,())),[1/3]*3)
  ns[1]['native_actions']=[0,1,11]
  with self.assertRaises(ValueError):s.Teacher(Parent(),ns).values(1,(1,()))
 @unittest.skipUnless(__import__('os').environ.get('QUALIFICATION_BUILD'),'native build required')
 def test_native_expansion_preserves_initial_policy_and_updates_responses(self):
  import tempfile
  from gto.qualification import stream_chance as sc,stream_sampling as ss,active_chance as ac,public_chance_solver as pcs
  from gto.qualification.build import load
  rules,_=load(__import__('os').environ['QUALIFICATION_BUILD'])
  with tempfile.TemporaryDirectory() as tmp:
   lib=ac.build(tmp);nodes=sc.expanded_tree(rules,[0,1,102],(23,));q=ss.Game(lib,nodes,[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,False,True))]);pi=q.policy()
   class Parent:
    p=None;splits=q.splits
    def values(self,k,key):
     at=q.base[k]+q.keys[k].index(key)*len(q.nodes[k]['children']);return pi[at:at+len(q.nodes[k]['children'])]
   parent=Parent();parent.nodes=q.nodes
   ns=sc.expanded_tree(rules,[0,1,11,102],(23,));r,t=s.expand(q,ns,parent);count=4
   for j in range(169):np.testing.assert_allclose(r.policy()[r.base[0]+j*count:r.base[0]+(j+1)*count],[1/3,1/3,0,1/3])
   new=[k for k,n in enumerate(ns) if n['actor']>=0 and n['native_prefix'] and n['native_prefix'][0][2]==9];self.assertTrue(new);r.step();self.assertTrue(any(np.any(r.visits[r.base[k]:r.base[k]+len(r.keys[k])*len(ns[k]['children'])]) for k in new))
 @unittest.skipUnless(__import__('os').environ.get('QUALIFICATION_BUILD'),'native build required')
 def test_common_optimizer_history_exact_new_action_zero(self):
  import tempfile
  from gto.qualification import support_warm,stream_chance as sc,stream_sampling as ss,active_chance as ac,public_chance_solver as pcs
  from gto.qualification.build import load
  rules,_=load(__import__('os').environ['QUALIFICATION_BUILD'])
  with tempfile.TemporaryDirectory() as tmp:
   lib=ac.build(tmp);ns=sc.expanded_tree(rules,[0,1,102],(23,));old=ss.Game(lib,ns,[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,False,True))]);old.step();pi=old.policy()
   class P:
    p=None;splits=old.splits;nodes=old.nodes
    def values(self,k,key):
     n=len(old.nodes[k]['children']);j=old.keys[k].index(key);return pi[old.base[k]+j*n:old.base[k]+(j+1)*n]
   nodes=sc.expanded_tree(rules,[0,1,11,102],(23,));q,t=support_warm.expand(old,nodes,P())
   for k,j in t.to_old.items():
    T=len(old.keys[j]);na=len(old.nodes[j]['children']);nb=len(nodes[k]['children'])
    for field in ('R','A','visits'):
     a=getattr(old,field)[old.base[j]:old.base[j]+T*na].reshape(T,na);b=getattr(q,field)[q.base[k]:q.base[k]+len(q.keys[k])*nb].reshape(len(q.keys[k]),nb)
     for col,action in enumerate(old.nodes[j]['native_actions']):np.testing.assert_array_equal(a[:,col],b[:T,nodes[k]['native_actions'].index(action)])
     for col,action in enumerate(nodes[k]['native_actions']):
      if action not in old.nodes[j]['native_actions']:np.testing.assert_array_equal(b[:,col],0)
