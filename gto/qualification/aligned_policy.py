"""Native serving extension identical to the active kernel's frozen prior.
Indexed rows are unchanged. On missing rows of a KNOWN public node, use the
same parent.values(k,key) used by cf_refine.fill_new. Legacy native delegation
is retained for unknown public histories. This is an isolated research policy,
not an upgrade of any old digest or a quality/registry certificate.
"""
from pathlib import Path
from gto.qualification import fullstreet_solver as fs, active_chance as ac
from gto.qualification.native_mccfr import digest
from gto.qualification.policy import sha


def key(policy,o,k):
    p=policy.base
    def code(r):
        z=(o.own,o.board[:(0,3,4,5)[r]])
        if z not in p.cache:
            if len(p.cache)>16384:p.cache.clear()
            p.cache[z]=fs.signal(p.q.lib,*z)
        return (fs.public_code(z[1])>>(3-r))*(169<<r)+(p.cache[z]>>(3-r))
    memory=tuple((a,ac.feature(p.q.lib,o.own,o.board[:(0,3,4,5)[p.q.nodes[a]['round']]])) for a in p.ancestors[k]+[k] if p.q.nodes[a]['actor']==o.actor and p.q.nodes[a]['round'] and (a,code(p.q.nodes[a]['round'])) in p.q.splits)
    return code(o.round),memory


class Policy:
    def __init__(self,policy):
        self.original=policy;self.base=policy.base;self.parent=policy.parent;self.native=policy.native;self.rules=policy.rules;self.stats=policy.stats
        self.policy_digest=digest(dict(parent=policy.policy_digest,adapter_sha=sha(Path(__file__)),known_missing='exact frozen training parent.values, no new key allocation'))
    def row(self,o,average=False):
        k=self.base.known.get((o.round,tuple(tuple(h[:3]) for h in o.history)))
        if k is None:return self.original.row(o,True)
        if len(o.live)!=2 or any(o.live[p]+o.remaining[p]!=100 for p in (0,1)) or any(o.dead):raise ValueError('HU50 research scope')
        n=self.base.q.nodes[k]
        if n['actor']!=o.actor or not set(n['native_actions'])<=set(o.actions):raise ValueError('native public action identity')
        information=key(self.original,o,k)
        if information in self.base.lookup[k]:return self.original.row(o,True)
        values=self.parent.values(k,information)
        if len(values)!=len(n['native_actions']) or any(v<0 for v in values) or abs(sum(values)-1)>1e-10:raise ValueError('normalized frozen training prior')
        self.stats[o.round]['queries']+=1;self.stats[o.round]['aligned_unlearned_prior']+=1
        weights=dict(zip(n['native_actions'],values));return [float(weights.get(a,0.)) for a in o.actions]


def run(seed):
    import gc,json,random,time,resource
    import numpy as np
    from gto.qualification import batch_final,batch_release as study,cf_refine as cf,public_chance_solver as pcs,integrated_study as probes
    from gto.qualification.test_aligned_policy import observation
    from gto.qualification.sparse_study import samples,rb_value,Force
    from gto.qualification.action_native import interval
    from gto.qualification.evaluate import atomic
    from gto.qualification.variance_study import compressed
    from gto.native.training import NativeGame
    out=study.ROOT/str(seed)/'aligned-native'
    if out.exists():raise FileExistsError('immutable alignment evidence')
    out.mkdir();q,parent,identity,rng,rules,native,m=batch_final.restore(seed,'batch');legacy=cf.Policy(q,parent,dict(recipe=sha(study.ROOT/str(seed)/'batch'/'checkpoint.json')));aligned=Policy(legacy)
    assert legacy.policy_digest==json.load(open(study.ROOT/str(seed)/'batch'/'result.json'))['digest']
    board=random.Random(17182901+seed).sample(range(52),5);block=dict(pcs.block(q.lib,board,1.),stratum='mapping-audit');snap=cf.next_bank(q,[block],parent);pi=snap.policy();checked=missing=mismatches=0;max_old=max_new=0.;TV=[]
    nodes=[k for k,n in enumerate(q.nodes) if n['actor']>=0 and n['round']>0]
    # Causal decoder audit, not target probability coverage or BR sampling.
    chosen=sorted(random.Random(17182911+seed).sample(nodes,min(128,len(nodes))))
    for k in chosen:
        n=q.nodes[k]
        for h in range(0,1081,67):
            o=observation(q.nodes,k,rules,block['holes'][h],board);at=snap.active[0,k,h];weights=dict(zip(n['native_actions'],pi[at:at+len(n['children'])]));expected=np.array([weights.get(a,0.) for a in o.actions]);old=np.array(legacy.row(o,True));new=np.array(aligned.row(o,True));e=float(np.max(abs(new-expected)));a=float(np.max(abs(old-expected)));checked+=1;missing+=key(legacy,o,k) not in legacy.base.lookup[k];mismatches+=a>1e-10;max_old=max(max_old,a);max_new=max(max_new,e);TV.append(.5*float(abs(old-expected).sum()))
    if max_new>1e-10:raise ValueError('native and kernel prior still disagree')
    atomic(out/'decoder-oracle.json',dict(seed=17182901+seed,board=board,checked_rows=checked,unindexed_rows=missing,legacy_mismatch_rows=mismatches,max_legacy_probability_error=max_old,max_aligned_probability_error=max_new,mean_legacy_TV=float(np.mean(TV)),old_digest=legacy.policy_digest,new_digest=aligned.policy_digest,selection=False,scope='same support, causal private/public key, exact kernel snapshot; NOT full native quality'))
    del snap,pi;gc.collect();reports=[];rows=[];names=probes.KINDS[:5]+['open4p5','open49','open49p5'];signs=probes.SIGNS[:5]+[1,1,1];delta=.001/200
    for name,p in [('legacy',legacy),('aligned',aligned)]:
        policies=[p,*probes.probes(p)[:5],Force(p,11),Force(p,100),Force(p,101)];values=[[] for _ in policies];start=time.monotonic()
        for deck,tape in samples(17183001,4096):
            for policy,row in zip(policies,values):row.append(rb_value(policy,native,NativeGame([100,100]),deck,tape,m))
        rows.append(values);reports.append(dict(mode=name,digest=p.policy_digest,EV=interval(values[0],-50,50,delta),gains={k:interval([s*(a-b) for a,b in zip(x,values[0])],-100,100,delta) for k,s,x in zip(names,signs,values[1:])},seconds=time.monotonic()-start))
        atomic(out/f'{name}.json',reports[-1])
    paired=dict(EV=interval([a-b for a,b in zip(rows[1][0],rows[0][0])],-100,100,delta),gains={k:interval([s*((a-b)-(c-d)) for a,b,c,d in zip(x,rows[1][0],y,rows[0][0])],-200,200,delta) for k,s,x,y in zip(names,signs,rows[1][1:],rows[0][1:])})
    compressed(out/'values.json.gz',dict(seed=17183001,n=4096,values=rows,digests=[r['digest'] for r in reports]))
    atomic(out/'result.json',dict(reports=reports,paired=paired,n=4096,world_seed=17183001,family=.999,events=200,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,source_sha=sha(Path(__file__)),full_native_BR_upper=None,formal_pass=0,selection=False))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);a=p.parse_args();run(a.seed)
