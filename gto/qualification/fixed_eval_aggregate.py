"""Aggregate completed fixed-plan job receipts, not private per-hand data.

Input envelopes must come from the trusted Actions job listing and completed
job logs. This module checks consistency; it cannot authenticate arbitrary
caller-supplied logs. No network, credential, upload, training or rerun.
"""
import json,math
from gto.qualification import fixed_eval_plan as p

RUN=48682735893
HEAD='8cc43b2fd680ceb2d6f537b283ebd6f5bf7e769e'
PLAN='c539dc8efaf4afc96bd3ce7034cd518721813918e7ba6ab802ef4da8863e0141'
PREFIX='APPROVED_FIXED_UNIT='

def count(r,key,maxval):
    v=r.get(key)
    if type(v) is not int or not 0<=v<=maxval:raise ValueError('invalid count: '+key)
    return v

def number(r,key,lo,hi):
    v=r.get(key)
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:
        raise ValueError('invalid finite bound: '+key)
    return v

def receipt(envelope):
    if (envelope.get('run_id')!=RUN or envelope.get('head_sha')!=HEAD
        or envelope.get('conclusion')!='success' or envelope.get('status')!='completed'
        or type(envelope.get('job_id')) is not int or envelope['job_id']<=0):
        raise ValueError('completed trusted run/head/job required')
    lines=[line.split(PREFIX,1)[1] for line in envelope['log'].splitlines() if PREFIX in line]
    if len(lines)!=1:raise ValueError('exactly one final receipt required')
    r=json.loads(lines[0])
    u=p.unit(r['seed'],r['task'])
    if (p.identity()!=PLAN or r.get('plan_sha256')!=PLAN or r.get('kind')!=u['kind']
        or r.get('policy_digest')!=u['policy_digest'] or r.get('formal_pass') is not False
        or r.get('actual_restore_verified') is not True or r.get('arrays_RNG_unchanged') is not True
        or count(r,'uploaded_assets',0)!=0 or count(r,'learning_updates',0)!=0):
        raise ValueError('fixed plan identity and unchanged restore required')
    if r['kind']=='jam':
        n=len(u['jam_labels'])
        if r.get('context')!=u['context'] or count(r,'requested_cells',n)!=n:
            raise ValueError('jam unit coverage')
        unknown=count(r,'unknown_cells',n)
        good=count(r,'precision_cells',n-unknown)
        count(r,'samples',u['max_samples'])
        if unknown==n:
            if r.get('max_halfwidth') is not None or r['samples']:raise ValueError('zero-range jam receipt')
        else:
            width=number(r,'max_halfwidth',0,100)
            if good==n-unknown and width>.05:raise ValueError('jam precision contradicts interval')
    elif r['kind']=='action':
        n=len(u['labels']);unknown=count(r,'unknown_classes',n)
        if r.get('context')!=u['context'] or count(r,'requested_classes',n)!=n:
            raise ValueError('action unit coverage')
        nonfold=(n-unknown)*len(u['action_indices'])
        fold=count(r,'exact_fold_cells',len(u['fold_labels']))
        if fold>n-unknown or fold<max(0,len(u['fold_labels'])-unknown):
            raise ValueError('fold coverage contradicts zero-range classes')
        if count(r,'cells',nonfold+fold)!=nonfold+fold:raise ValueError('action cell count mismatch')
        good=count(r,'precision_nonfold_cells',nonfold)
        if count(r,'precision_cells',nonfold+fold)!=good+fold:raise ValueError('precision accounting')
        count(r,'paths',u['max_paths']);count(r,'response_rows',u['max_response_rows'])
    else:
        if count(r,'owner',1)!=u['owner'] or count(r,'n',u['n'])!=u['n']:
            raise ValueError('BR unit coverage')
        for k in ('gain_upper','paired_gain_upper','marginal_gain_upper','mean_paired_gain_upper'):
            number(r,k,0,100)
        if r['gain_upper']!=min(r['paired_gain_upper'],r['marginal_gain_upper']):
            raise ValueError('BR combined upper mismatch')
        number(r,'BR_relaxed_upper',-50,50);number(r,'baseline_EV_lower',-50,50)
        number(r,'confidence',0,1)
    return r

def aggregate(envelopes):
    seen=set();jobs=set();jam_evaluated=jam_pass=jam_unknown=jam_samples=0
    fold=nonfold=nonfold_pass=paths=response_rows=0;br=[]
    for e in envelopes:
        r=receipt(e);key=(r['seed'],r['task'])
        if key in seen or e['job_id'] in jobs:raise ValueError('duplicate unit/job receipt')
        seen.add(key);jobs.add(e['job_id'])
        if r['kind']=='jam':
            jam_evaluated+=r['requested_cells']-r['unknown_cells'];jam_unknown+=r['unknown_cells']
            jam_pass+=r['precision_cells'];jam_samples+=r['samples']
        elif r['kind']=='action':
            fold+=r['exact_fold_cells'];nonfold+=r['cells']-r['exact_fold_cells']
            nonfold_pass+=r['precision_nonfold_cells'];paths+=r['paths'];response_rows+=r['response_rows']
        else:br.append({k:r[k] for k in ('seed','owner','n','gain_upper','confidence')})
    pending=[x for x in p.matrix() if (x['seed'],x['task']) not in seen]
    return dict(run_id=RUN,head_sha=HEAD,plan_sha256=PLAN,completed_units=len(seen),pending_units=pending,
        jam_evaluated=jam_evaluated,jam_precision=jam_pass,jam_unknown=jam_unknown,jam_samples=jam_samples,
        total_jam_precision_with_prior=18+jam_pass,fold_exact=fold,total_fold_exact_with_prior=18+fold,
        nonfold_evaluated=nonfold,nonfold_precision=nonfold_pass,action_paths=paths,response_rows=response_rows,
        br_decks=sum(x['n'] for x in br),br=sorted(br,key=lambda x:(x['seed'],x['owner'])),
        all_units_completed=not pending,formal_pass=False)
