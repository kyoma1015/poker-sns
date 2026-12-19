"""Exact shared-row optimizer warm transfer on legal action expansion.
New actions and new information rows have R/A/visits0. Common-action historical
arrays are copied without rescaling. This is an explicit warm initialization in
a NEW game, not invented historical regrets for unobserved actions or proof of
native quality. Action support cannot drop old positive probability.
"""
from gto.qualification import br_support

def expand(old,nodes,parent):
 q,teacher=br_support.expand(old,nodes,parent)
 for k,j in teacher.to_old.items():
  oldactions=old.nodes[j]['native_actions'];newactions=nodes[k]['native_actions'];T=len(old.keys[j]);a0=old.base[j];a1=q.base[k]
  for field in ('R','A','visits'):
   source=getattr(old,field)[a0:a0+T*len(oldactions)].reshape(T,len(oldactions));target=getattr(q,field)[a1:a1+len(q.keys[k])*len(newactions)].reshape(len(q.keys[k]),len(newactions))
   for col,action in enumerate(oldactions):target[:T,newactions.index(action)]=source[:,col]
 return q,teacher
