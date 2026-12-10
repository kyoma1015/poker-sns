"""Independent planning-only regressions; no protected checkpoint access."""
import json,unittest
from fractions import Fraction as F
from unittest.mock import patch
from types import SimpleNamespace
from gto.qualification import planned_jam_ev as p

class Planning(unittest.TestCase):
    def test_exact_conditional_call_mass_with_blockers(self):
        group=[(0,1),(2,3)];pairs=[(0,4),(1,5),(2,5),(6,7)]
        self.assertEqual(p.mass(group,pairs,[3,5,7,11],[F(1,8),0,F(1,4),F(1,16)]),F(7,74))
        self.assertEqual(p.mass(group,pairs,[3,5,7,11],[0]*4),0)
        self.assertIsNone(p.mass([(0,1)],[(0,2)],[1],[1]))
    def test_worst_case_budget_predeclared(self):
        rows={}
        for m in (F(0),F(1,100),F(1,10),F(1,4),F(1,2),F(1)):
            n=p.samples(m);rows[str(m)]=n
            if not m:self.assertEqual(n,0);continue
            self.assertTrue(2<=n<=p.MAX_N)
            if n<p.MAX_N:self.assertLessEqual(p.worst_radius(n,m),p.TARGET)
            if n>2 and p.worst_radius(p.MAX_N,m)<=p.TARGET:
                self.assertGreater(p.worst_radius(n-1,m),p.TARGET)
        self.assertEqual(list(rows.values()),sorted(rows.values()))
        self.assertLess(rows['1/10'],p.MAX_N//10)
        print('PLANNED_JAM_BUDGET='+json.dumps(rows,sort_keys=True),flush=True)
    def test_completed_and_overbudget_refused_before_sampling(self):
        policy=SimpleNamespace(policy_digest='fixture')
        kw=dict(expected_digest='fixture',completed=['AA','AQs','72o'],max_samples=0,seed=1)
        with patch.object(p.jam,'table') as table,patch.object(p.jam,'cell') as draw:
            with self.assertRaisesRegex(ValueError,'successful-cell'):p.evaluate(None,None,policy,'rfi',['AA'],**kw)
            table.assert_not_called();draw.assert_not_called()
        with patch.object(p.jam,'table',return_value=(0,[(0,1)],[1],[F(1)],F(1))),patch.object(p.jam,'cell') as draw:
            with self.assertRaisesRegex(ValueError,'budget exceeded'):p.evaluate(None,None,policy,'rfi',['KK'],**kw)
            draw.assert_not_called()
    def test_zero_call_is_exact_without_sampling(self):
        policy=SimpleNamespace(policy_digest='fixture')
        with patch.object(p.jam,'table',return_value=(0,[(0,1)],[1],[F(0)],F(1))),patch.object(p.jam,'native_counts') as draw:
            result=p.evaluate(None,None,policy,'rfi',['KK'],expected_digest='fixture',completed=['AA'],max_samples=0,seed=2)
            draw.assert_not_called()
        self.assertEqual(result['samples'],0);self.assertEqual(result['precision_cells'],1)
        self.assertFalse(result['formal_pass'])
