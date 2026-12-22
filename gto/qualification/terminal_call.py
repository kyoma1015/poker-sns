"""Exact HU50 preflop all-in Call target and card-removable Bayes range.
Conditional decision EV excludes hero past reach (reported separately by existing
certificate). Only opponent public-history likelihood enters opponent range.
No opponent hand/future board is passed to hero policy. No unequal/rake transfer.
"""
import numpy as np
from gto.abstract import model
from gto.qualification.native_mccfr import betting
from gto.qualification.policy import act
from gto.qualification.public_response import observe

def tables(p,rules,prefix):
 b=betting(rules)
 for a in prefix:act(b,a)
 hero=b.actor
 if b.round!=0 or hero not in (0,1) or b.live[1-hero]!=100 or b.remaining[1-hero] or any(b.dead) or any(b.live[i]+b.remaining[i]!=100 for i in (0,1)):raise ValueError('HU50 zero-ante/rake terminal all-in Call context only')
 if set(observe(b,(48,49),[]).actions)!={0,1}:raise ValueError('fold/call terminal response required')
 test=betting(rules)
 for a in list(prefix)+[1]:act(test,a)
 if not test.done or any(test.remaining):raise ValueError('call must close hand')
 L=[]
 for group in model.classes():
  def one(own):
   state=betting(rules);w=1.
   for a in prefix:
    if state.actor!=hero:
     o=observe(state,own,[]);w*=p.row(o,True)[o.actions.index(a)]
    act(state,a)
   return w
  a=one(group[0]);z=one(group[-1]);np.testing.assert_allclose(a,z,atol=1e-14);L.append(a)
 return b,hero,np.asarray(L),np.ones(169)
