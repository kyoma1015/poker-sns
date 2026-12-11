"""Independent rational receipt checks; no native build, policy or cell rerun."""
import copy
import json
import unittest
from fractions import Fraction as F
from gto.qualification.nonterminal_cell_contract import aggregate_cells


def defined(**changes):
    row = dict(status='UNRESOLVED_CONTINUATION', reach_mass='7/9',
               resolved_mass='2/7', residual_mass='5/7', mass_partition_verified=True,
               interval=['-4/9', '13/7'], EV=None)
    row.update(changes)
    return row


def zero(**changes):
    row = dict(status='ZERO_ACTUAL_REACH', reach_mass='0',
               resolved_mass=None, residual_mass=None, mass_partition_verified=None,
               interval=None, EV=None)
    row.update(changes)
    return row


class CellContract(unittest.TestCase):
    def check_rejected(self, row):
        with self.assertRaises(ValueError):
            aggregate_cells({'AA': row})

    def test_independent_fraction_width_canonical_public_only_and_idempotent(self):
        row = defined(parts=[{'private': 'must not be exported'}], provider_row=[1, 2])
        before = copy.deepcopy(row)
        result = aggregate_cells({'AA': row})
        self.assertEqual(result['AA']['interval_width'], '145/63')
        self.assertEqual(F(result['AA']['interval_width']), F(13, 7) - F(-4, 9))
        self.assertEqual(row, before)
        self.assertEqual(set(result['AA']), {'status', 'interval', 'reach_mass', 'resolved_mass',
                                            'residual_mass', 'mass_partition_verified', 'interval_width', 'EV'})
        self.assertEqual(aggregate_cells(result), result)
        self.assertNotIn('private', json.dumps(result))

    def test_existing_mass_contract_strict_sum_nonnegative_and_proof(self):
        for changes in ({'resolved_mass': '-1/7', 'residual_mass': '8/7'},
                        {'resolved_mass': '8/7', 'residual_mass': '-1/7'},
                        {'resolved_mass': '2/7', 'residual_mass': '4/7'},
                        {'resolved_mass': None}, {'residual_mass': None},
                        {'mass_partition_verified': None}, {'mass_partition_verified': 1},
                        {'reach_mass': '-1'}, {'status': 'ZERO_ACTUAL_REACH'}):
            with self.subTest(changes=changes):
                self.check_rejected(defined(**changes))
        # No floating tolerance: the exact decimal rationals differ from one.
        self.check_rejected(defined(resolved_mass='1/2', residual_mass='500000000000000001/1000000000000000000'))

    def test_interval_endpoint_order_shape_finiteness_and_reported_width(self):
        for interval in (['1', '-1'], ['1'], ['0', '1', '2'], '01', None,
                         ['NaN', '1'], ['-Infinity', '1'], [0, float('inf')], [True, 1]):
            with self.subTest(interval=interval):
                self.check_rejected(defined(interval=interval))
        self.check_rejected(defined(interval_width='0'))
        self.check_rejected(defined(interval_width=None))
        self.assertEqual(aggregate_cells({'AA': defined(interval_width='145/63')})['AA']['interval_width'], '145/63')

    def test_native_terminal_exact_point_and_mass_consistency(self):
        valid = defined(status='EXACT_TERMINAL_SUM', resolved_mass='1', residual_mass='0',
                        interval=['-1/2', '-1/2'], EV='-1/2', exact_without_continuation=True)
        self.assertEqual(aggregate_cells({'AA': valid})['AA']['EV'], '-1/2')
        for changes in ({'EV': None}, {'EV': '-3/5'}, {'EV': '0'},
                        {'interval': ['-1', '0']},
                        {'resolved_mass': '2/7', 'residual_mass': '5/7'},
                        {'exact_without_continuation': False}):
            with self.subTest(changes=changes):
                self.check_rejected(dict(valid, **changes))

    def test_caller_evidence_point_checked_without_native_ev_promotion(self):
        valid = defined(status='CALLER_CONTINUATION_INTERVAL', interval=['1/3', '1/3'],
                        conditional_point_if_caller_evidence='1/3', exact_without_continuation=False)
        result = aggregate_cells({'AA': valid})['AA']
        self.assertIsNone(result['EV'])
        self.assertEqual(result['interval'], ['1/3', '1/3'])
        for changes in ({'conditional_point_if_caller_evidence': '1/2'},
                        {'interval': ['0', '1']}, {'EV': '1/3'},
                        {'status': 'UNRESOLVED_CONTINUATION'},
                        {'exact_without_continuation': True}):
            with self.subTest(changes=changes):
                self.check_rejected(dict(valid, **changes))
        self.check_rejected(defined(EV='100'))

    def test_zero_mass_both_targets_are_undefined_and_null(self):
        for status in ('ZERO_ACTUAL_REACH', 'ZERO_COUNTERFACTUAL_MASS'):
            result = aggregate_cells({'AA': zero(status=status)})['AA']
            self.assertEqual(result['reach_mass'], '0')
            self.assertTrue(all(result[k] is None for k in ('interval', 'EV', 'interval_width',
                                                           'resolved_mass', 'residual_mass', 'mass_partition_verified')))
        for changes in ({'interval': ['0', '0']}, {'EV': '0'}, {'interval_width': '0'},
                        {'conditional_point_if_caller_evidence': '0'}, {'resolved_mass': '0'},
                        {'residual_mass': '1'}, {'mass_partition_verified': False},
                        {'exact_without_continuation': False}, {'status': 'UNRESOLVED_CONTINUATION'}):
            with self.subTest(changes=changes):
                self.check_rejected(zero(**changes))

    def test_unit_timeout_and_resource_states_are_never_cell_statuses(self):
        for status in ('HARD_TIMEOUT', 'RESOURCE_STOP_BEFORE_NORMALIZATION', 'MEMORY_RESERVE_STOP',
                       'UNIT_FAILED', 'INTEGRITY_FAILURE', 'COMPLETED', 'UNKNOWN'):
            with self.subTest(status=status):
                self.check_rejected(defined(status=status))
                self.check_rejected(zero(status=status))
        # A unit stop can have no rows; it is not a fictitious zero-EV cell.
        self.assertEqual(aggregate_cells({}), {})

    def test_fraction_inputs_and_no_epsilon_repair(self):
        row = defined(interval=[F(-4, 9), F(13, 7)], reach_mass=F(7, 9),
                      resolved_mass=F(2, 7), residual_mass=F(5, 7))
        self.assertEqual(aggregate_cells({'AA': row})['AA']['interval'], ['-4/9', '13/7'])
        self.check_rejected(defined(interval=['1/3', '333333333333333333/1000000000000000000']))


if __name__ == '__main__':
    unittest.main()
