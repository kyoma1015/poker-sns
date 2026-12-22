"""Fresh wire-level workers; no numeric snapshot, training or asset access."""
import json,multiprocessing as mp,os,signal,struct,time,unittest
from types import SimpleNamespace
from unittest.mock import patch
from unittest.mock import Mock
from gto.qualification import nonterminal_live_eval as live,nonterminal_eval_plan as plan

GOOD=dict(status='COMPLETED',array_rng_verified_in_child=True,cells={})
def sleep_forever():
    signal.signal(signal.SIGTERM,signal.SIG_IGN)
    time.sleep(10)
def partial_header(conn,*args):
    os.write(conn.fileno(),b'\x00\x00');sleep_forever()
def partial_payload(conn,*args):
    os.write(conn.fileno(),struct.pack('!i',100)+b'{');sleep_forever()
def trickle(conn,*args):
    os.write(conn.fileno(),struct.pack('!i',100))
    for _ in range(100):os.write(conn.fileno(),b' ');time.sleep(.1)
def complete_but_stuck(conn,*args):
    conn.send_bytes(json.dumps(GOOD).encode());conn.close();sleep_forever()
def integrity_but_stuck(conn,*args):
    conn.send_bytes(json.dumps(dict(status='INTEGRITY_FAILURE',verification_phase='POST_EVALUATION',cells=None,array_rng_verified_in_child=False)).encode());conn.close();sleep_forever()
def oversized(conn,*args):
    os.write(conn.fileno(),struct.pack('!i',live.MAX_REPLY+1));sleep_forever()
def empty_exit(conn,*args):conn.close()
def valid_exit(conn,*args):conn.send_bytes(json.dumps(GOOD).encode());conn.close()

class AbsoluteDeadline(unittest.TestCase):
    def invoke(self,worker):
        before={p.pid for p in mp.active_children()};start=time.monotonic()
        seed=17120101;policy=SimpleNamespace(policy_digest=plan.DIGESTS[seed])
        with patch.object(live,'_child',worker),patch.object(live,'resource_guard',return_value=1):
            r=live.one(None,None,policy,plan.units(seed)[0],lambda:None,seconds=1)
        elapsed=time.monotonic()-start
        self.assertLess(elapsed,1.15,'receive/exit/reap must share one1s budget')
        self.assertEqual({p.pid for p in mp.active_children()}-before,set(),'worker leaked')
        print('DEADLINE_FIXTURE='+json.dumps(dict(worker=worker.__name__,budget_seconds=1,elapsed_seconds=elapsed,status=r['status'],new_children_remaining=0)),flush=True)
        return r,elapsed
    def test_partial_header_never_blocks_recv_bytes(self):
        r,_=self.invoke(partial_header);self.assertEqual((r['status'],r['timeout_stage']),('HARD_TIMEOUT','RECEIVE'))
    def test_partial_payload_uses_same_absolute_deadline(self):
        r,_=self.invoke(partial_payload);self.assertEqual((r['status'],r['timeout_stage']),('HARD_TIMEOUT','RECEIVE'))
    def test_trickle_does_not_reset_budget_per_read(self):
        r,_=self.invoke(trickle);self.assertEqual(r['status'],'HARD_TIMEOUT')
    def test_complete_frame_nonexiting_worker_is_not_accepted(self):
        r,_=self.invoke(complete_but_stuck);self.assertEqual((r['status'],r['timeout_stage']),('HARD_TIMEOUT','EXIT'));self.assertIsNone(r['cells'])
    def test_observed_integrity_failure_survives_stalled_exit(self):
        r,elapsed=self.invoke(integrity_but_stuck);self.assertEqual(r['status'],'INTEGRITY_FAILURE');self.assertLess(elapsed,.5)
        with self.assertRaises(live.IntegrityFailure):live.check_unit_result(r)
    def test_oversized_frame_rejected_without_unbounded_allocation(self):
        r,elapsed=self.invoke(oversized);self.assertEqual(r['status'],'INVALID_CHILD_REPLY');self.assertLess(elapsed,.5)
    def test_truncated_exit_is_protocol_failure_not_integrity_failure(self):
        r,_=self.invoke(empty_exit);self.assertEqual(r['status'],'INVALID_CHILD_REPLY')
    def test_normal_frame_and_exit_complete_within_one_budget(self):
        r,_=self.invoke(valid_exit);self.assertEqual(r,GOOD)
    def test_integrity_reply_decoded_at_cleanup_boundary_is_not_a_timeout(self):
        rd,wr=os.pipe();wire=b'{"status":"INTEGRITY_FAILURE"}'
        try:
            os.write(wr,struct.pack('!i',len(wire))+wire)
            with patch.object(live.time,'monotonic',side_effect=[0.,0.,.81]):
                self.assertEqual(live._receive_frame(rd,.8),wire)
        finally:os.close(rd);os.close(wr)
        seed=17120101;clock=[0.]
        def frame(*args):
            clock[0]=.81
            return json.dumps(dict(status='INTEGRITY_FAILURE',verification_phase='POST_EVALUATION',cells=None,array_rng_verified_in_child=False)).encode()
        with patch.object(live,'_child',partial_payload),patch.object(live,'resource_guard',return_value=1),patch.object(live,'_receive_frame',side_effect=frame),patch.object(live.time,'monotonic',side_effect=lambda:clock[0]):
            r=live.one(None,None,SimpleNamespace(policy_digest=plan.DIGESTS[seed]),plan.units(seed)[0],lambda:None,seconds=1)
        self.assertEqual(r['status'],'INTEGRITY_FAILURE')
    def boundary_reply(self,exitcode,trailer):
        seed=17120101;clock=[0.];process=Mock(exitcode=exitcode)
        process.is_alive.return_value=False;recv=Mock();recv.fileno.return_value=77;send=Mock()
        context=Mock();context.Pipe.return_value=(recv,send);context.Process.return_value=process
        def join(*args):
            if exitcode:clock[0]=1.01
        def tail(*args):clock[0]=1.01;return trailer
        process.join.side_effect=join
        with patch.object(live.mp,'get_context',return_value=context),patch.object(live,'resource_guard',return_value=1),patch.object(live,'_receive_frame',return_value=json.dumps(GOOD).encode()),patch.object(live.time,'monotonic',side_effect=lambda:clock[0]),patch.object(live.os,'read',side_effect=tail):
            return live.one(None,None,SimpleNamespace(policy_digest=plan.DIGESTS[seed]),plan.units(seed)[0],lambda:None,seconds=1)
    def test_observed_exit_failure_is_fatal_even_at_deadline(self):
        r=self.boundary_reply(7,b'');self.assertEqual(r['status'],'CHILD_EXIT_FAILED')
        with self.assertRaises(live.SeedEvaluationFailure):live.check_unit_result(r)
    def test_observed_extra_frame_is_fatal_even_at_deadline(self):
        r=self.boundary_reply(0,b'extra');self.assertEqual(r['status'],'INVALID_CHILD_REPLY')
        with self.assertRaises(live.SeedEvaluationFailure):live.check_unit_result(r)
