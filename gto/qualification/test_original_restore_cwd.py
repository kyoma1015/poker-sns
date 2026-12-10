"""Regression for actual pinned archive relative source check, no real assets."""
import contextlib,hashlib,inspect,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gto.qualification import frozen_original_eval as f,standalone_numeric as numeric

class ArchiveWorkingDirectory(unittest.TestCase):
    def test_numeric_relative_source_hash_and_failure_cleanup(self):
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'restore';root.mkdir();(root/'sources').mkdir();(root/'numeric').mkdir()
            source=root/'sources/frozen_release_controller.py';source.write_bytes(b'fixture only')
            lib=root/'fixture.so';lib.write_bytes(b'not executable')
            sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            meta=dict(schema=numeric.SCHEMA,parent_required=False,sources={'sources/frozen_release_controller.py':sha(source)},
                      binary_sha256=sha(lib),records=[dict(field=k) for k in numeric.stream.FIELDS])
            identity=root/'numeric/identity.json.zst'
            identity.write_bytes(subprocess.check_output(['zstd','-q','-c'],input=json.dumps(meta).encode()))
            (root/'numeric/receipt.json').write_text(json.dumps(dict(schema=numeric.SCHEMA,identity_sha256=sha(identity))))
            from types import SimpleNamespace
            before=Path.cwd()
            with self.assertRaises(FileNotFoundError):numeric.metadata(root/'numeric',SimpleNamespace(_name=str(lib)))
            with self.assertRaisesRegex(ValueError,'source SHA'):
                with contextlib.ExitStack() as cleanup:
                    cleanup.enter_context(contextlib.chdir(root.resolve()))
                    self.assertEqual(numeric.metadata(root/'numeric',SimpleNamespace(_name=str(lib))),meta)
                    source.write_bytes(b'tampered')
                    numeric.metadata(root/'numeric',SimpleNamespace(_name=str(lib)))
            self.assertEqual(Path.cwd(),before)
    def test_actual_evaluator_uses_verified_root_before_restore(self):
        code=inspect.getsource(f.restore_and_evaluate)
        self.assertLess(code.index('manifest=bundle.extract'),code.index('cleanup.enter_context(contextlib.chdir(root.resolve()))'))
        self.assertLess(code.index('cleanup.enter_context(contextlib.chdir(root.resolve()))'),code.index('loader.restore()'))
        self.assertIn('contextlib.ExitStack() as cleanup',code)
        self.assertIn("before!=previous['selected_array_SHA']",code)
        self.assertIn("policy.policy_digest!=selected['policy_digest']",code)
