"""Deterministic deadline tests of actual refine() with mocked native callbacks."""
import unittest
from fractions import Fraction as F
from types import SimpleNamespace as S
from unittest.mock import patch
from . import frontier_fold as f


class State:
    def __init__(self):self.done=False
    def is_terminal(self):return self.done
    def is_chance_node(self):return False
    def legal_actions(self):return (0,1)
    def current_player(self):return 1
    def audit(self):return dict(round=0,live=[4,2],remaining=[96,98],dead=[0,0],folded=[False,False])
    def apply_action(self,a):
        if a!=0:raise AssertionError('unexpected action')
        self.done=True
    def returns(self):return (2,-2)


def leaf(ident,prefix,own,opponent,kind,coefficients=None):
    return S(ident=ident,prefix=prefix,own=own,opponent=opponent,kind=kind,coefficients=coefficients)


class Deadline(unittest.TestCase):
    def run_case(self,mode):
        cfg=dict(stacks=[100,100],rules=dict(bb=2))
        policy=S(policy_digest='fixture')
        native=S(__file__='native-fixture')
        own={(0,1):F(1)};pairs=((4,5),(6,7))
        q=S(target='actual',hero=0,bb=2,digest='fixture',identity=dict(game=cfg,native_SHA='fixture',source_SHA='fixture'),
            groups={'X':list(own)},pairs=pairs,den={'X':F(1)},terminal={'X':F(0)},terminal_mass={'X':F(0)},response_rows=0,
            leaves=[leaf(0,(8,),own,(F(3,8),F(3,8)),'response_budget'),leaf(1,(9,),own,(F(1,8),F(1,8)),'response_budget')])
        now=[0.];calls=[];witness=[True]
        def mass(groups,pairs,weights,own):
            return {k:sum((own.get(h,F(0))*w for h in hs for o,w in zip(pairs,weights) if not set(h)&set(o)),F(0)) for k,hs in groups.items()}
        def row(native,game,policy,prefix,actor,hole):
            calls.append((prefix,hole))
            if mode=='provider_timeout':raise TimeoutError('provider failed')
            if mode=='soft_first' and len(calls)==1:now[0]=8.1
            if mode in ('soft_second','hard','witness') and len(calls)==3:
                now[0]=10.1 if mode=='hard' else 8.1
                if mode=='witness':witness[0]=False
            return (0,1),(F(1,2),F(1,2))
        with patch.object(f.old,'_config',return_value=cfg),patch.object(f,'_sha',return_value='fixture'),patch.object(f.time,'monotonic',side_effect=lambda:now[0]),patch.multiple(f.native_ev,weighted_mass=mass,_state=lambda *args:State(),_row=row,Leaf=leaf):
            result=f.refine(native,None,policy,q,verify=lambda:witness[0],seconds=10)
        self.assertEqual(q.terminal_mass,{'X':F(0)})
        self.assertEqual(len(q.leaves),2)
        return result,calls,q

    def test_soft_stop_keeps_completed_leaf_and_never_partially_conditions_next(self):
        (result,cond,stats),calls,q=self.run_case('soft_second')
        self.assertEqual(len(calls),3)
        self.assertEqual(stats['provider_rows'],3)
        self.assertEqual(stats['extracted_leaves'],1)
        self.assertEqual(set(cond),{0})
        self.assertEqual(result.terminal_mass['X'],F(3,8))
        self.assertEqual(result.terminal['X'],F(3,8))
        self.assertIs(result.leaves[1],q.leaves[1])
        self.assertEqual(sum(sum(l.opponent) for l in result.leaves),F(5,8))

    def test_soft_stop_before_first_complete_leaf_preserves_baseline(self):
        (result,cond,stats),calls,q=self.run_case('soft_first')
        self.assertFalse(cond)
        self.assertEqual(stats['provider_rows'],1)
        self.assertEqual(result.terminal_mass,q.terminal_mass)
        self.assertEqual(result.leaves,q.leaves)

    def test_hard_timeout_and_provider_timeout_are_not_success(self):
        for mode in ('hard','provider_timeout'):
            with self.subTest(mode=mode),self.assertRaises(TimeoutError):self.run_case(mode)

    def test_frozen_witness_failure_is_not_soft_success(self):
        with self.assertRaisesRegex(ValueError,'witness'):
            self.run_case('witness')

if __name__=='__main__':unittest.main()
