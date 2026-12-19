"""Isolated complete residual draw -> finite-look confidence adapter.

No snapshot loading or policy selection. Caller supplies an already prepared,
unchanged fixed-policy sampler. No partial-success return on resource failure.
"""
import hashlib,json,random,time,resource
from fractions import Fraction as F
from gto.qualification.residual_eval.residual_confidence import enclose
from . import rational_wire,estimator_plan


TIME_POLICY='completed-look-reserve-v1'
SUPPORT_STOP='exact-physical-support-before-sampling-v1'
SUPPORT_SCOPE='deterministic physical support; no residual samples; NOT uniform BR'


def cell_seconds(deadline,now,remaining_cells=1,*,reserve=0.):
    if type(remaining_cells) is not int or remaining_cells<1 or reserve<0:raise ValueError('positive remaining cell count and reserve')
    remaining=deadline-now-reserve
    if not 0<remaining:raise TimeoutError('residual unit wall reserve exhausted')
    return min(60.,remaining/remaining_cells)


def next_look_fits(deadline,now,elapsed,completed_paths,next_paths):
    """Prediction only; never relax the hard deadline or reuse interrupted draws."""
    if not 0<completed_paths or not 0<next_paths or elapsed<0:raise ValueError('completed look timing')
    return deadline-now>max(1.,2.*elapsed*next_paths/completed_paths)


def evaluate(prepared,*,seed,looks,family_delta,family_cells,half_width_goal,budget,method='empirical_bernstein',estimator='raw',time_stop=False,support_stop=False):
    if type(support_stop) is not bool or support_stop and estimator!=estimator_plan.FRONTIER_RB:raise ValueError('explicit deterministic support stop')
    if type(time_stop) is not bool or (time_stop and not estimator_plan.time_stop_allowed(estimator)):raise ValueError('explicit bounded RB time policy')
    if estimator not in ('raw','fold-rb-v1','nonfold-rb-v1','nonfold-stratified-rb-v1','frontier-fold-rb-v1') or getattr(prepared,'estimator','raw')!=estimator:raise ValueError('explicit fixed estimator identity')
    if type(seed) is not int:raise ValueError('explicit experiment seed')
    if not isinstance(looks,(tuple,list)) or not looks or any(type(n) is not int or n<2 for n in looks) or tuple(looks)!=tuple(sorted(set(looks))) or max(looks)>budget.max_paths:raise ValueError('declared looks within bounded path budget')
    goal=F(half_width_goal)
    if goal<=0:raise ValueError('positive proposed precision goal')
    # Validate BEFORE any draw. This does not consume or fabricate samples.
    enclose([prepared.support[0]]*looks[0] if prepared.mixture.residual else [],support=prepared.support,
        terminal_contribution=prepared.mixture.terminal/prepared.mixture.z,
        residual_mass=prepared.mixture.residual/prepared.mixture.z,
        family_delta=family_delta,family_cells=family_cells,looks=looks,method=method)
    plan=dict(policy_digest=prepared.digest,seed=seed,looks=list(looks),family_delta=str(F(family_delta)),
        family_cells=family_cells,half_width_goal=str(goal),method=method,
        support=list(map(str,prepared.support)),target='actual fixed-policy residual conditional EV')
    if estimator!='raw':
        plan['estimator']=estimator
        plan['rounding']='unbiased-exact-grid-2^-20-BB'
        plan['input_seed']=seed
        seed=int.from_bytes(hashlib.sha256(f'{estimator}:{prepared.digest}:{seed}'.encode()).digest()[:16],'big')
        plan['seed']=seed
    if time_stop:plan['stop_rule']=TIME_POLICY
    if support_stop:plan['support_stop']=SUPPORT_STOP
    plan_sha=hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    rng=random.Random(seed);samples=[];curve=[];start=time.process_time();wall=time.monotonic()
    if not prepared.mixture.residual:
        exact=enclose([],support=prepared.support,terminal_contribution=prepared.mixture.terminal/prepared.mixture.z,residual_mass=0,family_delta=family_delta,family_cells=family_cells,looks=looks,method=method)
        return dict(plan=plan,plan_SHA=plan_sha,result=exact,curve=[exact],samples=0,formal_precision_cells=0,formal_pass=False,full_native_BR_upper=None)
    # A deterministic width already meeting the unchanged proposed goal
    # needs no Monte Carlo look. This is NOT an exact EV or formal GTO pass.
    if support_stop:
        t=prepared.mixture.terminal/prepared.mixture.z;r=prepared.mixture.residual/prepared.mixture.z
        lo=t+r*prepared.support[0];hi=t+r*prepared.support[1]
        if hi-lo<=2*goal:
            with prepared.batch():budget.check()
            result=dict(interval=[rational_wire.text(lo),rational_wire.text(hi)],interval_width=rational_wire.text(hi-lo),
                n=0,exact_terminal=False,residual_mass=rational_wire.text(r),scope=SUPPORT_SCOPE,formal_precision_cells=0)
            return dict(plan=plan,plan_SHA=plan_sha,result=result,curve=[result],samples=0,
                proposed_precision_reached=True,stop_reason='deterministic_support',
                formal_precision_cells=0,formal_pass=False,full_native_BR_upper=None)
    reason='max_looks'
    for index,at in enumerate(looks):
        previous=len(samples);batch_start=time.monotonic()
        # Full snapshot witness only at declared batch boundaries. No sample or
        # CI is returned if either witness fails. Per-decision digest stays live.
        with prepared.batch():
            while len(samples)<at:samples.append(prepared.draw(rng,budget=budget))
        if estimator!='raw':budget.check()
        if getattr(prepared,'estimator','raw')!=estimator:raise ValueError('estimator changed within family')
        result=enclose(samples,support=prepared.support,
            terminal_contribution=prepared.mixture.terminal/prepared.mixture.z,
            residual_mass=prepared.mixture.residual/prepared.mixture.z,
            family_delta=family_delta,family_cells=family_cells,looks=looks,method=method,report_variance=(estimator!='raw'))
        if estimator!='raw':budget.check()
        curve.append(result)
        if rational_wire.parse(result['interval_width'])<=2*goal:
            reason='precision_goal';break
        if time_stop and index+1<len(looks):
            now=time.monotonic()
            if not next_look_fits(budget.deadline,now,now-batch_start,at-previous,looks[index+1]-at):
                reason='time_reserve';break
    report=dict(plan=plan,plan_SHA=plan_sha,result=curve[-1],curve=curve,
        samples=len(samples),sample_stream_SHA=hashlib.sha256(json.dumps(list(map(str,samples))).encode()).hexdigest(),
        cpu_seconds=time.process_time()-start,wall_seconds=time.monotonic()-wall,
        peak_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        proposed_precision_reached=rational_wire.parse(curve[-1]['interval_width'])<=2*goal,
        source_scope='isolated prototype; caller must independently prove source/arrays/RNG/native identity',
        formal_precision_cells=0,formal_pass=False,full_native_BR_upper=None)
    if time_stop:report['stop_reason']=reason
    return report
