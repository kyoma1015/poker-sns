import unittest
from dataclasses import replace
from gto.qualification.profile_resources import (ImmutableInput, action_ev_work, bounded_stage,
                               proposed_grid, residual_sample_budget, reusable_result, finite_campaign_envelope)


class ProfileResourceTests(unittest.TestCase):
    def test_grid_is_explicit_unapproved(self):
        grid = proposed_grid([f'proposed-stack-{n}' for n in range(20)], ['A1', 'A7'])
        self.assertEqual(grid['equal_stack_scenarios'], 320)
        self.assertEqual(grid['seat_position_queries'],1760)
        self.assertEqual(grid['status'], 'PROPOSED_NOT_APPROVED')
        self.assertIn('continuous', grid['unequal_stack_total'])
        with self.assertRaises(ValueError):
            proposed_grid(['x', 'x'], ['A1'])

    def test_identity_changes_prevent_reuse(self):
        identity = ImmutableInput(*(['a'*64]*5))
        self.assertTrue(reusable_result(identity, identity))
        for field in identity.__dataclass_fields__:
            self.assertFalse(reusable_result(identity, replace(identity, **{field: 'b'*64})))
        with self.assertRaises(ValueError):
            ImmutableInput(*(['short']*5))

    def test_action_factor_and_analytic_terms(self):
        work = action_ev_work(3, 1000, 7)
        self.assertEqual(work['shared_deal_action_evaluations'], 3000)
        self.assertEqual(work['analytic_term_evaluations'], 21)
        with self.assertRaises(ValueError):
            action_ev_work(True, 100)

    def test_precision_quadratic_mass_and_multiple_comparisons(self):
        full = residual_sample_budget(1, 4, .01, .05)['samples']
        residual = residual_sample_budget(.1, 4, .01, .05)['samples']
        self.assertLessEqual(abs(full/100-residual), 1)
        self.assertGreater(residual_sample_budget(.1, 4, .01, .05, 10)['samples'], residual)
        self.assertEqual(residual_sample_budget(0, 4, .01, .05)['samples'], 0)
        for args in [(1.1, 4, .01, .05), (.1, float('nan'), .01, .05), (.1, 4, .01, 1)]:
            with self.assertRaises(ValueError):
                residual_sample_budget(*args)

    def test_caps_do_not_turn_rss_into_storage(self):
        args = dict(requested_units=1000, measured_units=100, measured_cpu_seconds=10,
                    cpu_limit_seconds=30, row_limit=500, measured_rows=200,
                    peak_rss_bytes=200000000)
        result = bounded_stage(**args)
        self.assertEqual(result['planned_unit_cap'], 250)
        self.assertEqual(result['projected_payload_bytes'], 'UNKNOWN')
        self.assertEqual(result['projected_peak_rss_bytes'], 'UNKNOWN')
        result = bounded_stage(**args, measured_payload_bytes=10000, storage_limit_bytes=12000)
        self.assertEqual(result['planned_unit_cap'], 120)
        self.assertEqual(result['projected_payload_bytes'], 12000)

    def test_campaign_allocations_do_not_assert_quality(self):
        result = finite_campaign_envelope(320, 2, {'pilot': 30, 'evaluation': 60},
                                          cpu_parallelism=4)
        self.assertEqual(result['runs'], 640)
        self.assertEqual(result['total_cpu_allocation_seconds'], 57600)
        self.assertEqual(result['ideal_full_utilization_wall_seconds'], 14400)
        self.assertEqual(result['payload_storage_bytes'], 'UNKNOWN')
        self.assertEqual(result['stage_quality_sufficiency'], 'UNKNOWN')
        result = finite_campaign_envelope(3, 2, {'pilot': 30},
                                          per_run_payload_bytes=1000, retained_copies=2)
        self.assertEqual(result['payload_storage_bytes'], 12000)

    def test_invalid_caps_rejected(self):
        with self.assertRaises(ValueError):
            bounded_stage(requested_units=1, measured_units=0, measured_cpu_seconds=1,
                          cpu_limit_seconds=1, row_limit=1, measured_rows=1)


if __name__ == '__main__':
    unittest.main()
