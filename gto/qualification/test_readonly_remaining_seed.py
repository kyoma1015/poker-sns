"""Check next approved read is limited to the failed seed, never seed 17120102."""
import json,re,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
POLICY='ee82e5d9e541076d09c1fbe1a95898c5b5bc8b98437a9168957a0a6037ee9074'
# Aggregate-only successful receipt: run 48624415361 attempt 2, job 149431534244.
# The historical BR gain upper was 100 BB on each seat, NOT convergence proof.

class RemainingSeed(unittest.TestCase):
    def test_completed_policy_matches_pinned_identity(self):
        plan=json.loads((ROOT/'gto/qualification/acceleration_restore_pins.json').read_text())
        rows={r['seed']:r for r in plan['seeds']}
        self.assertEqual(set(rows),{17120101,17120102})
        self.assertEqual(rows[17120102]['policy_digest'],POLICY)
    def test_failed_seed_only_with_fresh_privacy_and_exact_read_approval(self):
        workflow=(ROOT/'.github/workflows/gto-pr120-approved-readonly.yml').read_text()
        self.assertEqual(re.findall(r'^        seed: (.+)$',workflow,re.M),['[17120101]'])
        self.assertIn('needs: [collect]',workflow)
        self.assertEqual(len(re.findall(r'^  piece-[0-3]-[0-2]:
        self.assertEqual(workflow.count('vars.GTO_PR120_APPROVED_READ_SHA == github.sha'),14)
        self.assertEqual(workflow.count('vars.GTO_PR120_APPROVED_LEARNING_SHA != github.sha'),14)
        self.assertEqual(workflow.count('contents: write'),1)
        self.assertIn('run: python -B -m gto.qualification.approved_readonly_eval ${{ matrix.seed }} all',workflow)
,workflow,re.M)),12)
        self.assertEqual(workflow.count('vars.GTO_PR120_APPROVED_READ_SHA == github.sha'),5)
        self.assertEqual(workflow.count('vars.GTO_PR120_APPROVED_LEARNING_SHA != github.sha'),5)
        self.assertEqual(workflow.count('contents: write'),1)
        self.assertIn('run: python -B -m gto.qualification.approved_readonly_eval ${{ matrix.seed }} all',workflow)
