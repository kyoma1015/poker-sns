"""Isolated fixed-prefix169 aggregate sharing/transport candidate.

No original-policy evaluation/IO. No existing module, plan, or wire protocol is
modified. The existing private_law hook shares opponent posterior only; own
reach still runs separately inside each action's original decomposition.
"""
import hashlib,inspect,json
from fractions import Fraction as F
from pathlib import Path
from gto.abstract.model import CLASSES
from gto.abstract import model as hand_model
from gto.qualification import nonterminal_ev as n
from gto.qualification.nonterminal_cell_contract import aggregate_cells
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.residual_eval.prepared_nonterminal_components import Prepared
from gto.qualification.residual_eval.aggregate_frames import encode,decode,Limits,encode_partition,decode_partition,PartitionBudget
from gto.qualification.residual_eval.witness_adapter import strict_witness


def _sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class _Count:
    def __init__(self,p):self.p=p;self.rows=0
    @property
    def policy_digest(self):return self.p.policy_digest
    def row(self,o,average=False):self.rows+=1;return self.p.row(o,average)


class PrefixContext:
    """One bounded immutable-by-convention prefix cache, not a global cache.

    A verifier is required before/after preparation and each decomposition.
    Synthetic tests use a stateless synthetic provider; live use would require
    the existing full array/RNG witness in the SAME protected process.
    """
    def __init__(self,native,game,policy,prefix,*,target,verify_unchanged):
        if target not in ('actual','counterfactual') or not callable(verify_unchanged):raise ValueError('explicit target and frozen-state verifier')
        self.native,self.game,self.policy=native,game,policy
        self.prefix=tuple(prefix);self.target=target;self.verify=strict_witness(verify_unchanged)
        self.identity=self._identity();self.key=hashlib.sha256(json.dumps(self.identity,sort_keys=True).encode()).hexdigest()
        self.counter=_Count(policy);self._check()
        hero,actions,pairs,masses=n.base.posterior(native,game,self.counter,self.prefix)
        self.hero=hero;self.actions=tuple(actions)
        self.pairs=tuple(tuple(p) for p in pairs);self.masses=tuple(F(m) for m in masses)
        if len(self.pairs)!=1326 or len(set(self.pairs))!=1326 or any(m<0 for m in self.masses):raise ValueError('complete nonnegative private posterior')
        self.preparation_rows=self.counter.rows;self._check()

    def _identity(self):
        source=inspect.getsourcefile(type(self.policy))
        if source is None:raise ValueError('explicit provider implementation source required')
        return dict(policy_digest=self.policy.policy_digest,provider_source_SHA=_sha(source),
            sharing_source_SHA=_sha(__file__),class_source_SHA=_sha(hand_model.__file__),class_order=list(CLASSES),
            decomposition_source_SHA=_sha(n.__file__),posterior_source_SHA=_sha(n.base.__file__),
            native_SHA=_sha(self.native.__file__),game=checked_config(self.game),
            public_prefix=list(self.prefix),target=self.target)

    def _check(self):
        if self.verify() is not True or self._identity()!=self.identity:raise ValueError('frozen prefix identity/witness changed')

    def decompose(self,action,*,labels=CLASSES,**budgets):
        if any(k in budgets for k in ('private_law','target','expected_digest')):raise ValueError('cache identity arguments cannot be overridden')
        if action not in self.actions:raise ValueError('legal native action')
        self._check();before=self.counter.rows
        analysis=n.decompose(self.native,self.game,self.counter,self.prefix,action,
            expected_digest=self.identity['policy_digest'],labels=tuple(labels),target=self.target,
            private_law=(self.pairs,self.masses),**budgets)
        self._check()
        if analysis.hero!=self.hero:raise ValueError('cached actor mismatch')
        return analysis,dict(prefix_cache_key=self.key,preparation_policy_rows=self.preparation_rows,
            action_policy_rows=self.counter.rows-before,opponent_posterior_shared=True,own_reach_shared=False,
            action_frontier_shared=False,original_private_law_scope=analysis.scope,
            original_policy_cells_evaluated=0,formal_precision_cells=0)


def physical_aggregate(analysis):
    """Same cells as enclose(bounds=None), with one all-class mass proof.

    Prepared validates every leaf/private mass and copies the fixed numeric
    state once. Uniform physical support is unchanged, NEVER a quality proof.
    No per-leaf caller bounds or residual rollout are silently substituted.
    """
    terminal_mass={k:F(v) for k,v in analysis.terminal_mass.items()}
    prepared=Prepared(analysis);rows={};fallback=False
    for label,z in prepared.den.items():
        if not z:
            rows[label]=dict(status='ZERO_ACTUAL_REACH' if prepared.target=='actual' else 'ZERO_COUNTERFACTUAL_MASS',EV=None,interval=None,reach_mass='0',resolved_mass=None,residual_mass=None,mass_partition_verified=None)
            continue
        residual=z-terminal_mass[label]
        if residual<0:raise ValueError('negative remaining mass')
        lo=(prepared.terminal[label]+residual*analysis.support[0])/z
        hi=(prepared.terminal[label]+residual*analysis.support[1])/z
        exact=residual==0;fallback|=bool(residual)
        rows[label]=dict(status='EXACT_TERMINAL_SUM' if exact else 'UNRESOLVED_CONTINUATION',EV=str(lo) if exact else None,interval=[str(lo),str(hi)],reach_mass=str(z),resolved_mass=str(terminal_mass[label]/z),residual_mass=str(residual/z),mass_partition_verified=True)
    cells=aggregate_cells(rows)
    return prepared,cells,fallback


def package(analysis,*,limits=Limits()):
    prepared,cells,fallback=physical_aggregate(analysis)
    reply=dict(status='COMPLETED',cells=cells,response_rows=analysis.response_rows,
        expanded_public_nodes=analysis.expanded,unresolved_leaves=len(analysis.leaves),
        physical_fallback_used=fallback,source_identity=analysis.identity,
        # This helper does not perform child-local optimizer/RNG verification.
        # It is deliberately NOT publishable by the existing runtime gate.
        array_rng_verified_in_child=False)
    manifest,frames=encode(reply,limits)
    decoded=decode(frames,expected_sha=manifest['canonical_SHA'],limits=limits)
    if decoded!=reply:raise ValueError('canonical aggregate roundtrip')
    return dict(manifest=manifest,frames=frames,prepared=prepared,cells=cells,
        existing_runtime_publishable=False,original_policy_precision_cells=0,formal_precision_cells=0)


def package_partitioned(analysis,*,expected_labels=CLASSES,limits=Limits(),budget=PartitionBudget()):
    """All-label aggregate once; byte chunks never rerun private evaluation."""
    prepared,cells,fallback=physical_aggregate(analysis)
    reply=dict(status='COMPLETED',cells=cells,response_rows=analysis.response_rows,
        expanded_public_nodes=analysis.expanded,unresolved_leaves=len(analysis.leaves),
        physical_fallback_used=fallback,source_identity=analysis.identity,
        array_rng_verified_in_child=False)
    manifest,parts=encode_partition(reply,expected_labels=expected_labels,limits=limits,budget=budget)
    result=decode_partition(manifest,parts,expected_sha=manifest['canonical_SHA'],expected_labels=expected_labels,limits=limits,budget=budget)
    if result!=reply:raise ValueError('all-label canonical aggregate roundtrip')
    return dict(manifest=manifest,parts=parts,prepared=prepared,cells=cells,
        existing_runtime_publishable=False,original_policy_precision_cells=0,formal_precision_cells=0)
