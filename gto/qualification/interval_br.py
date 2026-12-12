"""Sequence-plan interval BR for an EXPLICIT finite native game.

Each frontier interval must enclose EVERY continuation (not just sigma EV).
Hidden worlds are summed before choosing an information-set action. Independent
of Joint.br/reach/values. Perfect recall is checked, including own action history.
Missing chance/action/frontier evidence is not a full-native certificate.
"""
import math
import numpy as np
from fractions import Fraction


def enclose(q, pi, owner, frontier=None):
    if type(owner) is not int or not 0 <= owner < q.N:
        raise ValueError('owner')
    frontier = {} if frontier is None else frontier
    if any(type(k) is not int or not 0 <= k < len(q.nodes) for k in frontier):
        raise ValueError('frontier node')
    if len(q.weights) != q.W or any(not math.isfinite(w) or w <= 0 for w in q.weights) or abs(sum(q.weights)-1) > 1e-12:
        raise ValueError('explicit normalized chance law')
    # Exact binary-rational declared inputs, normalized as a probability model.
    # Exported bounds are outward rounded, not floating point point estimates.
    f=lambda x: Fraction.from_float(float(x))
    weights=[f(w) for w in q.weights];z=sum(weights);weights=[w/z for w in weights]
    plans, recalls, ev = [], {}, [Fraction(0),Fraction(0)]
    visited, used = set(), set()

    def walk(k, w, plan, opponents, own):
        node = q.nodes[k]
        visited.add(k)
        if k in frontier or node['actor'] < 0:
            if k in frontier:
                a = np.asarray(frontier[k], dtype=float)
                if a.shape != (q.W, 2) or not np.all(np.isfinite(a)) or np.any(a[:, 0] > a[:, 1]):
                    raise ValueError('uniform continuation interval per world')
                lo, hi = a[w]; used.add(k)
            else:
                lo = hi = float(node['utility'][w, owner])
                if not math.isfinite(lo): raise ValueError('terminal utility')
            weight = weights[w] * opponents
            plans.append((plan, weight*f(lo), weight*f(hi)))
            ev[0]+=weight*own*f(lo);ev[1]+=weight*own*f(hi)
            return
        key = node['keys'][w]
        p = np.asarray(pi[key], dtype=float)
        if p.shape != (len(node['children']),) or not np.all(np.isfinite(p)) or np.any(p < 0) or abs(p.sum()-1) > 1e-12:
            raise ValueError('normalized policy/action identity')
        p=[f(x) for x in p];z=sum(p);p=[x/z for x in p]
        if node['actor'] == owner:
            if key in recalls and recalls[key] != plan:
                raise ValueError('imperfect recall or hidden action merge')
            recalls[key] = plan
        for a, child in enumerate(node['children']):
            walk(child, w, plan+((key, a),) if node['actor'] == owner else plan,
                 opponents if node['actor'] == owner else opponents*p[a],
                 own*p[a] if node['actor'] == owner else own)

    for w in range(q.W): walk(0, w, (), Fraction(1), Fraction(1))
    if used != set(frontier): raise ValueError('unreachable/overlapping frontier evidence')

    def best(rows, column):
        total, groups = Fraction(0), {}
        for plan, lo, hi in rows:
            if not plan: total += (lo, hi)[column]
            else: groups.setdefault(plan[0][0], []).append((plan, lo, hi))
        for key, records in groups.items():
            total += max(best([(p[1:], lo, hi) for p, lo, hi in records if p[0][1] == a], column)
                         for a in range(len(pi[key])))
        return total

    br = [best(plans, c) for c in (0, 1)]
    outward=lambda v:[math.nextafter(float(v[0]),-math.inf),math.nextafter(float(v[1]),math.inf)]
    exact_intervals=dict(EV=ev,BR=br,gain=[max(0,br[0]-ev[1]),max(0,br[1]-ev[0])])
    exported={name:outward(v) for name,v in exact_intervals.items()}
    def round_up(v):
        value=float(v)
        return math.nextafter(value,math.inf) if Fraction.from_float(value)<v else value
    # Exact arithmetic has zero operation error for the declared normalized
    # binary-rational game. Outward DISPLAY intervals add nonzero width even
    # for a point result; report that excess instead of silently discarding it.
    excess={name:round_up(f(exported[name][1])-v[1]+v[0]-f(exported[name][0]))
            for name,v in exact_intervals.items()}
    return dict(EV_interval=exported['EV'], BR_interval=exported['BR'],
                gain_interval=exported['gain'], interval_export_width_excess_upper=excess,
                arithmetic='exact binary-rational normalized inputs, outward float export',
                visited_public_nodes=len(visited), frontier_nodes=len(used),
                scope='declared finite chance/action game only; caller must prove uniform frontier envelopes',
                full_native_BR_upper=None, formal_pass=False)


def chance_completion(covered_mass, covered_interval, missing_interval):
    """Law-of-total-expectation envelope. NOT empirical-catalog coverage.

    covered_mass must be exact target-law mass (or separately proved), never
    number of sampled boards / number of draws. Uniform missing-region bounds
    are mandatory even when a caller expects their contribution to be small.
    """
    vals = [covered_mass, *covered_interval, *missing_interval]
    if not all(math.isfinite(x) for x in vals) or not 0 <= covered_mass <= 1 or covered_interval[0] > covered_interval[1] or missing_interval[0] > missing_interval[1]:
        raise ValueError('proved chance mass and ordered intervals')
    f=lambda x: Fraction.from_float(float(x))
    mass=f(covered_mass)
    out=[mass*f(covered_interval[i])+(1-mass)*f(missing_interval[i]) for i in (0,1)]
    return [math.nextafter(float(out[0]),-math.inf),math.nextafter(float(out[1]),math.inf)]


def chance_br_upper(finite_upper, weights, utility_width, delta, *, numeric_error_upper=None):
    """Jensen + one-sided McDiarmid, conditional on a FROZEN causal policy.

    For independent board draws from declared strata, F(C)=sup_pi sum w*f(pi,C).
    E F >= sup_pi E f = target BR. Replacing board i changes F by at most
    utility_width*w_i. Thus target BR <= F + width*sqrt(log(1/delta)*sum(w²)/2).
    This covers the SAME action game only. A finite floating point BR estimate
    is not automatically a proved finite upper: an arithmetic envelope is needed.
    Policy/strata must be fixed before draws, with private laws/card removal exact.
    Future-inference/empirical maximization bias can keep this bound VERY loose.
    """
    from decimal import Decimal,localcontext
    if (not weights or any(not math.isfinite(w) or w<=0 for w in weights)
        or abs(math.fsum(weights)-1)>1e-12 or not math.isfinite(utility_width)
        or utility_width<=0 or not 0<delta<1):raise ValueError('fixed normalized strata/range/confidence')
    with localcontext() as ctx:
        ctx.prec=70
        w=[Fraction.from_float(float(x)) for x in weights];total=sum(w);w=[x/total for x in w];s=sum(x*x for x in w)
        d=lambda x:Decimal(x.numerator)/Decimal(x.denominator)
        log=(Decimal(1)/Decimal.from_float(float(delta))).ln()
        r=Decimal.from_float(float(utility_width))*(log*d(s)/2).sqrt()+Decimal('1e-50')
        radius=math.nextafter(float(r),math.inf)
    upper=None
    if numeric_error_upper is not None:
        if finite_upper is None or not math.isfinite(finite_upper) or not math.isfinite(numeric_error_upper) or numeric_error_upper<0:raise ValueError('proved finite arithmetic upper required')
        upper=math.nextafter(math.fsum([finite_upper,numeric_error_upper,radius]),math.inf)
    return dict(statistical_radius=radius,restricted_action_target_BR_upper=upper,
                arithmetic_error_upper=numeric_error_upper,
                assumptions='frozen policy; independent declared strata; exact conditional private law; all BR actions in this restricted game; proved finite arithmetic envelope',
                full_native_BR_upper=None,formal_pass=False)


def iid_board_requirement(utility_width,error,delta):
    """Worst-range radius requirement only; does NOT remove optimistic BR bias."""
    if not all(math.isfinite(x) and x>0 for x in (utility_width,error,delta)) or delta>=1:raise ValueError('positive width/error/confidence')
    return math.ceil(utility_width**2*math.log(1/delta)/(2*error**2))
