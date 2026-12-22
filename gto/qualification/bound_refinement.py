"""Opt-in finite BR reducer and simultaneous EV confidence intersection.
Never declares complete native BR or a formal acceptance condition.
"""
from fractions import Fraction
import math


def plan_bounds(rows, action_counts):
    """Sum hidden worlds by own sequence before maximizing each infoset.

    Inputs are the exact weighted (plan, lower, upper) rows of interval_br.
    A trie avoids repeated filtering of the same terminal paths for each action.
    """
    def node():
        return [Fraction(0), Fraction(0), {}]
    root = node()
    recalls = {}
    for plan, lo, hi in rows:
        if not isinstance(lo, Fraction) or not isinstance(hi, Fraction) or lo > hi:
            raise ValueError('ordered exact rational weighted bounds required')
        cur = root
        prefix = ()
        for key, action in plan:
            n = action_counts.get(key)
            if type(n) is not int or n <= 0 or type(action) is not int or not 0 <= action < n:
                raise ValueError('declared legal action identity required')
            if key in recalls and recalls[key] != prefix:
                raise ValueError('imperfect recall')
            recalls[key] = prefix
            branches = cur[2].setdefault(key, {})
            if action not in branches:
                branches[action] = node()
            cur = branches[action]
            prefix += ((key, action),)
        cur[0] += lo
        cur[1] += hi
    def solve(cur):
        lo, hi, groups = cur
        for key, branches in groups.items():
            # Missing action paths have no weighted terminal contribution,
            # exactly as the reference finite sequence-plan reducer.
            results = [solve(branches[a]) if a in branches else (Fraction(0), Fraction(0))
                       for a in range(action_counts[key])]
            lo += max(x[0] for x in results)
            hi += max(x[1] for x in results)
        return lo, hi
    return solve(root)


def intersect_intervals(intervals, support):
    """Intersection only for the SAME estimand and jointly valid intervals."""
    lo, hi = support
    if not math.isfinite(lo) or not math.isfinite(hi) or lo > hi:
        raise ValueError('ordered finite support')
    for a, b in intervals:
        if not math.isfinite(a) or not math.isfinite(b) or a > b:
            raise ValueError('ordered finite confidence interval')
        lo, hi = max(lo, a), min(hi, b)
        if lo > hi:
            raise ValueError('incompatible simultaneous confidence intervals; no precision pass')
    return lo, hi


def conditional_cell(own, pairs, weights, calls, profit, *, delta, seed, halfwidth=.05, max_power=25, sampler=None):
    """Same frozen HU50 conditional estimator, same dyadic confidence spending.

    Keep every previous look's interval rather than discarding it. The union
    bound already covers the looks simultaneously. Do not mix seeds/policies.
    """
    import random
    import numpy as np
    if not 0 < delta < 1 or not 0 < halfwidth or type(max_power) is not int or not 18 <= max_power <= 25:
        raise ValueError('fixed confidence and bounded look budget')
    if not math.isfinite(profit) or not -50 <= profit <= 50:
        raise ValueError('HU50 profit range')
    weights, calls = np.asarray(weights, dtype=float), np.asarray(calls, dtype=float)
    if (weights.ndim != 1 or weights.shape != calls.shape or len(weights) != len(pairs)
        or not np.all(np.isfinite(weights)) or not np.all(np.isfinite(calls))
        or np.any(weights < 0) or np.any(calls < 0) or np.any(calls > 1)
        or abs(float(weights.sum())-1) > 1e-12):
        raise ValueError('normalized caller range required')
    mass = weights * calls
    Cmass = float(mass.sum())
    if Cmass == 0:
        return dict(EV=profit, interval=[profit, profit], halfwidth=0., n=0, exact=True, formal_precision_pass=False)
    probs = mass / Cmass
    rng = random.Random(seed)
    if sampler is None:
        from gto.qualification.range_ev import equity
        sampler = equity
    sample = sampler
    total, count, trace, tv_upper = 0., 0, [], 0.
    joint = (-50., 50.)
    for k, power in enumerate(range(18, max_power+1), 1):
        target = 2**power
        n = target-count
        mean, tv = sample(own, pairs, probs, n, rng.getrandbits(64))
        if not math.isfinite(mean) or not 0 <= mean <= 1 or not math.isfinite(tv) or not 0 <= tv <= 1:
            raise ValueError('bounded equity observation')
        tv_upper = max(tv_upper, tv)
        total += n*mean
        count = target
        average = total/count
        spend = delta/(2*k*(k+1))
        log = math.log(4/spend)
        variance = count*average*(1-average)/(count-1)
        eb = min(1., math.sqrt(2*variance*log/count)+7*log/(3*(count-1)))
        hw = 100*Cmass*(min(eb, math.sqrt(math.log(2/spend)/(2*count)))+tv_upper)+1e-10
        value = profit+Cmass*(100*average-50-profit)
        point = (math.nextafter(value-hw,-math.inf), math.nextafter(value+hw,math.inf))
        joint = intersect_intervals((joint,point),(-50.,50.))
        midpoint = joint[0]+(joint[1]-joint[0])/2
        width = math.nextafter(max(midpoint-joint[0],joint[1]-midpoint),math.inf)
        trace.append(dict(n=count, single_look_halfwidth=hw, joint_halfwidth=width, interval=list(joint)))
        if width <= halfwidth:
            break
    return dict(EV=midpoint, latest_sample_EV=value, interval=list(joint), halfwidth=width, n=count,
                call_mass=Cmass, CDF_bias_upper=100*Cmass*tv_upper, exact=False,
                proposal_precision_pass=width<=halfwidth, formal_precision_pass=False, trace=trace)
