"""Same-digest all169 reachable terminalCall EV; shared chance/private work."""
import argparse, itertools, json, math, resource, time, gc
from pathlib import Path
import numpy as np
from gto.abstract import model
from gto.qualification import support_warm_study as warm, cf_refine as cf, terminal_call, vector_call as vc, range_ev
from gto.qualification.policy import sha
from gto.qualification.evaluate import atomic
ROOT=Path('docs/qa/release-path-20261203')


def extend_calls(seed,resume=False):
    """Reuse the existing dyadic estimator, broaden beyond the saved7hands.
    Fixed class order;240CPU-second threshold after each complete cell. Every
    completed cell is saved. No precision claim for unmeasured/zero-range cells.
    """
    out=ROOT/str(seed)/'call-extension.json';source=sha(Path(__file__))
    if out.exists() and not resume:raise FileExistsError('explicit call --resume required')
    q,parent,identity,_,rules,native,m=warm.restore(seed);p=cf.Policy(q,parent,identity);b,hero,L,_=terminal_call.tables(p,rules,[8,23,102]);pid=p.policy_digest
    old=json.load(open(f'docs/qa/br-adaptive-20261128/{seed}/warm/EV/extra-EV.json'));assert old['policy_digest']==pid
    keep=old['contexts']['call_vs_4bet_jam']['rows'];rows={};CPU=0.
    if out.exists():
        data=json.load(open(out));assert data['policy_digest']==pid and data['source_sha']==source;rows=data['new_rows']
    del q,parent,p,native,m;gc.collect();classes=model.classes();cid={tuple(sorted(h)):i for i,g in enumerate(classes) for h in g};delta=.000125/(2*169)
    # Cycle every17classes before the next offset, rather than only strong hands.
    order=[j for offset in range(17) for j in range(offset,169,17)]
    for c in order:
        label=model.CLASSES[c]
        if label in keep or label in rows:continue
        own=classes[c][0];pairs=list(itertools.combinations([x for x in range(52) if x not in own],2));w=np.array([L[cid[x]] for x in pairs]);z=float(w.sum())
        if z<=0:r=dict(status='TRUE_ZERO_RANGE',EV=None)
        else:
            tick=time.process_time();r=range_ev.cell(own,pairs,w/z,np.ones(len(pairs)),50.,delta=delta,seed=17182401+seed+c,max_power=26);r['CPU']=time.process_time()-tick;CPU+=r['CPU']
        rows[label]=r
        atomic(out,dict(policy_digest=pid,prefix=[8,23,102],hero=hero,action=1,new_rows=rows,reused_labels=list(keep),proposal_call_cells_same_digest=len(keep)+sum(v.get('proposal_precision_pass',False) for v in rows.values()),CPU_this_invocation=CPU,delta_per_cell=delta,new_cells_family_at_least=.999875,source_sha=source,kernel_sha=sha(Path(range_ev.__file__).with_name('range_ev_core.cc')),formal_precision_cells=0,full_native_BR_upper=None))
        print(json.dumps(dict(seed=seed,label=label,n=r.get('n'),halfwidth=r.get('halfwidth'),CPU=CPU)),flush=True)
        if CPU>=240:break


def run(seed):
    out=ROOT/str(seed)/'vector-EV'
    if out.exists():raise FileExistsError('immutable vector EV')
    out.mkdir(parents=True);q,parent,identity,_,rules,native,m=warm.restore(seed);p=cf.Policy(q,parent,identity);b,hero,L,_=terminal_call.tables(p,rules,[8,23,102]);lib=vc.build();source=sha(Path(vc.__file__));kernel=sha(Path(vc.__file__).with_name('vector_call_core.cc'))
    old=json.load(open(f'docs/qa/br-adaptive-20261128/{seed}/warm/EV/extra-EV.json'));pid=p.policy_digest
    assert old['policy_digest']==pid
    del q,parent,p,native,m;gc.collect()
    # Benchmark repeated fixed-n means: empirical variance*time, NOT a proof of
    # population variance reduction. Use independently declared pilot worlds.
    labels=list(model.CLASSES);classes=model.classes();cid={tuple(sorted(h)):i for i,g in enumerate(classes) for h in g};vectors=[];prepared=vc.inputs(L);range_ev.build();tick=time.process_time()
    for j in range(32):vectors.append(vc.sample(L,128,17182101+seed+j,prepared=prepared)[0])
    vector_cpu=time.process_time()-tick;direct=[];tick=time.process_time()
    for label in labels:
        c=model.CLASSES.index(label);own=classes[c][0];pairs=list(itertools.combinations([x for x in range(52) if x not in own],2));weights=np.array([L[cid[x]] for x in pairs]);weights/=weights.sum();r=[]
        for j in range(32):
            x,_=range_ev.equity(own,pairs,weights,4096,17182201+seed+j);r.append(100*x-50)
        direct.append(r)
    direct_cpu=time.process_time()-tick;idx=[model.CLASSES.index(x) for x in labels];v=np.array(vectors)[:,idx].var(axis=0,ddof=1);d=np.array(direct).var(axis=1,ddof=1);ratio=float(v.sum()*vector_cpu/(d.sum()*direct_cpu))
    atomic(out/'pilot.json',dict(labels=labels,trials=32,vector_n_per_trial=128,direct_n_per_trial=4096,vector_CPU=vector_cpu,direct_CPU=direct_cpu,vector_variance_sum=float(v.sum()),direct_variance_sum=float(d.sum()),empirical_variance_CPU_ratio=ratio,all169_vector_cost_charged=True,selection_only=True,not_statistical_proof_of_dominance=True))
    # Fixed final sample size chosen from pilot timing/variance only. Fresh RNG.
    n=262144 if ratio<.9 and vector_cpu/4096*262144<240 else 16384
    tick=time.process_time();mean,var,Z=vc.sample(L,n,17182301+seed);cpu=time.process_time()-tick;delta=.00025/(2*169);lo,hi,radius=vc.intervals(mean,var,n,delta)
    rows={label:dict(EV=float(mean[c]),interval=[float(lo[c]),float(hi[c])],halfwidth=float(radius[c]),range_mass=float(Z[c]),proposal_precision_pass=bool(radius[c]<=.05),formal_precision_pass=False) if Z[c]>0 else dict(status='TRUE_ZERO_RANGE',EV=None) for c,label in enumerate(model.CLASSES)}
    if old is not None:
        for label,r in old['contexts']['call_vs_4bet_jam']['rows'].items():
            if rows[label]['interval'][0]>r['interval'][1] or rows[label]['interval'][1]<r['interval'][0]:raise ValueError('independent Call confidence intervals disagree')
    atomic(out/'result.json',dict(policy_digest=pid,prefix=[8,23,102],hero=hero,action=1,rows=rows,n_public_boards=n,CPU=cpu,family_confidence=.99975,delta_per_cell=delta,proposal_precision_cells=sum(r.get('proposal_precision_pass',False) for r in rows.values()),formal_precision_cells=0,source_sha=source,kernel_source_sha=kernel,build_sha=sha(Path(lib._name)),conditional_target='opponent-history Bayes range; hero past reach excluded; all own-class combos/private pairs integrated',same_digest_previous_cells_preserved=True,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,full_native_BR_upper=None))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--extend-calls',action='store_true');p.add_argument('--resume',action='store_true');a=p.parse_args();extend_calls(a.seed,a.resume) if a.extend_calls else run(a.seed)
