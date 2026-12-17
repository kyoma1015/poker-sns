"""Conditional fixed-checkdown support; never an all-action BR certificate."""
import copy
from fractions import Fraction

def checkdown_support(betting,native_audit,hero,*,policy_digest,future_action_support,game):
    """Caller must prove global fixed-policy support=(check/call,) at ALL future
    own/private/public histories. Observing a few sampled rows is insufficient.
    Native public ledger must match reference; no hidden cards are consumed.
    """
    if (type(hero) is not int or not 0<=hero<betting.n or future_action_support!=(1,)
        or not isinstance(policy_digest,str) or len(policy_digest)!=64
        or any(c not in '0123456789abcdef' for c in policy_digest)):
        raise ValueError('explicit globally check-only fixed-policy witness required')
    from gto.qualification.multiplayer_scope import checked_config
    cfg=checked_config(game)
    if cfg['rules']!=betting.rules.manifest() or game.num_players()!=betting.n:
        raise ValueError('native/reference rules mismatch')
    expected_initial=list(cfg['stacks'])
    if cfg['rules']['stack_basis']=='after_ante':expected_initial[1]+=cfg['rules']['bba']
    if betting.initial!=expected_initial:raise ValueError('reference initial stack mismatch')
    for field in ('n','actor','done','price','last_full','round'):
        if native_audit[field]!=getattr(betting,field):raise ValueError('native/reference public state mismatch')
    for field in ('live','dead','remaining','street','folded','initial','history'):
        if (list(map(list,native_audit[field])) if field=='history' else list(native_audit[field]))!=(list(map(list,getattr(betting,field))) if field=='history' else list(getattr(betting,field))):raise ValueError('native/reference ledger mismatch')
    if [None if x==-1 else x for x in native_audit['seen']]!=betting.seen:raise ValueError('native/reference seen mismatch')
    if native_audit['round']!=betting.round:raise ValueError('native street mismatch')
    b=copy.deepcopy(betting);before=(b.live.copy(),b.dead.copy(),b.remaining.copy(),b.folded.copy())
    for _ in range(64):
        if b.done:break
        if b.actor is None:b.next_round();continue
        p=b.actor
        if 1 not in b.legal() or min(max(0,b.price-b.street[p]),b.remaining[p]):
            raise ValueError('checkdown would require additional investment')
        b.act(1)
    else:raise ValueError('bounded checkdown did not terminate')
    if before!=(b.live,b.dead,b.remaining,b.folded):raise ValueError('fixed ledger changed')
    # Hero payout is monotone in its showdown rank. Ties cannot fall outside
    # uniquely weakest/strongest ranks; all sidepot eligibility/refunds are fixed.
    weak=[1]*b.n;weak[hero]=0;strong=[0]*b.n;strong[hero]=1
    low=b.settle(weak,b.round>=1);high=b.settle(strong,b.round>=1)
    lo,hi=low['net'][hero],high['net'][hero]
    if lo>hi:raise ValueError('nonmonotone fixed ledger payout')
    bb=b.rules.bb
    return dict(interval_chips=[lo,hi],interval_bb=[str(Fraction(lo,bb)),str(Fraction(hi,bb))],
        policy_digest=policy_digest,scope='fixed globally check-only policy; no additional investment',
        caller_global_support_proof_required=True,rake_chips=low['rake'],refund_chips=low['refund'],
        physical_width_chips=sum(b.initial),ledger_width_chips=hi-lo,
        full_native_BR_upper=None,formal_pass=False)
