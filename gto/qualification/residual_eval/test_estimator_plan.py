import unittest
from contextlib import contextmanager
from fractions import Fraction as F
from types import SimpleNamespace
from unittest.mock import patch
from . import estimator_plan as e,residual_pipeline as p


class Fixed:
    digest='fixture'
    estimator=e.STRATIFIED
    support=(F(-50),F(50))
    mixture=SimpleNamespace(z=F(1),terminal=F(0),residual=F(1))
    @contextmanager
    def batch(self):yield self
    def draw(self,rng,*,budget):return F(rng.randrange(-3,4),2)


class Plan(unittest.TestCase):
    def test_explicit_matrix(self):
        for plan in (e.CALL,e.RAISE,e.WIDE,e.FRONTIER,e.RUNOUT,e.RUNOUT_DEEP,e.DEEP_4BET,e.RECOVERY,e.BOARD_COMPLEMENT,e.PAIR_ORBIT,e.PAIR_DIRECT,e.PAIR_POPULATION,e.PAIR_STREET,e.PAIR_REUSE,e.PAIR_RIVER,e.PAIR_FAST_RIVER,'unknown',None):
            for estimator in ('raw',e.FOLD,e.STRATIFIED,e.FRONTIER_RB,'nonfold-rb-v1',None):
                allowed=(plan==e.CALL and estimator in ('raw',e.FOLD)) or (plan,estimator) in ((e.RAISE,e.FOLD),(e.WIDE,e.STRATIFIED),(e.FRONTIER,e.FRONTIER_RB),(e.RUNOUT,e.FRONTIER_RB),(e.RUNOUT_DEEP,e.FRONTIER_RB),(e.DEEP_4BET,e.FRONTIER_RB),(e.RECOVERY,e.FRONTIER_RB),(e.BOARD_COMPLEMENT,e.FRONTIER_RB),(e.PAIR_ORBIT,e.FRONTIER_RB),(e.PAIR_DIRECT,e.FRONTIER_RB),(e.PAIR_POPULATION,e.FRONTIER_RB),(e.PAIR_STREET,e.FRONTIER_RB),(e.PAIR_REUSE,e.FRONTIER_RB),(e.PAIR_RIVER,e.FRONTIER_RB),(e.PAIR_FAST_RIVER,e.FRONTIER_RB))
                if allowed:self.assertEqual(e.validate(plan,estimator),plan in e.RAISE_PLANS)
                else:
                    with self.assertRaises(ValueError):e.validate(plan,estimator)

    def test_runout_plan_schedule_is_separate(self):
        self.assertEqual(e.looks_for(e.FRONTIER),(64,128,256))
        self.assertEqual(e.looks_for(e.RUNOUT),(256,512,1024))
        self.assertEqual(e.looks_for(e.RUNOUT_DEEP),(1024,2048,4096,8192))
        self.assertEqual(e.path_cap(e.RUNOUT_DEEP),8192)
        self.assertEqual(e.looks_for(e.DEEP_4BET),e.looks_for(e.RUNOUT_DEEP))
        self.assertEqual(e.path_cap(e.DEEP_4BET),8192)
        self.assertTrue(e.uses_runout(e.DEEP_4BET))
        self.assertTrue(e.uses_frontier(e.DEEP_4BET))
        self.assertEqual(e.path_cap(e.RUNOUT),1024)
        self.assertTrue(e.uses_runout(e.RUNOUT_DEEP))
        self.assertTrue(e.uses_runout(e.RUNOUT))
        self.assertFalse(e.uses_runout(e.FRONTIER))
        self.assertEqual(e.RUNOUT_LIMIT,44)
        self.assertTrue(e.uses_frontier(e.RUNOUT))
        self.assertFalse(e.uses_frontier(e.RAISE))

    def test_recovery_manifest_separates_family_looks_and_legacy(self):
        manifest=e.look_manifest(e.RECOVERY)
        self.assertEqual(e.looks_for(e.RECOVERY),e.DEEP_LOOKS)
        self.assertEqual(e.path_cap(e.RECOVERY),8192)
        self.assertEqual(e.unit_looks(e.RECOVERY,'rfi',e.DEEP_LOOKS,manifest),e.RECOVERY_LOOKS)
        self.assertEqual(e.unit_looks(e.RECOVERY,'vs_open3',e.DEEP_LOOKS,manifest),e.RECOVERY_LOOKS)
        self.assertEqual(e.unit_looks(e.RECOVERY,'vs_3bet10p5',e.DEEP_LOOKS,manifest),e.DEEP_LOOKS)
        self.assertTrue(e.uses_runout(e.RECOVERY));self.assertTrue(e.uses_frontier(e.RECOVERY))
        self.assertTrue(e.deep_frontier(e.RECOVERY))
        self.assertEqual(e.RUNOUT_LIMIT,44)
        self.assertEqual(e.unit_looks(e.DEEP_4BET,'rfi',e.DEEP_LOOKS),e.DEEP_LOOKS)
        for ctx,default,m in [('rfi',e.DEEP_LOOKS,None),('unknown',e.DEEP_LOOKS,manifest),('rfi',e.RECOVERY_LOOKS,manifest),('rfi',e.DEEP_LOOKS,dict(manifest,rfi=[1024,8192]))]:
            with self.assertRaises(ValueError):e.unit_looks(e.RECOVERY,ctx,default,m)
        with self.assertRaises(ValueError):e.unit_looks(e.DEEP_4BET,'rfi',e.DEEP_LOOKS,manifest)
        with self.assertRaises(ValueError):e.look_manifest(e.DEEP_4BET)

    def test_recovery_family_confidence_multiplier_and_stop(self):
        class Fold(Fixed):
            estimator=e.FRONTIER_RB
        manifest=e.look_manifest(e.RECOVERY)
        for ctx,count in [('rfi',7),('vs_open3',7),('vs_3bet10p5',4)]:
            looks=e.unit_looks(e.RECOVERY,ctx,e.DEEP_LOOKS,manifest)
            with patch.object(p,'next_look_fits',return_value=False):
                r=p.evaluate(Fold(),seed=77,looks=looks,family_delta=F(1,1000),family_cells=24,
                    half_width_goal=F(1,20),budget=SimpleNamespace(max_paths=8192,deadline=0,check=lambda:None),
                    estimator=e.FRONTIER_RB,time_stop=True)
            self.assertEqual(r['samples'],1024)
            self.assertEqual(F(r['result']['local_delta']),F(1,1000*24*count))
            self.assertEqual(r['result']['looks'],list(looks))
            self.assertFalse(r['formal_pass']);self.assertEqual(r['stop_reason'],'time_reserve')

    def test_custom_and_restore_guards(self):
        for plan,estimator in ((e.RAISE,e.FOLD),(e.WIDE,e.STRATIFIED),(e.FRONTIER,e.FRONTIER_RB),(e.RUNOUT,e.FRONTIER_RB),(e.RUNOUT_DEEP,e.FRONTIER_RB),(e.DEEP_4BET,e.FRONTIER_RB),(e.RECOVERY,e.FRONTIER_RB),(e.BOARD_COMPLEMENT,e.FRONTIER_RB),(e.PAIR_ORBIT,e.FRONTIER_RB),(e.PAIR_DIRECT,e.FRONTIER_RB),(e.PAIR_POPULATION,e.FRONTIER_RB),(e.PAIR_STREET,e.FRONTIER_RB),(e.PAIR_REUSE,e.FRONTIER_RB),(e.PAIR_RIVER,e.FRONTIER_RB),(e.PAIR_FAST_RIVER,e.FRONTIER_RB)):
            with self.assertRaises(ValueError):e.validate(plan,estimator,custom=True)
            with self.assertRaises(ValueError):e.restore_contract(False,plan,estimator)
            self.assertTrue(e.restore_contract(True,plan,estimator))
        self.assertFalse(e.restore_contract(False,e.CALL,'raw'))
        with self.assertRaises(ValueError):e.restore_contract(False,e.CALL,e.FOLD)

    def test_wide_pipeline_completed_look_stop(self):
        with patch.object(p,'next_look_fits',return_value=False):
            r=p.evaluate(Fixed(),seed=77,looks=(64,128,256),family_delta=F(1,1000),family_cells=24,
                half_width_goal=F(1,20),budget=SimpleNamespace(max_paths=256,deadline=0,check=lambda:None),
                estimator=e.STRATIFIED,time_stop=True)
        self.assertEqual(r['samples'],64)
        self.assertEqual(r['stop_reason'],'time_reserve')
        self.assertEqual(r['plan']['stop_rule'],p.TIME_POLICY)
        self.assertEqual(r['plan']['estimator'],e.STRATIFIED)
        self.assertFalse(r['formal_pass']);self.assertIsNone(r['full_native_BR_upper'])
        self.assertIn('normalized_sample_variance',r['result'])

    def test_no_implicit_wide_estimator_or_legacy_time_change(self):
        for estimator in ('raw',e.FOLD,'nonfold-rb-v1'):
            with self.assertRaises(ValueError):p.evaluate(Fixed(),seed=77,looks=(64,),family_delta=F(1,1000),family_cells=24,
                half_width_goal=F(1,20),budget=SimpleNamespace(max_paths=64),estimator=estimator,time_stop=True)
        self.assertFalse(e.time_stop_allowed('raw'));self.assertFalse(e.time_stop_allowed('nonfold-rb-v1'))

    def test_frontier_explicit_pipeline_and_distinct_seed(self):
        class Fold(Fixed):
            estimator=e.FRONTIER_RB
        with patch.object(p,'next_look_fits',return_value=False):
            args=dict(seed=77,looks=(64,128,256),family_delta=F(1,1000),family_cells=24,
                half_width_goal=F(1,20),budget=SimpleNamespace(max_paths=256,deadline=0,check=lambda:None),time_stop=True)
            a=p.evaluate(Fold(),estimator=e.FRONTIER_RB,**args)
            b=p.evaluate(Fixed(),estimator=e.STRATIFIED,**args)
        self.assertNotEqual(a['plan_SHA'],b['plan_SHA'])
        self.assertNotEqual(a['plan']['seed'],b['plan']['seed'])
        self.assertEqual(a['samples'],64)
        self.assertEqual(a['stop_reason'],'time_reserve')
        self.assertFalse(a['formal_pass'])

    def test_support_stop_does_not_relax_width_goal_or_turn_exact_terminal(self):
        class Bound(Fixed):
            estimator=e.FRONTIER_RB
            mixture=SimpleNamespace(z=F(1),terminal=F(0),residual=F(1001,10**6))
        kwargs=dict(seed=1,looks=(2,),family_delta=F(1,1000),family_cells=24,half_width_goal=F(1,20),
                    budget=SimpleNamespace(max_paths=2,check=lambda:None),estimator=e.FRONTIER_RB,support_stop=True)
        r=p.evaluate(Bound(),**kwargs)
        self.assertEqual(r['samples'],2)
        self.assertIn('sample_stream_SHA',r)
        Bound.mixture=SimpleNamespace(z=F(1),terminal=F(0),residual=F(0))
        r=p.evaluate(Bound(),**kwargs)
        self.assertTrue(r['result']['exact_terminal'])
        self.assertNotIn('stop_reason',r)
        self.assertEqual(r['samples'],0)
        with self.assertRaises(ValueError):p.evaluate(Fixed(),**dict(kwargs,estimator=e.STRATIFIED))

if __name__=='__main__':unittest.main()
