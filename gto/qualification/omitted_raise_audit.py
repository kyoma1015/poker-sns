"""Read-only root-support audit joining paired/direct and shared-infoset BR.

Single-deal rows are a clairvoyant conditional relaxation. They are NOT
per-size errors under the uniform52 law and must never be summed. The separate
finite_native bridge integrates the declared hidden law before infoset max.
Neither entry trains, samples original evaluation cells, or accesses assets.
"""
from fractions import Fraction as F
from types import SimpleNamespace
import math,time,hashlib
from pathlib import Path
from gto.qualification import direct_regret_br as direct
from gto.qualification import paired_native_br as paired
from gto.qualification import frozen_native_br as base
from gto.qualification.frozen_all_action_ev import prepare_state,exact_row
from gto.qualification.multiplayer_joint import observation,clone_native
from gto.qualification import nonterminal_frontier as frontier_bridge
from gto.qualification.native_frontier_intervals import envelopes,uncertainty
from gto.qualification.interval_br import enclose
from gto.qualification.multiplayer_scope import checked_config


def _support(actions,support):
    support=tuple(support)
    if not support or len(set(support))!=len(support) or any(type(a) is not int or a not in actions for a in support):
        raise ValueError('explicit nonempty native root support')
    if any(a in actions and a not in support for a in (0,1)):
        raise ValueError('only raise actions may be omitted')
    return support


def _out(x,up=True):
    y=float(x)
    if (F(y)<x if up else F(y)>x):y=math.nextafter(y,math.inf if up else -math.inf)
    return y


def conditional_deal(native,game,policy,deck,owner,*,expected_digest,support,
                     prefix=(),max_expansions=128,max_edges=10000,max_seconds=10,
                     verify_unchanged):
    """Measure root omitted-action opportunities on ONE supplied physical deal.

    Uses one native tree and exact normalized causal rows for both existing
    envelope formulas. Root contains every legal action including zero-probability
    alternatives. Time/edge cuts keep physical intervals; none imply safe sizes.
    Prefix is conditioned, not weighted by actual reach. Caller verifies actual
    arrays/RNG before and after. Cooperative time requires outer process timeout.
    """
    if policy.policy_digest!=expected_digest or not callable(verify_unchanged):raise ValueError('frozen identity and unchanged verifier')
    if len(deck)!=52 or any(type(c) is not int for c in deck) or set(deck)!=set(range(52)):raise ValueError('physical full deck')
    if type(max_expansions) is not int or not 1<=max_expansions<=20000 or type(max_edges) is not int or not 1<=max_edges<=100000 or type(max_seconds) not in (int,float) or not math.isfinite(max_seconds) or not 0<max_seconds<=60:
        raise ValueError('bounded expansion/edge/time budget')
    verify_unchanged();start=time.monotonic();cpu=time.process_time()
    lo,hi,bb=base.support(game,owner)
    state=prepare_state(native,game,deck,tuple(prefix))
    if state.is_terminal() or state.is_chance_node():raise ValueError('preflop root decision required')
    obs=observation(state)
    if obs.actor!=owner:raise ValueError('root must belong to deviator')
    legal=tuple(obs.actions);support=_support(legal,support);counts=dict(expanded=0,edges=0,terminal=0,blocked=0)
    def make(s,parent):
        base.advance(s,deck)
        if s.is_terminal():
            counts['terminal']+=1;x=base.terminal(s,owner,bb,lo,hi)
            return direct.Node(None,parent,x,x)
        return direct.Node(s,parent,lo,hi)
    root=make(state,None)
    while root.target is not None and counts['expanded']<max_expansions and time.monotonic()-start<max_seconds:
        node=root.target;o=observation(node.state);node.owner=o.actor==owner
        row=exact_row(policy,o);edges=[(a,w) for a,w in zip(o.actions,row) if node.owner or w]
        if counts['edges']+len(edges)>max_edges:
            node.blocked=True;counts['blocked']+=1;direct.propagate(node);continue
        children=[]
        # A response row is atomic: timeout never drops only some legal edges.
        for a,w in edges:
            s=clone_native(native,game,deck,node.state);s.apply_action(a);children.append((w,make(s,node)))
        node.children=children;node.state=None
        counts['expanded']+=1;counts['edges']+=len(edges);direct.propagate(node)
    def paired_tree(node,parent=None):
        n=paired.Node(None,parent,node.bl,node.bu);n.pl=node.pl;n.pu=node.pu;n.owner=node.owner
        if node.children is not None:
            n.children=[(w,paired_tree(c,n)) for w,c in node.children];n.refresh()
        return n
    p=paired_tree(root)
    rows=[];gap=None
    if root.children is not None:
        children={a:(w,c) for a,(w,c) in zip(legal,root.children)}
        trained_lower=max(children[a][1].bl for a in support)
        trained_upper=max(children[a][1].bu for a in support)
        gap=[_out(max(F(0),root.bl-trained_upper),False),_out(max(F(0),root.bu-trained_lower))]
        for action,(w,c) in children.items():
            marginal=c.bu-root.pl
            cancellation=w*c.gain+(1-w)*c.bu-(root.pl-w*c.pl)
            gain=min(marginal,cancellation)
            rows.append(dict(action=action,in_support=action in support,profile_probability=str(w),
                BR_interval=[_out(c.bl,False),_out(c.bu)],
                paired_gain_upper=_out(marginal),direct_gain_upper=_out(cancellation),
                combined_gain_upper=_out(gain),
                root_omission_opportunity_upper=_out(max(F(0),c.bu-trained_lower)) if action not in support else None,
                continuation_unresolved=c.bl!=c.bu or c.pl!=c.pu))
    verify_unchanged()
    if policy.policy_digest!=expected_digest:raise ValueError('frozen policy changed')
    priorities=sorted((r for r in rows if not r['in_support']),key=lambda r:(-r['root_omission_opportunity_upper'],-r['combined_gain_upper'],r['action']))
    with open(native.__file__,'rb') as f:native_sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(policy_digest=expected_digest,owner=owner,prefix=list(prefix),config=checked_config(game),native_legal_actions=list(legal),
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        native_sha256=native_sha,
        support=list(support),omitted_actions=[a for a in legal if a not in support],rows=rows,
        root_omission_gap_interval=gap,omitted_priorities=priorities,
        paired_gain_upper=_out(max(F(0),p.bu-p.pl)),direct_gain_upper=_out(root.gain),
        combined_gain_upper=_out(min(max(F(0),p.bu-p.pl),root.gain)),counts=counts,
        wall_seconds=time.monotonic()-start,cpu_seconds=time.process_time()-cpu,
        root_expanded=bool(root.children),scope='single-deal preflop-prefix conditional clairvoyant relaxation; no reach or chance certificate',
        root_gap_scope='full future legal BR versus root support only; interval, not realized gain or additive size errors',
        omitted_size_error_uniform52=None,full_native_BR_upper=None,full_native_NashConv_upper=None,
        formal_pass=False,learning_updates=0)


def finite_native(q,pi,owner,*,support,priority_actions=(),priority_limit=8):
    """Native complete-action finite-law bridge with shared infoset constraints.

    Derives native descendant-payoff intervals for each root action, then reuses
    tagged error BR. Support restriction affects ROOT actions only. Finite law
    and legal-action completeness do not establish full uniform52 chance coverage.
    """
    if type(priority_limit) is not int or not 0<=priority_limit<=32:raise ValueError('bounded priority_limit 0..32')
    root=q.nodes[0]
    if root['actor']!=owner:raise ValueError('owner root required')
    actions=tuple(root['actions']);support=_support(actions,support)
    cuts=tuple(root['children']);env=envelopes(q,owner,cuts)
    priority_actions=tuple(priority_actions)
    if len(priority_actions)>priority_limit or len(set(priority_actions))!=len(priority_actions) or any(a not in actions or a in support for a in priority_actions):
        raise ValueError('bounded explicit omitted-raise priorities')
    tags={c:'continuation' if a in support else 'omitted_raise' for a,c in zip(actions,cuts)}
    result=frontier_bridge.analyze(q,pi,owner,env,tags,priority_limit=priority_limit)
    selected=[i for i,a in enumerate(actions) if a in support]
    restricted=dict(root,children=[cuts[i] for i in selected],actions=tuple(actions[i] for i in selected))
    nodes=list(q.nodes);nodes[0]=restricted;model=SimpleNamespace(N=q.N,W=q.W,weights=q.weights,nodes=nodes)
    policy=dict(pi)
    # Owner's profile is irrelevant to its BR; validation still needs legal rows.
    for key in set(root['keys']):policy[key]=[float(i==0) for i in range(len(selected))]
    subset={cuts[i]:env[cuts[i]] for i in selected}
    narrow=enclose(model,policy,owner,subset)
    full=result['interval']['BR_interval'];part=narrow['BR_interval']
    gap=[max(F(0),F(full[0])-F(part[1])),max(F(0),F(full[1])-F(part[0]))]
    priorities=uncertainty(q,pi,owner,env,priority_cuts=[cuts[actions.index(a)] for a in priority_actions]) if priority_actions else None
    result.update(priority_actions=list(priority_actions),priority_error_BR=priorities,support=list(support),omitted_actions=[a for a in actions if a not in support],
        restricted_root_BR_interval=part,root_omission_gap_interval=[_out(gap[0],False),_out(gap[1])],
        root_gap_scope='same finite native game/infosets/opponent policy, root action restriction ONLY',
        omitted_size_error_uniform52=None,learning_updates=0)
    return result
