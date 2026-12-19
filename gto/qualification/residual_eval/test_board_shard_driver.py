import unittest
from fractions import Fraction as F
from . import board_shard_contract as c
from .board_shard_driver import run_batches

class DriverTest(unittest.TestCase):
    def setUp(self):
        self.p=c.prepare('a'*64,'b'*64,den={'AA':1},terminal={'AA':0},terminal_mass={'AA':0},eligible={'AA':F(1,2)},support=(-2,2))
        self.calls=[]
    def receipt(self,a,b):
        m=F(b-a,2*c.TOTAL)
        return c.shard(self.p,a,b,{'AA':m},{'AA':m})
    def evaluate(self,a,n):
        self.calls.append((a,n));d=min(n,2)
        return dict(policy_digest='fixture',board_plan=self.p,boards_integrated=d,rank_evaluations=1081*d,board_shard=self.receipt(a,a+d))
    def verify(self,p,r):return p==self.p and r==self.receipt(r['start'],r['stop'])
    def run_driver(self,evaluate=None,**kw):
        args=dict(expected_digest='fixture',verify=self.verify,check=lambda:True,start=5,board_limit=5,batch_size=4,max_batches=8);args.update(kw)
        return run_batches(evaluate or self.evaluate,**args)
    def test_partial_batch_resumes_at_actual_stop(self):
        r=self.run_driver();self.assertEqual(self.calls,[(5,4),(7,3),(9,1)])
        self.assertEqual((r['boards_integrated'],r['next_board'],r['stop_reason']),(5,10,'range_complete'))
        self.assertEqual(r['rows'],c.compose(self.p,[self.receipt(5,10)],verify=self.verify)['rows'])
    def test_batch_cap_preserves_mass(self):
        r=self.run_driver(max_batches=1);self.assertEqual((r['next_board'],r['stop_reason']),(7,'batch_limit'));self.assertFalse(r['formal_pass'])
    def test_zero_progress_no_retry(self):
        def zero(a,n):
            r=self.evaluate(a,n);r.update(boards_integrated=0,rank_evaluations=0,board_shard=None);return r
        r=self.run_driver(zero);self.assertEqual((r['next_board'],r['batch_calls'],r['stop_reason']),(5,1,'no_progress'))
    def test_wrong_range_rejected(self):
        def bad(a,n):
            r=self.evaluate(a,n);r['board_shard']=self.receipt(a+1,a+3);return r
        with self.assertRaises(ValueError):self.run_driver(bad)
    def test_policy_change_rejected(self):
        def bad(a,n):
            r=self.evaluate(a,n);r['policy_digest']='other';return r
        with self.assertRaises(ValueError):self.run_driver(bad)
    def test_plan_change_rejected(self):
        def bad(a,n):
            r=self.evaluate(a,n)
            if len(self.calls)>1:r['board_plan']=c.prepare('c'*64,'b'*64,den={'AA':1},terminal={'AA':0},terminal_mass={'AA':0},eligible={'AA':F(1,2)},support=(-2,2))
            return r
        with self.assertRaises(ValueError):self.run_driver(bad)
    def test_verify_failure(self):
        with self.assertRaises(ValueError):self.run_driver(verify=lambda p,r:False)
    def test_guard_failure(self):
        checks=iter([True,False])
        with self.assertRaises(ValueError):self.run_driver(check=lambda:next(checks))
    def test_rank_accounting(self):
        def bad(a,n):
            r=self.evaluate(a,n);r['rank_evaluations']+=1;return r
        with self.assertRaises(ValueError):self.run_driver(bad)
    def test_invalid_budget(self):
        for kw in (dict(start=True),dict(board_limit=0),dict(batch_size=4097),dict(max_batches=0),dict(start=c.TOTAL-1,board_limit=2)):
            with self.assertRaises(ValueError):self.run_driver(**kw)
