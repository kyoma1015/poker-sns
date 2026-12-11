"""Native all-action finite-game continuation envelopes for interval BR.

Envelopes are derived from actual descendant terminal payoffs, not an assumed
physical utility cap or a continuation policy's mean. Every player's future
legal action is covered by the enumerated game. The supplied finite deck law is
explicit; uniform52 completion remains a separate, mandatory obligation.
"""
import numpy as np
import math
from fractions import Fraction
from gto.qualification.interval_br import enclose


def envelopes(q,owner,cuts):
    if q.action_scope!='native':raise ValueError('all native legal actions required')
    if not 0<=owner<q.N:raise ValueError('owner')
    cuts=tuple(cuts)
    if len(set(cuts))!=len(cuts) or any(type(k) is not int or not 0<=k<len(q.nodes) for k in cuts):raise ValueError('frontier cuts')
    memo={}
    bb=q.identity['config']['rules']['bb']
    if type(bb) is not int or bb<=0:raise ValueError('integer BB cashflow unit')
    def visit(k):
        if k not in memo:
            node=q.nodes[k]
            if node['actor']<0:
                chips=node.get('utility_chips')
                if chips is None:raise ValueError('exact native chip settlement required')
                pairs=[]
                for value in chips[:,owner]:
                    exact=Fraction(int(value),bb);rounded=float(exact)
                    lo=math.nextafter(rounded,-math.inf) if Fraction.from_float(rounded)>exact else rounded
                    hi=math.nextafter(rounded,math.inf) if Fraction.from_float(rounded)<exact else rounded
                    pairs.append((lo,hi))
                memo[k]=np.asarray(pairs)
            else:
                child=[visit(c) for c in node['children']]
                memo[k]=np.stack((np.min([c[:,0] for c in child],axis=0),np.max([c[:,1] for c in child],axis=0)),axis=1)
        return memo[k]
    return {k:visit(k) for k in cuts}


def bound(q,pi,owner,cuts,*,quantify_uncertainty=False):
    # Even uncut terminal leaves use rational native chip/BB envelopes, not
    # rounded point payoffs. Do not add shadowed descendants of a chosen cut.
    cuts=tuple(cuts);selected=set(cuts);leaves=[]
    def visit(k):
        if k in selected:return
        node=q.nodes[k]
        if node['actor']<0:leaves.append(k)
        else:
            for child in node['children']:visit(child)
    visit(0)
    frontier=envelopes(q,owner,list(cuts)+leaves)
    result=enclose(q,pi,owner,frontier)
    result.update(native_legal_action_scope_complete=True,
        frontier_nodes=list(frontier),frontier_world_widths={str(k):(v[:,1]-v[:,0]).tolist() for k,v in frontier.items()},
        chance_scope='declared finite whole-deck worlds ONLY',full_native_BR_upper=None,
        arithmetic_scope='exact integer native chips/BB with outward rational endpoints and rational sequence-plan propagation',
        all_chance_error_upper=None,full_native_NashConv_upper=None,
        scope='native complete-action finite-chance interval BR; not uniform52 NLH certificate')
    if quantify_uncertainty:
        result['uniform_frontier_uncertainty']=uncertainty(q,pi,owner,frontier)
    return result


def uncertainty(q, pi, owner, frontier, components=None, *, priority_cuts=()):
    """Information-constrained propagation of UNIFORM frontier error widths.

    For fixed opponent policy let L(s), H(s) be owner sequence-plan values.
    max H - max L <= max(H-L). The RHS is an error-payoff BR on the SAME
    infosets and exact declared chance/opponent reach. Summing local widths or
    maximizing separately in hidden worlds is unnecessary and can be much
    looser. This function never proves that caller-supplied intervals cover
    native continuations; it only propagates already-uniform evidence.

    Priority queries are explicit to avoid an unbounded per-cut BR sweep.
    Named components are nonnegative *width* envelopes, not point errors or
    conditional means. Their exact binary-rational sum must cover each supplied
    frontier width. A joint error BR is at most the sum of individual error BRs.
    """
    from types import SimpleNamespace
    if not frontier:raise ValueError('explicit nonempty uniform frontier required')
    widths={}
    exact=lambda x:Fraction.from_float(float(x))
    upward=lambda x:math.nextafter(float(x),math.inf) if exact(float(x))<x else float(x)
    for k,value in frontier.items():
        a=np.asarray(value,dtype=float)
        if a.shape!=(q.W,2) or not np.all(np.isfinite(a)) or np.any(a[:,0]>a[:,1]):
            raise ValueError('uniform continuation interval per world')
        widths[k]=[exact(hi)-exact(lo) for lo,hi in a]
    if components is None:
        components={'uniform_frontier_width':{k:[upward(w) for w in v] for k,v in widths.items()}}
    if not components or any(not isinstance(name,str) or not name for name in components):raise ValueError('named explicit error widths')
    checked={}
    for name,rows in components.items():
        if set(rows)!=set(frontier):raise ValueError('every error component must cover every frontier cut')
        checked[name]={}
        for k,values in rows.items():
            a=np.asarray(values,dtype=float)
            if a.shape!=(q.W,) or not np.all(np.isfinite(a)) or np.any(a<0):raise ValueError('finite nonnegative component widths')
            checked[name][k]=[exact(v) for v in a]
    total={k:[sum(checked[name][k][w] for name in checked) for w in range(q.W)] for k in frontier}
    if any(total[k][w]<widths[k][w] for k in widths for w in range(q.W)):
        raise ValueError('component widths do not cover uniform frontier interval')
    zero=np.broadcast_to(np.zeros((1,q.N)),(q.W,q.N))
    model=SimpleNamespace(N=q.N,W=q.W,weights=q.weights,nodes=[
        n if n['actor']>=0 else dict(n,utility=zero) for n in q.nodes])
    def error_br(rows):
        values={k:np.array([[upward(v),upward(v)] for v in vector]) for k,vector in rows.items()}
        return enclose(model,pi,owner,values)
    joint=error_br(total)
    original=enclose(q,pi,owner,frontier)
    export=original['interval_export_width_excess_upper']
    individual={name:error_br(rows) for name,rows in checked.items()}
    # These intervals also quantify a safe branch-refinement priority: resolve
    # a cut's width to zero, then compare maxima. Endpoints are outward bounds;
    # no difference of rounded point estimates is called an exact decrease.
    priority_cuts=tuple(priority_cuts)
    if len(set(priority_cuts))!=len(priority_cuts) or any(k not in frontier for k in priority_cuts):raise ValueError('explicit bounded priority cuts')
    priorities={}
    for k in priority_cuts:
        resolved=error_br({j:([Fraction(0)]*q.W if j==k else v) for j,v in total.items()})
        lo=max(Fraction(0),exact(joint['BR_interval'][0])-exact(resolved['BR_interval'][1]))
        hi=max(Fraction(0),exact(joint['BR_interval'][1])-exact(resolved['BR_interval'][0]))
        priorities[str(k)]=[math.nextafter(float(lo),-math.inf) if lo else 0.,math.nextafter(float(hi),math.inf)]
    return dict(frontier_BR_width_upper=math.nextafter(math.fsum([joint['BR_interval'][1],export['BR']]),math.inf),
        frontier_EV_width_upper=math.nextafter(math.fsum([joint['EV_interval'][1],export['EV']]),math.inf),
        frontier_gain_width_upper=math.nextafter(math.fsum([joint['BR_interval'][1],joint['EV_interval'][1],export['gain']]),math.inf),
        interval_export_width_excess_upper=export,
        joint_error_BR_upper=joint['BR_interval'][1],
        component_BR_width_uppers={name:r['BR_interval'][1] for name,r in individual.items()},
        sum_component_BR_width_uppers=math.nextafter(math.fsum(r['BR_interval'][1] for r in individual.values()),math.inf),
        cut_resolution_decrease_intervals=priorities,
        arithmetic='binary-rational component coverage; exact normalized chance/reach and sequence-plan propagation; outward export',
        information_constraint='hidden chance/opponent reach integrated before shared-infoset max',
        chance_scope='explicit declared finite law ONLY',
        caller_uniform_continuation_proof_required=True,
        full_native_BR_upper=None,full_native_NashConv_upper=None,formal_pass=False)
