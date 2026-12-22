"""Exact *within sampled public street* terminal transfer and residual tail.

Unlike full-future chance enumeration, never deal the next street and never
expose a future card to a provider. Each complete normalized row is split
atomically. Analytic terminal payoff plus one exact weighted residual state
is an unbiased conditional continuation estimator. A row/edge cap preserves
unexpanded states; a wall/witness failure invalidates the entire draw.
This does NOT credit unconditional private/board probability mass.
"""
from fractions import Fraction as F
from dataclasses import dataclass
from gto.qualification.multiplayer_joint import observation
from .fold_rb_weights import checked_weights

MAX_ROWS=4
MAX_EDGES=24
CONTEXT='vs_3bet10p5'
STREETS=(1,2,3)
MAX_STREETS=len(STREETS)
GRID=1<<20

def manifest():
    return dict(scope='sampled-current-postflop-street-terminal-credit-v1',context=CONTEXT,
        rows=MAX_ROWS,edges=MAX_EDGES,streets=list(STREETS),
        priority='largest-exact-mass-then-insertion',tail='one-exact-weighted-unexpanded-state',
        mass_scope='conditional-on-sampled-world-not-global-credit',mass_grid=GRID)

@dataclass(frozen=True)
class Step:
    terminal: F
    remaining: F
    state: object
    rows: int
    edges: int

def partition(state, *, expand, pay, choose, check, max_rows=MAX_ROWS,max_edges=MAX_EDGES):
    """Generic finite same-street splitter. expand returns full exact row of
    (mass,next_state) or None for next chance. pay returns terminal payoff or
    None. No chance expansion. Remaining states are sampled, never discarded.
    """
    if type(max_rows) is not int or not 1<=max_rows<=MAX_ROWS or type(max_edges) is not int or not 1<=max_edges<=MAX_EDGES:
        raise ValueError('explicit street bounds')
    if not all(map(callable,(expand,pay,choose,check))):raise ValueError('explicit street operations')
    def rational(x):
        if type(x) not in (int,F):raise ValueError('exact street rational')
        x=F(x)
        if max(x.numerator.bit_length(),x.denominator.bit_length())>16384:raise ValueError('street rational size')
        return x
    queue=[(F(1),state)];tail=[];rows=edges=0;terminal=F(0);settled=F(0)
    while queue:
        check()
        j=max(range(len(queue)),key=lambda k:queue[k][0])
        mass,node=queue.pop(j);v=pay(node);check()
        if v is not None:
            v=rational(v);terminal=rational(terminal+mass*v);settled=rational(settled+mass);continue
        if rows==max_rows or edges==max_edges:
            tail.append((mass,node));continue
        # Expand creates only complete rows; a too-wide row returns None before
        # native clones. No mass is credited from its partially prepared data.
        branch=expand(node,max_edges-edges);check()
        if branch is None:
            tail.append((mass,node));continue
        branch=list(branch)
        if not branch or len(branch)>max_edges-edges:raise ValueError('bounded complete street row')
        weights=[rational(w) for w,_ in branch]
        if any(w<=0 for w in weights) or sum(weights,F(0))!=1:raise ValueError('normalized positive street row')
        rows+=1;edges+=len(weights)
        queue.extend((rational(mass*w),child) for w,(_,child) in zip(weights,branch))
    remaining=rational(sum((p for p,_ in tail),F(0)))
    if remaining+settled!=1 or not 0<=remaining<=1:raise ValueError('street terminal/tail partition')
    check()
    if remaining:
        # checked_weights expects a normalized law, not raw subprobabilities.
        w,z=checked_weights(tuple(p/remaining for p,_ in tail))
        ix=choose(z)
        if type(ix) is not int or not 0<=ix<z:raise ValueError('exact street draw')
        for weight,(_,node) in zip(w,tail):
            if ix<weight:break
            ix-=weight
        else:raise ValueError('street tail selection')
    else:node=None
    check()
    return Step(terminal,remaining,node,rows,edges)

def integrate(native,game,state,policy,deck,hero,cfg,rng,check,*,weight_cache=None):
    start=state.audit();street=start['round'];board=tuple(start['board'])
    if street not in (1,2,3) or len(board)!=(0,3,4,5)[street] or state.is_terminal() or state.is_chance_node():
        raise ValueError('live postflop street required')
    bb=cfg['rules']['bb'];stacks=cfg['stacks']
    lo,hi=F(-stacks[hero],bb),F(stacks[1-hero],bb)
    def cash(node):
        if not node.is_terminal():return None
        v=node.returns()
        if len(v)!=2 or any(int(x)!=x for x in v) or sum(v) or not -stacks[hero]<=v[hero]<=stacks[1-hero]:
            raise ValueError('integer native zero-sum settlement')
        return F(int(v[hero]),bb)
    def expand(node,capacity):
        if node.is_chance_node():return None
        a=node.audit()
        if tuple(a['board'])!=board or a['round']!=street:raise ValueError('next-street chance must stay unexpanded')
        o=observation(node);acts=tuple(node.legal_actions())
        if tuple(o.actions)!=acts or not acts or len(set(acts))!=len(acts) or o.actor not in (0,1):raise ValueError('legal current-street row')
        check();raw=tuple(policy.row(o,True));check()
        if len(raw)!=len(acts):raise ValueError('complete current-street policy row')
        w,z=checked_weights(raw) if weight_cache is None else weight_cache.weights(raw)
        positive=[(action,weight) for action,weight in zip(acts,w) if weight]
        if len(positive)>capacity:return None
        # Native audit replay already contains exactly the dealt private and
        # observed public actions, without any undealt deck. Replaying its
        # bounded integer stream avoids repeated history/board parsing.
        replay=tuple(a['replay'])
        if not 4<=len(replay)<=512 or replay[:4]!=tuple(deck[:4]) or any(type(k) is not int for k in replay):
            raise ValueError('native observed replay identity')
        out=[]
        for action,weight in positive:
            check();child=native.NativeState(game)
            for k in replay:child.apply_action(k)
            check()
            ca=child.audit()
            if (tuple(ca['board'])!=board or child.is_terminal() or child.is_chance_node() or tuple(child.legal_actions())!=acts
                or any(ca[key]!=a[key] for key in ('actor','round','price','last_full','remaining','street','live','dead','folded','history','holes','replay'))):
                raise ValueError('exact native clone identity')
            child.apply_action(action);check()
            if tuple(child.audit()['board'])!=board:raise ValueError('native action dealt future cards')
            out.append((F(weight,z),child))
        return out
    result=partition(state,expand=expand,pay=cash,choose=rng.randrange,check=check)
    if not lo*(1-result.remaining)<=result.terminal<=hi*(1-result.remaining):raise ValueError('terminal transfer outside physical support')
    return result

def checked_stats(record,samples):
    fields={'draws','street_splits','closed_streets','expanded_rows','native_edges','conditional_mass_grid_lower_sum'}
    if not isinstance(record,dict) or set(record)!=fields or any(type(x) is not int or x<0 for x in record.values()):
        raise ValueError('street aggregate schema')
    d,s,c,r,e,m=(record[k] for k in ('draws','street_splits','closed_streets','expanded_rows','native_edges','conditional_mass_grid_lower_sum'))
    if not (d<=samples and d<=s<=MAX_STREETS*d and c<=d and s<=r<=MAX_ROWS*s and r<=e<=MAX_EDGES*s and m<=d*GRID):
        raise ValueError('bounded street aggregate')
    return True

def empty_stats():
    return dict(draws=0,street_splits=0,closed_streets=0,expanded_rows=0,native_edges=0,conditional_mass_grid_lower_sum=0)


def river_manifest():
    """Predeclared cheaper estimator; legacy plans retain their exact splitter."""
    return dict(scope='sampled-river-terminal-call-credit-v1',context=CONTEXT,
        rows=1,edges=1,streets=[3],priority='first-potentially-closing-mixed-call-raise-row',
        tail='exact-conditional-nonterminal-actions',mass_scope='conditional-on-sampled-world-not-global-credit',
        mass_grid=GRID)


def terminal_call(native,game,state,deck,hero,cfg,check):
    """Replay only one candidate action. No policy call or future card is used.

    None denotes a nonclosing check. Other legal actions are never cloned.
    All caller weights remain untouched unless the native state is terminal.
    """
    a=state.audit()
    if a['round']!=3 or len(a['board'])!=5 or state.is_terminal() or state.is_chance_node() or 1 not in state.legal_actions():
        raise ValueError('live river check/call required')
    replay=tuple(a['replay'])
    if not 9<=len(replay)<=512 or replay[:4]!=tuple(deck[:4]) or tuple(a['board'])!=tuple(deck[4:9]) or any(type(k) is not int for k in replay):
        raise ValueError('complete river replay required')
    check();child=native.NativeState(game)
    for k in replay:child.apply_action(k)
    check()
    if child.audit()!=a or child.is_terminal() or child.is_chance_node() or tuple(child.legal_actions())!=tuple(state.legal_actions()):
        raise ValueError('river replay identity')
    child.apply_action(1);check()
    if tuple(child.audit()['board'])!=tuple(a['board']) or child.is_chance_node():
        raise ValueError('river call cannot deal future cards')
    if not child.is_terminal():return None
    v=child.returns();stacks=cfg['stacks']
    if len(v)!=2 or any(int(x)!=x for x in v) or sum(v) or not -stacks[hero]<=v[hero]<=stacks[1-hero]:
        raise ValueError('river integer native zero-sum settlement')
    return F(int(v[hero]),cfg['rules']['bb'])


def checked_river_stats(record,samples):
    checked_stats(record,samples)
    d=record['draws']
    if any(record[k]!=d for k in ('street_splits','expanded_rows','native_edges')) or record['closed_streets']:
        raise ValueError('one mixed river terminal action per draw')
    return True
