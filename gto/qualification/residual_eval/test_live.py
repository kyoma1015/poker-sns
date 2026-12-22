"""Synthetic/native and mock residual live boundaries; no protected artifacts."""
import copy,hashlib,json,multiprocessing as mp,os,struct,time,unittest
from fractions import Fraction as F
from types import SimpleNamespace
from unittest.mock import patch
from gto.qualification.residual_eval import live
from .test_pair_orbit_credit import PairOrbitCredit
from .test_rank_population import Population
from .test_street_terminal_credit import Math as StreetMath, Native as StreetNative
from .test_board_complement import BoardComplement  # existing native CI collects this suite
from .test_river_rank_recovery import RiverRankRecovery  # explicit native workflow suite
from gto.qualification.build import load
from gto.native.training import NativeGame

class Synthetic:
    policy_digest='synthetic-live-fixed'
    def row(self,o,average=False):
        a=9 if o.round==0 and not o.history and 9 in o.actions else 1
        return [F(int(k==a)) for k in o.actions]


def partial(conn,*args):
    os.write(conn.fileno(),b'\x00\x00');time.sleep(10)

def complete_stuck(conn,*args):
    conn.send_bytes(json.dumps(dict(status='COMPLETED')).encode());conn.close();time.sleep(10)

def fatal_stuck(conn,*args):
    conn.send_bytes(json.dumps(dict(status='INTEGRITY_FAILURE')).encode());conn.close();time.sleep(10)

class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))

    def unit(self):return dict(seed=99,context='synthetic-call',prefix=[9],action=1,labels=['AA'],target='actual',policy_digest=Synthetic.policy_digest)

    def test_native_synthetic_prefix_to_residual_CI_with_frozen_child(self):
        r=live.evaluate(self.native,NativeGame([100,100]),Synthetic(),99,lambda:None,requested_units=[self.unit()],looks=(2,),family_cells=1,half_width_goal=50,unit_seconds=10,max_offline_seconds=20)
        self.assertEqual(r['defined_cells'],1);self.assertEqual(r['learning_updates'],0)
        unit=r['reports'][0]['result'];self.assertTrue(unit['array_rng_verified_in_child'])
        cell=unit['cells']['AA'];self.assertEqual(cell['status'],'RESIDUAL_STATISTICAL_INTERVAL')
        self.assertEqual(cell['residual_mass'],'1');self.assertEqual(cell['terminal_contribution'],'0')
        self.assertEqual(cell['report']['samples'],2)
        self.assertEqual(unit['prefix_sharing']['preparation_policy_rows'],1326)
        self.assertIsNone(r['full_native_BR_upper'])
        with self.assertRaises(live.EvaluationFailure):live.validate_receipt(r,17120101) # custom synthetic plan cannot publish as first approved plan

    def invoke_wire(self,worker):
        game=NativeGame([100,100]);p=Synthetic();unit=self.unit();ident=live.identity(self.native,game,p)
        options=dict(unit_seconds=1);before={p.pid for p in mp.active_children()};start=time.monotonic()
        with patch.object(live,'_child',worker):
            with self.assertRaises(live.EvaluationFailure):live.one(self.native,game,p,unit,lambda:True,ident,options)
        self.assertLess(time.monotonic()-start,1.2)
        self.assertEqual({p.pid for p in mp.active_children()}-before,set())

    def test_partial_frame_has_one_absolute_budget_and_no_leaked_child(self):self.invoke_wire(partial)
    def test_complete_frame_nonexiting_child_is_not_success(self):self.invoke_wire(complete_stuck)
    def test_observed_integrity_failure_does_not_wait_for_timeout(self):
        start=time.monotonic();self.invoke_wire(fatal_stuck);self.assertLess(time.monotonic()-start,.5)

    def test_seed_unit_failure_discards_prior_reports_and_parent_verified_finally(self):
        p=Synthetic();game=NativeGame([100,100]);u=self.unit();u2=dict(u,context='synthetic-second');calls=[]
        first=dict(status='COMPLETED',cells={'AA':dict(status='ZERO_ACTUAL_REACH')})
        with patch.object(live,'one',side_effect=[first,live.EvaluationFailure('fixture failure')]):
            with self.assertRaises(live.EvaluationFailure):live.evaluate(self.native,game,p,99,lambda:(calls.append(1) or True),requested_units=[u,u2],looks=(2,),family_cells=2,unit_seconds=1,max_offline_seconds=5)
        self.assertGreaterEqual(len(calls),3)

    def receipt(self,*,plan_name='call-v1',estimator='raw'):
        seed=17120101;u=live.units(seed,plan_name);p=Synthetic();p.policy_digest=live.old_plan.DIGESTS[seed];ident=live.identity(self.native,NativeGame([100,100]),p)
        def reply(native,game,policy,unit,verify,identity,options):
            prep=0 if unit['context']=='rfi' else 1326
            reads=26 if unit['context']=='vs_3bet10p5' else 0
            result=dict(status='COMPLETED',source_identity=identity,array_rng_verified_in_child=True,
                cells={h:dict(status='ZERO_ACTUAL_REACH',interval=None,EV=None,reach_mass='0',samples=0,formal_precision_cells=0) for h in unit['labels']},
                prefix_sharing=dict(prefix_cache_key=live._cache_key(identity,unit),preparation_policy_rows=prep,action_policy_rows=reads,opponent_posterior_shared=True,own_reach_shared=False,action_frontier_shared=False,original_private_law_scope='caller declared private-law fixture; NOT original full52 certificate',original_policy_cells_evaluated=0,formal_precision_cells=0),
                response_rows=reads,expanded_public_nodes=0,unresolved_leaves=1,cpu_seconds=.1,wall_seconds=.2,peak_RSS_KiB=65536,
                child_RLIMIT_CPU_seconds=180,child_RLIMIT_AS_bytes=live.MAX_AS,formal_precision_cells=0,full_native_BR_upper=None)
            if live.estimator_plan.uses_frontier(plan_name):
                result['fold_frontier']=dict(provider_rows=0,extracted_leaves=0,original_unresolved_leaves=1,
                    rows={h:None for h in unit['labels']},formal_pass=False)
            if live.estimator_plan.uses_runout(plan_name):result['runout_counts']={h:0 for h in unit['labels']}
            if plan_name==live.estimator_plan.BOARD_COMPLEMENT and unit['context']=='vs_3bet10p5':
                b=live.board_complement;zero={h:F(0) for h in unit['labels']}
                result['board_complement']=dict(plan=b.shards.prepare('a'*64,b.batch.engine_identity(b.orbit.ORDER),
                    den=zero,terminal=zero,terminal_mass=zero,eligible=zero,support=(-50,50)),
                    shard=None,boards=0,native_rank_calls=0,kernel_evaluations=0,allin_leaves=0,formal_pass=False)
            if plan_name in live.estimator_plan.PAIR_PLANS:result['flop_runout_counts']={h:0 for h in unit['labels']}
            if plan_name in live.estimator_plan.POPULATION_PLANS or plan_name in live.estimator_plan.PAIR_PLANS and unit['context']=='vs_3bet10p5':
                b=live.pair_orbit_credit;zero={h:F(0) for h in unit['labels']}
                result['pair_orbit']=dict(plan=b.shards.prepare('a'*64,b.engine(plan_name in live.estimator_plan.DIRECT_PAIR_PLANS,plan_name in live.estimator_plan.POPULATION_PLANS),den=zero,terminal=zero,
                    terminal_mass=zero,eligible=zero,support=(-50,50)),covered_orbits=0,eligible_orbits=0,
                    allin_leaves=0,mass={h:'0' for h in zero},ev={h:'0' for h in zero},
                    selection_SHA=b.shards.digest([]),formal_pass=False)
                if plan_name in live.estimator_plan.DIRECT_PAIR_PLANS:result['pair_orbit']['kernel_evaluations']=0
                if plan_name in live.estimator_plan.POPULATION_PLANS:result['pair_orbit'].update(population_binary_SHA=None,population_witnesses=0)
            if plan_name in live.estimator_plan.STREET_PLANS:result['street_stats']={h:live.street_terminal_credit.empty_stats() for h in unit['labels']}
            return result
        # Metadata-only validator fixture represents the pinned snapshot binary,
        # not the runner's separately compiled synthetic native executable.
        from pathlib import Path
        ident['native_SHA']=json.loads((Path(live.__file__).resolve().parent.parent/'snapshot_build_pins.json').read_text())['binaries']['native']
        with patch.object(live,'identity',return_value=ident),patch.object(live,'one',side_effect=reply):r=live.evaluate(self.native,NativeGame([100,100]),p,seed,lambda:True,plan_name=plan_name,estimator=estimator)
        return r

    def test_current_street_receipt_requires_aggregate_and_manifest(self):
        e=live.estimator_plan;r=self.receipt(plan_name=e.PAIR_STREET,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_STREET,expected_estimator=e.FRONTIER_RB))
        for mutation in ('missing','mass','manifest','formal'):
            bad=copy.deepcopy(r)
            if mutation=='missing':del bad['reports'][0]['result']['street_stats']
            elif mutation=='mass':bad['reports'][0]['result']['street_stats']['AA']['conditional_mass_grid_lower_sum']=1
            elif mutation=='manifest':bad['plan']['street_policy']['rows']=5
            else:bad['reports'][0]['result']['street_stats']['AA']['formal_pass']=True
            with self.subTest(mutation=mutation),self.assertRaises(live.EvaluationFailure):
                live.validate_receipt(bad,17120101,expected_plan_name=e.PAIR_STREET,expected_estimator=e.FRONTIER_RB)

    def test_river_plan_receipt_binds_cheap_terminal_route(self):
        e=live.estimator_plan;r=self.receipt(plan_name=e.PAIR_RIVER,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_RIVER,expected_estimator=e.FRONTIER_RB))
        bad=copy.deepcopy(r);bad['plan']['street_policy']=live.street_terminal_credit.manifest()
        with self.assertRaises(live.EvaluationFailure):
            live.validate_receipt(bad,17120101,expected_plan_name=e.PAIR_RIVER,expected_estimator=e.FRONTIER_RB)
        bad=copy.deepcopy(r);bad['reports'][0]['result']['street_stats']['AA']['expanded_rows']=2
        with self.assertRaises(live.EvaluationFailure):
            live.validate_receipt(bad,17120101,expected_plan_name=e.PAIR_RIVER,expected_estimator=e.FRONTIER_RB)
        self.assertEqual(e.look_manifest(e.PAIR_RIVER),e.look_manifest(e.PAIR_REUSE))
        self.assertEqual(live.raise_plan.budget_manifest(e.PAIR_RIVER),live.raise_plan.budget_manifest(e.PAIR_REUSE))

    def test_live_frontier_plan_receipt_binds_reused_slot_budget(self):
        e=live.estimator_plan;r=self.receipt(plan_name=e.PAIR_REUSE,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_REUSE,expected_estimator=e.FRONTIER_RB))
        for mutation in ('old_plan','priority','slots','rows','street'):
            bad=copy.deepcopy(r)
            if mutation=='old_plan':bad['plan']['plan_name']=e.PAIR_STREET
            elif mutation=='priority':bad['plan']['frontier_budgets']['rfi']['priority']='mass_per_cost'
            elif mutation=='slots':bad['reports'][0]['result']['unresolved_leaves']=130
            elif mutation=='rows':bad['reports'][2]['result']['response_rows']=32001
            else:del bad['reports'][0]['result']['street_stats']
            # Even a recomputed plan hash cannot substitute the declared budget.
            bad['plan_SHA']=hashlib.sha256(json.dumps(bad['plan'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
            with self.subTest(mutation=mutation),self.assertRaises((live.EvaluationFailure,ValueError)):
                live.validate_receipt(bad,17120101,expected_plan_name=e.PAIR_REUSE,expected_estimator=e.FRONTIER_RB)

    def test_rank_recovery_plan_keeps_fourbet_and_binds_adapter(self):
        e=live.estimator_plan;r=self.receipt(plan_name=e.PAIR_FAST_RIVER,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_FAST_RIVER,expected_estimator=e.FRONTIER_RB))
        self.assertEqual(e.look_manifest(e.PAIR_FAST_RIVER)['vs_3bet10p5'],e.look_manifest(e.PAIR_RIVER)['vs_3bet10p5'])
        self.assertEqual(e.look_manifest(e.PAIR_FAST_RIVER)['rfi'],list(e.FAST_RECOVERY_LOOKS))
        self.assertEqual(e.look_manifest(e.PAIR_FAST_RIVER)['vs_open3'],list(e.FAST_RECOVERY_LOOKS))
        self.assertEqual(live.raise_plan.budget_manifest(e.PAIR_FAST_RIVER),live.raise_plan.budget_manifest(e.PAIR_RIVER))
        self.assertEqual(live.street_manifest(e.PAIR_FAST_RIVER),live.street_manifest(e.PAIR_RIVER))
        self.assertEqual(r['plan']['river_rank_recovery']['contexts'],['rfi','vs_open3'])
        self.assertFalse(r['plan']['river_rank_recovery']['global_mass_credit'])
        for field,value in (('source_SHA','0'*64),('provider_source_SHA','0'*64),('contexts',['vs_3bet10p5']),('global_mass_credit',True)):
            bad=copy.deepcopy(r);bad['plan']['river_rank_recovery'][field]=value
            bad['plan_SHA']=hashlib.sha256(json.dumps(bad['plan'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
            with self.subTest(field=field),self.assertRaises(live.EvaluationFailure):
                live.validate_receipt(bad,17120101,expected_plan_name=e.PAIR_FAST_RIVER,expected_estimator=e.FRONTIER_RB)

    def test_runout_receipt_binds_schedule_and_counts(self):
        e=live.estimator_plan;r=self.receipt(plan_name=e.RUNOUT,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.RUNOUT,expected_estimator=e.FRONTIER_RB))
        self.assertEqual(r['plan']['looks'],[256,512,1024])
        r['reports'][0]['result']['runout_counts']['AA']=1
        with self.assertRaises(live.EvaluationFailure):live.validate_receipt(r,17120101,expected_plan_name=e.RUNOUT,expected_estimator=e.FRONTIER_RB)
        deep=self.receipt(plan_name=e.RUNOUT_DEEP,estimator=e.FRONTIER_RB)
        self.assertEqual(deep['plan']['looks'],[1024,2048,4096,8192])
        self.assertTrue(live.validate_receipt(deep,17120101,expected_plan_name=e.RUNOUT_DEEP,expected_estimator=e.FRONTIER_RB))
        with self.assertRaises(live.EvaluationFailure):live.validate_receipt(deep,17120101,expected_plan_name=e.RUNOUT,expected_estimator=e.FRONTIER_RB)
        deep['reports'][0]['result']['runout_counts']['AA']=1
        with self.assertRaises(live.EvaluationFailure):live.validate_receipt(deep,17120101,expected_plan_name=e.RUNOUT_DEEP,expected_estimator=e.FRONTIER_RB)

    def test_deep_4bet_exact_terminal_mass_grows_native(self):
        from itertools import combinations
        from gto.qualification import nonterminal_ev as n
        e=live.estimator_plan
        class Fixed:
            policy_digest='synthetic-deep-4bet-exact-frontier'
            def row(self,o,average=False):
                if len(o.history)<3:
                    target=(8,23,38)[len(o.history)]
                    return [F(int(a==target)) for a in o.actions]
                raises=tuple(a for a in o.actions if a>=4)[:3]
                weights=({0:F(1,4),1:F(1,4),**{a:F(1,2*len(raises)) for a in raises}}
                         if raises else {0:F(1,2),1:F(1,2)})
                return [weights.get(a,F(0)) for a in o.actions]
        unit=live.raise_plan.units(17120101,live.old_plan.DIGESTS)[-1]
        pairs=tuple(combinations(range(52),2))
        game=NativeGame([100,100]);policy=Fixed()
        args=dict(expected_digest=policy.policy_digest,labels=tuple(unit['labels']),target='actual',
                  private_law=(pairs,tuple(F(1) for _ in pairs)))
        def evaluate(plan):
            return n.decompose(self.native,game,policy,tuple(unit['prefix']),unit['action'],
                               **args,**live.raise_plan.budget_for(plan,unit))
        old,new=evaluate(e.RUNOUT_DEEP),evaluate(e.DEEP_4BET)
        self.assertEqual(old.den,new.den)
        self.assertEqual(old.expanded,8)
        self.assertGreater(new.expanded,old.expanded)
        old_rows,new_rows=old.enclose()['rows'],new.enclose()['rows']
        for k in old.den:
            self.assertGreater(new.terminal_mass[k],old.terminal_mass[k])
            # Full exact partition is independently checked by decompose and enclose.
            self.assertLess(F(new_rows[k]['residual_mass']),F(old_rows[k]['residual_mass']))

    def test_deep_4bet_receipt_binds_budget_and_legacy_plan(self):
        e=live.estimator_plan
        r=self.receipt(plan_name=e.DEEP_4BET,estimator=e.FRONTIER_RB)
        self.assertEqual(r['plan']['frontier_budgets'],live.raise_plan.budget_manifest(e.DEEP_4BET))
        self.assertEqual(r['plan']['looks'],[1024,2048,4096,8192])
        self.assertEqual(r['plan']['max_offline_seconds'],900)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.DEEP_4BET,expected_estimator=e.FRONTIER_RB))
        with self.assertRaises(live.EvaluationFailure):
            live.validate_receipt(r,17120101,expected_plan_name=e.RUNOUT_DEEP,expected_estimator=e.FRONTIER_RB)
        bad=copy.deepcopy(r)
        bad['plan']['frontier_budgets']['rfi']['max_nodes']=32
        bad['plan_SHA']=hashlib.sha256(json.dumps(bad['plan'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
        with self.assertRaises(live.EvaluationFailure):
            live.validate_receipt(bad,17120101,expected_plan_name=e.DEEP_4BET,expected_estimator=e.FRONTIER_RB)

    def test_recovery_receipt_binds_context_specific_looks(self):
        e=live.estimator_plan
        r=self.receipt(plan_name=e.RECOVERY,estimator=e.FRONTIER_RB)
        self.assertEqual(r['plan']['looks_by_context'],e.look_manifest(e.RECOVERY))
        self.assertEqual(r['plan']['frontier_budgets'],live.raise_plan.budget_manifest(e.DEEP_4BET))
        self.assertEqual(r['plan']['looks'],list(e.DEEP_LOOKS))
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.RECOVERY,expected_estimator=e.FRONTIER_RB))
        for ctx in ('rfi','vs_3bet10p5'):
            bad=copy.deepcopy(r)
            bad['plan']['looks_by_context'][ctx]=[1024,8192]
            bad['plan_SHA']=hashlib.sha256(json.dumps(bad['plan'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
            with self.assertRaises(live.EvaluationFailure):
                live.validate_receipt(bad,17120101,expected_plan_name=e.RECOVERY,expected_estimator=e.FRONTIER_RB)
        with self.assertRaises(live.EvaluationFailure):
            live.validate_receipt(r,17120101,expected_plan_name=e.DEEP_4BET,expected_estimator=e.FRONTIER_RB)

    def test_board_complement_plan_requires_context_bound_4bet_receipt(self):
        e=live.estimator_plan;r=self.receipt(plan_name=e.BOARD_COMPLEMENT,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.BOARD_COMPLEMENT,expected_estimator=e.FRONTIER_RB))
        self.assertEqual(r['plan']['looks_by_context'],e.look_manifest(e.RECOVERY))
        self.assertEqual(r['plan']['board_policy'],live.board_complement.manifest())
        self.assertNotIn('board_complement',r['reports'][0]['result'])
        self.assertIn('board_complement',r['reports'][-1]['result'])
        for mutation in (
            lambda x:x['reports'][-1]['result'].pop('board_complement'),
            lambda x:x['reports'][0]['result'].update(board_complement=x['reports'][-1]['result']['board_complement']),
            lambda x:x['reports'][-1]['result']['board_complement'].update(boards=1),
            lambda x:x['plan']['board_policy'].update(max_boards=1)):
            bad=copy.deepcopy(r);mutation(bad)
            with self.assertRaises(live.EvaluationFailure):
                live.validate_receipt(bad,17120101,expected_plan_name=e.BOARD_COMPLEMENT,expected_estimator=e.FRONTIER_RB)

    def test_pair_orbit_plan_validates_separate_receipt(self):
        e=live.estimator_plan;r=self.receipt(plan_name=e.PAIR_ORBIT,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_ORBIT,expected_estimator=e.FRONTIER_RB))
        self.assertNotIn('pair_orbit',r['reports'][0]['result'])
        self.assertIn('pair_orbit',r['reports'][-1]['result'])
        for mutation in (
            lambda x:x['reports'][-1]['result'].pop('pair_orbit'),
            lambda x:x['reports'][-1]['result']['pair_orbit'].update(covered_orbits=1),
            lambda x:x['plan']['pair_policy'].update(max_orbits=1)):
            bad=copy.deepcopy(r);mutation(bad)
            with self.assertRaises(live.EvaluationFailure):
                live.validate_receipt(bad,17120101,expected_plan_name=e.PAIR_ORBIT,expected_estimator=e.FRONTIER_RB)

    def test_pair_direct_receipt_binds_source_and_mirror_counter(self):
        e=live.estimator_plan;r=self.receipt(plan_name=e.PAIR_DIRECT,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_DIRECT,expected_estimator=e.FRONTIER_RB))
        self.assertIn('pair_complement.py',r['source_identity']['sources'])
        self.assertEqual(r['plan']['pair_policy'],live.pair_orbit_credit.manifest(True))
        for unit in r['reports'][:2]:
            self.assertIn('flop_runout_counts',unit['result'])
            self.assertNotIn('pair_orbit',unit['result'])
        for mutation in (
            lambda x:x['reports'][-1]['result']['pair_orbit'].update(kernel_evaluations=1),
            lambda x:x['reports'][-1]['result']['pair_orbit'].pop('kernel_evaluations'),
            lambda x:x['plan']['pair_policy'].update(complement={}),
            lambda x:x['source_identity']['sources'].pop('pair_complement.py')):
            bad=copy.deepcopy(r);mutation(bad)
            with self.assertRaises(live.EvaluationFailure):
                live.validate_receipt(bad,17120101,expected_plan_name=e.PAIR_DIRECT,expected_estimator=e.FRONTIER_RB)
        with self.assertRaises(live.EvaluationFailure):
            live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_ORBIT,expected_estimator=e.FRONTIER_RB)

    def test_population_receipt_is_distinct_and_binds_witnesses(self):
        e=live.estimator_plan;r=self.receipt(plan_name=e.PAIR_POPULATION,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_POPULATION,expected_estimator=e.FRONTIER_RB))
        self.assertEqual(r['plan']['pair_policy']['rank_population'],live.rank_population.manifest())
        self.assertTrue(all('pair_orbit' in row['result'] for row in r['reports']))
        for mutation in (
            lambda x:x['reports'][-1]['result']['pair_orbit'].update(population_witnesses=3),
            lambda x:x['reports'][-1]['result']['pair_orbit'].update(population_binary_SHA='bad'),
            lambda x:x['reports'][-1]['result']['pair_orbit'].pop('population_binary_SHA'),
            lambda x:x['plan']['pair_policy']['rank_population'].update(source_SHA='0'*64),
            lambda x:x['source_identity']['sources'].pop('rank_population.py')):
            bad=copy.deepcopy(r);mutation(bad)
            with self.assertRaises(live.EvaluationFailure):
                live.validate_receipt(bad,17120101,expected_plan_name=e.PAIR_POPULATION,expected_estimator=e.FRONTIER_RB)
        with self.assertRaises(live.EvaluationFailure):
            live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_DIRECT,expected_estimator=e.FRONTIER_RB)

    def test_exact_support_stop_rfi_and_3bet_no_fabricated_samples(self):
        from contextlib import contextmanager
        e=live.estimator_plan
        r=self.receipt(plan_name=e.PAIR_DIRECT,estimator=e.FRONTIER_RB)
        for item in r['reports'][:2]:
            u,v=item['unit'],item['result'];digest=r['policy_digest']
            token=f"residual-fixed-v1:{r['plan_SHA']}:17120101:{u['context']}:{u['action']}:AA"
            stream=int.from_bytes(hashlib.sha256(token.encode()).digest()[:16],'big')
            class Fixed:
                estimator=e.FRONTIER_RB
                support=(F(-50),F(50));mixture=SimpleNamespace(terminal=F(2),z=F(1),residual=F(1,1000))
                @contextmanager
                def batch(self):yield self
                def draw(self,*a,**k):raise AssertionError('support bound already meets goal')
            q=Fixed();q.digest=digest
            report=live.residual_pipeline.evaluate(q,seed=stream,looks=e.RECOVERY_LOOKS,family_delta=F(1,1000),
                family_cells=24,half_width_goal=F(1,20),budget=SimpleNamespace(max_paths=8192,check=lambda:None),
                estimator=e.FRONTIER_RB,time_stop=True,support_stop=True)
            self.assertEqual(report['samples'],0)
            self.assertEqual(report['result']['interval'],['39/20','41/20'])
            self.assertEqual(report['result']['interval_width'],'1/10')
            self.assertNotIn('sample_stream_SHA',report)
            self.assertFalse(report['formal_pass'])
            v['cells']['AA']=dict(status='RESIDUAL_SUPPORT_INTERVAL',reach_mass='1',terminal_contribution='2',
                residual_mass='1/1000',support=['-50','50'],report=report,formal_precision_cells=0)
            v['fold_frontier']['rows']['AA']=dict(resolved_before='999/1000',resolved_after='999/1000',
                terminal_before='2',terminal_after='2')
        r['defined_cells']=2;r['undefined_zero_reach_cells']=10
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.PAIR_DIRECT,expected_estimator=e.FRONTIER_RB))
        for mutate in (lambda x:x.update(samples=1),lambda x:x.update(formal_pass=True),
                       lambda x:x['curve'][0].update(interval=['2','2'],interval_width='0'),
                       lambda x:x['curve'][0].update(estimate='2'),lambda x:x.update(sample_stream_SHA='a'*64),
                       lambda x:x.update(stop_reason='precision_goal')):
            bad=copy.deepcopy(r);mutate(bad['reports'][0]['result']['cells']['AA']['report'])
            with self.assertRaises(live.EvaluationFailure):
                live.validate_receipt(bad,17120101,expected_plan_name=e.PAIR_DIRECT,expected_estimator=e.FRONTIER_RB)

    def test_validator_fixture_does_not_depend_on_runner_compiler_binary(self):
        import tempfile,hashlib
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            different=Path(folder)/'synthetic-other-compiler.so';different.write_bytes(b'metadata fixture only, not a loaded binary')
            with patch.object(self,'native',SimpleNamespace(__file__=str(different))):r=self.receipt()
        self.assertTrue(live.validate_receipt(r,17120101))
        r['source_identity']['native_SHA']=hashlib.sha256(b'metadata fixture only, not a loaded binary').hexdigest()
        r['plan']['algorithm_identity_SHA']=hashlib.sha256(json.dumps(r['source_identity'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
        r['plan_SHA']=hashlib.sha256(json.dumps(r['plan'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
        with self.assertRaisesRegex(live.EvaluationFailure,'native'):live.validate_receipt(r,17120101)

    def test_validator_binds_plan_sources_labels_zero_and_quality(self):
        r=self.receipt();self.assertTrue(live.validate_receipt(r,17120101))
        changes=[lambda x:x.update(formal_precision_cells=1),lambda x:x['reports'][0]['result']['cells'].pop('AA'),
            lambda x:x['source_identity'].update(native_SHA='0'*64),lambda x:x['reports'][0]['result'].update(array_rng_verified_in_child=False),
            lambda x:x['reports'][0]['result']['cells']['AA'].update(EV='0'),lambda x:x['plan'].update(looks=[64]),lambda x:x.update(defined_cells=1),
            lambda x:x.update(unexpected_numeric_payload=[101,202,303]),lambda x:x['reports'][0]['result'].update(unexpected_nested_payload={'x':[1,2]}),
            lambda x:x.update(parent_cpu_seconds=[1,2]),lambda x:x['reports'][0]['result'].update(cpu_seconds=[1,2]),
            lambda x:x.update(parent_cpu_seconds=float('nan')),lambda x:x.update(parent_cpu_seconds=True),lambda x:x.update(formal_precision_cells=False)]
        with self.assertRaisesRegex(live.EvaluationFailure,'provider'):live.validate_receipt(r,17120101,expected_provider_source='0'*64)
        for mutate in changes:
            x=copy.deepcopy(r);mutate(x)
            with self.assertRaises((live.EvaluationFailure,KeyError,ValueError)):live.validate_receipt(x,17120101)

    def test_statistical_curve_schema_rejects_unknown_vectors_at_every_level(self):
        from contextlib import contextmanager
        r=self.receipt();unit=r['reports'][0]['unit'];label='AA';digest=r['policy_digest']
        token=f"residual-fixed-v1:{r['plan_SHA']}:17120101:{unit['context']}:{unit['action']}:{label}"
        stream=int.from_bytes(__import__('hashlib').sha256(token.encode()).digest()[:16],'big')
        class Fixed:
            support=(F(-50),F(50));mixture=SimpleNamespace(terminal=F(0),z=F(1),residual=F(1))
            @contextmanager
            def batch(self):yield self
            def draw(self,rng,*,budget):return F(0)
        prepared=Fixed();prepared.digest=digest
        p=live.residual_pipeline.evaluate(prepared,seed=stream,looks=(64,128,256),family_delta=F(1,1000),family_cells=16,half_width_goal=F(1,20),budget=SimpleNamespace(max_paths=256))
        r['reports'][0]['result']['cells'][label]=dict(status='RESIDUAL_STATISTICAL_INTERVAL',reach_mass='1',terminal_contribution='0',residual_mass='1',support=['-50','50'],report=p,formal_precision_cells=0)
        r['defined_cells']=1;r['undefined_zero_reach_cells']=7
        self.assertTrue(live.validate_receipt(r,17120101))
        mutations=[lambda x:x['reports'][0]['result']['cells']['AA']['report'].update(extra=[1,2]),
            lambda x:x['reports'][0]['result']['cells']['AA']['report']['plan'].update(extra=[1,2]),
            lambda x:x['reports'][0]['result']['cells']['AA']['report']['curve'][0].update(extra=[1,2]),
            lambda x:x['reports'][0]['result']['cells']['AA']['report'].update(cpu_seconds=[1,2]),
            lambda x:x['reports'][0]['result']['cells']['AA']['report'].update(samples=257)]
        for mutate in mutations:
            q=copy.deepcopy(r);mutate(q)
            with self.assertRaises((live.EvaluationFailure,KeyError,ValueError)):live.validate_receipt(q,17120101)

    def test_wide_fixed_plan_receipt_and_source_pins(self):
        from gto.qualification.residual_eval import estimator_plan as e
        r=self.receipt(plan_name=e.WIDE,estimator=e.STRATIFIED)
        self.assertEqual(r['requested_cells'],12)
        self.assertEqual(r['plan']['family_cells'],24)
        self.assertEqual(r['plan']['plan_name'],e.WIDE)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.WIDE,expected_estimator=e.STRATIFIED))
        self.assertEqual(live.reply_limit(r['plan']),live.wire.UNIT_WIRE)
        for plan,est in ((e.RAISE,e.FOLD),(e.WIDE,e.FOLD),(e.CALL,'raw')):
            with self.assertRaises(live.EvaluationFailure):live.validate_receipt(r,17120101,expected_plan_name=plan,expected_estimator=est)
        for filename in ('nonfold_partition.py','nonfold_expectation.py','nonfold_prepared.py','estimator_plan.py'):
            self.assertIn(filename,r['source_identity']['sources'])
            bad=copy.deepcopy(r);bad['source_identity']['sources'][filename]='0'*64
            with self.assertRaises(live.EvaluationFailure):live.validate_receipt(bad,17120101,expected_plan_name=e.WIDE,expected_estimator=e.STRATIFIED)

    def test_wide_nonzero_statistical_receipt(self):
        from contextlib import contextmanager
        import hashlib
        from gto.qualification.residual_eval import estimator_plan as e
        r=self.receipt(plan_name=e.WIDE,estimator=e.STRATIFIED);u=r['reports'][0]['unit'];digest=r['policy_digest']
        token=f"residual-fixed-v1:{r['plan_SHA']}:17120101:{u['context']}:{u['action']}:AA"
        stream=int.from_bytes(hashlib.sha256(token.encode()).digest()[:16],'big')
        class Fixed:
            estimator=e.STRATIFIED
            support=(F(-50),F(50));mixture=SimpleNamespace(terminal=F(0),z=F(1),residual=F(1))
            @contextmanager
            def batch(self):yield self
            def draw(self,rng,*,budget):return F(rng.randrange(-2,3))
        q=Fixed();q.digest=digest
        with patch.object(live.residual_pipeline,'next_look_fits',return_value=False):
            report=live.residual_pipeline.evaluate(q,seed=stream,looks=(64,128,256),family_delta=F(1,1000),family_cells=24,half_width_goal=F(1,20),budget=SimpleNamespace(max_paths=256,deadline=0,check=lambda:None),estimator=e.STRATIFIED,time_stop=True)
        r['reports'][0]['result']['cells']['AA']=dict(status='RESIDUAL_STATISTICAL_INTERVAL',reach_mass='1',terminal_contribution='0',residual_mass='1',support=['-50','50'],report=report,formal_precision_cells=0)
        r['defined_cells']=1;r['undefined_zero_reach_cells']=11
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.WIDE,expected_estimator=e.STRATIFIED))
        report['stop_reason']='max_looks'
        with self.assertRaises(live.EvaluationFailure):live.validate_receipt(r,17120101,expected_plan_name=e.WIDE,expected_estimator=e.STRATIFIED)

    def test_frontier_receipt_rejects_wrong_plan_or_forged_mass(self):
        e=live.estimator_plan
        r=self.receipt(plan_name=e.FRONTIER,estimator=e.FRONTIER_RB)
        self.assertTrue(live.validate_receipt(r,17120101,expected_plan_name=e.FRONTIER,expected_estimator=e.FRONTIER_RB))
        with self.assertRaises(live.EvaluationFailure):live.validate_receipt(r,17120101,expected_plan_name=e.RAISE,expected_estimator=e.FOLD)
        for mutate in (lambda x:x.pop('fold_frontier'),lambda x:x['fold_frontier'].update(provider_rows=4097),
                       lambda x:x['fold_frontier']['rows'].update(AA=dict(resolved_before='0',resolved_after='1')),
                       lambda x:x['fold_frontier'].update(extracted_leaves=1,provider_rows=1)):
            bad=copy.deepcopy(r);mutate(bad['reports'][0]['result'])
            with self.assertRaises(live.EvaluationFailure):live.validate_receipt(bad,17120101,expected_plan_name=e.FRONTIER,expected_estimator=e.FRONTIER_RB)

if __name__=='__main__':unittest.main()
