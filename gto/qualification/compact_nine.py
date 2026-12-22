"""Opt-in exact-row memory candidate; never modifies historical solvers/checkpoints.
The row budget is an accounting model, not a process RSS or release-storage limit.
No eviction, hand abstraction changes, training invocation or formal BR claim.
"""
import bisect
import math
from collections.abc import Mapping
import numpy as np

class FrozenRegretView(Mapping):
    """Normalize only when read, while the parent step owns the regret table."""
    def __init__(self, rows):
        # Parent SparseJoint replaces arrays at commit; retain pre-step array references.
        self.rows = dict(rows)
    def __iter__(self):
        return iter(self.rows)
    def __len__(self):
        return len(self.rows)
    def __getitem__(self, key):
        v = self.rows[key]
        total = v.sum()
        return v / total if total > 0 else np.ones(len(v)) / len(v)


def row_accounting(actions, history):
    """Deterministic conservative row charge; not an allocator measurement."""
    return sum(1024 + 2 * len(k.encode('utf-8')) + 128 * len(a)
               + sum(128 + 16 * len(p) for _, p in history.get(k, ()))
               for k, a in actions.items())


def exact_lazy_averages(solver, actions, info, pi):
    T = solver.t + 1
    allactions = {**solver.actions, **actions}
    known = {**solver.lazy_info, **info}
    if set(known) != set(allactions):
        raise ValueError('lazy infoset metadata incomplete')
    # Account for the potential additional history entry for every row, before
    # changing any optimizer state. No row is discarded or approximated.
    charge = row_accounting(allactions, solver.behavior_history)
    charge += sum(128 + 16 * len(a) for a in allactions.values())
    if charge > solver.row_budget_bytes:
        raise ValueError('compact row byte budget; incompletebatch')
    current = {}
    def policy_at(key, t):
        if t == T:
            try:
                return pi[key]
            except KeyError:
                pass
        else:
            history = solver.behavior_history.get(key, ())
            i = bisect.bisect_right(history, t, key=lambda h: h[0]) - 1
            if i >= 0:
                return history[i][1]
        return np.ones(len(allactions[key])) / len(allactions[key])
    def current_reach(key):
        if key not in current:
            parent = known[key]['parent']
            current[key] = 1. if parent is None else current_reach(parent[0]) * policy_at(parent[0], T)[parent[1]]
        return current[key]
    def prior_reach(key, t):
        # Do not keep a (row,time) cache across discoveries. Preserve the
        # original root-to-leaf multiplication order and fsum order exactly.
        chain = []
        parent = known[key]['parent']
        while parent is not None:
            chain.append(parent)
            parent = known[parent[0]]['parent']
        value = 1.
        for p, action in reversed(chain):
            value = value * policy_at(p, t)[action]
        return value
    output = {}
    for key in allactions:
        mass = known[key]['mass']
        if key in solver.A:
            output[key] = solver.A[key] + T * mass * current_reach(key) * policy_at(key, T)
        else:
            output[key] = np.ones(len(allactions[key])) / len(allactions[key]) * mass * math.fsum(
                t * (current_reach(key) if t == T else prior_reach(key, t)) for t in range(1, T + 1))
    return output, known


class CompactLazyMixin:
    def __init__(self, *args, row_budget_bytes, **kwargs):
        from pathlib import Path
        from gto.qualification.policy import sha
        if type(row_budget_bytes) is not int or row_budget_bytes <= 0:
            raise ValueError('explicit positive row accounting budget required')
        if kwargs.get('average_mode') != 'lazy':
            raise ValueError('compact candidate requires exact lazy averaging')
        self.row_budget_bytes = row_budget_bytes
        self._compact_step = False
        super().__init__(*args, **kwargs)
        self.identity['compact_candidate'] = dict(source_sha256=sha(Path(__file__)), row_budget_bytes=row_budget_bytes,
                                                  max_infosets=self.max_infosets, eviction=False)
    def policy(self, average=True):
        if not average and self._compact_step:
            return FrozenRegretView(self.R)
        return super().policy(average)
    def lazy_averages(self, actions, info, pi):
        return exact_lazy_averages(self, actions, info, pi)
    def step(self):
        if self.identity['compact_candidate']['row_budget_bytes'] != self.row_budget_bytes or self.identity['compact_candidate']['max_infosets'] != self.max_infosets:
            raise ValueError('compact capacity identity changed')
        # Parent restores RNG on pre-commit failure. Its chance batch is
        # transient (not in state()), but must also survive a rejected step.
        previous_batch = self.batch
        self._compact_step = True
        try:
            return super().step()
        except Exception:
            self.batch = previous_batch
            raise
        finally:
            self._compact_step = False
    def restore(self, state):
        if row_accounting(state['actions'], state.get('behavior_history', {})) > self.row_budget_bytes:
            raise ValueError('compact checkpoint row budget')
        return super().restore(state)


def candidate_class(mode):
    if mode == 'iid':
        from gto.qualification.integrated_solver import Multiplayer as Base
    elif mode == 'stratified':
        from gto.qualification.stream_multiplayer import Stratified as Base
    else:
        raise ValueError('unknown N-owner proposal')
    class CompactCandidate(CompactLazyMixin, Base):
        pass
    return CompactCandidate


def migrate_candidate(native, n, seed, mode, *, max_infosets, row_budget_bytes):
    """Restore the existing protected 9max source, then verify every state field.

    This is restore-only. The caller must separately approve any new learning.
    """
    from gto.qualification.stream_multiplayer_study import migrated
    from gto.qualification.native_mccfr import digest
    if n != 9 or type(max_infosets) is not int or not 1 <= max_infosets <= 100000:
        raise ValueError('explicit bounded 9max candidate capacity required')
    old, game = migrated(native, n, seed, mode)
    state = old.state()
    cls = candidate_class(mode)
    q = cls(native, game, seed=old.identity['seed'], chance_batch=old.chance_batch,
            average_mode='lazy', max_nodes=old.max_nodes, max_seconds=old.max_seconds,
            max_infosets=max_infosets, row_budget_bytes=row_budget_bytes)
    if {k:v for k,v in q.identity.items() if k != 'compact_candidate'} != {k:v for k,v in old.identity.items() if k != 'migration'}:
        raise ValueError('candidate game/algorithm identity changed')
    q.identity['migration'] = old.identity['migration']
    q.identity['compact_candidate']['parent_state_digest'] = state['digest']
    migrated_state = {**state, 'identity':q.identity}
    migrated_state['digest'] = digest({k:v for k,v in migrated_state.items() if k != 'digest'})
    q.restore(migrated_state)
    restored = q.state()
    if any(restored[k] != state[k] for k in state if k not in ('identity','digest')):
        raise ValueError('compact migration changed optimizer state')
    return q, game
