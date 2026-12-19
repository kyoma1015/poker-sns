import unittest,math,random
from unittest.mock import patch
from gto.qualification.residual_eval import residual_confidence as rc
from fractions import Fraction as F
from gto.qualification.residual_eval.residual_confidence import enclose

class Confidence(unittest.TestCase):
    def q(self,x,**kw):
        d=dict(support=(0,1),terminal_contribution=0,residual_mass=1,family_delta=F(1,10),family_cells=1,looks=(64,));d.update(kw);return enclose(x,**d)
    def test_independent_binomial_exact_failure_mass(self):
        for method in ('empirical_bernstein','hoeffding'):
            failure=F(0);p=F(1,4);n=64
            for k in range(n+1):
                q=self.q([1]*k+[0]*(n-k),method=method);a,b=map(F,q['interval'])
                if not a<=p<=b:failure+=math.comb(n,k)*p**k*(1-p)**(n-k)
            self.assertLessEqual(failure,F(1,10))
    def test_finite_looks_joint_exact_bernoulli_oracle(self):
        p=F(1,3);failure=F(0)
        for k in range(9):
            for j in range(9):
                first=[1]*k+[0]*(8-k);xs=first+[1]*j+[0]*(8-j)
                qs=[self.q(first,looks=(8,16)),self.q(xs,looks=(8,16))]
                if any(not F(q['interval'][0])<=p<=F(q['interval'][1]) for q in qs):
                    failure+=math.comb(8,k)*math.comb(8,j)*p**(k+j)*(1-p)**(16-k-j)
        self.assertLessEqual(failure,F(1,10))
    def test_residual_affine_scaling_and_degenerate_samples(self):
        xs=[F(1,4)]*256;q=self.q(xs,looks=(256,));a,b=map(F,q['interval'])
        z=self.q(xs,looks=(256,),residual_mass=F(1,5),terminal_contribution=F(-2,7));lo,hi=map(F,z['interval'])
        self.assertEqual((lo,hi),(F(-2,7)+a/5,F(-2,7)+b/5));self.assertLess(F(z['interval_width']),F(1,10))
        exact=self.q([],residual_mass=0,terminal_contribution=F(7,9));self.assertEqual(exact['interval'],['7/9','7/9'])
    def test_grid_exact_moments_and_serialized_intervals_match_dense_oracle(self):
        rng=random.Random(357)
        def dense(xs,a,b):
            ys=[(x-a)/(b-a) for x in xs];m=sum(ys,F(0))/len(xs)
            return m,sum((y-m)**2 for y in ys)/(len(xs)-1)
        for size in (2,64,1024,3072,8192):
            grid=[F(rng.randrange(-50*(1<<20),50*(1<<20)+1),1<<20) for _ in range(size)]
            for xs in (grid,[F(0)]*size,grid[:-1]+[F(1,3)]):
                for method in ('empirical_bernstein','hoeffding'):
                    options=dict(support=(-50,50),terminal_contribution=F(-2,7),residual_mass=F(711,1000),
                        family_delta=F(1,1000),family_cells=24,looks=(size,),method=method,report_variance=True)
                    expected=rc.normalized_moments(tuple(xs),F(-50),F(50))
                    self.assertEqual(expected,dense(xs,F(-50),F(50)))
                    actual=rc.enclose(xs,**options)
                    with patch.object(rc,'normalized_moments',side_effect=dense):
                        self.assertEqual(actual,rc.enclose(xs,**options))
    def test_contract_rejects_bad_inputs_or_unplanned_stopping(self):
        for args in (dict(looks=(63,)),dict(looks=(64,64)),dict(family_cells=0),dict(family_delta=0),dict(residual_mass=-1),dict(method='min')):
            with self.subTest(args=args),self.assertRaises(ValueError):self.q([0]*64,**args)
        for bad in (float('nan'),float('inf'),True,2):
            with self.assertRaises(ValueError):self.q([bad]*64)
        with self.assertRaises(ValueError):self.q([0]*64,residual_mass=0)

if __name__=='__main__':unittest.main(verbosity=2)
