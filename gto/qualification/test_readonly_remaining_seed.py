"""Historical completed receipts and current fixed-plan exclusion checks."""
import json,re,unittest
from pathlib import Path
from gto.qualification import fixed_eval_plan as plan

ROOT=Path(__file__).resolve().parents[2]

class RemainingSeed(unittest.TestCase):
    def test_completed_policy_matches_pinned_identity(self):
        pins=json.loads((ROOT/'gto/qualification/acceleration_restore_pins.json').read_text())
        self.assertEqual({r['seed']:r['policy_digest'] for r in pins['seeds']},plan.DIGESTS)
    def test_failed_seed_only_with_fresh_privacy_and_exact_read_approval(self):
        # Both initial evaluations completed; neither historical task may run
        # again. The new fixed units exclude their successful jam/fold cells.
        workflow=(ROOT/'.github/workflows/gto-pr120-approved-readonly.yml').read_text()
        self.assertEqual(len(re.findall(r'^  piece-[0-3]-[0-2]:$',workflow,re.M)),12)
        self.assertIn('needs: [collect]',workflow)
        self.assertEqual(workflow.count('vars.GTO_PR120_APPROVED_READ_SHA == github.sha'),14)
        self.assertEqual(workflow.count('vars.GTO_PR120_APPROVED_LEARNING_SHA != github.sha'),14)
        self.assertEqual(workflow.count('contents: write'),1)
        self.assertNotIn('approved_readonly_eval '+chr(36)+'{{ matrix.seed }} all',workflow)
        for s in plan.SEEDS:
            for task in plan.tasks():
                row=plan.unit(s,task)
                self.assertFalse(set(row.get('jam_labels',()))&set(plan.DONE))
                self.assertFalse(set(row.get('fold_labels',()))&set(plan.DONE))
