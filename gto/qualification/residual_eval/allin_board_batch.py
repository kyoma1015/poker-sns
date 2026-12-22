"""Bounded deterministic unordered-board integration for forced HU showdown.

Use only original preflop decompositions. All-in leaves have no further
decisions: order of the five public cards is immaterial to rank7 settlement.
Every compatible private pair has exactly C(48,5) boards. Partial board
coverage is never extrapolated. No protected restore or registry admission.
"""
from fractions import Fraction as F
from itertools import combinations
from math import comb, gcd
from pathlib import Path
import hashlib
import time

from gto.qualification import nonterminal_ev as n
from . import residual_rollout as old, rational_wire as wire, board_shard_contract as shards, allin_board_math, allin_integer_kernel
from .allin_board_math import combine
from . import native_rank_order, suit_orbit_rank

TOTAL = comb(52,5)
PRIVATE_BOARD_COUNT = comb(48,5)
STRIDE = 104729
LEGACY_ORDER = 'coprime-lexicographic-v1'


def board_at(index):
    """Unrank a lexicographic board; stride is a permutation of all boards."""
    if type(index) is not int or not 0<=index<TOTAL or gcd(STRIDE,TOTAL)!=1:
        raise ValueError('unique bounded board index')
    index = index*STRIDE % TOTAL
    out=[];start=0
    for remaining in range(4,-1,-1):
        for c in range(start,52-remaining):
            count=comb(51-c,remaining)
            if index<count:
                out.append(c);start=c+1;break
            index-=count
        else:raise ValueError('board unrank failed')
    return tuple(out)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def law_identity(q):
    """Hash the exact reach law without exposing the private vectors."""
    def weight(x):
        return wire.text(shards.number(x))
    leaves=[]
    for l in q.leaves:
        leaves.append(shards.digest(dict(ident=l.ident,prefix=list(l.prefix),kind=l.kind,
            coefficients=None if l.coefficients is None else list(map(weight,l.coefficients)),
            own=[[list(h),weight(w)] for h,w in sorted(l.own.items())],
            opponent=list(map(weight,l.opponent)))))
    return shards.digest(dict(digest=q.digest,hero=q.hero,identity=q.identity,target=q.target,
        groups={k:sorted(hs) for k,hs in q.groups.items()},pairs=list(q.pairs),leaves=leaves,bb=q.bb,
        support=list(map(weight,q.support)),den={k:weight(x) for k,x in q.den.items()},
        terminal={k:weight(x) for k,x in q.terminal.items()},terminal_mass={k:weight(x) for k,x in q.terminal_mass.items()}))


def engine_identity(board_order=LEGACY_ORDER):
    if board_order not in (LEGACY_ORDER,suit_orbit_rank.ORDER):raise ValueError('explicit board ordering')
    identity=dict(order=board_order,stride=STRIDE,total=TOTAL,
        private_board_count=PRIVATE_BOARD_COUNT,batch=sha(__file__),arithmetic=sha(allin_board_math.__file__),
        contract=sha(shards.__file__),wire=sha(wire.__file__),integer_kernel=sha(allin_integer_kernel.__file__),rank_order=sha(native_rank_order.__file__))
    if board_order==suit_orbit_rank.ORDER:identity['orbit_source']=sha(suit_orbit_rank.__file__)
    return shards.digest(identity)


def evaluate(native,game,policy,q,*,expected_digest,verify_unchanged,max_boards=256,start_board=0,seconds=15.,
             board_order=LEGACY_ORDER,verify_rank_suit_equivariance=None):
    """One rank vector per visited board, reused across every class/all-in leaf.

    Exact original policy reach is consumed from the existing decomposition;
    caller must attest that it is the original unconditioned native result.
    The cooperative deadline is not a substitute for an outer process watchdog.
    """
    if type(max_boards) is not int or not 1<=max_boards<=4096 or type(seconds) not in (int,float) or not 0<seconds<=30 or not callable(verify_unchanged):
        raise ValueError('bounded board work and explicit frozen witness')
    if type(start_board) is not int or not 0<=start_board<TOTAL or start_board+max_boards>TOTAL:
        raise ValueError('bounded disjoint board range')
    if board_order not in (LEGACY_ORDER,suit_orbit_rank.ORDER):
        raise ValueError('explicit board ordering')
    orbit_mode=board_order==suit_orbit_rank.ORDER
    if orbit_mode and not callable(verify_rank_suit_equivariance):
        raise ValueError('native binary suit-equivariance witness required')
    if not orbit_mode and verify_rank_suit_equivariance is not None:
        raise ValueError('rank witness only for orbit mode')
    # Explicit external proof for the exact binary, not sampled policy symmetry
    # or an inference from its file name. The ordinary path remains unchanged.
    start=time.monotonic();deadline=start+seconds
    binary_sha=sha(native.__file__) if orbit_mode else None
    def suit_witness():
        if orbit_mode and (sha(native.__file__)!=binary_sha or verify_rank_suit_equivariance(binary_sha) is not True):
            raise ValueError('native rank suit-equivariance not verified')
    suit_witness()
    cfg=old._config(game)
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError('all-in board hard deadline')
        if policy.policy_digest!=expected_digest:raise ValueError('frozen policy identity changed')
        return True
    if verify_unchanged() is not True:raise ValueError('frozen witness required')
    guard()
    if q.digest!=expected_digest or q.target!='actual' or q.hero not in (0,1) or q.bb!=cfg['rules']['bb'] or q.identity.get('game')!=cfg or q.identity.get('native_SHA')!=sha(native.__file__) or q.identity.get('source_SHA')!=sha(n.__file__):
        raise ValueError('original actual native decomposition required')
    support=(F(-cfg['stacks'][q.hero],q.bb),F(cfg['stacks'][1-q.hero],q.bb))
    if tuple(q.support)!=support or set(q.groups)!=set(q.den) or set(q.terminal_mass)!=set(q.den) or set(q.terminal)!=set(q.den) or len(q.leaves)>129 or len({l.ident for l in q.leaves})!=len(q.leaves):
        raise ValueError('complete native ledger and bounded frontier')
    if len(q.pairs)!=len(set(q.pairs)) or any(len(h)!=2 or not 0<=h[0]<h[1]<52 for h in q.pairs):
        raise ValueError('unique physical opponent pairs')
    total=dict(q.terminal_mass);allin=[];eligible={k:F(0) for k in q.den}
    try:
        for l in q.leaves:
            guard()
            m=n.weighted_mass(q.groups,q.pairs,l.opponent,l.own)
            for k in total:total[k]+=m[k]
            if l.kind!='allin_showdown':continue
            s=n._state(native,game,l.prefix);a=s.audit()
            if s.is_terminal() or not s.is_chance_node() or a['board'] or any(a['dead']) or any(a['folded']) or len(a['remaining'])!=2 or len(a['live'])!=2 or sum(x>0 for x in a['remaining'])>=2 or any(a['live'][i]+a['remaining'][i]!=cfg['stacks'][i] for i in (0,1)):
                raise ValueError('forced preflop showdown ledger required')
            matched=min(a['live']);c0,c1=F(-matched,q.bb),F(2*matched,q.bb)
            if l.coefficients!=(c0,c1) or not support[0]<=c0<=c0+c1<=support[1]:
                raise ValueError('exact native matched-pot coefficients')
            allin.append(allin_integer_kernel.Prepared(l.own,dict(zip(q.pairs,l.opponent)),q.groups,c0,c1))
            for k in eligible:eligible[k]+=m[k]
        if total!=q.den:raise ValueError('original full mass partition')
        law_sha=law_identity(q)
        plan=shards.prepare(law_sha,engine_identity(board_order),den=q.den,terminal=q.terminal,
                           terminal_mass=q.terminal_mass,eligible=eligible,support=support)
        guard()
        mass={k:F(0) for k in q.den};ev=mass.copy();done=0;ranks_computed=0
        rank_stream=suit_orbit_rank.RankStream(native.rank7,guard) if orbit_mode else None
        # No policy-wide symmetry assumption. Only exact, immutable,
        # board-independent leaf reach vectors and labels can collapse.
        collapse=orbit_mode and bool(allin) and all(suit_orbit_rank.invariant(k) for k in allin)
        kernel_evaluations=0
        while allin and done<max_boards:
            index=start_board+done
            guard()
            if time.monotonic()>=start+seconds*.8:break
            if orbit_mode:
                holes,ranks,count=rank_stream.block(index,max_boards-done,collapse=collapse)
            else:
                board=board_at(index);excluded=set(board)
                hs=list(combinations((c for c in range(52) if c not in excluded),2))
                ranked=[]
                for h in hs:
                    guard();rank=native.rank7(list(h)+list(board))
                    ranked.append((rank,h))
                holes,ranks=native_rank_order.order(ranked)
                count=1
            bm={k:F(0) for k in q.den};bv=bm.copy()
            for kernel in allin:
                guard()
                m,v=kernel.evaluate(holes,ranks)
                for k in bm:bm[k]+=m[k]*count/PRIVATE_BOARD_COUNT;bv[k]+=v[k]*count/PRIVATE_BOARD_COUNT
            guard()
            # Atomic board commit: no partial leaf sum or duplicate board.
            for k in mass:
                mass[k]+=bm[k];ev[k]+=bv[k]
                if mass[k]>eligible[k]:raise ValueError('board mass exceeds all-in stratum')
            done+=count;ranks_computed+=len(holes)*count;kernel_evaluations+=len(allin)
        rows=combine(q.den,q.terminal,q.terminal_mass,mass,ev,support)
        for k,r in rows.items():
            if r is not None:
                r['interval']=list(map(wire.text,r['interval']))
                r['interval_width']=wire.text(wire.parse(r['interval'][1])-wire.parse(r['interval'][0]))
                for field in ('resolved','residual','integrated'):r[field]=wire.text(r[field])
                r['eligible_allin_mass']=wire.text(eligible[k]/q.den[k])
        if law_identity(q)!=law_sha:raise ValueError('decomposition law changed during board evaluation')
        receipt=shards.shard(plan,start_board,start_board+done,mass,ev) if done else None
        result=dict(policy_digest=expected_digest,rows=rows,boards_integrated=done,total_unordered_boards=TOTAL,
                    board_plan=plan,board_shard=receipt,
                    rank_evaluations=ranks_computed,allin_leaves=len(allin),board_order='fixed coprime permutation of lexicographic combinations' if not orbit_mode else suit_orbit_rank.ORDER,
                    formal_pass=False,formal_precision_cells=0,ordinary_registry_admission=False,full_native_BR_upper=None)
        if orbit_mode:
            # Keep legacy receipt count as represented logical rank entries;
            # native rank invocations and kernel work are separately measured.
            result.update(native_rank_calls=rank_stream.native_rank_calls,
                          kernel_evaluations=kernel_evaluations,
                          suit_invariant_reach=collapse)
        return result
    finally:
        try:suit_witness()
        finally:
            if verify_unchanged() is not True:raise ValueError('post-board frozen witness failed')
            guard()
