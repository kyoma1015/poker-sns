"""Pure planning arithmetic; no solver execution or convergence prediction.

All stack/profile lists supplied here are proposals, never approval records.
Saved process RSS is intentionally not used as bytes per strategy row.
"""
from dataclasses import dataclass
from math import ceil, isfinite, log


def positive(value, name):
    if not isfinite(value) or value <= 0:
        raise ValueError(name + ' must be finite and positive')
    return value


def natural(value, name, minimum=1):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(name + ' must be an integer >= ' + str(minimum))
    return value


def proposed_grid(stack_labels, profile_labels, seats=tuple(range(2, 10))):
    """Count equal-stack scenarios only; unequal stacks have no finite total."""
    stacks, profiles, seat_counts = tuple(stack_labels), tuple(profile_labels), tuple(seats)
    if not stacks or not profiles or not seat_counts:
        raise ValueError('nonempty explicit proposed lists required')
    for values in (stacks, profiles, seat_counts):
        if len(set(values)) != len(values):
            raise ValueError('duplicate labels')
    if any(not isinstance(s, int) or isinstance(s, bool) or not 2 <= s <= 9 for s in seat_counts):
        raise ValueError('seats must be 2..9')
    if any(not isinstance(label, str) or not label.strip() for label in stacks + profiles):
        raise ValueError('nonempty labels required')
    return dict(status='PROPOSED_NOT_APPROVED', equal_stack_scenarios=len(stacks)*len(profiles)*len(seat_counts),
                seat_position_queries=len(stacks)*len(profiles)*sum(seat_counts),
                position_scope='query count only; joint solver work is not multiplied by seat count',
                seat_counts=list(seat_counts), stack_labels=list(stacks), profile_labels=list(profiles),
                unequal_stack_total='UNKNOWN: continuous stack vectors are not finitely enumerable')


@dataclass(frozen=True)
class ImmutableInput:
    """Digests must cover full state (including cards), policy and evaluator inputs."""
    state_sha256: str
    policy_sha256: str
    rules_sha256: str
    profile_sha256: str
    evaluator_sha256: str

    def __post_init__(self):
        for digest in self.__dict__.values():
            if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
                raise ValueError('canonical lowercase SHA256 required')


def reusable_result(source, target):
    """Equality permits reuse of immutable results, never transfer of strategies."""
    if not isinstance(source, ImmutableInput) or not isinstance(target, ImmutableInput):
        raise TypeError('complete ImmutableInput identities required')
    return source == target


def action_ev_work(actions, joint_samples, analytic_successor_terms=None):
    """Term counts, not runtime: analytic terms require valid conditional probabilities.

    Sharing one joint deal across actions does not remove the action factor;
    analytic evaluation can eliminate sampling only where the sum is tractable.
    """
    natural(actions, 'actions'); natural(joint_samples, 'joint_samples')
    if analytic_successor_terms is not None:
        natural(analytic_successor_terms, 'analytic_successor_terms')
    return dict(joint_deals=joint_samples, shared_deal_action_evaluations=actions*joint_samples,
                analytic_term_evaluations=None if analytic_successor_terms is None else actions*analytic_successor_terms,
                runtime_seconds='UNKNOWN: benchmark action/term cost first')


def residual_sample_budget(residual_mass, payoff_width, epsilon, delta, comparisons=1):
    """IID bounded residual conditional samples, simultaneous Hoeffding guarantee.

    EV = exact_part + residual_mass * E[X]. Width is a certified conditional
    payoff range, not an observed sample min/max. Mass must be certified or its
    uncertainty must be charged separately to epsilon. This is fixed-policy EV
    precision, not regret, exploitability, or strategy convergence.
    """
    if not isfinite(residual_mass) or not 0 <= residual_mass <= 1:
        raise ValueError('residual_mass must be in [0,1]')
    if not isfinite(payoff_width) or payoff_width < 0:
        raise ValueError('payoff_width must be finite and nonnegative')
    positive(epsilon, 'epsilon'); natural(comparisons, 'comparisons')
    if not isfinite(delta) or not 0 < delta < 1:
        raise ValueError('delta must be in (0,1)')
    width = residual_mass * payoff_width
    return dict(status='INFERRED_CONDITIONAL_BOUND', samples=ceil(width**2 * log(2*comparisons/delta)/(2*epsilon**2)),
                weighted_payoff_width=width, epsilon=epsilon, delta=delta, comparisons=comparisons,
                formal_strategy_quality='UNKNOWN')


def bounded_stage(*, requested_units, measured_units, measured_cpu_seconds,
                  cpu_limit_seconds, row_limit, measured_rows, measured_payload_bytes=None,
                  storage_limit_bytes=None, peak_rss_bytes=None):
    """Linear local pilot projection; enforce CPU and row caps separately.

    A serialization byte measurement may be supplied; RSS cannot substitute.
    Nonlinear tree growth makes extrapolated units a planning ceiling only.
    """
    for name, value in [('requested_units', requested_units), ('measured_units', measured_units),
                        ('row_limit', row_limit), ('measured_rows', measured_rows)]:
        natural(value, name)
    positive(measured_cpu_seconds, 'measured_cpu_seconds'); positive(cpu_limit_seconds, 'cpu_limit_seconds')
    for name, value in [('measured_payload_bytes', measured_payload_bytes), ('storage_limit_bytes', storage_limit_bytes),
                        ('peak_rss_bytes', peak_rss_bytes)]:
        if value is not None:
            natural(value, name)
    rate = measured_units / measured_cpu_seconds
    units = min(requested_units, int(cpu_limit_seconds*rate), row_limit*measured_units//measured_rows)
    bytes_per_unit = None if measured_payload_bytes is None else measured_payload_bytes/measured_units
    if storage_limit_bytes is not None and bytes_per_unit is not None:
        units = min(units, int(storage_limit_bytes/bytes_per_unit))
    return dict(status='INFERRED_LOCAL_LINEAR_PILOT_ONLY', planned_unit_cap=units,
                projected_cpu_seconds=units/rate, cpu_limit_seconds=cpu_limit_seconds,
                projected_rows=ceil(units*measured_rows/measured_units), row_limit=row_limit,
                projected_payload_bytes='UNKNOWN' if bytes_per_unit is None else ceil(units*bytes_per_unit),
                storage_limit_bytes=storage_limit_bytes, storage_gate='UNKNOWN' if bytes_per_unit is None else 'MODELED',
                measured_process_peak_rss_bytes=peak_rss_bytes, projected_peak_rss_bytes='UNKNOWN',
                formal_quality_resources='UNKNOWN', completion_date='UNKNOWN')


def finite_campaign_envelope(scenarios, seeds, stage_cpu_limits_seconds,
                             per_run_payload_bytes=None, retained_copies=1,
                             cpu_parallelism=1):
    """Allocate capped stage work; this does not say the caps suffice for quality.

    CPU/parallelism is an ideal scheduling lower bound, not an elapsed-time
    promise. Storage excludes executable/dependencies, logs and filesystem costs.
    """
    natural(scenarios, 'scenarios'); natural(seeds, 'seeds')
    natural(retained_copies, 'retained_copies'); natural(cpu_parallelism, 'cpu_parallelism')
    stages = dict(stage_cpu_limits_seconds)
    if not stages:
        raise ValueError('explicit stage CPU limits required')
    for name, seconds in stages.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError('stage names required')
        positive(seconds, name)
    runs = scenarios*seeds
    cpu = runs*sum(stages.values())
    if per_run_payload_bytes is not None:
        natural(per_run_payload_bytes, 'per_run_payload_bytes')
    return dict(status='PROPOSED_CAPPED_ALLOCATION_NOT_QUALITY_FORECAST', runs=runs,
                stage_cpu_allocations_seconds={k: runs*v for k,v in stages.items()},
                total_cpu_allocation_seconds=cpu,
                ideal_full_utilization_wall_seconds=cpu/cpu_parallelism,
                payload_storage_bytes='UNKNOWN' if per_run_payload_bytes is None else runs*retained_copies*per_run_payload_bytes,
                stage_quality_sufficiency='UNKNOWN', completion_date='UNKNOWN')
