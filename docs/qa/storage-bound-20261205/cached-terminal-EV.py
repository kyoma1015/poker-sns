"""Existing EV kernels, exact exported preflop range equivalence, no CFR replay.
Terminal Call only; CF EV excludes hero past reach. New guarded digests are
rebound by a public-predicate proof, never by summing unrelated old evidence.
"""
import argparse,gzip,itertools,json,time
from pathlib import Path
import numpy as np
from gto.abstract import model
from gto.qualification import vector_call as vc,range_ev
from gto.qualification.policy import sha
from gto.qualification.evaluate import atomic
A=argparse.ArgumentParser();A.add_argument('--seed',type=int,required=True);seed=A.parse_args().seed
root=Path('docs/qa/storage-bound-20261205')/str(seed);out=root/'terminal-EV';out.mkdir(exist_ok=False);oldroot=Path(f'docs/qa/release-path-20261203/{seed}/warm-response')
f=json.loads(gzip.decompress((oldroot/'best-frequencies.json.gz').read_bytes()));fold=json.load(open(oldroot/'range-and-fold.json'));proof=json.load(open(root/'guarded-rebind.json'));assert f['digest']==fold['digest']==proof['original']
L=[]
for label in model.CLASSES:
 def frequency(context,action):
  row=f['contexts'][context][label];return row['frequency'][row['actions'].index(action)]
 L.append(frequency('rfi',8)*frequency('vs_3bet10p5',102))
L=np.array(L);classes=model.classes();cid={tuple(sorted(h)):i for i,g in enumerate(classes) for h in g};pairs=[];weights=[];maxdiff=0.
for label,g in zip(model.CLASSES,classes):
 own=g[0];ps=list(itertools.combinations([c for c in range(52) if c not in own],2));w=np.array([L[cid[h]] for h in ps]);Z=w.sum()/1225;maxdiff=max(maxdiff,abs(Z-fold['contexts']['vs_4bet_jam']['rows'][label]['opponent_history_mass']));pairs.append(ps);weights.append(w/w.sum())
assert maxdiff<1e-12
atomic(out/'range-cache-equivalence.json',dict(base=f['digest'],guarded=proof['guarded'],max_all169_range_mass_error=maxdiff,original_frequencies_sha=sha(oldroot/'best-frequencies.json.gz'),guard_rebind_sha=sha(root/'guarded-rebind.json'),L=L.tolist(),prefix=[8,23,102],CF_EV_excludes_hero_past_reach=True,actual_conditional_EV_defined={label:r['actual_conditional_EV_defined'] for label,r in fold['contexts']['vs_4bet_jam']['rows'].items()}))
prepared=vc.inputs(L);range_ev.build();t=time.process_time();vectors=[vc.sample(L,128,17252401+seed+j,prepared=prepared)[0] for j in range(32)];vCPU=time.process_time()-t;t=time.process_time();direct=[]
for c in range(169):direct.append([100*range_ev.equity(classes[c][0],pairs[c],weights[c],4096,17252501+seed+j)[0]-50 for j in range(32)])
dCPU=time.process_time()-t;ratio=float(np.array(vectors).var(axis=0,ddof=1).sum()*vCPU/(np.array(direct).var(axis=1,ddof=1).sum()*dCPU))
atomic(out/'pilot.json',dict(seed=seed,all169=True,trials=32,vector_CPU=vCPU,direct_CPU=dCPU,empirical_variance_times_CPU_ratio=ratio,not_population_dominance_proof=True))
n=262144;t=time.process_time();mean,var,Z=vc.sample(L,n,17252601+seed,prepared=prepared);CPU=time.process_time()-t;lo,hi,radius=vc.intervals(mean,var,n,.00025/(2*169))
rows={label:dict(EV=float(mean[c]),interval=[float(lo[c]),float(hi[c])],halfwidth=float(radius[c]),proposal_precision=bool(radius[c]<=.05),formal_precision=False) for c,label in enumerate(model.CLASSES)}
atomic(out/'all169.json',dict(policy_digest=proof['guarded'],same_target_base_digest=proof['original'],prefix=[8,23,102],action=1,n=n,rows=rows,CPU=CPU,formal_precision_cells=0,conditional_target='counterfactual decision EV; actual conditional only when own reach>0',full_native_BR_upper=None,source_sha=sha(Path(__file__)),kernel_sha=sha(Path(vc.__file__).with_name('vector_call_core.cc'))))
strong={};t=time.process_time()
for label in ['AA','KK','QQ']:
 c=model.CLASSES.index(label);strong[label]=range_ev.cell(classes[c][0],pairs[c],weights[c],np.ones(len(pairs[c])),50.,delta=.000125/(2*169),seed=17252701+seed+c,max_power=26)
 atomic(out/'strong-hands.json',dict(policy_digest=proof['guarded'],prefix=[8,23,102],action=1,rows=strong,proposal_precision_cells=sum(x.get('proposal_precision_pass',False) for x in strong.values()),formal_precision_cells=0,CPU=time.process_time()-t,source_sha=sha(Path(__file__)),full_native_BR_upper=None))
 print(json.dumps({'seed':seed,'label':label,'halfwidth':strong[label].get('halfwidth'),'CPU':time.process_time()-t}),flush=True)
print(json.dumps({'seed':seed,'range_error':maxdiff,'pilot_ratio':ratio,'vector_CPU':CPU}),flush=True)
