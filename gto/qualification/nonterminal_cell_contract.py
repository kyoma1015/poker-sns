"""Pure exact contract for public nonterminal cell aggregates.

A cell has positive conditional reach, or explicitly undefined zero reach.
Timeout/resource/worker failures are UNIT states, never alternative cell states.
The existing mass-partition checks live here once; callers should reuse this
helper for both worker aggregation and receipt validation. No private frontier
parts, provider rows, credentials, assets, policy state or IO are exported.
"""
from fractions import Fraction as F

ZERO = frozenset(('ZERO_ACTUAL_REACH', 'ZERO_COUNTERFACTUAL_MASS'))
DEFINED = frozenset(('EXACT_TERMINAL_SUM', 'UNRESOLVED_CONTINUATION',
                     'CALLER_CONTINUATION_INTERVAL'))


def _fraction(value):
    if value is None or isinstance(value, bool):
        raise ValueError('finite exact cell number required')
    try:
        return F(value)
    except (ValueError, TypeError, OverflowError, ZeroDivisionError):
        raise ValueError('finite exact cell number required') from None


def aggregate_cells(rows):
    """Validate and export aggregate masses, intervals and conditional EV only.

    Fractions keep the exact supplied rational (including binary float inputs),
    with no tolerance or clipping. An interval is required for positive reach;
    any supplied point must lie inside it. Native-exact terminal cells must have
    resolved mass one, residual zero and one matching interval/EV point. Optional
    caller-evidence points are checked but are never promoted into native EV.
    """
    summary = {}
    for label, r in rows.items():
        z = _fraction(r['reach_mass'])
        resolved, residual = r['resolved_mass'], r['residual_mass']
        status = r['status']
        if z > 0:
            if status in ZERO:
                raise ValueError('positive reach cannot be labeled zero')
            if status not in DEFINED:
                raise ValueError('unit stop/failure is not a conditional cell status')
            # The original aggregate_cells mass contract, moved here rather
            # than duplicated at the worker and publication boundaries.
            if r['mass_partition_verified'] is not True or resolved is None or residual is None:
                raise ValueError('independent mass partition evidence required')
            a, b = _fraction(resolved), _fraction(residual)
            if a < 0 or b < 0 or a + b != 1:
                raise ValueError('normalized terminal/frontier mass sum must equal one')
            interval = r.get('interval')
            if not isinstance(interval, (tuple, list)) or len(interval) != 2:
                raise ValueError('positive reach requires two interval endpoints')
            lo, hi = map(_fraction, interval)
            if lo > hi:
                raise ValueError('cell interval lower endpoint exceeds upper')
            point = r.get('EV')
            point = None if point is None else _fraction(point)
            conditional = r.get('conditional_point_if_caller_evidence')
            conditional = None if conditional is None else _fraction(conditional)
            if any(x is not None and not lo <= x <= hi for x in (point, conditional)):
                raise ValueError('cell point lies outside interval')
            if 'interval_width' in r and _fraction(r['interval_width']) != hi - lo:
                raise ValueError('published cell width does not match endpoints')
            if status == 'EXACT_TERMINAL_SUM':
                if a != 1 or b != 0 or point is None or lo != hi or point != lo:
                    raise ValueError('native terminal exactness requires complete mass and matching point')
            elif point is not None:
                raise ValueError('continuation point cannot be promoted to native-exact EV')
            if conditional is not None and (status != 'CALLER_CONTINUATION_INTERVAL' or lo != hi):
                raise ValueError('caller-evidence point requires its own point interval status')
            if r.get('exact_without_continuation') is not None and r['exact_without_continuation'] is not (status == 'EXACT_TERMINAL_SUM'):
                raise ValueError('native exactness flag disagrees with cell status')
            interval_out = [str(lo), str(hi)]
            width_out = str(hi - lo)
            resolved, residual = str(a), str(b)
            point_out = None if point is None else str(point)
        else:
            if (z != 0 or resolved is not None or residual is not None
                or r['mass_partition_verified'] is not None or status not in ZERO):
                raise ValueError('undefined zero reach cannot carry normalized mass')
            if any(r.get(k) is not None for k in ('interval', 'EV', 'interval_width',
                                                'conditional_point_if_caller_evidence', 'exact_without_continuation')):
                raise ValueError('undefined zero reach cannot carry interval or point')
            interval_out = width_out = point_out = None
        summary[label] = dict(status=status, interval=interval_out,
                              reach_mass=str(z), resolved_mass=resolved,
                              residual_mass=residual,
                              mass_partition_verified=r['mass_partition_verified'],
                              interval_width=width_out, EV=point_out)
    return summary
