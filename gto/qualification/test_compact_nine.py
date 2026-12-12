import bisect, math, unittest
from types import SimpleNamespace
import numpy as np
from gto.qualification.compact_nine import FrozenRegretView, exact_lazy_averages, row_accounting

# Original SparseJoint.lazy_averages arithmetic, extracted from pinned source.
def reference(s, actions, info, pi):
    T=s.t+1;allactions={**s.actions,**actions};known={**s.lazy_info,**info};cache={}
    def policy_at(key,t):
        if t==T:return pi.get(key,np.ones(len(allactions[key]))/len(allactions[key]))
        history=s.behavior_history.get(key,());i=bisect.bisect_right([h[0] for h in history],t)-1
        return history[i][1] if i>=0 else np.ones(len(allactions[key]))/len(allactions[key])
    def reach(key,t):
        if (key,t) not in cache:
            parent=known[key]['parent'];cache[key,t]=1. if parent is None else reach(parent[0],t)*policy_at(parent[0],t)[parent[1]]
        return cache[key,t]
    output={}
    for key in allactions:
        mass=known[key]['mass']
        if key in s.A:output[key]=s.A[key]+T*mass*reach(key,T)*policy_at(key,T)
        else:output[key]=np.ones(len(allactions[key]))/len(allactions[key])*mass*math.fsum(t*reach(key,t) for t in range(1,T+1))
    return output,known

class CompactNine(unittest.TestCase):
    def test_exact_history_and_current(self):
        s=SimpleNamespace(t=9,actions={'a':(0,1),'b':(0,1)},A={'a':np.array([.5,.1]),'b':np.array([.1,.4])},lazy_info={'a':{'parent':None,'mass':.1},'b':{'parent':('a',1),'mass':.1}},behavior_history={'a':[(2,[.2,.8]),(4,[1.,0.]),(9,[.3,.7])],'b':[(3,[.9,.1])]},row_budget_bytes=10**7)
        rows={'a':np.array([2.,3.]),'b':np.array([0.,0.])};pi=FrozenRegretView(rows)
        acts={'c':(0,1,2),'d':(0,1)};info={'c':{'parent':('b',0),'mass':.1},'d':{'parent':('c',2),'mass':.1}}
        old,oi=reference(s,acts,info,dict(pi));new,ni=exact_lazy_averages(s,acts,info,pi)
        self.assertEqual(oi,ni)
        for k in old:np.testing.assert_array_equal(old[k],new[k])
    def test_over_20000_preserves_all_rows(self):
        actions={f'row-{i}':(0,1) for i in range(20001)}
        info={k:{'parent':None,'mass':.01} for k in actions}
        s=SimpleNamespace(t=1,actions={},A={},lazy_info={},behavior_history={},row_budget_bytes=64*1024**2)
        result,known=exact_lazy_averages(s,actions,info,FrozenRegretView({}))
        self.assertEqual(len(result),20001);self.assertEqual(known,info)
        np.testing.assert_array_equal(result['row-20000'],[.015,.015]);self.assertEqual(s.A,{})
    def test_byte_budget_blocks_without_mutation(self):
        s=SimpleNamespace(t=0,actions={},A={},lazy_info={},behavior_history={},row_budget_bytes=1)
        with self.assertRaisesRegex(ValueError,'row byte budget'):
            exact_lazy_averages(s,{'a':(0,1)},{'a':{'parent':None,'mass':1.}},FrozenRegretView({}))
        self.assertEqual(s.A,{});self.assertEqual(s.actions,{})
    def test_policy_exact(self):
        rows={'a':np.array([1.,2.,3.]),'b':np.zeros(2)};p=FrozenRegretView(rows)
        for k,v in rows.items():np.testing.assert_array_equal(p[k],v/v.sum() if v.sum()>0 else np.ones(len(v))/len(v))
        self.assertIsNone(p.get('missing'))
    def test_charge_counts_history(self):
        self.assertGreater(row_accounting({'a':(0,1)},{'a':[(1,[.5,.5])]}),row_accounting({'a':(0,1)},{}))
    def test_pre_step_view_survives_parent_row_replacement(self):
        rows={'a':np.array([1.,3.])};p=FrozenRegretView(rows)
        rows['a']=np.array([4.,0.]);rows['new']=np.zeros(2)
        np.testing.assert_array_equal(p['a'],[.25,.75]);self.assertNotIn('new',p)
