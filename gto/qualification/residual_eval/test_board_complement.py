"""Independent synthetic native settlement and complement-law tests; no checkpoint."""
import copy
import os
import random
import unittest
from fractions import Fraction as F
from math import comb
from unittest.mock import patch
from types import SimpleNamespace
from gto.native.training import NativeGame
from gto.qualification.build import load
from gto.qualification import nonterminal_ev as n
from gto.qualification.multiplayer_scope import checked_config
from . import board_complement as b, residual_rollout as old, estimator_plan as e

class Fixed:
    policy_digest='synthetic-board-complement'
    def row(self,*args,**kwargs):
        raise AssertionError('forced showdown must not query a policy row')

class BoardComplement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,cls.native=load(os.environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))

    def fixture(self,hero=0):
        game=NativeGame([100,100]);policy=Fixed()
        s=n._state(self.native,game,());prefix=(max(s.legal_actions()),1)
        self.assertTrue(n._state(self.native,game,prefix).is_chance_node())
        own={(48,49):F(2,3),(46,47):F(1,7)}
        pairs=((50,51),(48,50),(0,1));op=(F(2),F(3,5),F(4,9))
        groups={'X':list(own),'Z':[(10,11)]};den=n.weighted_mass(groups,pairs,op,own)
        coeff=(F(-50),F(100));zero={h:F(0) for h in groups}
        q=n.Decomposition(policy.policy_digest,hero,groups,pairs,den,zero.copy(),zero.copy(),
              [n.Leaf(0,prefix,own,op,'allin_showdown',coeff)],2,(F(-50),F(50)),
              'actual','fixture',0,0)
        q.identity=dict(game=checked_config(game),native_SHA=b.batch.sha(self.native.__file__),source_SHA=b.batch.sha(n.__file__))
        return game,policy,q

    def credit(self,game,policy,q):
        # The exercise binary is a separately compiled native fixture, never
        # represented as the approved protected binary.
        with patch.object(b,'NATIVE_SHA',b.batch.sha(self.native.__file__)),patch.object(b,'MAX_BOARDS',12):
            return b.capture(self.native,game,policy,q,verify=lambda:True,seconds=8.)

    def settle(self,game,hero,prefix,private,board):
        s=n.base.prepare_state(self.native,game,private,prefix)
        for c in board:s.apply_action(c)
        self.assertTrue(s.is_terminal())
        return F(int(s.returns()[hero]),2)

    def test_exact_board_credit_against_independent_native_settlement(self):
        for hero in (0,1):
            game,p,q=self.fixture(hero);meta,covered,leaves,m,v=self.credit(game,p,q)
            self.assertEqual(len(covered),12);self.assertEqual(meta['boards'],12)
            want_m=want_v=F(0);leaf=q.leaves[0]
            for board in covered:
                for h,w in leaf.own.items():
                    for o,ow in zip(q.pairs,leaf.opponent):
                        if len(set(h+o+board))!=9:continue
                        private=h+o if hero==0 else o+h
                        mass=w*ow/comb(48,5)
                        want_m+=mass;want_v+=mass*self.settle(game,hero,leaf.prefix,private,board)
            self.assertGreater(want_m,0)
            self.assertEqual((m['X'],v['X']),(want_m,want_v))
            self.assertEqual((m['Z'],v['Z']),(0,0))
            sampler=b.PreparedBoardComplement(self.native,game,p,q,'X',expected_digest=p.policy_digest,
                verify_unchanged=lambda:True,conditioned={},max_runouts=44,board_credit=(meta,covered,leaves,m,v))
            self.assertEqual(sampler.mixture.residual,q.den['X']-want_m)
            self.assertEqual(sampler.mixture.terminal,want_v)
            self.assertEqual(sampler.mixture.z,q.den['X'])

    def test_conditioned_river_integral_excludes_credit_and_wrong_leaf(self):
        game,p,q=self.fixture();credit=self.credit(game,p,q);meta,covered,leaves,m,v=credit
        sampler=b.PreparedBoardComplement(self.native,game,p,q,'X',expected_digest=p.policy_digest,
            verify_unchanged=lambda:True,conditioned={},max_runouts=44,board_credit=credit)
        private=(48,49,50,51);hit=next(x for x in sorted(covered) if not set(x)&set(private))
        board=hit[:4]
        candidates=[r for r in range(52) if r not in private+board and tuple(sorted(board+(r,))) not in covered]
        self.assertLess(len(candidates),44);self.assertGreater(len(candidates),0)
        def world(leaf,full):
            return old.World(leaf,q.leaves[0].prefix,private+full+tuple(c for c in range(52) if c not in private+full),0)
        removed=world(0,hit);kept=world(0,board+(candidates[0],))
        self.assertTrue(b.excluded(removed,covered,leaves));self.assertFalse(b.excluded(world(9,hit),covered,leaves))
        with patch.object(old,'sample_world',side_effect=(removed,kept)) as sample:
            self.assertEqual(sampler._sample_world(random.Random(1),old.Budget()),kept)
            self.assertEqual(sample.call_count,2)
        expected=sum((self.settle(game,0,q.leaves[0].prefix,private,board+(r,)) for r in candidates),F(0))/len(candidates)
        counter=[];budget=old.Budget(seconds=5)
        result=sampler._value(kept,p,lambda:True,budget,counter.append)
        self.assertEqual(result,expected);self.assertEqual(counter,[4]);self.assertEqual(budget.started,1)
        rng=random.Random(2);state=rng.getstate()
        with patch.object(old,'sample_world',return_value=removed):
            with self.assertRaises(TimeoutError):sampler.draw(rng,budget=old.Budget(seconds=5))
        self.assertEqual(rng.getstate(),state)

    def test_parent_transfer_rejects_tampering_and_zero_reach(self):
        game,p,q=self.fixture();meta,covered,leaves,m,v=self.credit(game,p,q);z=q.den['X']
        fold=dict(provider_rows=0,extracted_leaves=0,original_unresolved_leaves=1,
            rows={'X':dict(resolved_before='0',resolved_after='0',terminal_before='0',terminal_after='0'),'Z':None},formal_pass=False)
        cells={'X':dict(status='RESIDUAL_STATISTICAL_INTERVAL',reach_mass=b.wire.text(z),
                       residual_mass=b.wire.text(1-m['X']/z),terminal_contribution=b.wire.text(v['X']/z)),
               'Z':dict(status='ZERO_ACTUAL_REACH')}
        self.assertTrue(b.verify_aggregate(meta,fold,cells,1,b.wire.parse))
        for mutate in (
            lambda x:x['X'].update(residual_mass='1'),
            lambda x:x['X'].update(terminal_contribution='99'),
            lambda x:x['X'].update(reach_mass='1'),
            lambda x:x['Z'].update(status='RESIDUAL_STATISTICAL_INTERVAL')):
            bad=copy.deepcopy(cells);mutate(bad)
            with self.assertRaises((ValueError,KeyError)):b.verify_aggregate(meta,fold,bad,1,b.wire.parse)
        for mutate in (lambda x:x.update(boards=5),lambda x:x.update(formal_pass=True),lambda x:x['shard'].update(start=1),
                       lambda x:x.update(native_rank_calls=0),lambda x:x['plan'].update(engine_sha256='0'*64)):
            bad=copy.deepcopy(meta);mutate(bad)
            with self.assertRaises(ValueError):b.checked(bad)

    def test_live_child_connects_exact_credit_to_actual_residual_draws(self):
        from . import live,raise_plan,residual_pipeline
        game,p,q=self.fixture()
        unit=dict(seed=17120101,context='vs_3bet10p5',prefix=[8,23],action=38,
                  labels=['X','Z'],target='actual',policy_digest=p.policy_digest)
        ctx=SimpleNamespace(actions=(0,1,38,100),decompose=lambda *a,**k:(q,{}))
        actual=residual_pipeline.evaluate
        def short_fixture(prepared,**kwargs):
            self.assertIsInstance(prepared,b.PreparedBoardComplement)
            kwargs.update(looks=(2,4),time_stop=False)
            return actual(prepared,**kwargs)
        plan=e.BOARD_COMPLEMENT
        with patch.object(b,'NATIVE_SHA',b.batch.sha(self.native.__file__)),patch.object(b,'MAX_BOARDS',12), \
                patch.object(live.prefix_shared_transport,'PrefixContext',return_value=ctx), \
                patch.object(residual_pipeline,'evaluate',side_effect=short_fixture):
            identity=live.identity(self.native,game,p)
            options=dict(plan_name=plan,frontier_budgets=raise_plan.budget_manifest(plan),
                looks=list(e.DEEP_LOOKS),looks_by_context=e.look_manifest(plan),board_policy=b.manifest(),
                plan_SHA='1'*64,unit_seconds=25,max_RSS_bytes=live.MAX_AS,estimator=e.FRONTIER_RB,
                family_delta=F(1,1000),family_cells=24,half_width_goal=F(1,20),method='empirical_bernstein')
            result=live.one(self.native,game,p,unit,lambda:True,identity,options)
        self.assertEqual(result['status'],'COMPLETED')
        self.assertEqual(result['board_complement']['boards'],12)
        self.assertLess(F(result['cells']['X']['residual_mass']),1)
        self.assertEqual(result['cells']['X']['report']['samples'],4)
        self.assertEqual(result['runout_counts']['X'],4)
        self.assertEqual(result['cells']['Z']['status'],'ZERO_ACTUAL_REACH')

    def test_native_pin_and_plan_are_explicit(self):
        game,p,q=self.fixture()
        with patch.object(b,'NATIVE_SHA','0'*64):
            with self.assertRaisesRegex(ValueError,'unapproved native'):b.capture(self.native,game,p,q,verify=lambda:True)
        self.assertTrue(e.validate(e.BOARD_COMPLEMENT,e.FRONTIER_RB))
        self.assertEqual(e.look_manifest(e.BOARD_COMPLEMENT),e.look_manifest(e.RECOVERY))
        self.assertEqual(b.manifest()['context'],'vs_3bet10p5')
        self.assertFalse(b.rank_witness('0'*64))
