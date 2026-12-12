import json,os,time,unittest
import subprocess,signal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch,Mock
from gto.qualification import nonterminal_live_eval as live,nonterminal_eval_plan as plan,approved_nonterminal_eval as entry
from gto.qualification import frozen_original_eval as frozen
from gto.qualification.draft_storage_gate import Blocked

def envelope():
    return dict(rows={k:dict(status='EXACT_TERMINAL_SUM',interval=['-1/2','-1/2'],EV='-1/2',reach_mass='1',resolved_mass='1',residual_mass='0',mass_partition_verified=True) for k in plan.LABELS},identity={'source':'fixture'},response_rows=1,expanded_public_nodes=1,unresolved_leaves=0,physical_fallback_used=False)

class Live(unittest.TestCase):
    def setUp(self):
        self.seed=17120101;self.policy=SimpleNamespace(policy_digest=plan.DIGESTS[self.seed]);self.unit=plan.units(self.seed)[0]
    def test_child_checks_and_measures_exact_mass_without_completed_cells(self):
        with patch.object(plan.e,'decompose',return_value=SimpleNamespace(enclose=envelope)):
            r=live.one(None,None,self.policy,self.unit,lambda:None)
        self.assertEqual(r['status'],'COMPLETED');self.assertTrue(r['array_rng_verified_in_child'])
        self.assertEqual(r['cells']['AA']['residual_mass'],'0');self.assertEqual(r['cells']['AA']['interval_width'],'0')
        self.assertGreaterEqual(r['verification_cpu_seconds'],0);self.assertGreater(r['peak_RSS_KiB'],0)
    def test_child_mutation_detected_even_when_parent_copy_unchanged(self):
        a=[0]
        def verify():
            if a[0]:raise ValueError('fixture mutation')
        def bad(*args,**kwargs):a[0]=1;return SimpleNamespace(enclose=envelope)
        with patch.object(plan.e,'decompose',side_effect=bad):r=live.one(None,None,self.policy,self.unit,verify)
        self.assertEqual(r['status'],'INTEGRITY_FAILURE');self.assertEqual(r['verification_phase'],'POST_EVALUATION');self.assertFalse(r['array_rng_verified_in_child']);self.assertEqual(a,[0])
    def test_hard_timeout_never_forges_partial_ev(self):
        def slow(*args,**kwargs):time.sleep(3)
        start=time.monotonic()
        with patch.object(plan.e,'decompose',side_effect=slow):r=live.one(None,None,self.policy,self.unit,lambda:None,seconds=1)
        self.assertEqual(r['status'],'HARD_TIMEOUT');self.assertIsNone(r['cells']);self.assertIsNone(r['cpu_seconds'])
        self.assertLess(time.monotonic()-start,2.5)
    def test_memory_stop_does_not_fork_or_create_fake_cells(self):
        with patch.object(live,'resource_guard',side_effect=MemoryError),patch.object(live.mp,'get_context') as ctx:
            r=live.one(None,None,self.policy,self.unit,lambda:None)
        ctx.assert_not_called();self.assertEqual(r['status'],'MEMORY_RESERVE_STOP');self.assertIsNone(r['cells'])
    def test_separate_approval_rejects_old_path_before_transport(self):
        env=dict(GITHUB_REPOSITORY=entry.gate.REPO,GITHUB_SHA='a'*40,GITHUB_REF='refs/heads/codex/c-native-hand169-bridge-20261023',GITHUB_EVENT_NAME='workflow_dispatch',GTO_PR120_APPROVED_NONTERMINAL_SHA='a'*40,GH_TOKEN='test-only')
        entry.authorize(env)
        for delta in ({'GTO_PR120_APPROVED_NONTERMINAL_SHA':''},{'GITHUB_EVENT_NAME':'pull_request'},{'GTO_PR120_APPROVED_LEARNING_SHA':'a'*40},{'GTO_PR120_APPROVED_READ_SHA':'a'*40}):
            with self.subTest(delta=delta),self.assertRaises(Blocked):entry.authorize(dict(env,**delta))
        with patch.dict(os.environ,{},clear=True),patch.object(entry,'ReadOnlyTransport') as client:
            with self.assertRaises(Blocked):entry.run(self.seed)
            client.assert_not_called()
    def test_nonterminal_restore_cannot_enter_old_dispatcher(self):
        with patch.dict(os.environ,{},clear=True),patch.object(frozen,'select_inputs') as select:
            for kwargs in ({'fixed_task':'jam-rfi-0'},{'n':1},{'jam_n':1},{'labels':['AA']}):
                args=dict(context='all',labels=(),n=0,max_paths=0,nonterminal_only=True);args.update(kwargs)
                with self.assertRaises(ValueError):frozen.restore_and_evaluate('/unused',self.seed,**args)
            select.assert_not_called()
    def test_all_six_units_use_bounded_process_and_parent_verifier(self):
        verify=Mock()
        with patch.object(plan,'validate'),patch.object(live,'one',return_value={'status':'COMPLETED','array_rng_verified_in_child':True,'cells':envelope()['rows']}) as one:
            r=live.hard_evaluate(None,None,self.policy,self.seed,verify)
        self.assertEqual(one.call_count,6);self.assertEqual(verify.call_count,2)
        self.assertEqual((r['Jam_cells_recomputed'],r['Fold_cells_recomputed'],r['learning_updates']),(0,0,0))
    @unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
    def test_native_new_fixture_fork_pipeline_and_exact_terminal_mass(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.nonterminal_ev import F
        import random,hashlib
        _,native=load(os.environ['QUALIFICATION_BUILD']);rng=random.Random(9212026121209)
        arrays=bytearray(b'new fixture arrays; not accepted numeric snapshot');before=hashlib.sha256(arrays).hexdigest();state=rng.getstate()
        def verify():
            if before!=hashlib.sha256(arrays).hexdigest() or state!=rng.getstate():raise ValueError('fixture witness mutation')
        class Policy:
            policy_digest='9'*64
            def row(self,o,average=False):
                a=0 if 0 in o.actions else 1
                return [F(int(k==a)) for k in o.actions]
        with patch.dict(plan.DIGESTS,{self.seed:Policy.policy_digest}):
            r=live.hard_evaluate(native,NativeGame([100,100]),Policy(),self.seed,verify)
        self.assertTrue(all(x['result']['status'] in ('COMPLETED','RESOURCE_STOP_BEFORE_NORMALIZATION') for x in r['reports']))
        for x in r['reports']:
            if x['result']['status']=='RESOURCE_STOP_BEFORE_NORMALIZATION':
                self.assertIsNone(x['result']['cells']);self.assertTrue(x['result']['array_rng_verified_in_child'])
        exact=r['reports'][1]['result']['cells']
        self.assertEqual(set(exact),set(plan.LABELS));self.assertTrue(all(x['resolved_mass']=='1' and x['interval_width']=='0' for x in exact.values()))
        print('NEW_NATIVE_NONTERMINAL_FIXTURE='+json.dumps(dict(units=6,wall_seconds=r['wall_seconds'],child_cpu_seconds=sum(x['result']['cpu_seconds'] for x in r['reports']),peak_child_RSS_KiB=max(x['result']['peak_RSS_KiB'] for x in r['reports']),original_policy=False)),flush=True)
    def test_new_workflow_is_manual_dormant_and_not_old_52_dispatch(self):
        p=Path(__file__).resolve().parents[2]/'.github/workflows/gto-pr120-nonterminal-pilot.yml';s=p.read_text()
        self.assertIn('workflow_dispatch:',s);self.assertIn('  push:',s);self.assertIn("branches: ['codex/c-native-hand169-bridge-20261023']",s)
        self.assertIn('GTO_PR120_APPROVED_NONTERMINAL_SHA == github.sha',s)
        self.assertIn('vars.GTO_PR120_APPROVED_READ_SHA != github.sha',s)
        self.assertNotIn('task: jam-',s);self.assertNotIn('matrix.task',s);self.assertIn('approved_nonterminal_eval',s)
    def test_outer_deadline_cleans_own_isolated_fork_process_group(self):
        child=Mock(pid=543210,returncode=None);child.stdout.fileno.return_value=77
        with patch.object(entry.subprocess,'Popen',return_value=child) as popen,patch.object(entry.os,'set_blocking'),patch.object(entry.select,'select',side_effect=subprocess.TimeoutExpired('fixture',1200)),patch.object(entry.os,'killpg') as kill:
            with self.assertRaises(subprocess.TimeoutExpired):entry.offline_process(['fixture'],{'PATH':'fixture'})
        self.assertTrue(popen.call_args.kwargs['start_new_session']);kill.assert_called_once_with(543210,signal.SIGKILL);child.wait.assert_called_once()
    def test_successful_offline_process_does_not_signal_unrelated_groups(self):
        child=Mock(pid=543210,returncode=0);child.stdout.fileno.return_value=77;child.poll.return_value=0
        with patch.object(entry.subprocess,'Popen',return_value=child),patch.object(entry.os,'set_blocking'),patch.object(entry.select,'select',return_value=([77],[],[])),patch.object(entry.os,'read',return_value=b''),patch.object(entry.os,'killpg') as kill:
            entry.offline_process(['fixture'],{'PATH':'fixture'})
        kill.assert_not_called()
    def test_failed_offline_parent_also_cleans_remaining_fork_children(self):
        child=Mock(pid=543210,returncode=7);child.stdout.fileno.return_value=77;child.poll.return_value=7
        with patch.object(entry.subprocess,'Popen',return_value=child),patch.object(entry.os,'set_blocking'),patch.object(entry.select,'select',return_value=([77],[],[])),patch.object(entry.os,'read',return_value=b''),patch.object(entry.os,'killpg') as kill:
            with self.assertRaises(Blocked):entry.offline_process(['fixture'],{'PATH':'fixture'})
        kill.assert_called_once_with(543210,signal.SIGKILL);child.wait.assert_called_once()
    def test_remote_parent_does_not_forward_credentials_or_old_task_selector(self):
        env=dict(PATH=os.environ['PATH'],GITHUB_REPOSITORY=entry.gate.REPO,GITHUB_SHA='a'*40,
                 GITHUB_REF='refs/heads/codex/c-native-hand169-bridge-20261023',GITHUB_EVENT_NAME='push',
                 GTO_PR120_APPROVED_NONTERMINAL_SHA='a'*40,GH_TOKEN='not-a-real-credential')
        client=Mock();client.metadata.return_value={}
        from gto.qualification.test_nonterminal_inventory_commit import provisional,encoded
        data=encoded(provisional(self.seed))
        with patch.dict(os.environ,env,clear=True),patch.object(entry,'ReadOnlyTransport',return_value=client),patch.object(entry.previous,'inventory_guard',return_value=[]),patch.object(entry.shutil,'disk_usage',return_value=SimpleNamespace(free=5*1024**3)),patch.object(entry,'offline_process',return_value=data) as offline:
            entry.run(self.seed)
        argv,child_env=offline.call_args.args
        self.assertEqual(set(child_env),{'PATH','OPENBLAS_NUM_THREADS','PYTHONDONTWRITEBYTECODE'})
        self.assertIn('--offline',argv);self.assertEqual(argv[-1],str(self.seed));self.assertNotIn('GH_TOKEN',child_env)
