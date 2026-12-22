"""Exact fold-mass extraction, independent of cards, native engine and IO."""
from fractions import Fraction as F

MAX_BITS = 65536


def scalar(value):
    if type(value) not in (int, F):
        raise ValueError('exact rational required')
    value = F(value)
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_BITS:
        raise ValueError('fold frontier rational size cap')
    return value


def split(weights, probabilities):
    """Split one acting-player reach vector, not the joint hidden law."""
    weights = {h: scalar(w) for h, w in weights.items()}
    if any(w < 0 for w in weights.values()):
        raise ValueError('nonnegative original reach required')
    if set(probabilities) != {h for h, w in weights.items() if w}:
        raise ValueError('complete positive-reach Fold row coverage')
    folded, continued = {}, {}
    for h, w in weights.items():
        p = scalar(probabilities[h]) if w else F(0)
        if not 0 <= p <= 1:
            raise ValueError('Fold probability outside unit interval')
        folded[h] = scalar(w * p)
        continued[h] = scalar(w * (1 - p))
        if folded[h] + continued[h] != w:
            raise ValueError('exact reach split failed')
    return folded, continued


def conditional_nonfold(actions, raw):
    """Renormalize the *same* causal row after exact Fold extraction."""
    actions, raw = tuple(actions), tuple(map(scalar, raw))
    if len(actions) != len(raw) or len(set(actions)) != len(actions) or 0 not in actions:
        raise ValueError('complete legal Fold row required')
    if any(p < 0 for p in raw) or sum(raw, F(0)) <= 0:
        raise ValueError('positive normalized source row required')
    if abs(sum(raw, F(0)) - 1) > F(1, 10**10):
        raise ValueError('normalized source row required')
    mass = scalar(sum((p for a, p in zip(actions, raw) if a != 0), F(0)))
    if mass <= 0:
        raise ValueError('zero conditional nonfold reach')
    row = tuple(scalar(p / mass) if a != 0 else F(0) for a, p in zip(actions, raw))
    if sum(row, F(0)) != 1:
        raise ValueError('exact conditional normalization')
    return row


def transfer(den, terminal, terminal_mass, before, folded, after, payoff):
    """Check every class independently before moving Fold into exact EV."""
    keys = set(den)
    if any(set(m) != keys for m in (terminal, terminal_mass, before, folded, after)):
        raise ValueError('complete class partition required')
    payoff = scalar(payoff)
    out, mass = {}, {}
    for k in den:
        z, t, tm, b, f, a = map(scalar, (den[k], terminal[k], terminal_mass[k], before[k], folded[k], after[k]))
        if not 0 <= tm <= z or not 0 <= b <= z - tm or not 0 <= f <= b or a < 0 or f + a != b:
            raise ValueError('exact blocker-compatible Fold partition required')
        out[k], mass[k] = scalar(t + f * payoff), scalar(tm + f)
    return out, mass


def verify_aggregate(meta, cells, remaining_leaves, parse, *, max_rows=4096, max_leaves=8):
    """Strict aggregate contract; arithmetic consistency, not raw-row provenance."""
    if not isinstance(meta, dict) or set(meta) != {'provider_rows', 'extracted_leaves', 'original_unresolved_leaves', 'rows', 'formal_pass'} or meta['formal_pass'] is not False:
        raise ValueError('exact fold refinement aggregate schema')
    n, e, old = (meta[k] for k in ('provider_rows', 'extracted_leaves', 'original_unresolved_leaves'))
    if any(type(x) is not int for x in (n, e, old, remaining_leaves)) or not 0 <= e <= min(n, max_leaves, old) or not 0 <= n <= max_rows or not 0 <= remaining_leaves <= old <= 129 or old - remaining_leaves > e:
        raise ValueError('bounded fold refinement counters')
    if not isinstance(meta['rows'], dict) or set(meta['rows']) != set(cells):
        raise ValueError('complete fold refinement class coverage')
    changed = False
    for k, c in cells.items():
        row = meta['rows'][k]
        if c.get('status') == 'ZERO_ACTUAL_REACH':
            if row is not None:
                raise ValueError('zero reach has no conditional Fold mass')
            continue
        if not isinstance(row, dict) or set(row) != {'resolved_before', 'resolved_after', 'terminal_before', 'terminal_after'}:
            raise ValueError('exact class fold refinement shape')
        b, a, tb, ta = (parse(row[x]) for x in ('resolved_before', 'resolved_after', 'terminal_before', 'terminal_after'))
        if not 0 <= b <= a <= 1 or not -50*b <= tb <= 50*b or not -50*a <= ta <= 50*a or abs(ta-tb) > 50*(a-b):
            raise ValueError('impossible exact Fold mass or payoff transfer')
        if a != 1-parse(c['residual_mass']) or ta != parse(c['terminal_contribution']):
            raise ValueError('refinement and statistical receipt disagree')
        changed |= a > b
    if changed != bool(e):
        raise ValueError('Fold extraction count/mass mismatch')
    return True
