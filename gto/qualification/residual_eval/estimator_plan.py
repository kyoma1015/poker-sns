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
RECOVERY = 'raise-actions-frontier-runout-8192-multilook-recovery-v1'
BOARD_COMPLEMENT = "raise-actions-frontier-runout-8192-board-complement-v1"
PAIR_ORBIT = "raise-actions-frontier-runout-8192-pair-orbit-v1"
PAIR_DIRECT = "raise-actions-frontier-runout-8192-pair-direct-v1"
PAIR_POPULATION = "raise-actions-frontier-runout-8192-pair-population-v1"
PAIR_STREET = "raise-actions-frontier-runout-8192-street-credit-v1"
PAIR_REUSE = "raise-actions-frontier-runout-8192-live-frontier-v1"
PAIR_RIVER = "raise-actions-frontier-runout-8192-river-terminal-v1"
PAIR_FAST_RIVER = "raise-actions-frontier-runout-8192-river-rank-recovery-v1"
STREET_PLANS = (PAIR_STREET,PAIR_REUSE,PAIR_RIVER,PAIR_FAST_RIVER)
POPULATION_PLANS = (PAIR_POPULATION,*STREET_PLANS)
PAIR_PLANS = (PAIR_ORBIT,PAIR_DIRECT,*POPULATION_PLANS)
DIRECT_PAIR_PLANS = (PAIR_DIRECT,*POPULATION_PLANS)
CONTEXT_LOOK_PLANS = (RECOVERY, BOARD_COMPLEMENT, PAIR_ORBIT, PAIR_DIRECT, PAIR_POPULATION, *STREET_PLANS)
# The two frozen receipts show premature 2048/4096-sample stops in RFI/3BET.
# Predeclare more affordable intermediate looks, but keep the four-look 4BET
# family unchanged. The 180s unit/900s outer/max8192 limits do not change.
DEEP_LOOKS = (1024,2048,4096,8192)
RECOVERY_LOOKS = (1024,3072,4096,5120,6144,7168,8192)
# New plan only: 1024->3072 can stop after the first look even when
# one additional 1024-draw increment fits the existing hard reserve.
# The confidence family charges this extra predeclared look.
FAST_RECOVERY_LOOKS = (1024,2048,3072,4096,5120,6144,7168,8192)
RECOVERY_CONTEXTS = ('rfi','vs_open3','vs_3bet10p5')
RAISE_PLANS = (RAISE, WIDE, FRONTIER, RUNOUT, RUNOUT_DEEP, DEEP_4BET, RECOVERY, BOARD_COMPLEMENT, PAIR_ORBIT, PAIR_DIRECT, PAIR_POPULATION, *STREET_PLANS)


def looks_for(plan):
    if plan in (RUNOUT_DEEP, DEEP_4BET, RECOVERY, BOARD_COMPLEMENT, PAIR_ORBIT, PAIR_DIRECT, PAIR_POPULATION, *STREET_PLANS):return DEEP_LOOKS
    return (256,512,1024) if plan == RUNOUT else (64,128,256)


def deep_frontier(plan):
    return plan in (DEEP_4BET,RECOVERY,BOARD_COMPLEMENT,PAIR_ORBIT,PAIR_DIRECT,PAIR_POPULATION, *STREET_PLANS)


def look_manifest(plan):
    if plan not in CONTEXT_LOOK_PLANS:raise ValueError('explicit recovery look manifest only')
    return {ctx:list(DEEP_LOOKS if ctx=='vs_3bet10p5' else FAST_RECOVERY_LOOKS if plan==PAIR_FAST_RIVER else RECOVERY_LOOKS)
            for ctx in RECOVERY_CONTEXTS}


def unit_looks(plan, context, default, manifest=None):
    # Legacy/custom first Call routes retain their caller-declared schedule.
    if plan not in CONTEXT_LOOK_PLANS:
        if manifest is not None:raise ValueError('unexpected look manifest')
        return tuple(default)
    if tuple(default)!=DEEP_LOOKS or manifest!=look_manifest(plan) or context not in RECOVERY_CONTEXTS:
        raise ValueError('explicit recovery context and look manifest')
    return tuple(manifest[context])


def uses_frontier(plan):
    return plan in (FRONTIER,RUNOUT,RUNOUT_DEEP,DEEP_4BET,RECOVERY,BOARD_COMPLEMENT,PAIR_ORBIT,PAIR_DIRECT,PAIR_POPULATION, *STREET_PLANS)


def uses_runout(plan):
    return plan in (RUNOUT,RUNOUT_DEEP,DEEP_4BET,RECOVERY,BOARD_COMPLEMENT,PAIR_ORBIT,PAIR_DIRECT,PAIR_POPULATION, *STREET_PLANS)


def path_cap(plan):
    return DEEP_LOOKS[-1] if plan in (RUNOUT_DEEP,DEEP_4BET,RECOVERY,BOARD_COMPLEMENT,PAIR_ORBIT,PAIR_DIRECT,PAIR_POPULATION, *STREET_PLANS) else 1024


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
