"""Only new Fold-RB connection contracts; no native restore or assets."""
import copy,hashlib,unittest
from contextlib import contextmanager
from fractions import Fraction as F
from types import SimpleNamespace
from gto.qualification.residual_eval import residual_pipeline as p,residual_confidence as c


class Fixed:
    estimator='fold-rb-v1'
    digest='a'*64
    support=(F(-50),F(50))
    mixture=SimpleNamespace(terminal=F(0),z=F(1),residual=F(1))
    @contextmanager
    def batch(self):yield self
    def draw(self,rng,*,budget):return F(rng.randrange(-4,5),2)


class Budget:
    max_paths=64
    def check(self):pass


class FoldRBContract(unittest.TestCase):
    def run_cell(self,prepared=None,budget=None,**kw):
        args=dict(seed=17,looks=(64,),family_delta=F(1,1000),family_cells=16,
                  half_width_goal=F(1,20),budget=budget or Budget(),estimator='fold-rb-v1')
        args.update(kw)
        return p.evaluate(prepared or Fixed(),**args)

    def verify(self,point):
        c.verify_moments(point,support=(-50,50),terminal_contribution=0,residual_mass=1)

    def test_seed_and_estimator_pinned(self):
        plan=self.run_cell()['plan']
        self.assertEqual(plan['estimator'],'fold-rb-v1')
        self.assertEqual(plan['rounding'],'unbiased-exact-grid-2^-20-BB')
        self.assertEqual(plan['input_seed'],17)
        self.assertEqual(plan['seed'],int.from_bytes(hashlib.sha256(('fold-rb-v1:'+'a'*64+':17').encode()).digest()[:16],'big'))

    def test_mixed_estimator_rejected(self):
        with self.assertRaises(ValueError):self.run_cell(estimator='raw')

    def test_reported_moments_reproduce_interval(self):
        self.verify(self.run_cell()['result'])

    def test_narrowed_interval_rejected(self):
        point=copy.deepcopy(self.run_cell()['result'])
        point.update(interval=[point['estimate']]*2,interval_width='0')
        with self.assertRaises(ValueError):self.verify(point)

    def test_impossible_variance_rejected(self):
        point=self.run_cell()['result'];point['normalized_sample_variance']='2'
        with self.assertRaises(ValueError):self.verify(point)

    def test_absolute_remaining_budget(self):
        self.assertEqual(p.cell_seconds(180,30),60)
        self.assertEqual(p.cell_seconds(180,177),3)
        with self.assertRaises(TimeoutError):p.cell_seconds(180,180)

    def test_expired_after_batch_cannot_emit_receipt(self):
        class Expired(Budget):
            def check(self):raise TimeoutError('expired')
        with self.assertRaises(TimeoutError):self.run_cell(budget=Expired())


class TimeReserve(unittest.TestCase):
    def test_equal_remaining_share_and_reserve(self):
        self.assertEqual(p.cell_seconds(180,18,4,reserve=2),40)
        self.assertEqual(p.cell_seconds(180,18,1,reserve=2),60)
        with self.assertRaises(TimeoutError):p.cell_seconds(180,179,1,reserve=2)

    def test_prediction_conservative(self):
        self.assertTrue(p.next_look_fits(100,50,5,64,128))
        self.assertFalse(p.next_look_fits(100,85,5,64,128))

    def test_complete_look_time_stop_keeps_precision_false(self):
        from unittest.mock import patch
        budget=Budget();budget.max_paths=256;budget.deadline=100.5
        with patch.object(p.time,'monotonic',return_value=100.):
            report=FoldRBContract().run_cell(budget=budget,looks=(64,128,256),time_stop=True)
        self.assertEqual(report['samples'],64)
        self.assertEqual(report['stop_reason'],'time_reserve')
        self.assertFalse(report['proposed_precision_reached']);self.assertFalse(report['formal_pass'])
        self.assertEqual(report['plan']['stop_rule'],p.TIME_POLICY)
        c.verify_moments(report['result'],support=(-50,50),terminal_contribution=0,residual_mass=1)

    def test_full_look_and_no_legacy_schema_change(self):
        budget=Budget();budget.max_paths=256;budget.deadline=float('inf')
        report=FoldRBContract().run_cell(budget=budget,looks=(64,128,256),time_stop=True)
        self.assertEqual(report['samples'],256);self.assertEqual(report['stop_reason'],'max_looks')
        old=FoldRBContract().run_cell(budget=budget,looks=(64,128,256))
        self.assertNotIn('stop_reason',old);self.assertNotIn('stop_rule',old['plan'])

    def test_interrupted_batch_still_fails_closed(self):
        class Interrupted(Fixed):
            def draw(self,rng,*,budget):raise TimeoutError('fixture incomplete draw')
        with self.assertRaises(TimeoutError):FoldRBContract().run_cell(prepared=Interrupted(),time_stop=True)


if __name__=='__main__':unittest.main()
