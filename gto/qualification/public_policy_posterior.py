"""Causal factors and exact HU/uniform/sparse multiway public posteriors.
No snapshot IO. Nonuniform N-player disjoint matching is UNKNOWN, never replaced
by independent marginal products. Tables stay internal; summary is aggregate.
"""
import itertools,json,hashlib,time,math,inspect
from fractions import Fraction as F
from pathlib import Path
from gto.qualification.multiplayer_joint import observation
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.frozen_all_action_ev import exact_row
from gto.qualification.nonterminal_ev import BlockerIndex
from gto.qualification.residual_eval.rational_wire import parse,text


def build(native,game,policy,events,*,policy_digest,verify,pairs=None,seconds=30,max_policy_rows=50000,forced_actions=()):
    cfg=checked_config(game);n=game.num_players();events=tuple(tuple(e) for e in events)
    if cfg['fixture'] is not None:raise ValueError('full52 physical private prior required')
    if (not callable(verify) or policy.policy_digest!=policy_digest or type(seconds) not in (int,float)
        or not math.isfinite(seconds) or not 0<seconds<=60 or type(max_policy_rows) is not int or not 1<=max_policy_rows<=100000
        or len(events)>1024 or any(len(e)!=2 or e[0] not in ('card','action') or type(e[1]) is not int for e in events)):
        raise ValueError('bounded verified public history required')
    board=tuple(v for k,v in events if k=='card')
    if len(board) not in (0,3,4,5) or len(set(board))!=len(board) or any(not 0<=c<52 for c in board):raise ValueError('public board cards')
    full=tuple(itertools.combinations([c for c in range(52) if c not in board],2))
    pairs=full if pairs is None else tuple(tuple(h) for h in pairs)
    if not pairs or len(set(pairs))!=len(pairs) or any(len(h)!=2 or any(type(c) is not int for c in h) or not 0<=h[0]<h[1]<52 or set(h)&set(board) for h in pairs):raise ValueError('unique board-compatible hands')
    forced_actions=tuple(forced_actions)
    if len(set(forced_actions))!=len(forced_actions) or any(type(i) is not int or not 0<=i<len(events) or events[i][0]!='action' for i in forced_actions):raise ValueError('explicit legal action interventions')
    started=time.monotonic();deadline=started+seconds;reads=0;token=getattr(policy.row,'__func__',policy.row)
    provider=inspect.getsourcefile(policy.row)
    if not provider:raise ValueError('provider source required')
    pins={k:hashlib.sha256(Path(v).read_bytes()).hexdigest() for k,v in {'engine':__file__,'provider':provider,'exact_row':inspect.getsourcefile(exact_row),'observation':inspect.getsourcefile(observation)}.items()}
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError('public posterior cooperative deadline')
        if policy.policy_digest!=policy_digest or getattr(policy.row,'__func__',policy.row) is not token:raise ValueError('provider changed')
    def witness():
        if verify() is False:raise ValueError('state witness rejected')
        guard()
    def public(a):return tuple(json.dumps(a[k],sort_keys=True) for k in ('actor','done','board','round','price','last_full','remaining','street','live','dead','folded','history'))
    witness();trace_reference=None;final_reference=None;factors=[]
    try:
        for owner in range(n):
            rows={}
            for hand in pairs:
                guard();pool=iter(c for c in range(52) if c not in board and c not in hand)
                holes=[hand if p==owner else (next(pool),next(pool)) for p in range(n)]
                s=native.NativeState(game)
                for h in holes:
                    for c in h:s.apply_action(c)
                weight=F(1);trace=[]
                for event_index,(kind,value) in enumerate(events):
                    guard();trace.append(public(s.audit()))
                    if kind=='card':
                        if not s.is_chance_node() or value not in s.legal_actions():raise ValueError('illegal public card')
                    else:
                        if s.is_chance_node() or s.is_terminal() or value not in s.legal_actions():raise ValueError('illegal public action')
                        o=observation(s)
                        if o.actor==owner and event_index not in forced_actions:
                            if reads>=max_policy_rows:raise ValueError('public posterior policy-row budget')
                            reads+=1;weight=parse(weight*exact_row(policy,o)[o.actions.index(value)]);guard()
                    s.apply_action(value)
                final=public(s.audit())
                if trace_reference is None:trace_reference=trace;final_reference=final
                if trace!=trace_reference or final!=final_reference:raise ValueError('private cards changed public replay')
                rows[hand]=weight
            factors.append(rows)
        if hashlib.sha256(Path(provider).read_bytes()).hexdigest()!=pins['provider']:raise ValueError('provider source changed')
        ident=dict(game=cfg,events=events,forced_actions=forced_actions,posterior_semantics='observed history likelihood with explicit do-action interventions excluded',policy_digest=policy_digest,native_sha256=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest(),sources=pins,
            private_scope='all board-compatible hands' if set(pairs)==set(full) else 'explicit restricted private support',
            prior='uniform physical disjoint private assignments; public-card likelihood cancels uniformly',
            final_public_state_SHA=hashlib.sha256(repr(final_reference).encode()).hexdigest())
        result=Posterior(factors,ident,check=guard);result.policy_rows=reads;result.wall_seconds=time.monotonic()-started
    finally:witness()
    return result


class Posterior:
    def __init__(self,factors,identity,*,check=lambda:None):
        self.factors=tuple({tuple(h):parse(w) for h,w in row.items()} for row in factors);self.identity=identity
        if any(w<0 for row in self.factors for w in row.values()):raise ValueError('nonnegative likelihood')
        self._indexes={};self.Z=None;self.uniform=False;self.sparse_exact=False;self._three={};self._check=check;self.partition_diagnostics={};self.partition_blocker=None;self.normalizer_interval=None;self.normalizer_error_terms=None
        if len(factors)==2:self.Z=self.conditional_mass(0)
        elif identity.get('private_scope')=='all board-compatible hands':
            board=tuple(v for k,v in identity['events'] if k=='card');m=52-len(board)
            if all(len(set(row.values()))==1 for row in self.factors):
                z=F(1)
                for i,row in enumerate(self.factors):z=parse(z*next(iter(row.values()))*math.comb(m-2*i,2))
                self.Z=z;self.uniform=True
        if len(factors)>2 and self.Z is None and math.prod(sum(w>0 for w in row.values()) for row in self.factors)<=20000:
            self.sparse_exact=True;self.Z=self._sparse_mass(0,None)
        if len(factors)==3 and self.Z is None:
            from gto.qualification.three_hand_partition import PartitionBudget
            try:self.Z=self._three_mass(0,None)
            except PartitionBudget as e:self.partition_blocker=str(e)
        if self.Z is None:
            from gto.qualification.three_hand_partition import matching_interval
            self.normalizer_interval,self.normalizer_error_terms=matching_interval(self.factors,check=self._check)
        else:self.normalizer_interval=(self.Z,self.Z)
    def _three_mass(self,hero,own):
        from gto.qualification.three_hand_partition import complement
        if hero not in self._three:
            others=[i for i in range(3) if i!=hero]
            self._three[hero],self.partition_diagnostics[hero]=complement(self.factors[others[0]],self.factors[others[1]],check=self._check)
        allowed=self.factors[hero] if own is None else dict.fromkeys(tuple(h) for h in own)
        self._check()
        return sum((self.factors[hero].get(h,F(0))*self._three[hero][h] for h in allowed),F(0))
    def joint_mass(self,hands):
        if len(hands)!=len(self.factors) or len(set(c for h in hands for c in h))!=2*len(hands):return F(0)
        mass=F(1)
        for row,h in zip(self.factors,hands):mass=parse(mass*row.get(tuple(h),F(0)))
        return mass
    def _sparse_mass(self,hero,own):
        allowed=None if own is None else set(tuple(h) for h in own)
        rows=[tuple((h,w) for h,w in row.items() if w and (i!=hero or allowed is None or h in allowed)) for i,row in enumerate(self.factors)]
        def walk(i,used):
            if i==len(rows):return F(1)
            total=F(0)
            for h,w in rows[i]:
                bits=(1<<h[0])|(1<<h[1])
                if not used&bits:total=parse(total+w*walk(i+1,used|bits))
            return total
        return walk(0,0)
    def conditional_mass(self,hero,own=None):
        if type(hero) is not int or not 0<=hero<len(self.factors):raise ValueError('owner')
        allowed=tuple(self.factors[hero] if own is None else dict.fromkeys(tuple(h) for h in own))
        if len(self.factors)==2:
            other=1-hero
            if other not in self._indexes:self._indexes[other]=BlockerIndex(tuple(self.factors[other]),tuple(self.factors[other].values()))
            return self._indexes[other].mass({'query':allowed},self.factors[hero])['query']
        if self.uniform:
            board=tuple(v for k,v in self.identity['events'] if k=='card');m=52-len(board);z=F(1)
            for i,row in enumerate(self.factors):z=parse(z*next(iter(row.values())))
            z*=sum(h in self.factors[hero] for h in allowed)
            for i in range(len(self.factors)-1):z*=math.comb(m-2-2*i,2)
            return parse(z)
        if self.sparse_exact:return self._sparse_mass(hero,allowed)
        if len(self.factors)==3 and self.partition_blocker is None:return self._three_mass(hero,allowed)
        raise ValueError('nonuniform multiway matching normalizer UNKNOWN')
    def iter_joint(self,hero=0,own=None):
        allowed=tuple(self.factors[hero] if own is None else dict.fromkeys(tuple(h) for h in own));z=self.conditional_mass(hero,allowed)
        if not z:raise ValueError('undefined zero conditional reach')
        allowed_set=set(allowed)
        choices=[tuple(h for h,w in row.items() if w and (i!=hero or h in allowed_set)) for i,row in enumerate(self.factors)]
        def walk(i,hands,used,weight):
            if i==len(choices):yield tuple(hands),parse(weight/z);return
            for h in choices[i]:
                if not used.intersection(h):yield from walk(i+1,hands+[h],used|set(h),parse(weight*self.factors[i][h]))
        yield from walk(0,[],set(),F(1))
    def fingerprint(self):
        h=hashlib.sha256(json.dumps(dict(identity=self.identity,normalizer=text(self.Z) if self.Z is not None else None,uniform=self.uniform),sort_keys=True).encode())
        for row in self.factors:
            for hand,w in sorted(row.items()):h.update(bytes(hand));h.update(text(w).encode());h.update(b'\0')
        return h.hexdigest()
    def summary(self):
        return dict(schema='causal-public-posterior-v1',identity=self.identity,posterior_sha256=self.fingerprint(),players=len(self.factors),
            positive_hands=[sum(w>0 for w in row.values()) for row in self.factors],
            normalizer=text(self.Z) if self.Z is not None else None,
            normalizer_interval=[text(v) for v in self.normalizer_interval],
            collision_union_bound_terms=None if self.normalizer_error_terms is None else [dict(seats=[i,j],unnormalized_mass_upper=text(v)) for i,j,v in self.normalizer_error_terms['pair_contributions']],
            normalizer_scope='unnormalized action-likelihood partition over legal private assignments given board',
            normalizer_status='EXACT' if self.Z is not None else 'UNKNOWN_NONUNIFORM_MULTIWAY_MATCHING',
            dense_three_occupancy=bool(self._three),partition_diagnostics=self.partition_diagnostics,partition_blocker=self.partition_blocker,
            sparse_exact_matching=self.sparse_exact,sparse_matching_product_cap=20000,
            policy_rows=getattr(self,'policy_rows',None),wall_seconds=getattr(self,'wall_seconds',None),
            independent_marginal_approximation=False,pure_fixed_provider_external_obligation=True,caller_full_source_pin_required=True,formal_pass=False)
