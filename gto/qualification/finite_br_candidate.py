"""Streaming exact finite BR evaluation; original interval oracle remains pinned.
No claim about absent native actions/chance worlds or formal release acceptance.
"""
import math
from fractions import Fraction
import numpy as np
from gto.qualification.bound_refinement import plan_bounds


def enclose_streaming(q, pi, owner, frontier=None):
    if type(owner) is not int or not 0 <= owner < q.N:
        raise ValueError('owner')
    frontier = {} if frontier is None else frontier
    if any(type(k) is not int or not 0 <= k < len(q.nodes) for k in frontier):
        raise ValueError('frontier node')
    if len(q.weights) != q.W or not q.W or any(not math.isfinite(w) or w <= 0 for w in q.weights) or abs(sum(q.weights)-1) > 1e-12:
        raise ValueError('explicit normalized chance law')
    f = lambda x: Fraction.from_float(float(x))
    weights = [f(w) for w in q.weights]
    z = sum(weights); weights = [w/z for w in weights]
    ev = [Fraction(0), Fraction(0)]
    visited, used = set(), set()
    counts, actors, policies = {}, {}, {}
    terminals = 0

    def walk(k, w, plan, opponents, own, ancestors):
        nonlocal terminals
        if type(k) is not int or not 0 <= k < len(q.nodes) or k in ancestors:
            raise ValueError('invalid finite tree edge')
        node = q.nodes[k]; visited.add(k)
        if k in frontier or node['actor'] < 0:
            if k in frontier:
                a = np.asarray(frontier[k], dtype=float)
                if a.shape != (q.W, 2) or not np.all(np.isfinite(a)) or np.any(a[:,0] > a[:,1]):
                    raise ValueError('uniform continuation interval per world')
                lo, hi = a[w]; used.add(k)
            else:
                lo = hi = float(node['utility'][w,owner])
                if not math.isfinite(lo): raise ValueError('terminal utility')
            lo, hi = f(lo), f(hi)
            weight = weights[w]*opponents
            ev[0] += weight*own*lo; ev[1] += weight*own*hi
            terminals += 1
            yield plan, weight*lo, weight*hi
            return
        actor = node['actor']; key = node['keys'][w]; n = len(node['children'])
        if not 0 <= actor < q.N or n < 1:
            raise ValueError('declared actor/action identity')
        if key in counts and (counts[key] != n or actors[key] != actor):
            raise ValueError('infoset actor/action identity changed')
        if key not in counts:
            p = np.asarray(pi[key], dtype=float)
            if p.shape != (n,) or not np.all(np.isfinite(p)) or np.any(p < 0) or abs(p.sum()-1) > 1e-12:
                raise ValueError('normalized policy/action identity')
            p = [f(x) for x in p]; z = sum(p)
            policies[key] = [x/z for x in p]; counts[key] = n; actors[key] = actor
        p = policies[key]
        for a, child in enumerate(node['children']):
            yield from walk(child, w, plan+((key,a),) if actor == owner else plan,
                            opponents if actor == owner else opponents*p[a],
                            own*p[a] if actor == owner else own, ancestors+(k,))

    def plans():
        for w in range(q.W):
            yield from walk(0,w,(),Fraction(1),Fraction(1),())
    br = plan_bounds(plans(),counts)
    if used != set(frontier): raise ValueError('unreachable/overlapping frontier evidence')
    def outward(v):
        return [math.nextafter(float(v[0]),-math.inf),math.nextafter(float(v[1]),math.inf)]
    return dict(EV_interval=outward(ev), BR_interval=outward(br),
                gain_interval=outward([max(0,br[0]-ev[1]),max(0,br[1]-ev[0])]),
                arithmetic='exact binary-rational normalized inputs, outward float export',
                visited_public_nodes=len(visited),frontier_nodes=len(used),terminal_paths=terminals,
                scope='declared finite chance/action game only; caller must prove uniform frontier envelopes',
                full_native_BR_upper=None,formal_pass=False)
