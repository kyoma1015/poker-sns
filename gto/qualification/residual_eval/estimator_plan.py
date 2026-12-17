"""Finite, disjoint residual evaluation plans; never authorizes remote execution."""
CALL = 'call-v1'
RAISE = 'raise-actions-v1'
WIDE = 'raise-actions-stratified-v1'
FOLD = 'fold-rb-v1'
STRATIFIED = 'nonfold-stratified-rb-v1'
FRONTIER = 'raise-actions-frontier-fold-v1'
FRONTIER_RB = 'frontier-fold-rb-v1'
RUNOUT = 'raise-actions-frontier-runout-1024-v1'
RUNOUT_LIMIT = 44
RUNOUT_DEEP = 'raise-actions-frontier-runout-8192-v1'
DEEP_4BET = 'raise-actions-frontier-runout-8192-deep4bet-v1'
DEEP_LOOKS = (1024,2048,4096,8192)
RAISE_PLANS = (RAISE, WIDE, FRONTIER, RUNOUT, RUNOUT_DEEP, DEEP_4BET)


def looks_for(plan):
    if plan in (RUNOUT_DEEP, DEEP_4BET):return DEEP_LOOKS
    return (256,512,1024) if plan == RUNOUT else (64,128,256)


def uses_frontier(plan):
    return plan in (FRONTIER,RUNOUT,RUNOUT_DEEP,DEEP_4BET)


def uses_runout(plan):
    return plan in (RUNOUT,RUNOUT_DEEP,DEEP_4BET)


def path_cap(plan):
    return DEEP_LOOKS[-1] if plan in (RUNOUT_DEEP,DEEP_4BET) else 1024


def validate(plan, estimator, *, custom=False):
    if type(plan) is not str or type(estimator) is not str or type(custom) is not bool:
        raise ValueError('explicit plan and estimator identity')
    if plan == CALL and estimator in ('raw', FOLD):
        return False
    if not custom and ((plan == RAISE and estimator == FOLD) or
                       (plan == WIDE and estimator == STRATIFIED) or
                       (uses_frontier(plan) and estimator == FRONTIER_RB)):
        return True
    raise ValueError('explicit disjoint residual plan and estimator required')


def restore_contract(residual_only, plan, estimator):
    if type(residual_only) is not bool:
        raise ValueError('explicit residual-only mode')
    if not residual_only and (plan != CALL or estimator != 'raw'):
        raise ValueError('estimator requires explicit residual-only task')
    return validate(plan, estimator)


def time_stop_allowed(estimator):
    return estimator in (FOLD, STRATIFIED, FRONTIER_RB)
