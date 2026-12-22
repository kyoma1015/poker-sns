import unittest
from fractions import Fraction as F
from .frontier_fold_math import split, conditional_nonfold, transfer, verify_aggregate


def mass(own, other):
    return sum((w * v for h, w in own.items() for o, v in other.items() if not set(h) & set(o)), F(0))


class ExactFold(unittest.TestCase):
    def test_exact_joint_mass_and_payoff_for_both_actors(self):
        own = {(0, 1): F(2, 3), (2, 3): F(1, 7)}
        other = {(0, 2): F(2), (4, 5): F(3, 5), (6, 7): F(4, 9)}
        for actor in (0, 1):
            selected = own if actor == 0 else other
            probs = {h: F(i + 1, len(selected) + 1) for i, h in enumerate(selected)}
            f, r = split(selected, probs)
            before = mass(own, other)
            folded, after = (mass(f, other), mass(r, other)) if actor == 0 else (mass(own, f), mass(own, r))
            t, tm = transfer({'X': before}, {'X': F(0)}, {'X': F(0)}, {'X': before}, {'X': folded}, {'X': after}, F(-2))
            self.assertEqual(tm['X'] + after, before)
            payoff = lambda h, o: F(sum(h) - sum(o), 3)
            direct = sum((w * v * (-2 * probs[h if actor == 0 else o] + (1 - probs[h if actor == 0 else o]) * payoff(h, o)) for h, w in own.items() for o, v in other.items() if not set(h) & set(o)), F(0))
            new_own, new_other = (r, other) if actor == 0 else (own, r)
            continued = sum((w * v * payoff(h, o) for h, w in new_own.items() for o, v in new_other.items() if not set(h) & set(o)), F(0))
            self.assertEqual(t['X'] + continued, direct)

    def test_residual_mass_reduction_and_existing_terminal(self):
        # Fixture: 3/4 of a remaining leaf folds, all other mass retained.
        t, m = transfer({'X': F(1)}, {'X': F(1, 2)}, {'X': F(1, 4)}, {'X': F(3, 4)}, {'X': F(9, 16)}, {'X': F(3, 16)}, F(2))
        self.assertEqual(m['X'], F(13, 16))
        self.assertEqual(t['X'], F(13, 8))
        self.assertEqual(F(1)-m['X'], F(3, 16))

    def test_all_fold_and_zero_reach(self):
        f, r = split({'a': F(1), 'b': F(0)}, {'a': F(1)})
        self.assertEqual(f, {'a': F(1), 'b': F(0)})
        self.assertEqual(r, {'a': F(0), 'b': F(0)})
        with self.assertRaises(ValueError):
            conditional_nonfold((0, 1), (F(1), F(0)))

    def test_conditional_row_exact_law_and_float_rejection(self):
        raw = (F(3, 4), F(1, 16), F(3, 16))
        result = conditional_nonfold((0, 1, 8), raw)
        self.assertEqual(result, (0, F(1, 4), F(3, 4)))
        self.assertEqual(sum(p*v for p, v in zip(raw, (-2, 3, 8))), raw[0]*(-2)+(1-raw[0])*sum(p*v for p, v in zip(result, (-2, 3, 8))))
        for actions, row in (((0,1),(0.5,0.5)), ((0,1),(F(1,4),F(1,4))), ((0,0),(F(1,2),F(1,2))), ((1,8),(F(1,2),F(1,2)))):
            with self.assertRaises(ValueError):
                conditional_nonfold(actions, row)

    def test_missing_rows_negative_and_fabricated_partition_rejected(self):
        for weights, probs in (({'a':1}, {}), ({'a':1}, {'a':F(2)}), ({'a':-1}, {}), ({'a':0}, {'a':F(0)})):
            with self.assertRaises(ValueError):
                split(weights, probs)
        with self.assertRaises(ValueError):
            transfer({'X':F(1)}, {'X':F(0)}, {'X':F(0)}, {'X':F(1)}, {'X':F(1,4)}, {'X':F(1,4)}, F(1))
        with self.assertRaises(ValueError):
            transfer({'X':F(1)}, {'X':F(0)}, {'X':F(3,4)}, {'X':F(1)}, {'X':F(1,4)}, {'X':F(3,4)}, F(1))

    def test_refined_receipt_mass_and_terminal_contribution_binding(self):
        import copy
        meta = dict(provider_rows=2, extracted_leaves=1, original_unresolved_leaves=1,
            rows={'X':dict(resolved_before='1/4',resolved_after='3/4',terminal_before='0',terminal_after='1/2'),'Y':None},formal_pass=False)
        cells={'X':dict(status='RESIDUAL_STATISTICAL_INTERVAL',residual_mass='1/4',terminal_contribution='1/2'),'Y':dict(status='ZERO_ACTUAL_REACH')}
        self.assertTrue(verify_aggregate(meta,cells,1,F))
        for mutate in (lambda x:x.update(provider_rows=4097),lambda x:x.update(extracted_leaves=0),lambda x:x.update(formal_pass=True),lambda x:x['rows']['X'].update(resolved_after='1/2'),lambda x:x['rows']['X'].update(terminal_before='-50'),lambda x:x['rows'].update(Y={})):
            bad=copy.deepcopy(meta);mutate(bad)
            with self.assertRaises(ValueError):verify_aggregate(bad,cells,1,F)
        with self.assertRaises(ValueError):verify_aggregate(meta,cells,2,F)


if __name__ == '__main__':
    unittest.main()
