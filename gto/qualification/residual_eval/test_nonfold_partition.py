import unittest
from fractions import Fraction as F
from .nonfold_partition import partition


class Draw:
    def __init__(self,x):self.x=x;self.calls=[]
    def randrange(self,n):self.calls.append(n);return self.x


class Partition(unittest.TestCase):
    def test_exact_mass_and_expectation_all_tail_draws(self):
        rows=[(1,F(5,16)),(2,F(4,16)),(3,F(3,16)),(4,F(2,16)),(5,F(1,16))]
        payoff={1:F(-3),2:F(2),3:F(8),4:F(-9),5:F(7)}
        for cap in (1,2,3,4):
            ordered=sorted(rows,key=lambda r:(-r[1],r[0]));tail=ordered[cap-1:]
            # Exact enumeration of the integer RNG support, not Monte Carlo.
            probe=Draw(0);partition(rows,cap,probe);mass=probe.calls[0]
            values=[]
            for i in range(mass):
                out=partition(rows,cap,Draw(i));self.assertEqual(len(out),cap)
                self.assertEqual(sum(w for _,w in out),F(15,16))
                values.append(sum(w*payoff[a] for a,w in out))
            self.assertEqual(sum(values)/mass,sum(w*payoff[a] for a,w in rows))

    def test_wide_99_actions_bounded_and_no_mass_dropped(self):
        rows=[(i,F(1,100)) for i in range(1,100)]
        for draw in range(92):
            result=partition(rows,8,Draw(draw))
            self.assertEqual(result[:7],tuple(rows[:7]))
            self.assertEqual(result[-1],(draw+8,F(92,100)))
            self.assertEqual(sum(w for _,w in result),F(99,100))

    def test_small_support_no_rng_and_order_preserved(self):
        rows=[(9,F(1,4)),(1,F(1,2))]
        self.assertEqual(partition(rows,2,None),tuple(rows))
        self.assertEqual(partition([],8,None),())

    def test_invalid_or_unbounded_inputs_fail_closed(self):
        for rows,cap,rng in [([(1,F(1)),(1,F(1))],1,Draw(0)), ([(1,F(2))],1,None), ([(0,F(1))],1,None), ([(1,F(1,2)),(2,F(1,2))],1,None), ([(1,F(1,2)),(2,F(1,2))],1,Draw(2)), ([(i,F(1,129)) for i in range(1,130)],8,Draw(0)), ([(1,F(1,2))],True,None)]:
            with self.subTest(cap=cap),self.assertRaises(ValueError):partition(rows,cap,rng)


if __name__=='__main__':unittest.main()
