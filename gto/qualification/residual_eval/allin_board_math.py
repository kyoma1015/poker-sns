"""Exact board-compatible private mass and net showdown numerator in one pass."""
from fractions import Fraction as F


def rank_mass_ev(holes, ranks, own, opponent, groups, c0, c1):
    """Sorted native ranks (larger wins); exclude all overlapping hole pairs.

    Return each class's compatible joint mass and weighted payoff. The caller
    must certify that the supplied holes/ranks cover the entire public board.
    No float conversion or dense private-pair cross product.
    """
    holes, ranks = tuple(holes), tuple(ranks)
    if len(holes) != len(ranks) or len(set(holes)) != len(holes) or list(ranks) != sorted(ranks):
        raise ValueError('unique rank-sorted holes required')
    if any(len(h) != 2 or not 0 <= h[0] < h[1] < 52 for h in holes):
        raise ValueError('physical holes required')
    labels = {}
    for k, hs in groups.items():
        for h in hs:
            if h in labels:
                raise ValueError('disjoint classes required')
            labels[h] = k
    weights = [F(opponent.get(h, 0)) for h in holes]
    if any(w < 0 for w in weights):
        raise ValueError('nonnegative opponent weights')
    total = sum(weights, F(0)); cards = [F(0)] * 52
    for h, w in zip(holes, weights):
        cards[h[0]] += w; cards[h[1]] += w
    mass = {k: F(0) for k in groups}; ev = mass.copy()
    below = F(0); before = [F(0)] * 52; i = 0
    while i < len(holes):
        j = i + 1
        while j < len(holes) and ranks[j] == ranks[i]:
            j += 1
        tie = sum(weights[i:j], F(0)); tc = [F(0)] * 52
        for h, w in zip(holes[i:j], weights[i:j]):
            tc[h[0]] += w; tc[h[1]] += w
        for x in range(i, j):
            h = holes[x]; k = labels.get(h); w = F(own.get(h, 0))
            if w < 0:
                raise ValueError('nonnegative own weights')
            if k is None or not w:
                continue
            a, b = h
            m = total - cards[a] - cards[b] + weights[x]
            win = below - before[a] - before[b] + (tie - tc[a] - tc[b] + weights[x])/2
            if not 0 <= win <= m:
                raise ValueError('blocker/tie identity')
            mass[k] += w*m; ev[k] += w*(F(c0)*m+F(c1)*win)
        below += tie
        for c in range(52):
            before[c] += tc[c]
        i = j
    return mass, ev


def combine(den, terminal, terminal_mass, board_mass, board_ev, support):
    """Compose already-normalized exact board contributions with fallback.

    Board mass is divided by C(48,5) before calling. Non-all-in leaves and
    unvisited boards keep the original physical bounds.
    """
    if any(set(x) != set(den) for x in (terminal, terminal_mass, board_mass, board_ev)):
        raise ValueError('complete class coverage')
    a,b = map(F,support)
    if not a<b:
        raise ValueError('physical support')
    out = {}
    for k,z in den.items():
        z,t,m,u,v = map(F,(z,terminal[k],terminal_mass[k],board_mass[k],board_ev[k]))
        if not 0 <= m <= m+u <= z or not a*m <= t <= b*m or not a*u <= v <= b*u:
            raise ValueError('invalid exact board partition')
        if not z:
            out[k] = None; continue
        remaining = z-m-u
        out[k] = dict(interval=((t+v+a*remaining)/z,(t+v+b*remaining)/z),
                      resolved=(m+u)/z, residual=remaining/z, integrated=u/z)
    return out
