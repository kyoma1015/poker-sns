"""ISOLATED exact terminal-plus-residual law over existing Decomposition/Leaf.

Reuse weighted_mass and integer_weights; no native rollout/evaluation/IO.
The simulator may sample hidden cards, but they are NEVER policy observations.
Only the declared normalized binary-rational policy law is covered; native CDF
execution error, variance reduction and precision improvements are unproved.
"""
from fractions import Fraction as F
from bisect import bisect_right
from itertools import accumulate
from weakref import WeakKeyDictionary
from gto.qualification.nonterminal_ev import BlockerIndex
from gto.qualification.archived_integer_ev import integer_weights
from gto.qualification.residual_eval.error_priority import number
from gto.qualification.residual_eval.blocked_cdf import CollisionFallback


SAMPLER='residual-exact-cdf-rejection-v2'
MAX_REJECTIONS=100000
_OP_CDFS=WeakKeyDictionary()


class ExactCDF:
    """One exact integer normalization, reused without floating quantization."""
    def __init__(self,items,weights):
        self.items=tuple(items);weights=tuple(weights)
        if len(self.items)!=len(weights):raise ValueError('CDF item/weight shape')
        self.cdf=tuple(accumulate(integer_weights(weights)));self.total=self.cdf[-1] if self.cdf else 0
        if self.total<=0:raise ValueError('positive conditional draw mass required')
    def draw(self,rng):return self.items[bisect_right(self.cdf,rng.randrange(self.total))]


def pick(items,weights,rng):
    # Compatibility helper for changing distributions, not used by Mixture.draw.
    return ExactCDF(items,weights).draw(rng)


class ResidualMixture:
    def __init__(self,q,label,*,expected_digest,bounded_collision=False):
        if type(bounded_collision) is not bool:raise ValueError('explicit collision mode')
        self._collision=CollisionFallback() if bounded_collision else None
        if q.digest!=expected_digest:raise ValueError('fixed policy identity')
        self.digest=q.digest;self.label=label;self.z=number(q.den[label]);self.terminal=number(q.terminal[label]);self.terminal_mass=number(q.terminal_mass[label])
        if self.z<=0 or not 0<=self.terminal_mass<=self.z:raise ValueError('positive target and nonnegative terminal mass required')
        group=tuple(q.groups[label]);pairs=tuple(q.pairs)
        if not group or len(set(group))!=len(group) or any(len(h)!=2 or not 0<=h[0]<h[1]<52 for h in group):raise ValueError('unique physical own hands')
        self.pairs=pairs;self.leaves={};self.mass={};seen=set();self._own_cdfs={};self._op_cdfs={}
        try:shared=_OP_CDFS.setdefault(q,{})
        except TypeError:shared={} # Unhashable/non-weakref fixture: correct local fallback.
        for leaf in q.leaves:
            if leaf.ident in seen:raise ValueError('unique leaf identity')
            seen.add(leaf.ident)
            own={h:number(w) for h,w in leaf.own.items()}
            key=(expected_digest,leaf.ident);entry=shared.get(key)
            immutable=isinstance(q.pairs,tuple) and all(isinstance(h,tuple) for h in q.pairs) and isinstance(leaf.opponent,tuple) and all(type(w) in (int,F) for w in leaf.opponent)
            cached=immutable and entry is not None and entry[0] is q.pairs and entry[1] is leaf.opponent
            opponent=entry[2] if cached else tuple(number(w) for w in leaf.opponent)
            if any(w<0 for w in own.values()) or (not cached and any(w<0 for w in opponent)):raise ValueError('nonnegative reach required')
            blocker=entry[4] if cached else BlockerIndex(pairs,opponent)
            marginal=blocker.mass({h:[h] for h in group},own)
            mass=sum(marginal.values(),F(0))
            if mass!=blocker.mass({label:group},own)[label]:raise ValueError('leaf/own marginal mismatch')
            if mass:
                self.leaves[leaf.ident]=({h:own.get(h,F(0)) for h in group},opponent,marginal,tuple(leaf.prefix));self.mass[leaf.ident]=mass
                self._own_cdfs[leaf.ident]=ExactCDF(tuple(marginal),tuple(marginal.values()))
                op_cdf=entry[3] if cached else ExactCDF(pairs,opponent)
                self._op_cdfs[leaf.ident]=op_cdf
                if immutable and not cached:shared[key]=(q.pairs,leaf.opponent,opponent,op_cdf,blocker)
        self.residual=sum(self.mass.values(),F(0))
        if self.terminal_mass+self.residual!=self.z:raise ValueError('independent exact mass partition required')
        self._leaf_cdf=ExactCDF(tuple(self.mass),tuple(self.mass.values())) if self.residual else None

    def contract(self):
        return dict(policy_digest=self.digest,label=self.label,terminal_analytic_contribution=str(self.terminal/self.z),
            terminal_mass=str(self.terminal_mass/self.z),residual_mass=str(self.residual/self.z),
            leaf_conditional_probabilities={str(k):str(m/self.residual) for k,m in self.mass.items()} if self.residual else {},
            residual_sampling_defined=bool(self.residual),native_CDF_execution_error_upper=None,
            full_native_BR_upper=None,formal_precision_cells=0,sampler_namespace=SAMPLER if self._collision is None else 'residual-exact-cdf-bounded-collision-v3',
            rejection_attempt_cap=MAX_REJECTIONS if self._collision is None else self._collision.attempts,old_MC_seed_stream_preserved=False)

    def probability(self,leaf,own,opponent):
        """Exact residual joint probability; useful for a small independent oracle."""
        if not self.residual:raise ValueError('zero residual has no conditional distribution')
        if leaf not in self.leaves:return F(0)
        h,o=tuple(own),tuple(opponent);ow,op,_,_=self.leaves[leaf]
        if h not in ow or set(h)&set(o) or o not in self.pairs:return F(0)
        return ow[h]*op[self.pairs.index(o)]/self.residual

    def draw(self,rng,check=None):
        """Exact same residual law; NEW source/MC namespace, not old RNG stream.

        Opponent is drawn from ONE leaf CDF then rejected on card collision.
        Guard failure or cap exhaustion aborts the draw, never skip/retry an
        own hand or publish a partial successful-sample confidence interval.
        """
        if not self.residual:raise ValueError('zero residual has no conditional distribution')
        if check is not None and not callable(check):raise ValueError('callable rejection resource guard')
        def guard():
            if check is not None and check() is False:raise TimeoutError('residual rejection guard refused')
        guard();leaf=self._leaf_cdf.draw(rng)
        own,op,marginal,prefix=self.leaves[leaf]
        guard();h=self._own_cdfs[leaf].draw(rng)
        if marginal.get(h,F(0))<=0 or own.get(h,F(0))<=0:raise ValueError('zero compatible own/opponent mass')
        # Positive marginal and positive own reach prove positive compatible
        # opponent mass BEFORE rejection. No per-own opponent CDF is allocated.
        if self._collision is not None:
            opponent=self._collision.draw(self._op_cdfs[leaf],h,rng,guard)
            return leaf,h,opponent,prefix
        for _ in range(MAX_REJECTIONS):
            guard();opponent=self._op_cdfs[leaf].draw(rng)
            if h[0] not in opponent and h[1] not in opponent:return leaf,h,opponent,prefix
        raise TimeoutError('residual opponent rejection budget exhausted')

    def combine(self,residual_mean):
        if not self.residual:
            if residual_mean is not None:raise ValueError('no residual estimate is needed')
            return self.terminal/self.z
        if residual_mean is None:raise ValueError('residual expectation remains UNKNOWN')
        return self.terminal/self.z+self.residual/self.z*number(residual_mean)
