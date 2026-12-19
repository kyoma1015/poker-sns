import sys,unittest
from fractions import Fraction as F
from gto.qualification.residual_eval import rational_wire as w

class RationalWire(unittest.TestCase):
    def test_large_exact_fraction_without_global_limit_change(self):
        old=sys.get_int_max_str_digits()
        try:
            sys.set_int_max_str_digits(4300)
            q=F((1<<16000)+1,(1<<16001)+3)
            with self.assertRaises(ValueError):str(q)
            s=w.text(q)
            self.assertGreater(len(s),8600)
            self.assertEqual(w.parse(s),q)
            self.assertEqual(sys.get_int_max_str_digits(),4300)
        finally:sys.set_int_max_str_digits(old)

    def test_ordinary_format_and_numeric_values(self):
        for q in (F(0),F(-2,3),F(4),F(1,1000),F(2**300,7)):
            self.assertEqual(w.text(q),str(q));self.assertEqual(w.parse(w.text(q)),q)
        self.assertEqual(w.parse('0.25'),F(1,4))

    def test_large_negative_and_integer(self):
        for q in (F(-(1<<18000),3),F(1<<18000)):
            self.assertEqual(w.parse(w.text(q)),q)

    def test_bound_and_malformed_rejected(self):
        for s in ('1'*20000,'1/'+'2'*20000,'0'*5000,'1/'+'0'*5000,'1e'+'9'*5000):
            with self.subTest(length=len(s)),self.assertRaises(ValueError):w.parse(s)
        with self.assertRaises(ValueError):w.text(F(1<<65536))
        with self.assertRaises(ValueError):w.parse(True)

    def test_confidence_with_large_exact_reach_mass(self):
        from gto.qualification.residual_eval import residual_confidence as c
        m=F((1<<16000)+1,(1<<16001)+3)
        point=c.enclose([F(1),F(-1)],support=(-50,50),terminal_contribution=0,residual_mass=m,family_delta=F(1,1000),family_cells=24,looks=(2,),report_variance=True)
        c.verify_moments(point,support=(-50,50),terminal_contribution=0,residual_mass=m)
        self.assertEqual(w.parse(point['residual_mass']),m)

    def test_exponent_allocation_bound(self):
        for s in ('1e999999999','1e-999999999','1e65536','1e999_999_999','1e９９９９９９９９９'):
            with self.assertRaises(ValueError):w.parse(s)

if __name__=='__main__':unittest.main()
