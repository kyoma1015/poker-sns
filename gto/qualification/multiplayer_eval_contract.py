"""Read-only all-seat fixed-deviation evaluation; never trains or certifies NLH.

Paired iid full52-permutation rollouts measure a FIXED unilateral attacker, not BR.
The separate finite-game path oracle excludes clairvoyant hidden-world decisions.
Caller must enforce a process wall limit; cooperative limits cannot stop a provider.
"""
import hashlib,json,math,random,resource,time
from pathlib import Path
from gto.qualification.multiplayer_scope import OfflineProfile,checked_config,replay


def _sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def _digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def _composed(game,base,attacker,owner):
    """Only the selected seat deviates; providers still see own/public Observation."""
    def provider(o):
        return (attacker if o.actor==owner else base).response.provider(o)
    pin=dict(base=base.identity,attacker=attacker.identity,owner=owner)
    return OfflineProfile(game,provider,players=base.players,provider_digest=_digest(pin))


def evaluate(native,game,base,attackers,*,worlds,seed,verify_unchanged,
             alpha=.001,max_seconds=120,max_steps=512):
    """All requested seats, SAME deck/action seed for baseline and each attacker.

    Bound uses the full known chip-payoff range, never observed sample min/max.
    RNG is evaluation-local. No asset IO, state restore, optimization or row creation.
    Incomplete paired worlds are discarded. Complete worlds remain a time-selected
    pilot: a stopped run reports no fixed-sample confidence interval.
    """
    cfg=checked_config(game);n=game.num_players();bb=cfg['rules']['bb']
    if (type(worlds) is not int or not 1<=worlds<=4096 or type(seed) is not int
        or not callable(verify_unchanged) or not isinstance(attackers,dict) or not attackers
        or any(type(p) is not int or not 0<=p<n for p in attackers)
        or type(alpha) not in (int,float) or not 0<alpha<1
        or type(max_seconds) not in (int,float) or not 0<max_seconds<=120
        or type(max_steps) is not int or not 1<=max_steps<=10000):
        raise ValueError('explicit bounded all-seat evaluator contract required')
    base.validate_game(game)
    for profile in attackers.values():profile.validate_game(game)
    identities=dict(base=base.identity,attackers={str(p):v.identity for p,v in sorted(attackers.items())},
        game=cfg,source_sha256=_sha(__file__),native_sha256=_sha(native.__file__),seed=seed,
        worlds=worlds,alpha=alpha,max_steps=max_steps,max_seconds=max_seconds)
    original=_digest(identities);verify_unchanged()
    profiles={p:_composed(game,base,a,p) for p,a in sorted(attackers.items())}
    rng=random.Random(seed);total=sum(cfg['stacks'])/bb;data={p:[] for p in profiles}
    cpu=time.process_time();wall=time.monotonic();calls=0;decks_hash=hashlib.sha256();completed=0
    def check():
        verify_unchanged()
        now=dict(base=base.identity,attackers={str(p):v.identity for p,v in sorted(attackers.items())},
            game=checked_config(game),source_sha256=_sha(__file__),native_sha256=_sha(native.__file__),seed=seed,
            worlds=worlds,alpha=alpha,max_steps=max_steps,max_seconds=max_seconds)
        if _digest(now)!=original:raise ValueError('evaluation identity changed')
    for _ in range(worlds):
        if time.monotonic()-wall>=max_seconds:break
        deck=list(range(52));rng.shuffle(deck);action_seed=rng.getrandbits(128)
        ref=replay(native,game,base,deck=deck,seed=action_seed,max_steps=max_steps);calls+=1
        pending={}
        for p,profile in profiles.items():
            if time.monotonic()-wall>=max_seconds:break
            changed=replay(native,game,profile,deck=deck,seed=action_seed,max_steps=max_steps);calls+=1
            pending[p]=(changed['net_chips'][p]-ref['net_chips'][p])/bb
            if not -total<=pending[p]<=total:raise ValueError('native payoff outside certified range')
        check()
        if len(pending)!=len(profiles):break
        completed+=1;decks_hash.update(bytes(deck));decks_hash.update(action_seed.to_bytes(16,'big'))
        for p,v in pending.items():data[p].append(v)
    check();fixed=completed==worlds
    rows=[]
    for p,x in data.items():
        mean=math.fsum(x)/len(x) if x else None
        radius=2*total*math.sqrt(math.log(2*len(profiles)/alpha)/(2*len(x))) if fixed else None
        interval=[max(-total,mean-radius),min(total,mean+radius)] if radius is not None else None
        rows.append(dict(owner=p,paired_worlds=len(x),fixed_attack_gain_bb=mean,
            family_confidence_interval_bb=interval,BR_gain_lower_from_fixed_attack_bb=max(0.,interval[0]) if interval else None))
    return dict(schema='all-seat-paired-fixed-deviation-v1',identity=identities,identity_sha256=original,
        status='FIXED_SAMPLE_COMPLETE' if fixed else 'RESOURCE_STOP_PILOT_NO_CI',players=n,
        chance_law='iid uniform full52 permutations; evaluation-local seeded PRNG',
        pair_law='same deck and action RNG seed, only owner provider replaced',results=rows,
        completed_worlds=completed,requested_worlds=worlds,native_replays=calls,
        deck_seed_sha256=decks_hash.hexdigest(),cpu_seconds=time.process_time()-cpu,
        wall_seconds=time.monotonic()-wall,process_lifetime_peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
        RSS_scope='Linux process lifetime peak, not per-function increment',
        confidence_scope='fixed-sample bounded Hoeffding with union over requested owners; no BR upper',
        full_native_BR_upper=None,full_native_NashConv_upper=None,formal_precision_cells=0,
        ordinary_registry_admission=False,formal_acceptance_complete=0,learning_updates=0)


def finite_oracle(q,pi,*,verify_unchanged,max_terminal_paths=50000):
    """Existing independent terminal path oracle, not full52-chance certification."""
    from gto.qualification.multiplayer_joint import path_br,path_oracle
    cfg=checked_config(q.game);n=q.game.num_players()
    if (not callable(verify_unchanged) or type(max_terminal_paths) is not int
        or not 1<=max_terminal_paths<=50000 or q.N!=n
        or q.W*sum(node['actor']<0 for node in q.nodes)>max_terminal_paths):
        raise ValueError('bounded finite terminal-path oracle required')
    if set(pi)!=set(q.actions):raise ValueError('all finite infosets required')
    for key,row in pi.items():
        if len(row)!=len(q.actions[key]) or any(not math.isfinite(float(x)) or x<0 for x in row) or abs(math.fsum(row)-1)>1e-12:
            raise ValueError('normalized finite legal rows required')
    identity=dict(game=q.identity,policy={k:list(map(float,v)) for k,v in pi.items()},source_sha256=_sha(__file__))
    pin=_digest(identity)
    verify_unchanged();cpu=time.process_time();ev=path_oracle(q,pi)['EV'];br=[path_br(q,pi,p) for p in range(n)]
    verify_unchanged()
    if _digest(dict(game=q.identity,policy={k:list(map(float,v)) for k,v in pi.items()},source_sha256=_sha(__file__)))!=pin:raise ValueError('finite identity changed')
    gains=[b-float(v) for b,v in zip(br,ev)]
    if min(gains)<-1e-9:raise ValueError('independent BR below supplied profile')
    return dict(schema='all-seat-finite-path-oracle-v1',players=n,config=cfg,identity=identity,identity_sha256=pin,
        finite_EV_bb=ev.tolist(),finite_BR_bb=br,finite_unilateral_gain_bb=gains,
        sum_finite_unilateral_gain_bb=math.fsum(gains),cpu_seconds=time.process_time()-cpu,
        chance_scope='explicit finite Joint deck law only; NOT full52 chance',
        infoset_rule='opponent reach and hidden-world mass integrated before shared-action max',
        full_native_BR_upper=None,full_native_NashConv_upper=None,ordinary_registry_admission=False,
        formal_acceptance_complete=0,learning_updates=0)


def sparse_finite_oracle(sparse,q,*,verify_unchanged,max_terminal_paths=50000):
    """Freeze sparse all-seat response into an independent finite native BR tree.

    No collect/step/new sparse rows. The evaluation deck law is q's explicit law,
    not a full52 certificate. Original unseen-row uniform prior remains explicit.
    Missing actions in the evaluation tree fail, never project/renormalize them.
    """
    from gto.qualification.public_response import Observation
    if not callable(verify_unchanged):raise ValueError('unchanged verifier required')
    if checked_config(sparse.game)!=checked_config(q.game) or sparse.N!=q.N:
        raise ValueError('sparse/native evaluation game mismatch')
    if sparse.identity['native_binary_sha256']!=q.identity['native_binary_sha256']:
        raise ValueError('source native binary mismatch')
    if verify_unchanged() is False:raise ValueError('unchanged verifier rejected sparse evaluation')
    before=sparse.state()['digest'];profile=sparse.profile();pi={}
    for key,actions in q.actions.items():
        row=json.loads(key)
        for field in ('own','board','remaining','street','live','dead','folded','actions'):row[field]=tuple(row[field])
        row['history']=tuple(tuple(h) for h in row['history'])
        obs=Observation(**row);weights=profile.response.provider(obs)
        if (not isinstance(weights,dict) or any(type(a) is not int or a not in actions for a,w in weights.items() if w)
            or any(not math.isfinite(float(w)) or w<0 for w in weights.values())
            or abs(math.fsum(weights.values())-1)>1e-12):
            raise ValueError('finite action tree does not cover frozen sparse response')
        import numpy as np
        pi[key]=np.asarray([float(weights.get(a,0)) for a in actions])
    def unchanged():
        if verify_unchanged() is False:raise ValueError('unchanged verifier rejected sparse evaluation')
        if sparse.state()['digest']!=before:raise ValueError('sparse arrays/RNG/rows changed')
    result=finite_oracle(q,pi,verify_unchanged=unchanged,max_terminal_paths=max_terminal_paths)
    result.update(sparse_state_digest=before,sparse_policy_digest=profile.identity['provider_digest'],
        sparse_rows_before=len(sparse.actions),sparse_rows_after=len(sparse.actions),
        prior_scope='original SparseJoint unseen-row uniform prior; no evaluator fallback',
        evaluation_law_scope='declared finite native deck law, independent of sparse training draws')
    return result
