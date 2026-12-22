"""New synthetic native fixtures only. No protected snapshot or network."""
import hashlib
import os
import random
import unittest
from fractions import Fraction as F
from pathlib import Path

from gto.native.training import NativeGame
from gto.qualification.build import load
from gto.qualification import nonterminal_ev as n
from gto.qualification.multiplayer_scope import checked_config
from . import frontier_fold as f, residual_rollout as old, residual_pipeline as pipeline


class Mixed:
    policy_digest = 'synthetic-frontier-fold-v1'
    def __init__(self, always_fold=False):
        self.always_fold = always_fold
    def fold_prob(self, own):
        return F(1) if self.always_fold else F(3 if sum(own)%2 else 1, 4)
    def row(self, o, average=False):
        if o.round == 0 and 0 in o.actions:
            p = self.fold_prob(o.own)
            return [p if a == 0 else 1-p if a == 1 else F(0) for a in o.actions]
        return [F(int(a == 1)) for a in o.actions]


class Frontier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.native = load(os.environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))

    def fixture(self, policy, hero):
        game = NativeGame([100,100])
        own = {(48,49):F(2,3),(50,51):F(1,7)}
        pairs = ((44,45),(48,50),(0,48))
        weights = (F(2),F(3,5),F(4,9))
        groups = {'X':list(own)}
        den = n.weighted_mass(groups,pairs,weights,own)
        q = n.Decomposition(policy.policy_digest,hero,groups,pairs,den,{'X':F(0)},{'X':F(0)},
            [n.Leaf(0,(9,),own,weights,'response_budget')],2,(F(-50),F(50)), 'actual','fixture',0,0)
        q.identity = dict(game=checked_config(game),native_SHA=hashlib.sha256(Path(self.native.__file__).read_bytes()).hexdigest(),
            source_SHA=hashlib.sha256(Path(n.__file__).read_bytes()).hexdigest())
        return game,q

    def prepare(self, game, q, policy):
        r, cond, stats = f.refine(self.native,game,policy,q,verify=lambda:True)
        p = f.PreparedFrontierFold(self.native,game,policy,r,'X',conditioned=cond,
            expected_digest=policy.policy_digest,verify_unchanged=lambda:True)
        return r, p, stats

    def test_exact_card_removed_fold_mass_and_conditional_native_payoff_both_owners(self):
        for hero in (0,1):
            policy = Mixed()
            game,q = self.fixture(policy,hero)
            leaf=q.leaves[0]
            state = n._state(self.native,game,leaf.prefix)
            actor=state.current_player()
            exact = sum((w*v*policy.fold_prob(h if hero==actor else o) for h,w in leaf.own.items() for o,v in zip(q.pairs,leaf.opponent) if not set(h)&set(o)),F(0))
            state.apply_action(0)
            r,p,stats=self.prepare(game,q,policy)
            self.assertEqual(stats['extracted_leaves'],1)
            self.assertEqual(r.terminal_mass['X'],exact)
            self.assertEqual(r.terminal['X'],exact*F(int(state.returns()[hero]),2))
            self.assertEqual(p.mixture.residual,q.den['X']-exact)
            self.assertEqual(q.terminal_mass['X'],0)
            self.assertIs(q.leaves[0],leaf)
            for seed in range(8):
                world=old.sample_world(p.mixture,hero,random.Random(seed))
                s=n.base.prepare_state(self.native,game,world.deck,world.prefix)
                s.apply_action(1)
                while not s.is_terminal():
                    if s.is_chance_node():s.apply_action(world.deck[4+len(s.audit()['board'])])
                    else:s.apply_action(1)
                want=F(int(s.returns()[hero]),2)
                self.assertEqual(p.draw(random.Random(seed),budget=old.Budget()),want)

    def test_all_fold_eliminates_residual_and_produces_exact_ci(self):
        policy=Mixed(always_fold=True);game,q=self.fixture(policy,0)
        r,p,stats=self.prepare(game,q,policy)
        self.assertEqual(stats['extracted_leaves'],1)
        self.assertEqual(p.mixture.residual,0)
        self.assertFalse(r.leaves)
        report=pipeline.evaluate(p,seed=5,looks=(2,),family_delta=F(1,1000),family_cells=1,
            half_width_goal=F(1,20),budget=old.Budget(max_paths=2),estimator=f.ESTIMATOR)
        self.assertEqual(report['samples'],0)
        self.assertEqual(report['result']['interval_width'],'0')
        self.assertFalse(report['formal_pass'])

    def test_row_budget_and_witness_fail_closed(self):
        policy=Mixed();game,q=self.fixture(policy,0)
        r,cond,stats=f.refine(self.native,game,policy,q,verify=lambda:True,max_rows=1)
        self.assertEqual(stats['provider_rows'],0);self.assertFalse(cond)
        self.assertEqual(r.terminal_mass,q.terminal_mass)
        with self.assertRaises(ValueError):f.refine(self.native,game,policy,q,verify=lambda:False)
        r,p,stats=self.prepare(game,q,policy)
        p.verify=lambda:False
        rng=random.Random(3);before=rng.getstate()
        with self.assertRaises(ValueError):p.draw(rng,budget=old.Budget())
        self.assertEqual(rng.getstate(),before)


if __name__ == '__main__':
    unittest.main()
