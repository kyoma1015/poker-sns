"""New failure injection only; never evaluates original Jam/Fold or private assets."""
import contextlib,io,os,unittest,random
from fractions import Fraction as F
from types import SimpleNamespace
from unittest.mock import patch
from gto.qualification import nonterminal_live_eval as live,nonterminal_eval_plan as plan
from gto.qualification import approved_nonterminal_eval as entry,latest_frozen_receipt as latest
from gto.qualification.test_nonterminal_live_eval import envelope

class FailClosed(unittest.TestCase):
    def setUp(self):
        self.seed=17120101;self.policy=SimpleNamespace(policy_digest=plan.DIGESTS[self.seed])
    def failure(self,phase,kind='arrays'):
        parent=os.getpid();state=[0];arrays=bytearray([0]);rng=random.Random(123);rng_before=rng.getstate()
        def verify():
            if os.getpid()!=parent and phase=='PRE_EVALUATION':
                if kind=='arrays':arrays[0]=1
                elif kind=='rng':rng.random()
            if arrays!=bytearray([0]) or rng.getstate()!=rng_before:
                raise AssertionError('private witness must never appear in logs')
        def decompose(*args,**kwargs):
            state[0]=1
            if kind=='arrays':arrays[0]=1
            elif kind=='rng':rng.random()
            if kind=='digest':self.policy.policy_digest='0'*64
            return SimpleNamespace(enclose=envelope)
        if kind=='digest' and phase=='PRE_EVALUATION':
            def verify():
                if os.getpid()!=parent:self.policy.policy_digest='0'*64
        def evaluate(*args,**kwargs):
            return live.hard_evaluate(None,None,self.policy,self.seed,verify)
        output=io.StringIO()
        with patch.dict(os.environ,{},clear=True),patch.object(entry.sys,'addaudithook'),patch.object(plan,'validate'),patch.object(plan.e,'decompose',side_effect=decompose),patch.object(live,'one',wraps=live.one) as worker,patch.object(latest,'evaluate',side_effect=evaluate),contextlib.redirect_stdout(output):
            with self.assertRaises(live.IntegrityFailure) as caught:entry.offline('/unused',self.seed)
        self.assertEqual(caught.exception.phase,phase);self.assertEqual(worker.call_count,1)
        self.assertNotIn('APPROVED_NONTERMINAL',output.getvalue());self.assertNotIn('private witness',output.getvalue())
        self.assertNotIn('NONTERMINAL_STAGED=',output.getvalue())
        self.assertEqual(self.policy.policy_digest,plan.DIGESTS[self.seed])
    def test_pre_verification_failure_stops_before_next_unit_and_approved_log(self):
        for kind in ('arrays','rng'):
            with self.subTest(kind=kind):self.failure('PRE_EVALUATION',kind)
    def test_post_verification_failure_stops_before_next_unit_and_approved_log(self):
        for kind in ('arrays','rng'):
            with self.subTest(kind=kind):self.failure('POST_EVALUATION',kind)
    def test_digest_failure_before_and_after_evaluation_is_dedicated(self):
        for phase in ('PRE_EVALUATION','POST_EVALUATION'):
            with self.subTest(phase=phase):self.failure(phase,'digest')
    def test_false_verifier_return_is_not_accepted(self):
        parent=os.getpid()
        with patch.object(plan,'validate'),patch.object(live,'one',wraps=live.one) as worker:
            with self.assertRaises(live.IntegrityFailure) as caught:
                live.hard_evaluate(None,None,self.policy,self.seed,lambda:False if os.getpid()!=parent else None)
        self.assertEqual(caught.exception.phase,'PRE_EVALUATION');self.assertEqual(worker.call_count,1)
    def test_success_completes_six_units_and_publishable_aggregate(self):
        output=io.StringIO()
        def evaluate(*args,**kwargs):
            r=live.hard_evaluate(None,None,self.policy,self.seed,lambda:None)
            return dict(latest=dict(actual_restore_verified=True),evaluation=dict(optimizer_unchanged=True,nonterminal=r))
        with patch.dict(os.environ,{},clear=True),patch.object(entry.sys,'addaudithook'),patch.object(plan,'validate'),patch.object(plan.e,'decompose',return_value=SimpleNamespace(enclose=envelope)),patch.object(live,'one',wraps=live.one) as worker,patch.object(latest,'evaluate',side_effect=evaluate),contextlib.redirect_stdout(output):
            entry.offline('/unused',self.seed)
        self.assertEqual(worker.call_count,6);self.assertEqual(output.getvalue().count('NONTERMINAL_STAGED='),1)
        self.assertNotIn('APPROVED_NONTERMINAL=',output.getvalue())
        self.assertNotIn('"parts"',output.getvalue());self.assertNotIn('"opponent"',output.getvalue())
    def test_timeout_and_zero_reach_are_not_integrity_failures(self):
        with patch.object(plan,'validate'),patch.object(plan.e,'decompose',side_effect=TimeoutError):
            r=live.hard_evaluate(None,None,self.policy,self.seed,lambda:None)
        self.assertEqual(r['unit_status_counts'],{'RESOURCE_STOP_BEFORE_NORMALIZATION':6});live.require_publishable(r)
        with patch.object(plan,'validate'),patch.object(live,'one',return_value=dict(status='HARD_TIMEOUT',cells=None,array_rng_verified_in_child=False)):
            r=live.hard_evaluate(None,None,self.policy,self.seed,lambda:None)
        self.assertEqual(r['unit_status_counts'],{'HARD_TIMEOUT':6});live.require_publishable(r)
        zero=dict(rows={k:dict(status='ZERO_ACTUAL_REACH',EV=None,interval=None,reach_mass='0',resolved_mass=None,residual_mass=None,mass_partition_verified=None) for k in plan.LABELS})
        with patch.object(plan,'validate'),patch.object(plan.e,'decompose',return_value=SimpleNamespace(enclose=lambda:zero)):
            r=live.hard_evaluate(None,None,self.policy,self.seed,lambda:None)
        self.assertEqual(r['unit_status_counts'],{'COMPLETED':6});live.require_publishable(r)
        self.assertIsNone(r['reports'][0]['result']['cells']['AA']['residual_mass'])
    def test_log_boundary_rejects_forged_failed_receipt(self):
        r=dict(parent_array_rng_verified=True,reports=[dict(result=dict(status='INTEGRITY_FAILURE',verification_phase='POST_EVALUATION'))]*6)
        with self.assertRaises(live.IntegrityFailure):live.require_publishable(r)
    def test_cli_aborts_with_only_fixed_aggregate_status(self):
        output=io.StringIO()
        with patch.object(entry,'offline',side_effect=live.IntegrityFailure('POST_EVALUATION')),contextlib.redirect_stdout(output):
            code=entry.offline_main('/unused',self.seed)
        self.assertEqual(code,2);self.assertNotIn('APPROVED_NONTERMINAL',output.getvalue())
        self.assertEqual(output.getvalue(),'NONTERMINAL_ABORT={"seed": 17120101, "status": "INTEGRITY_FAILURE", "verification_phase": "POST_EVALUATION"}\n')
    def test_aggregate_mass_tampering_cannot_be_published(self):
        row=envelope()['rows']['AA'];row['residual_mass']='1/3'
        with self.assertRaises(ValueError):live.aggregate_cells({'AA':row})
        row=envelope()['rows']['AA'];row['status']='ZERO_ACTUAL_REACH'
        with self.assertRaises(ValueError):live.aggregate_cells({'AA':row})

class IndependentMass(unittest.TestCase):
    def fixture(self):
        from gto.qualification import nonterminal_ev as ev
        # One compatible private pair, one own hand, absolute reach 2+3=5.
        leaf=ev.Leaf(0,(),{(0,1):F(1)},(F(3),),'new-unexpanded-fixture')
        q=ev.Decomposition('fixture',0,{'AA':[(0,1)]},[(2,3)],{'AA':F(5)},{'AA':F(0)},{'AA':F(2)},[leaf],2,(-50,50),'actual','new fixture',0,0)
        q.identity={'fixture':'independent masses'};return q
    def test_frontier_mass_independently_sums_to_three_fifths(self):
        q=self.fixture();r=q.enclose()['rows']['AA']
        self.assertEqual((r['resolved_mass'],r['residual_mass']),('2/5','3/5'))
        self.assertEqual(F(r['resolved_mass'])+F(r['residual_mass']),1)
        s=live.aggregate_cells({'AA':r})['AA'];self.assertEqual(s['residual_mass'],'3/5');self.assertTrue(s['mass_partition_verified'])
        self.assertNotIn('parts',s)
    def test_changed_leaf_mass_is_rejected_instead_of_one_minus_resolved(self):
        q=self.fixture();q.leaves[0].opponent=(F(4),)
        with self.assertRaisesRegex(ValueError,'partition'):q.enclose()
    def test_changed_terminal_mass_is_also_rejected(self):
        q=self.fixture();q.terminal_mass['AA']=F(1)
        with self.assertRaisesRegex(ValueError,'partition'):q.enclose()
