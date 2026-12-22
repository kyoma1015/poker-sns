"""Actual selected-CP replay, conditional range audit and fresh usage diagnostic."""
import argparse,collections,hashlib,itertools,json
from pathlib import Path
import numpy as np
from gto.abstract import model
from gto.qualification import warm_response as w,integrated_precision as precision,terminal_call,public_stream_batch as chance,aligned_policy
from gto.qualification.policy import act,sha
from gto.qualification.native_mccfr import betting
from gto.qualification.sparse_study import samples,rb_value
from gto.qualification.evaluate import atomic
from gto.native.training import NativeGame


def run(seed,fixed_only=False,with_fixed=False):
    out=w.ROOT/str(seed)/'warm-response';q,parent,rng,rules,native,m,state=w.restore(seed,'best');point=state['best'];p=w.policy(q,parent,seed,point['draws'],point['mode']);final=json.load(open(out/'best-final.json'))
    assert p.policy_digest==final['digest']
    if fixed_only:
        from gto.qualification.fixed_attack import evaluate
        return evaluate(p,native,m,out/'fixed-attacks')
    classes=model.classes();cid={tuple(sorted(h)):i for i,g in enumerate(classes) for h in g};contexts={};folds=0
    for name,prefix in [('rfi',[]),('vs_open3p5',[9]),('vs_3bet10p5',[8,23]),('vs_4bet_jam',[8,23,102])]:
        b,hero,L,C=(terminal_call.tables(p,rules,prefix) if name=='vs_4bet_jam' else precision.tables(p,rules,prefix));rows={}
        for label,g in zip(model.CLASSES,classes):
            own=g[0];ids=[cid[x] for x in itertools.combinations([c for c in range(52) if c not in own],2)];Z=float(L[ids].sum());ownreach=1.;test=betting(rules)
            for a in prefix:
                if test.actor==hero:
                    o=__import__('gto.qualification.public_response',fromlist=['observe']).observe(test,own,[]);ownreach*=p.row(o,True)[o.actions.index(a)]
                act(test,a)
            # Z>0 defines counterfactual range even when hero's own sigma reach0.
            rows[label]=dict(opponent_history_mass=Z/1225,hero_own_history_reach=ownreach,counterfactual_fold_EV=-b.live[hero]/2 if Z>0 else None,actual_conditional_EV_defined=bool(Z>0 and ownreach>0),status='NONZERO_OPPONENT_RANGE' if Z>0 else 'UNKNOWN_ZERO_OPPONENT_RANGE',formal_pass=False)
            folds+=int(Z>0)
        contexts[name]=dict(prefix=prefix,nonzero_opponent_range=sum(r['opponent_history_mass']>0 for r in rows.values()),zero_own_reach=sum(r['hero_own_history_reach']==0 for r in rows.values()),rows=rows)
    atomic(out/'range-and-fold.json',dict(digest=p.policy_digest,contexts=contexts,exact_counterfactual_fold_cells=folds,formal_precision_cells=0,other_action_EV='UNKNOWN',source_sha=sha(Path(__file__))))
    counts={r:collections.Counter() for r in range(4)}
    class Audit:
        def row(self,o,average=False):
            c=counts[o.round];c['queries']+=1;k=p.base.known.get((o.round,tuple(tuple(h[:3]) for h in o.history)))
            if k is None:c['offtree']+=1
            else:
                information=aligned_policy.key(p.original,o,k);at=p.base.lookup[k].get(information)
                if at is None:c['aligned_unlearned_prior']+=1
                else:
                    size=len(q.nodes[k]['children']);R=q.R[at:at+size];A=q.A[at:at+size];c['indexed']+=1;c['nonzero_R_row']+=int(np.any(R>0));c['nonzero_historical_A_row']+=int(np.any(A>0));used=A if point['mode']=='historical' else R;c['selected_matrix_zero_uses_prior']+=int(not np.any(used>0))
            return p.row(o,True)
    for deck,tape in samples(17183601,1024):rb_value(Audit(),native,NativeGame([100,100]),deck,tape,m)
    atomic(out/'usage.json',dict(digest=p.policy_digest,mode=point['mode'],world_seed=17183601,n=1024,counts={r:dict(c) for r,c in counts.items()},interpretation='R and historicalA coverage measured separately; current mode does not serve historicalA; unlearned prior is never quality proof',selection=False))
    draw=rng.getrandbits(64);assert draw==final['next_step']['draw'];n=w.cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();assert w.old.hashes(n)==final['next_step']['array_hashes']
    del n
    atomic(out/'replay.json',dict(actual_computational_checkpoint_restore=True,all4_arrays_and_next_fresh_RNG_exact=True,all4_next_arrays_SHA_exact=True,digest=p.policy_digest,best_updates=len(point['draws']),last_updates=len(state['last']['draws']),numeric_shards_saved=False,source_sha=sha(Path(__file__))))


    if with_fixed:
        import gc
        gc.collect()
        from gto.qualification.fixed_attack import evaluate
        evaluate(p,native,m,out/'fixed-attacks')


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seed',type=int,required=True);a.add_argument('--fixed-only',action='store_true');a.add_argument('--with-fixed',action='store_true');v=a.parse_args();run(v.seed,v.fixed_only,v.with_fixed)
