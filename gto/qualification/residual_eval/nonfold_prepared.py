"""Opt-in residual-mixture adapter for exact first postflop action integration.
Never selected by live/entry; new SHA/plan approval and source pins are required.
No policy snapshot IO, learning or public branch-payoff output.
"""
import threading
from fractions import Fraction as F
from gto.qualification.residual_eval import residual_rollout as old
from gto.qualification.residual_eval.nonfold_expectation import integrate
from . import rational_wire

ESTIMATOR='nonfold-rb-v1'
WIDE_ESTIMATOR='nonfold-stratified-rb-v1'

class PreparedNonfold(old.PreparedRB):
    estimator=ESTIMATOR
    def __init__(self,*args,max_branches=8,**kwargs):
        if type(max_branches) is not int or not 1<=max_branches<=8:
            raise ValueError('explicit bounded nonfold support')
        super().__init__(*args,**kwargs)
        self.max_branches=max_branches
    def draw(self,rng,*,budget):
        budget.available();before=rng.getstate()
        if self._batch_owner is not None and self._batch_owner!=threading.get_ident():
            raise ValueError('residual batch owner mismatch')
        verify=(lambda:True) if self._batch_owner is not None else self.verify
        def check():
            budget.check();old._verify(self.policy,self.digest,verify);return True
        try:
            world=old.sample_world(self.mixture,self.hero,rng,check=check)
            budget.begin();check()
            # Existing residual prefixes are preflop; draw the already-sampled
            # board only inside the simulator, then expand the first live row.
            s=old.base.prepare_state(self.native,self.game,world.deck,world.prefix)
            while s.is_chance_node() and not s.is_terminal():
                check();s.apply_action(world.deck[4+len(s.audit()['board'])])
            if s.is_terminal():
                chips=s.returns()
                if len(chips)!=2 or any(int(v)!=v for v in chips) or sum(chips)!=0:
                    raise ValueError('native exact zero-sum settlement')
                value=F(int(chips[self.hero]),old._config(self.game)['rules']['bb'])
            else:
                def continuation(action,target):
                    class ForcedFirst:
                        def row(inner,o,average=False):
                            check()
                            if o.key==target.key:
                                values=[F(int(a==action)) for a in o.actions]
                            else:values=self.policy.row(o,average)
                            check();return values
                    # Reuse the existing analytic Fold spine AFTER forcing the
                    # selected first action; later Fold variance is not restored.
                    return old.fold_rb_value(self.native,self.game,ForcedFirst(),world,
                        self.hero,budget,old._config(self.game),weight_cache=self._rb_cache)*old._config(self.game)['rules']['bb']
                result=integrate(self.native,self.game,self.policy,world.deck,world.prefix,
                    hero=self.hero,tape=world.tape,expected_digest=self.digest,
                    check=check,max_branches=self.max_branches,continuation_chips=continuation,
                    tail_rng=rng if self.estimator==WIDE_ESTIMATOR else None)
                value=rational_wire.parse(result['expectation_chips'])/old._config(self.game)['rules']['bb']
            check();value=old.grid_sample(value,rng);check()
            if not self.support[0]<=value<=self.support[1]:raise ValueError('rounded sample outside support')
            return value
        except Exception:
            self._rb_cache=None;rng.setstate(before);raise


class PreparedNonfoldStratified(PreparedNonfold):
    """Explicit opt-in wide-support estimator; exact top branches, one weighted tail."""
    estimator=WIDE_ESTIMATOR
    def __init__(self,*args,max_branches=8,**kwargs):
        if type(max_branches) is not int or max_branches!=8:raise ValueError('fixed wide-estimator branch cap')
        super().__init__(*args,max_branches=max_branches,**kwargs)
