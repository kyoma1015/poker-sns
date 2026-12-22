"""Isolated all-seat native residual adapter; explicit finite JOINT worlds only.

No HU product law, source migration, learning, actual stored-policy evaluation,
artifact IO, or fullchance/native BR certificate is implemented here.
"""
from dataclasses import dataclass
from fractions import Fraction
import hashlib,json
from gto.qualification.multiplayer_scope import checked_config,OfflineProfile,replay

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

@dataclass(frozen=True)
class JointDeck:
    cards: tuple
    tape: int
    weight: Fraction
    def __post_init__(self):
        if type(self.cards) is not tuple or len(self.cards)!=52 or set(self.cards)!=set(range(52)) or any(type(c) is not int for c in self.cards):raise ValueError('immutable full52 joint deck required')
        if type(self.tape) is not int or type(self.weight) is not Fraction or self.weight<=0:raise ValueError('integer paired tape and positive rational weight required')

class NativeResidualAdapter:
    """Caller-owned frozen all-seat profiles; required callbacks recompute digest.

    A callback must cover all mutable strategy/fallback/source state; a callback
    that merely repeats a cached identity is NOT a policy-immutability proof.
    Decks/tapes are simulator inputs, never arguments to a policy provider.
    """
    def __init__(self,native,game,target,control,*,verify_target,verify_control):
        self.native,self.game,self.target,self.control=native,game,target,control
        self.config=checked_config(game);self.N=len(self.config['stacks']);self.BB=self.config['rules']['bb']
        if not all(isinstance(p,OfflineProfile) for p in (target,control)):raise ValueError('explicit all-seat OfflineProfile required')
        if not callable(verify_target) or not callable(verify_control):raise ValueError('actual frozen-state digest callbacks required')
        self.verifiers=(verify_target,verify_control)
        self.identities=tuple(p.identity['provider_digest'] for p in (target,control))
        self.config_SHA=digest(self.config);self.verify()
    def verify(self):
        if digest(checked_config(self.game))!=self.config_SHA:raise ValueError('native config changed')
        for p,check,expected in zip((self.target,self.control),self.verifiers,self.identities):
            p.validate_game(self.game)
            if p.identity['provider_digest']!=expected or check()!=expected:raise ValueError('frozen all-seat policy digest changed')
    def pair(self,deck,tape):
        if type(deck) not in (list,tuple):raise ValueError('explicit full joint deck required')
        deck=tuple(deck)  # Freeze common chance input across both native paths.
        self.verify()
        try:
            a=replay(self.native,self.game,self.target,deck=deck,seed=tape)
            b=replay(self.native,self.game,self.control,deck=deck,seed=tape)
        finally:self.verify()
        av=tuple(Fraction(v,self.BB) for v in a['net_chips']);bv=tuple(Fraction(v,self.BB) for v in b['net_chips'])
        residual=tuple(x-y for x,y in zip(av,bv));total=sum(self.config['stacks'])
        if any(abs(v)>Fraction(total,self.BB) for v in residual):raise ValueError('residual vector outside native utility bounds')
        if sum(residual)!=Fraction(b['rake_chips']-a['rake_chips'],self.BB):raise ValueError('N-player rake conservation differs; never impose zero-sum')
        return dict(players=self.N,target_EV_bb=av,control_EV_bb=bv,residual_EV_bb=residual,
          target_rake_chips=a['rake_chips'],control_rake_chips=b['rake_chips'],
          target_refund_chips=a['refund_chips'],control_refund_chips=b['refund_chips'],
          target_pots=a['pots'],control_pots=b['pots'],config_SHA=self.config_SHA,
          target_digest=self.identities[0],control_digest=self.identities[1],
          scope='one known joint world root net utility vector; not conditional hand/action EV',
          full_native_BR_upper=None,full_native_NashConv_upper=None,formal_pass=False)
    def finite_joint(self,worlds):
        """Exact weighted sum under caller-declared finite N-seat joint decks.

        This is NOT uniform52 expectation and never constructs opponent-product
        weights. The caller must separately prove any claimed target chance law.
        """
        worlds=tuple(worlds)
        if not worlds or any(type(w) is not JointDeck or type(w.weight) is not Fraction or w.weight<=0 for w in worlds):raise ValueError('explicit positive rational JOINT deck law required; no HU mixture')
        if sum((w.weight for w in worlds),Fraction())!=1:raise ValueError('exact normalized finite JOINT law required')
        rows=[self.pair(w.cards,w.tape) for w in worlds]
        def integrated(field):return tuple(sum((w.weight*r[field][seat] for w,r in zip(worlds,rows)),Fraction()) for seat in range(self.N))
        target,control,residual=(integrated(f) for f in ('target_EV_bb','control_EV_bb','residual_EV_bb'))
        if any(t!=c+r for t,c,r in zip(target,control,residual)):raise ArithmeticError('paired vector residual identity failed')
        return dict(players=self.N,target_EV_bb=target,control_EV_bb=control,residual_EV_bb=residual,
          joint_law_SHA=digest([dict(deck=list(w.cards),tape=w.tape,weight=str(w.weight)) for w in worlds]),
          config_SHA=self.config_SHA,target_digest=self.identities[0],control_digest=self.identities[1],
          scope='declared finite full-joint-deck root utility ONLY; no HU private factorization',
          full52_chance_error_upper=None,conditional_action_EV=None,full_native_BR_upper=None,
          full_native_NashConv_upper=None,formal_precision_cells=0,formal_pass=False)
