"""Tagged uniform continuation bridge; no policy training or chance completion.

Tags describe evidence provenance (omitted_raise / continuation), not independent
errors. BR integrates declared hidden chance and opponent reach before maximizing
at shared infosets. Refinement priorities measure root BR upper-bound reduction,
which need not equal the sum of tagged error contributions.
"""
import math
from fractions import Fraction
from types import SimpleNamespace
import numpy as np
from gto.qualification.interval_br import enclose
from gto.qualification.native_frontier_intervals import uncertainty


def analyze(q, pi, owner, frontier, tags, *, refinements=None, priority_limit=8):
    """Analyze caller-proved uniform intervals on an explicit finite game.

    frontier: {public_node: W-by-2 analytic/native interval}; tags: same keys,
    values 'omitted_raise' or 'continuation'. refinements supplies tighter uniform
    intervals for at most priority_limit cuts. Proof of interval validity remains
    the caller's obligation. A priority is the certified decrease in the *upper
    envelope*, not a promised decrease in true BR error. No cut sweep is implicit.
    """
    if type(priority_limit) is not int or not 0 <= priority_limit <= 32:
        raise ValueError('bounded priority_limit 0..32')
    if not frontier or set(tags) != set(frontier) or any(t not in ('omitted_raise','continuation') for t in tags.values()):
        raise ValueError('explicit tagged frontier')
    refinements={} if refinements is None else refinements
    if len(refinements)>priority_limit or not set(refinements)<=set(frontier):
        raise ValueError('explicit bounded refinement candidates')
    base=enclose(q,pi,owner,frontier) # validates frontier, reach, recall and policy
    f=lambda x:Fraction.from_float(float(x))
    def up(x):
        y=float(x)
        return math.nextafter(y,math.inf) if f(y)<x else y
    parts={tag:{} for tag in sorted(set(tags.values()))}
    for k,row in frontier.items():
        a=np.asarray(row,dtype=float)
        for tag in parts:
            parts[tag][k]=[up(f(hi)-f(lo)) if tags[k]==tag else 0. for lo,hi in a]
    errors=uncertainty(q,pi,owner,frontier,parts)
    priorities=[]
    for k,row in refinements.items():
        a=np.asarray(row,dtype=float);old=np.asarray(frontier[k],dtype=float)
        if a.shape!=(q.W,2) or not np.all(np.isfinite(a)) or np.any(a[:,0]>a[:,1]) or np.any(a[:,0]<old[:,0]) or np.any(a[:,1]>old[:,1]):
            raise ValueError('refinement must be a nested uniform interval')
        candidate=dict(frontier);candidate[k]=a
        result=enclose(q,pi,owner,candidate)
        # Each exported upper encloses its exact rational upper with <= one ULP.
        # Widen both operands before subtraction to avoid claiming exact gains.
        blo=f(math.nextafter(base['BR_interval'][1],-math.inf));bhi=f(base['BR_interval'][1])
        rlo=f(math.nextafter(result['BR_interval'][1],-math.inf));rhi=f(result['BR_interval'][1])
        lo=max(Fraction(0),blo-rhi);hi=max(Fraction(0),bhi-rlo)
        lower=float(lo)
        if f(lower)>lo:lower=math.nextafter(lower,-math.inf)
        priorities.append(dict(node=k,tag=tags[k],BR_upper_decrease_interval=[lower,up(hi)],
                               refined_BR_interval=result['BR_interval']))
    priorities.sort(key=lambda r:(-r['BR_upper_decrease_interval'][0],-r['BR_upper_decrease_interval'][1],r['node']))
    responses=None
    root=q.nodes[0]
    if root['actor']==owner and len(set(root['keys']))==1 and 0 not in frontier:
        key=root['keys'][0];responses=[]
        for action,child in enumerate(root['children']):
            # Only relevant evidence is passed: sibling cuts become unreachable.
            reachable=set()
            def visit(k):
                if k in frontier:reachable.add(k);return
                if q.nodes[k]['actor']>=0:
                    for c in q.nodes[k]['children']:visit(c)
            visit(child)
            nodes=list(q.nodes);nodes[0]=dict(root,children=[child])
            model=SimpleNamespace(N=q.N,W=q.W,weights=q.weights,nodes=nodes)
            policy=dict(pi);policy[key]=[1.]
            result=enclose(model,policy,owner,{k:frontier[k] for k in reachable})
            responses.append(dict(action_index=action,BR_interval=result['BR_interval']))
    return dict(interval=base,tagged_uncertainty=errors,refinement_priorities=priorities,
                root_responses=responses,priority_evaluations=len(priorities),
                scope='declared finite chance/action game; caller-proved uniform analytic/native intervals',
                root_response_scope='common owner root infoset only; hidden reach integrated before max',
                all_chance_error_upper=None,full_native_BR_upper=None,full_native_NashConv_upper=None,
                formal_pass=False)
