"""Legal support warm behavior, explicitly reset optimizer on game expansion.
No size projection discards probability silently: original actions must be a
subset. New actions start probability zero at old histories, unlearned NEW
histories have explicit uniform legal support. This prior is NOT quality proof.
"""
from types import SimpleNamespace
import numpy as np
from gto.qualification.native_mccfr import digest
from gto.qualification.policy import sha
from pathlib import Path
from gto.qualification import cf_refine as cf,stream_sampling as ss

def signature(n):return (n['round'],n['actor'],tuple(map(tuple,n.get('native_prefix',()))))

class PriorRouter:
 def __init__(self,p,nodes):
  self.original=p;self.native=p.native;self.rules=p.rules;self.fallback=p.fallback;self.stats=p.stats
  old={(n['round'],tuple(map(tuple,n['native_prefix']))) for n in p.q.nodes if n['actor']>=0}
  self.new={(n['round'],tuple(map(tuple,n['native_prefix']))):n['native_actions'] for n in nodes if n['actor']>=0 and (n['round'],tuple(map(tuple,n['native_prefix']))) not in old}
  self.policy_digest=digest(dict(parent=p.policy_digest,new_uniform=self.new_repr(),source=sha(Path(__file__))))
 def new_repr(self):return [(r,h,a) for (r,h),a in self.new.items()]
 def row(self,o,average=False):
  a=self.new.get((o.round,tuple(tuple(h[:3]) for h in o.history)))
  if a is None:return self.original.row(o,True)
  if not set(a)<=set(o.actions):raise ValueError('new response support not legal')
  self.stats[o.round]['queries']+=1;self.stats[o.round]['new_uniform_prior']+=1
  return [float(x in a)/len(a) for x in o.actions]

class Teacher:
 def __init__(self,parent,nodes):
  self.old=parent;self.p=PriorRouter(parent.p,nodes) if hasattr(parent.p,'native') else parent.p;self.nodes=nodes
  lookup={signature(n):k for k,n in enumerate(parent.nodes) if n['actor']>=0}
  self.to_old={k:lookup[signature(n)] for k,n in enumerate(nodes) if n['actor']>=0 and signature(n) in lookup}
  self.to_new={v:k for k,v in self.to_old.items()}
  self.splits={(self.to_new[k],c) for k,c in parent.splits if k in self.to_new}
 def values(self,k,key):
  n=len(self.nodes[k]['children']);j=self.to_old.get(k)
  if j is None:return np.ones(n)/n
  oldkey=(key[0],tuple((self.to_old[a],f) for a,f in key[1] if a in self.to_old))
  row=self.old.values(j,oldkey);actions=self.old.nodes[j]['native_actions'];new=self.nodes[k]['native_actions']
  if not set(actions)<=set(new):raise ValueError('old support probability would be omitted')
  return np.asarray([row[actions.index(a)] if a in actions else 0. for a in new])

def expand(q,nodes,parent):
 teacher=Teacher(parent,nodes);keys=[];base=[];rows=[];S=0
 for k,n in enumerate(nodes):
  base.append(S)
  if n['actor']<0:keys.append(None);continue
  j=teacher.to_old.get(k);ks=[] if j is None else [(c,tuple((teacher.to_new[a],f) for a,f in mem)) for c,mem in q.keys[j]]
  keys.append(ks);count=len(n['children']);rows.append((S,len(ks),count,k));S+=len(ks)*count
 stub=SimpleNamespace(nodes=nodes,lib=q.lib,keys=keys,base=base,rows=rows,S=S,t=q.t,R=np.zeros(S),A=np.zeros(S),prior=np.zeros(S),visits=np.zeros(S,dtype=np.uint16))
 for st,t,n,k in rows:
  for j,key in enumerate(keys[k]):stub.prior[st+j*n:st+(j+1)*n]=teacher.values(k,key)
 new=ss.Game(q.lib,nodes,q.blocks,teacher.splits,previous=stub)
 for st,t,n,k in new.rows:
  for j in range(len(stub.keys[k]),t):new.prior[st+j*n:st+(j+1)*n]=teacher.values(k,new.keys[k][j])
 new.initial_average=np.zeros(new.S);new.initial_regret=np.zeros(new.S)
 return new,teacher
