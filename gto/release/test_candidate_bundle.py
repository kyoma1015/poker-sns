"""New full-bundle identity checks on an isolated local Git repository."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from gto.release import candidate_bundle as b


class CandidateBundleTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.git('init','-q')
        self.git('config','user.email','fixture@example.invalid')
        self.git('config','user.name','fixture')
        self.write('old.py','before')
        self.git('add','-A')
        self.git('commit','-qm','base')
        self.base=self.git('rev-parse','HEAD').decode().strip()
        self.write('old.py','after')
        self.write('new.py','new')
        self.write('migration.py','migration')
        self.git('add','-A')
        self.pins={p:b.blob((self.root/p).read_bytes()) for p in ('old.py','new.py')}
        self.migration={'migration.py'}

    def git(self,*args):return subprocess.check_output(['git',*args],cwd=self.root)
    def write(self,path,content):(self.root/path).write_text(content)
    def verify(self,pins=None):
        changed=set(self.git('diff','--name-only',self.base,'--').decode().splitlines())
        b.verify(self.root,self.base,changed,self.migration,self.pins if pins is None else pins)

    def test_exact_added_and_modified(self):self.verify()

    def test_unreviewed_path_rejected(self):
        self.write('extra.py','extra')
        self.git('add','extra.py')
        with self.assertRaisesRegex(ValueError,'unexpected change'):self.verify()

    def test_changed_bytes_rejected(self):
        self.write('new.py','wrong')
        with self.assertRaisesRegex(ValueError,'blob differs'):self.verify()

    def test_staged_bytes_rejected(self):
        self.write('old.py','wrong')
        self.git('add','old.py')
        self.write('old.py','after')
        with self.assertRaisesRegex(ValueError,'staged blob differs'):self.verify()

    def test_mode_change_rejected(self):
        (self.root/'new.py').chmod(0o755)
        with self.assertRaisesRegex(ValueError,'working-tree mode differs'):self.verify()

    def test_incomplete_pins_rejected(self):
        with self.assertRaisesRegex(ValueError,'unexpected change'):self.verify({'old.py':self.pins['old.py']})

if __name__=='__main__':unittest.main()
