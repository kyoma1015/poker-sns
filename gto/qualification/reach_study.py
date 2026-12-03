"""Same-budget target-support proposal test on 3/6/9 owners; no cap increase."""
import argparse, collections, copy, gzip, json, random, resource, time
from pathlib import Path
import numpy as np
from gto.qualification.reach_sparse import ReachSparse
from gto.qualification.multiplayer_joint import SparseJoint, Joint, expanded_decks, path_br
from gto.qualification.integrated_multiplayer_study import restore as oldrestore
from gto.qualification.build import load
from gto.qualification.multiplayer_scope import replay, OfflineProfile
from gto.qualification.multiplayer_joint import scoped_actions, sparse_key
from gto.qualification.action_native import interval
from gto.qualification.native_mccfr import digest
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha
from gto.native.training import NativeGame
ROOT=Path('docs/qa/release-path-20261203/multiplayer')


def make(native,n,seed,mode):
    cls=SparseJoint if mode=='control' else ReachSparse
    if n==3:return cls(native,NativeGame([24,22,20]),seed=seed,decks=expanded_decks(3),weights=[.25]*4,average_mode='lazy',max_infosets=20000,max_nodes=20000,max_seconds=5)
    old,game=oldrestore(native,n,seed,1);state=old.state();q=cls(native,game,seed=seed,average_mode='lazy',max_infosets=20000,max_nodes=20000,max_seconds=5)
    q.identity['migration']=dict(old_digest=state['digest'],scope='exact old R/A/actions/lazy metadata/RNG; changed sampling proposal only')
    state['identity']=q.identity;state['digest']=digest({k:v for k,v in state.items() if k!='digest'});q.restore(state)
    return q


def run(n,seed):
    out=ROOT/f'{n}max-{seed}'
    if out.exists():raise FileExistsError('immutable N study')
    out.mkdir(parents=True);_,native=load('/tmp/native-qualification');solvers=[];records=[]
    for mode in ('control','positive'):
        q=make(native,n,seed,mode);initial=q.t;cpu=0.;rows=[];stop='CPU_BUDGET'
        while cpu<5:
            tick=time.process_time()
            try:r=q.step()
            except ValueError as error:cpu+=time.process_time()-tick;stop=str(error);break
            cpu+=time.process_time()-tick;rows.append(r)
        q.export(out/f'{mode}.json.gz');before=q.state();other=make(native,n,seed,mode);other.restore(before)
        try:
            q.step();other.step();assert q.state()==other.state();replay_ok=True
        except ValueError:
            assert q.state()==before and other.state()==before;replay_ok='budget rollback exact'
        q.restore(before)
        distribution=collections.Counter();zero=0;cells=0;uniform=0
        for k,v in q.R.items():
            info=json.loads(k);distribution[len(info['history'])]+=1;cells+=len(v)
            if sum(v)>0:zero+=sum(x==0 for x in v)
            else:uniform+=1
        row=dict(mode=mode,initial_t=initial,updates=q.t-initial,CPU=cpu,nodes=sum(x['nodes'] for x in rows),rows=len(q.R),scalars=cells,zero_target_actions=int(zero),uniform_rows=uniform,history_depth_counts=dict(distribution),stop=stop,next_step_replay=replay_ok,digest=q.policy_digest,max_CF_scale=max((x['max_CF_scale'] for x in rows),default=0),checkpoint_sha=sha(out/f'{mode}.json.gz'))
        if n==3:
            joint=Joint(native,q.game,expanded_decks(3),[.25]*4,max_nodes=5000,action_scope='preflop');pi=joint.policy();sp=q.policy()
            for k in pi:pi[k]=sp.get(k,np.ones(len(pi[k]))/len(pi[k]))
            gains=[path_br(joint,pi,p)-float((joint.weights@joint.values(pi)[0])[p]) for p in range(3)];row['exact_finite_gains']=gains;row['exact_finite_sum_gain']=sum(gains)
        records.append(row);solvers.append(q);atomic(out/'training.json',dict(records=records,full_native_BR_upper=None,formal_pass=0));print(json.dumps(dict(players=n,seed=seed,**row)),flush=True)
    game=solvers[0].game;profiles=[q.profile() for q in solvers];probes=[]
    for q in solvers:
        pi=q.policy()
        def provider(o,pi=pi):
            acts=scoped_actions(o,'preflop');p=pi.get(sparse_key(o),np.ones(len(acts))/len(acts))
            if o.actor==2 and o.round==0 and not any(h[1]==2 for h in o.history):
                raises=[a for a in o.actions if a>1]
                if raises:return {min(raises):1.}
            return dict(zip(acts,p.tolist()))
        probes.append(OfflineProfile(game,provider,players=n,provider_digest=digest(dict(base=q.policy_digest,probe='seat2-first-native-minraise'))))
    values=[[] for _ in range(4)];rng=random.Random(17181901+n);start=time.process_time()
    for _ in range(512):
        deck=rng.sample(range(52),52);tape=rng.getrandbits(128)
        for profile,row in zip(profiles+probes,values):row.append(np.array(replay(native,game,profile,deck=deck,seed=tape)['net_chips'])/2)
    total=sum(game.stacks)/2;delta=.001/200
    atomic(out/'evaluation.json',dict(seed=17181901+n,n=512,family=.999,profiles=[dict(mode=mode,seat_EV=[interval([v[p] for v in values[i]],-game.stacks[p]/2,total-game.stacks[p]/2,delta) for p in range(n)],seat2_minraise_gain=interval([a[2]-b[2] for a,b in zip(values[i+2],values[i])],-total,total,delta)) for i,mode in enumerate(('control','positive'))],paired_EV_delta=[interval([a[p]-b[p] for a,b in zip(values[1],values[0])],-total,total,delta) for p in range(n)],CPU=time.process_time()-start,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,full_native_BR_upper=None,formal_pass=0))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--players',type=int,choices=[3,6,9],required=True);p.add_argument('--seed',type=int,required=True);a=p.parse_args();run(a.players,a.seed)
