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


if __name__=='__main__':unittest.main()
