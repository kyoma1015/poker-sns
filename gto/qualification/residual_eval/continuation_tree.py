"""Bounded deterministic fixed-policy expectation over a complete probability tree."""
from fractions import Fraction as F
from heapq import heappush, heappop
from dataclasses import dataclass


@dataclass(frozen=True)
class Terminal:
    value: F


def exact(x):
    if type(x) not in (int, F):
        raise ValueError('exact rational required')
    x = F(x)
    if max(x.numerator.bit_length(), x.denominator.bit_length()) > 65536:
        raise ValueError('bounded rational size')
    return x


def enclose(root, expand, *, support, max_nodes=4096, max_frontier=8192, max_children=2048, priority='mass', check=lambda: True, stop=lambda: False):
    """Expand largest probability first. Every expansion is an atomic full row.

    expand returns Terminal or iterable of (conditional probability, child).
    It must implement the declared law; this engine only proves mass arithmetic.
    No random draws, renormalized omissions, or partial terminal publication.
    """
    a,b = map(exact,support)
    if not a<b or any(type(x) is not int or not 1<=x<=100000 for x in (max_nodes,max_frontier,max_children)):
        raise ValueError('bounded explicit work and support')
    if priority not in ('mass','depth_mass'):
        raise ValueError('explicit expansion priority')
    if not all(map(callable,(expand,check,stop))):
        raise ValueError('explicit callbacks')
    def guard():
        if check() is not True:raise ValueError('continuation witness failed')
    guard()
    queue=[(0,-F(1),0,0,root)];serial=0;nodes=0;resolved=F(0);value=F(0);reason='exhausted'
    while queue:
        guard()
        if nodes>=max_nodes or stop():reason='work_limit';break
        _,neg,_,depth,state=queue[0];mass=-neg
        result=expand(state);guard();nodes+=1
        if isinstance(result,Terminal):
            v=exact(result.value)
            if not a<=v<=b:raise ValueError('terminal outside support')
            heappop(queue);resolved=exact(resolved+mass);value=exact(value+mass*v)
            continue
        children=[];total=F(0)
        for p,child in result:
            guard()
            if len(children)>=max_children:raise ValueError('child cap')
            p=exact(p)
            if not 0<p<=1:raise ValueError('positive conditional branch mass')
            total=exact(total+p);children.append((exact(mass*p),child))
        if total!=1:raise ValueError('complete probability row required')
        if len(queue)-1+len(children)>max_frontier:reason='frontier_limit';break
        heappop(queue)
        for p,child in children:
            serial+=1;heappush(queue,(-(depth+1) if priority=='depth_mass' else 0,-p,serial,depth+1,child))
    guard()
    unknown=exact(sum((-neg for _,neg,_,_,_ in queue),F(0)))
    if resolved+unknown!=1:raise ValueError('exact final partition required')
    return dict(interval=(exact(value+a*unknown),exact(value+b*unknown)),resolved=resolved,unresolved=unknown,terminal_value=value,nodes=nodes,frontier=len(queue),stop_reason=reason,formal_pass=False)
