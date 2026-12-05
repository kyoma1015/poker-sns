"""Bind EXISTING proven terminal-call completion to frozen best strategies.
Deterministic full1326-hole integration against candidate-independent attacks;
all future-card/opponent-hole uncertainty covered by existing universal floor.
No sampled-world selection, training or normal registry admission.
"""
import argparse,copy,itertools,json,math,time
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
from gto.qualification import warm_response as w,call_dominance as guard
from gto.qualification.native_mccfr import betting
from gto.qualification.policy import act,legal,sha
from gto.qualification.public_response import observe
from gto.qualification.evaluate import atomic
from gto.qualification.variance_study import compressed
from gto.native.training import NativeGame
A=argparse.ArgumentParser();A.add_argument('--seed',type=int,required=True);seed=A.parse_args().seed
out=Path('docs/qa/storage-bound-20261205')/str(seed);t=time.monotonic();q,parent,rng,rules,native,m,state=w.restore(seed,'best');setup=time.monotonic()-t;p=w.policy(q,parent,seed,state['best']['draws'],state['best']['mode']);new=guard.Policy(p,NativeGame([100,100]),chance_law='uniform52')
print(json.dumps({'restored':seed,'setup':setup}),flush=True)
all_hands=list(itertools.combinations(range(52),2));rows=[];details=[];start=time.process_time()
def normalized(weights):
 x=tuple(F.from_float(float(v)) for v in weights);return tuple(v/sum(x) for v in x)
# SB RFI, with a fixed BB-first-jam opponent. BB case is fixed SB open then
# max-raise at its next preflop response, check/call thereafter. Attacker policy
# depends only on public legality and is identical before/after completion.
for first in [None,6,7,9,11,16,18,21,23,42,50,51,52]:
 b=betting(rules)
 if first is not None:
  if first not in legal(b):continue
  act(b,first)
 actor=b.actor;actions=legal(b);groups=Counter();allowed=[a for a in (100,101) if a in actions]
 contexts={}
 for a in allowed:
  child=copy.deepcopy(b);act(child,a)
  if child.done:continue
  replies=[v for v in legal(child) if v>1]
  if not replies:continue
  act(child,max(replies))
  o=observe(child,all_hands[0],[])
  if child.actor!=actor or not guard.eligible(o):raise ValueError('terminal-call proof scope changed')
  cost=min(o.remaining[actor],o.price-o.street[actor]);gain=guard.FLOOR*F(2*(o.live[actor]+cost),2)-F(cost,2)
  assert gain>0;contexts[a]=(child,gain)
 for hand in all_hands:
  raw=p.row(observe(b,hand,[]),True);pi=normalized(raw);record=[]
  for a,(child,gain) in contexts.items():
   o=observe(child,hand,[]);old=normalized(p.row(o,True));fresh=new.row(o,True)
   assert fresh==[float(x==1) for x in o.actions]
   probability=pi[actions.index(a)];fold=old[o.actions.index(0)];record.append((a,probability,fold,gain))
  groups[tuple(record)]+=1
 mass=F(0);lower=F(0)
 for group,count in groups.items():
  for a,probability,fold,gain in group:mass+=F(count,1326)*probability*fold;lower+=F(count,1326)*probability*fold*gain
 row=dict(actor=actor,fixed_opponent='BB first preflop maxraise then check/call' if first is None else 'SB fixed open then preflop maxraise then check/call',fixed_open_native_action=first,exact_private_hand_count=1326,old_fold_path_mass=float(mass),strict_EV_gain_lower_bb=math.nextafter(float(lower),-math.inf) if lower else 0.,policy_digest_before=p.policy_digest,policy_digest_after=new.policy_digest,full_native_BR_upper=None,formal_pass=False)
 rows.append(row);details.append(dict(probe=row,groups=[dict(hand_count=count,branches=[dict(action=a,own_raise_probability=str(prob),old_fold_probability=str(fold),uniform_call_gain_lower=str(gain)) for a,prob,fold,gain in key]) for key,count in groups.items()]))
 print(json.dumps(row),flush=True)
compressed(out/'terminal-completion-exact-groups.json.gz',dict(rows=details,base=p.policy_digest,completed=new.policy_digest))
atomic(out/'terminal-completion.json',dict(seed=seed,source_sha=sha(Path(__file__)),guard_source_sha=sha(Path(guard.__file__)),base_digest=p.policy_digest,completed_digest=new.policy_digest,setup_wall=setup,diagnostic_CPU=time.process_time()-start,rows=rows,strict_positive_probe_count=sum(r['strict_EV_gain_lower_bb']>0 for r in rows),global_relative_theorem='ideal uniform52 HU zero-ante/rake chipEV full-game NashConv cannot increase; NO absolute NC bound',full_native_BR_upper=None,formal_pass=0,ordinary_registry_admission=False,learned_new_frequencies=False))
