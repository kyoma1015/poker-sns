"""Synthetic local Git histories; no network, solver, or release mutation."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from dataclasses import replace
from gto.release import verify_ui_transition as v
from gto.release.test_candidate_bundle import CandidateBundleTests


class TransitionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.git('init', '-q')
        self.git('config', 'user.email', 'synthetic@example.invalid')
        self.git('config', 'user.name', 'synthetic')
        self.workflows = sorted(v.MIGRATION_FILES - {'gto/release/verify_ui_transition.py', 'tests/test_ui_transition.py'})
        self.ui = 'src/GtoPreflop.tsx'
        self.catalog = 'src/gto/rangeCatalog.ts'
        self.dep = 'package-lock.json'
        self.numerical = 'gto/abstract/model.py'
        for path, content in ((self.ui, 'matched UI'), (self.catalog, 'matched catalog'), (self.dep, 'locked dependencies'), (self.numerical, 'historical numbers')):
            self.write(path, content)
        self.matched_sources = {name: self.sha(name) for name in (self.ui, self.catalog, self.numerical)}
        matched_head = self.commit()
        self.write(self.ui, 'release UI'); self.write(self.catalog, 'release catalog')
        for name in self.workflows:
            self.write(name, 'historical workflow ' + name)
        self.write('gto/release/verify_evidence.py', 'old verifier')
        self.release_sources = {name: self.sha(name) for name in [self.ui, self.catalog, self.numerical, 'gto/release/verify_evidence.py', *self.workflows]}
        self.write(v.RELEASE + '/result.json', 'release numbers')
        self.write(v.MATCHED + '/result.json', 'matched numbers')
        self.write(v.RELEASE + '/manifest.json', json.dumps(dict(source_sha256=self.release_sources, evidence_sha256={'result.json':self.sha(v.RELEASE+'/result.json')}, formal_acceptance_before_after=[0,0], ordinary_catalog_added=0)))
        self.write(v.MATCHED + '/manifest.json', json.dumps(dict(source_sha256=self.matched_sources, evidence_sha256={'result.json':self.sha(v.MATCHED+'/result.json')})))
        release_head = self.commit()
        self.write(self.ui, 'new tested UI'); self.write('src/gto/releaseDisplay.ts', 'new tested projection')
        tested_head = self.commit()
        ui_pins = {name: self.sha(name) for name in (self.ui, self.catalog, 'src/gto/releaseDisplay.ts')}
        for name in v.MIGRATION_FILES:
            self.write(name, 'migration ' + name)
        self.commit()
        self.spec = v.Transition(tested_head, release_head, matched_head, self.blob(v.RELEASE+'/manifest.json'), self.blob(v.MATCHED+'/manifest.json'), ui_pins, {name:self.sha(name) for name in self.workflows})

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root)

    def write(self, name, content):
        p = self.root/name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content)

    def commit(self):
        self.git('add','-A'); self.git('commit','-qm','fixture'); return self.git('rev-parse','HEAD').decode().strip()

    def sha(self, name):
        return v._sha((self.root/name).read_bytes())

    def blob(self, name):
        return v._blob((self.root/name).read_bytes())

    def verify(self, spec=None):
        return v.verify_transition(self.root, self.spec if spec is None else spec)

    def test_exact_migration_and_no_promotion(self):
        r=self.verify(); self.assertTrue(r['historical_evidence_preserved']); self.assertTrue(r['reviewed_ui_source_match'])
        self.assertFalse(r['formal_pass']); self.assertFalse(r['ordinary_registry_admission']); self.assertEqual(set(r['migration_paths']),v.MIGRATION_FILES)

    def test_modified_ui_is_refused_even_when_local_pin_is_recomputed(self):
        self.write(self.ui, 'untested UI')
        with self.assertRaises(ValueError): self.verify(replace(self.spec, ui_sha256=dict(self.spec.ui_sha256, **{self.ui:self.sha(self.ui)})))

    def test_dependency_changes_are_refused(self):
        self.write(self.dep, 'changed lockfile'); self.commit()
        with self.assertRaisesRegex(ValueError,'unexpected change'): self.verify()

    def test_numerical_evidence_and_source_changes_refused(self):
        for name in (v.RELEASE+'/result.json',v.MATCHED+'/result.json',self.numerical):
            with self.subTest(name=name):
                original=(self.root/name).read_bytes(); self.write(name,'tampered')
                with self.assertRaises(ValueError): self.verify()
                (self.root/name).write_bytes(original)

    def test_manifest_changes_even_with_recomputed_hash_refused(self):
        path=v.RELEASE+'/manifest.json'; self.write(path,'{}')
        with self.assertRaises(ValueError): self.verify(replace(self.spec,release_manifest_blob=self.blob(path)))

    def test_migration_workflow_content_is_pinned(self):
        self.write(self.workflows[0], 'bypassed workflow')
        with self.assertRaisesRegex(ValueError,'migration workflow changed'):self.verify()

    def test_wrong_old_origin_is_refused(self):
        with self.assertRaisesRegex(ValueError,'historical release source origin differs'):
            self.verify(replace(self.spec,historical_release_head=self.spec.tested_head))
        with self.assertRaisesRegex(ValueError,'historical matched source origin differs'):
            self.verify(replace(self.spec,historical_matched_head=self.spec.historical_release_head))

    def test_untracked_files_are_refused(self):
        self.write('src/untested.ts','new')
        with self.assertRaisesRegex(ValueError,'untracked'):self.verify()

    def test_missing_migration_file_is_refused(self):
        (self.root/'tests/test_ui_transition.py').unlink()
        with self.assertRaises(ValueError):self.verify()

    def test_symlink_migration_file_is_refused(self):
        p=self.root/'tests/test_ui_transition.py';p.unlink();p.symlink_to(self.root/self.ui)
        with self.assertRaises(ValueError):self.verify()

    def test_historical_blob_pin_is_required(self):
        with self.assertRaisesRegex(ValueError,'immutable historical manifest changed'):self.verify(replace(self.spec,matched_manifest_blob='0'*40))

    def test_old_verifier_cannot_be_modified(self):
        self.write('gto/release/verify_evidence.py','weakened')
        with self.assertRaisesRegex(ValueError,'unexpected change'):self.verify()

class CoreBundleTests(unittest.TestCase):
    setUp=TransitionTests.setUp
    git=TransitionTests.git
    write=TransitionTests.write
    commit=TransitionTests.commit
    sha=TransitionTests.sha
    blob=TransitionTests.blob
    verify=TransitionTests.verify
    # Share fixture helpers, not existing test methods.
    def prepare_core(self):
        # Add the exact allowed paths to the tested fixture, then recreate the
        # four-file migration as a descendant. No real policy or data used.
        migration = {p:(self.root/p).read_bytes() for p in v.MIGRATION_FILES}
        self.git('checkout','-q',self.spec.tested_head)
        for name in v.CORE_FILES:self.write(name, 'core before '+name)
        base = self.commit()
        pins = {name:(self.sha(name),v._sha(('core after '+name).encode())) for name in v.CORE_FILES}
        for name,data in migration.items():
            self.write(name,data.decode())
        self.commit()
        self.spec=replace(self.spec,tested_head=base,solver_sha256=pins)
        return pins

    def apply_core(self, paths=None):
        for name in (v.CORE_FILES if paths is None else paths):self.write(name,'core after '+name)

    def test_exact_core_combined_with_ui(self):
        self.prepare_core();self.apply_core();self.commit()
        r=self.verify();self.assertEqual(set(r['solver_candidate_paths']),v.CORE_FILES)
        self.assertTrue(r['solver_candidate_bytes_match']);self.assertFalse(r['solver_quality_verified']);self.assertFalse(r['formal_pass'])

    def test_ui_only_still_works(self):
        self.prepare_core();r=self.verify();self.assertEqual(r['solver_candidate_paths'],[]);self.assertFalse(r['solver_candidate_bytes_match'])

    def test_partial_bundle_rejected(self):
        self.prepare_core();self.apply_core(sorted(v.CORE_FILES)[:-1])
        with self.assertRaisesRegex(ValueError,'unexpected change'):self.verify()

    def test_wrong_core_bytes_rejected(self):
        self.prepare_core();self.apply_core();self.write(sorted(v.CORE_FILES)[0],'altered')
        with self.assertRaisesRegex(ValueError,'core candidate differs'):self.verify()

    def test_wrong_preimage_rejected(self):
        pins=self.prepare_core();self.apply_core();name=sorted(pins)[0];pins[name]=('0'*64,pins[name][1])
        with self.assertRaisesRegex(ValueError,'core preimage differs'):self.verify(replace(self.spec,solver_sha256=pins))

    def test_core_plus_extra_numerical_path_rejected(self):
        self.prepare_core();self.apply_core();self.write(self.numerical,'changed')
        with self.assertRaisesRegex(ValueError,'unexpected change'):self.verify()

    def test_core_plus_lockfile_rejected(self):
        self.prepare_core();self.apply_core();self.write(self.dep,'changed')
        with self.assertRaisesRegex(ValueError,'unexpected change'):self.verify()

    def test_core_plus_br_rejected(self):
        self.prepare_core();self.apply_core();self.write('gto/qualification/independent_br/new.py','new');self.commit()
        with self.assertRaisesRegex(ValueError,'unexpected change'):self.verify()

    def test_core_incomplete_pin_set_rejected(self):
        pins=self.prepare_core();pins.pop(sorted(pins)[0]);self.apply_core()
        with self.assertRaisesRegex(ValueError,'incomplete reviewed core pin set'):self.verify(replace(self.spec,solver_sha256=pins))

    def test_core_mode_change_rejected(self):
        self.prepare_core();self.apply_core();name=sorted(v.CORE_FILES)[0];(self.root/name).chmod(0o755);self.git('add',name)
        with self.assertRaisesRegex(ValueError,'core file mode differs'):self.verify()

    def test_core_unstaged_mode_change_rejected(self):
        self.prepare_core();self.apply_core();name=sorted(v.CORE_FILES)[0];(self.root/name).chmod(0o755)
        with self.assertRaisesRegex(ValueError,'core working-tree mode differs'):self.verify()

if __name__=='__main__':unittest.main()
