"""Remove exact preflop Fold mass from unresolved leaves, without expanding
all nonfold edges. The remainder is sampled with the conditional first row.
No protected restore, asset IO, remote activation or formal promotion.
"""
import copy
import hashlib
import threading
import time
from fractions import Fraction as F
from pathlib import Path
from types import MappingProxyType

from gto.qualification import nonterminal_ev as native_ev
from gto.qualification.multiplayer_joint import observation
from . import frontier_fold_math as math, residual_rollout as old

ESTIMATOR = 'frontier-fold-rb-v1'
MAX_ROWS = 4096
MAX_LEAVES = 8


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def refine(native, game, policy, q, *, verify, max_rows=MAX_ROWS, max_leaves=MAX_LEAVES, seconds=15., check=None):
    """One shared private-law refinement for every hand class in a unit.

    Select by exact blocker-compatible mass per provider row. Each selected
    leaf is an atomic split; a deadline cannot publish incomplete row coverage.
    Stop starting/committing work at 80% of the budget, reserving the rest for
    the final independent partition and witness. Hard timeout still fails closed.
    Caller still needs an outer process watchdog for hostile native callbacks.
    """
    if type(max_rows) is not int or not 1 <= max_rows <= MAX_ROWS or type(max_leaves) is not int or not 1 <= max_leaves <= MAX_LEAVES:
        raise ValueError('bounded fold frontier work')
    if type(seconds) not in (int, float) or not 0 < seconds <= 20 or not callable(verify) or check is not None and not callable(check):
        raise ValueError('explicit cooperative fold frontier deadline and witness')
    cfg = old._config(game)
    if q.target != 'actual' or type(q.hero) is not int or q.hero not in (0, 1) or q.bb != cfg['rules']['bb']:
        raise ValueError('actual native HU identity required')
    if q.identity.get('game') != cfg or q.identity.get('native_SHA') != _sha(native.__file__) or q.identity.get('source_SHA') != _sha(native_ev.__file__):
        raise ValueError('original decomposition identity required')
    if set(q.groups) != set(q.den) or set(q.terminal) != set(q.den) or set(q.terminal_mass) != set(q.den):
        raise ValueError('complete hand class identity')
    if len(q.leaves) > 129 or len({l.ident for l in q.leaves}) != len(q.leaves) or len({tuple(l.prefix) for l in q.leaves}) != len(q.leaves):
        raise ValueError('bounded unique original frontier')
    if policy.policy_digest != q.digest or verify() is not True:
        raise ValueError('frozen policy witness required')
    start = time.monotonic()
    deadline = start + seconds
    soft_deadline = start + seconds * 0.8
    def guard():
        if policy.policy_digest != q.digest or check is not None and check() is False:
            raise ValueError('fold frontier witness/resource changed')
        if time.monotonic() >= deadline:
            raise TimeoutError('fold frontier cooperative deadline')
    def soft_expired():
        guard()
        return time.monotonic() >= soft_deadline
    def mass(h, o):
        return native_ev.weighted_mass(q.groups, q.pairs, o, h)
    leaves = {l.ident: l for l in q.leaves}
    terminal = dict(q.terminal)
    terminal_mass = dict(q.terminal_mass)
    original_masses = {}
    conditioned = {}
    rows = 0
    try:
        candidates = []
        for leaf in q.leaves:
            guard()
            before = mass(leaf.own, leaf.opponent)
            original_masses[leaf.ident] = before
            if not any(before.values()):
                continue
            state = native_ev._state(native, game, leaf.prefix)
            if state.is_terminal():
                raise ValueError('unexpected terminal residual leaf')
            if state.is_chance_node():
                continue
            offered = tuple(state.legal_actions())
            actor = state.current_player()
            if state.audit()['round'] != 0 or actor not in (0, 1):
                raise ValueError('preflop live frontier required')
            if 0 not in offered:
                continue
            vector = leaf.own if actor == q.hero else dict(zip(q.pairs, leaf.opponent))
            cost = sum(bool(w) for w in vector.values())
            if not cost:
                raise ValueError('positive mass without acting reach')
            priority = max((before[k] / q.den[k] for k in q.den if q.den[k]), default=F(0)) / cost
            candidates.append((priority, leaf.ident, actor, offered, cost))
        if any(q.terminal_mass[k] + sum(v[k] for v in original_masses.values()) != q.den[k] for k in q.den):
            raise ValueError('original terminal/frontier partition')
        for _, ident, actor, offered, cost in sorted(candidates, key=lambda x: (-x[0], x[1])):
            if soft_expired():
                break
            if len(conditioned) >= max_leaves or rows + cost > max_rows:
                continue
            leaf = leaves[ident]
            vector = leaf.own if actor == q.hero else dict(zip(q.pairs, leaf.opponent))
            probs = {}
            for hole, weight in vector.items():
                if weight:
                    if soft_expired():
                        break
                    actions, p = native_ev._row(native, game, policy, leaf.prefix, actor, hole)
                    rows += 1
                    guard()
                    if tuple(actions) != offered:
                        raise ValueError('native Fold row identity changed')
                    probs[hole] = p[offered.index(0)]
            # Never transfer a partially evaluated acting reach vector.
            if len(probs) != cost or soft_expired():
                break
            folded, continued = math.split(vector, probs)
            if actor == q.hero:
                fh, fo, rh, ro = folded, leaf.opponent, continued, leaf.opponent
            else:
                fh, fo = leaf.own, tuple(folded[h] for h in q.pairs)
                rh, ro = leaf.own, tuple(continued[h] for h in q.pairs)
            f, r = mass(fh, fo), mass(rh, ro)
            if not any(f.values()):
                continue
            state = native_ev._state(native, game, leaf.prefix)
            audit = state.audit()
            live, remaining = audit['live'], audit['remaining']
            if len(live) != 2 or len(remaining) != 2 or any(audit['dead']) or any(audit['folded']) or any(type(v) is not int or v < 0 for v in (*live, *remaining)) or any(live[i]+remaining[i] != cfg['stacks'][i] for i in (0, 1)):
                raise ValueError('exact HU Fold ledger unavailable')
            value = F(min(live), q.bb) * (-1 if actor == q.hero else 1)
            state.apply_action(0)
            returns = state.returns()
            if not state.is_terminal() or len(returns) != 2 or any(int(v) != v for v in returns) or sum(returns) or F(int(returns[q.hero]), q.bb) != value:
                raise ValueError('native terminal Fold settlement mismatch')
            nt, nm = math.transfer(q.den, terminal, terminal_mass, original_masses[ident], f, r, value)
            if soft_expired():
                break
            # Commit the whole exact split only after both blocker partitions
            # and terminal settlement have independently passed.
            terminal, terminal_mass = nt, nm
            if any(r.values()):
                leaves[ident] = native_ev.Leaf(ident, tuple(leaf.prefix), rh, tuple(ro), leaf.kind, leaf.coefficients)
            else:
                del leaves[ident]
            conditioned[ident] = (tuple(leaf.prefix), actor, MappingProxyType(probs))
        guard()
        totals = dict(terminal_mass)
        for leaf in leaves.values():
            guard()
            m = mass(leaf.own, leaf.opponent)
            for k in totals:
                totals[k] += m[k]
        guard()
        if totals != q.den:
            raise ValueError('refined terminal/frontier partition')
        result = copy.copy(q)
        result.leaves = list(leaves.values())
        result.terminal, result.terminal_mass = terminal, terminal_mass
        result.response_rows = q.response_rows + rows
        return result, MappingProxyType(conditioned), dict(provider_rows=rows, extracted_leaves=len(conditioned),
            resolved_mass_before=dict(q.terminal_mass), resolved_mass_after=dict(terminal_mass), formal_pass=False)
    finally:
        if policy.policy_digest != q.digest or verify() is not True:
            raise ValueError('post-refinement frozen witness failed')


class PreparedFrontierFold(old.PreparedRB):
    """Distinct estimator. Never silently substitute the conditioned law."""
    estimator = ESTIMATOR

    def __init__(self, *args, conditioned, max_runouts=0, runout_kernel=None, **kwargs):
        super().__init__(*args, **kwargs)
        if type(max_runouts) is not int or max_runouts not in (0,44,990) or (max_runouts==990)!=(runout_kernel is not None):raise ValueError('fixed frontier runout option')
        self._conditioned = conditioned
        self._max_runouts = max_runouts
        self.runout_integrated = 0
        self.flop_integrated = 0
        self._runout_kernel = runout_kernel

    def _sample_world(self, rng, budget):
        return old.sample_world(self.mixture, self.hero, rng, check=budget.check)

    def _value(self, world, provider, verify, budget, count):
        return old.rollout_world_rb(self.native, self.game, provider, world, hero=self.hero,
            expected_digest=self.digest, verify_unchanged=verify, budget=budget, weight_cache=self._rb_cache,
            **(dict(max_runouts=self._max_runouts,runout_counter=count,runout_kernel=self._runout_kernel) if self._max_runouts else {}))

    def draw(self, rng, *, budget):
        budget.available()
        before = rng.getstate()
        if self._batch_owner is not None and self._batch_owner != threading.get_ident():
            raise ValueError('residual batch owner mismatch')
        verify = (lambda: True) if self._batch_owner is not None else self.verify
        try:
            world = self._sample_world(rng,budget)
            record = self._conditioned.get(world.leaf)
            provider = self.policy
            if record is not None:
                prefix, actor, probs = record
                if prefix != world.prefix:
                    raise ValueError('conditioned frontier prefix changed')
                s = old.base.prepare_state(self.native, self.game, world.deck, prefix)
                if s.is_terminal() or s.is_chance_node() or s.current_player() != actor:
                    raise ValueError('conditioned native frontier changed')
                expected = observation(s)
                class FirstOnly:
                    used = False
                    @property
                    def policy_digest(inner):
                        return self.policy.policy_digest
                    def row(inner, o, average=False):
                        if inner.used:
                            return self.policy.row(o, average)
                        if o.key != expected.key or o.actor != actor or tuple(o.actions) != tuple(expected.actions) or 0 not in o.actions:
                            raise ValueError('conditioned first observation mismatch')
                        row = old.base.exact_row(self.policy, o)
                        if row[o.actions.index(0)] != probs.get(tuple(sorted(o.own))):
                            raise ValueError('conditioned Fold probability changed')
                        inner.used = True
                        return math.conditional_nonfold(o.actions, row)
                provider = FirstOnly()
            integrated = []
            def count(street):
                if street not in ((3,4) if self._runout_kernel is not None else (4,)) or integrated:raise ValueError('exact runout accounting')
                integrated.append(street)
            value = self._value(world,provider,verify,budget,count)
            if record is not None and not provider.used:
                raise ValueError('conditioned row was not consumed')
            budget.check()
            value = old.grid_sample(value, rng)
            budget.check()
            if not self.support[0] <= value <= self.support[1]:
                raise ValueError('rounded sample outside support')
            self.runout_integrated += len(integrated)
            self.flop_integrated += integrated.count(3)
            return value
        except Exception:
            self._rb_cache = None
            rng.setstate(before)
            raise
