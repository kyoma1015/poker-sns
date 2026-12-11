"""New fake subprocess/inventory failures; no protected reads or original evaluation."""
import contextlib,copy,io,json,os,signal,subprocess,sys,time,unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from gto.qualification import approved_nonterminal_eval as entry,nonterminal_eval_plan as plan

SEED=17120101

def provisional(seed=SEED):
    reports=[dict(unit=u,result=dict(status='HARD_TIMEOUT',cells=None,array_rng_verified_in_child=False,
                                    wall_seconds=.01,cpu_seconds=None,peak_RSS_KiB=None)) for u in plan.units(seed)]
    receipt=dict(seed=seed,plan_SHA=plan.identity(),policy_digest=plan.DIGESTS[seed],reports=reports,
                 actual_restore_verified=True,parent_array_rng_verified=True,learning_updates=0,
                 Jam_cells_recomputed=0,Fold_cells_recomputed=0,formal_precision_cells=0,formal_pass=False)
    return dict(schema='nonterminal-uncommitted-aggregate-v1',source_sha256=entry.source_pins(),receipt=receipt)

def encoded(frame):return (entry.STAGED+json.dumps(frame,sort_keys=True)+'\n').encode()

class InventoryCommit(unittest.TestCase):
    def env(self):
        return dict(PATH=os.environ['PATH'],GITHUB_REPOSITORY=entry.gate.REPO,GITHUB_SHA='a'*40,
                    GITHUB_REF='refs/heads/codex/c-native-hand169-bridge-20261023',GITHUB_EVENT_NAME='workflow_dispatch',
                    GTO_PR120_APPROVED_NONTERMINAL_SHA='a'*40,GH_TOKEN='fixture-not-credential')
    def run_remote(self,data,*,final_fail=False):
        output=io.StringIO();client=Mock();client.metadata.return_value={};events=[]
        def guard(*args):
            events.append('inventory')
            self.assertNotIn('APPROVED_NONTERMINAL=',output.getvalue())
            if final_fail and len(events)==2:raise entry.gate.Blocked('changed inventory fixture')
            return []
        def offline(*args):
            self.assertEqual(len(events),1);return data
        with patch.dict(os.environ,self.env(),clear=True),patch.object(entry,'ReadOnlyTransport',return_value=client),patch.object(entry.previous,'inventory_guard',side_effect=guard),patch.object(entry.shutil,'disk_usage',return_value=SimpleNamespace(free=5*1024**3)),patch.object(entry,'offline_process',side_effect=offline),contextlib.redirect_stdout(output):
            if final_fail:
                with self.assertRaises(entry.gate.Blocked):entry.run(SEED)
            else:entry.run(SEED)
        return output.getvalue(),events
    def test_final_inventory_failure_never_publishes_formal_marker(self):
        out,events=self.run_remote(encoded(provisional()),final_fail=True)
        self.assertEqual(len(events),2);self.assertNotIn('APPROVED_NONTERMINAL=',out);self.assertNotIn(entry.STAGED,out)
    def test_success_publishes_once_only_after_final_inventory(self):
        data=encoded(provisional());out,events=self.run_remote(data)
        self.assertEqual(len(events),2);self.assertEqual(out.count('APPROVED_NONTERMINAL='),1)
        self.assertNotIn(entry.STAGED,out)
        receipt=json.loads(next(x.split('=',1)[1] for x in out.splitlines() if x.startswith('APPROVED_NONTERMINAL=')))
        self.assertTrue(receipt['inventory_verified_after_evaluation'])
        self.assertEqual(receipt['publication_commit']['staged_stdout_bytes'],len(data))
    def test_partial_frame_after_stdout_failure_is_never_forwarded(self):
        script="import sys;sys.stdout.write('NONTERMINAL_STAGED={');sys.stdout.flush();sys.exit(7)"
        output=io.StringIO()
        with contextlib.redirect_stdout(output),self.assertRaises(entry.gate.Blocked):entry.offline_process([sys.executable,'-I','-c',script],{'PATH':os.environ['PATH']},seconds=2)
        self.assertEqual(output.getvalue(),'')
        with self.assertRaises(entry.gate.Blocked):entry.staged_receipt(b'NONTERMINAL_STAGED={',SEED)
    def test_bounded_stdout_flood_kills_only_new_group_without_leak(self):
        script="import os;os.write(1,b'x'*2097152)"
        with patch.object(entry.os,'killpg',wraps=os.killpg) as kill,self.assertRaises(entry.gate.Blocked):
            entry.offline_process([sys.executable,'-I','-c',script],{'PATH':os.environ['PATH']},seconds=2)
        self.assertEqual(kill.call_args.args[1],signal.SIGKILL)
    def test_deadline_includes_fork_process_and_bounded_reap(self):
        script="import os,time;pid=os.fork();time.sleep(10)"
        start=time.monotonic()
        with patch.object(entry.os,'killpg',wraps=os.killpg) as kill,self.assertRaises(subprocess.TimeoutExpired):
            entry.offline_process([sys.executable,'-I','-c',script],{'PATH':os.environ['PATH']},seconds=.4)
        self.assertEqual(kill.call_args.args[1],signal.SIGKILL);self.assertLess(time.monotonic()-start,1)
    def test_successful_capture_is_private_bytes_not_automatic_commit(self):
        data=encoded(provisional());script="import sys;sys.stdout.write(sys.argv[1])"
        output=io.StringIO()
        with contextlib.redirect_stdout(output),patch.object(entry.os,'killpg',wraps=os.killpg) as kill:
            got=entry.offline_process([sys.executable,'-I','-c',script,data.decode()],{'PATH':os.environ['PATH']},seconds=2)
        self.assertEqual(got,data);self.assertEqual(output.getvalue(),'');kill.assert_not_called()
    def test_source_seed_digest_plan_and_array_proof_rechecked(self):
        for field,value in [('seed',17120102),('policy_digest','0'*64),('plan_SHA','0'*64),('parent_array_rng_verified',False),('actual_restore_verified',False)]:
            q=provisional();q['receipt'][field]=value
            with self.subTest(field=field),self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(q),SEED)
        q=provisional();q['source_sha256']['nonterminal_live_eval.py']='0'*64
        with self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(q),SEED)
        q=provisional();q['receipt']['reports'][0]['unit']['action']=0
        with self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(q),SEED)
        q=provisional();q['receipt']['R']=[1,2,3]
        with self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(q),SEED)
    def test_raw_arrays_under_unknown_or_metadata_names_are_rejected(self):
        for field in ('unexpected_data','parent_peak_RSS_KiB'):
            q=provisional();q['receipt'][field]=[123,456]
            with self.subTest(field=field),self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(q),SEED)
        q=provisional();q['receipt']['reports'][0]['result']['unexpected_data']=[123,456]
        with self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(q),SEED)
    def test_completed_child_source_and_native_build_identity_are_rechecked(self):
        from pathlib import Path
        q=provisional();unit=q['receipt']['reports'][0]['unit']
        native_pin=json.loads(Path(entry.__file__).with_name('snapshot_build_pins.json').read_text())['binaries']['native']
        cell=dict(status='EXACT_TERMINAL_SUM',interval=['0','0'],reach_mass='1',resolved_mass='1',residual_mass='0',mass_partition_verified=True,interval_width='0',EV='0')
        identity=dict(source_SHA=entry.source_pins()['nonterminal_ev.py'],native_SHA=native_pin,policy_digest=plan.DIGESTS[SEED],
                      public_prefix=unit['prefix'],forced_native_action=unit['action'],native_legal_actions=[1,23],
                      work_priority='mass_per_cost',max_seconds=plan.BUDGET['max_seconds'],time_budget_scope='fixture',
                      game=dict(schema=1,stacks=[100,100],fixture=None,rules=dict(bb=2,bba=0,rake_rate='0')))
        q['receipt']['reports'][0]['result']=dict(status='COMPLETED',cells={k:copy.deepcopy(cell) for k in unit['labels']},array_rng_verified_in_child=True,source_identity=identity)
        self.assertEqual(entry.staged_receipt(encoded(q),SEED)[0]['reports'][0]['result']['cells']['AA']['EV'],'0')
        for field in ('source_SHA','native_SHA','policy_digest'):
            changed=copy.deepcopy(q);changed['receipt']['reports'][0]['result']['source_identity'][field]='0'*64
            with self.subTest(field=field),self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(changed),SEED)
        changed=copy.deepcopy(q);changed['receipt']['reports'][0]['result']['array_rng_verified_in_child']=False
        with self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(changed),SEED)
    def test_completed_unit_cannot_omit_planned_labels(self):
        q=provisional()
        for cells in ({},{'AA':{}},{k:{} for k in plan.LABELS if k!='AA'}):
            changed=copy.deepcopy(q);changed['receipt']['reports'][0]['result']=dict(status='COMPLETED',cells=cells,array_rng_verified_in_child=True)
            with self.subTest(labels=list(cells)),self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(changed),SEED)
    def test_stopped_units_cannot_carry_measured_cells(self):
        for status in ('HARD_TIMEOUT','MEMORY_RESERVE_STOP','RESOURCE_STOP_BEFORE_NORMALIZATION'):
            q=provisional();q['receipt']['reports'][0]['result'].update(status=status,cells={'AA':{}},array_rng_verified_in_child=status=='RESOURCE_STOP_BEFORE_NORMALIZATION')
            with self.subTest(status=status),self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(q),SEED)
    def test_summary_counters_must_match_verified_unit_reports(self):
        for key,value in [('analyzed_cells',1),('exact_terminal_cells',1),('unit_status_counts',{'COMPLETED':6})]:
            q=provisional();q['receipt'][key]=value
            with self.subTest(key=key),self.assertRaises(entry.gate.Blocked):entry.staged_receipt(encoded(q),SEED)
    def test_old_marker_duplicate_and_nonfinite_frames_rejected(self):
        valid=encoded(provisional())
        for data in [valid+valid,b'APPROVED_NONTERMINAL={}\n',valid+b'private output\n',valid[:-2]+b'NaN}\n']:
            with self.subTest(data_length=len(data)),self.assertRaises(entry.gate.Blocked):entry.staged_receipt(data,SEED)

if __name__=='__main__':unittest.main()
