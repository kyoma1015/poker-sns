import gzip,json,tempfile,unittest
from pathlib import Path
from gto.qualification import br_adaptive_final as final
from gto.qualification.policy import sha
class Resume(unittest.TestCase):
 def test_rejects_changed_source_or_sample_count_without_overwrite(self):
  old=final.ROOT
  try:
   with tempfile.TemporaryDirectory() as d:
    final.ROOT=Path(d);p=final.ROOT/'1/independent-final';p.mkdir(parents=True)
    for source,n in [('bad',4),(sha(Path(final.__file__)),8)]:
     raw=json.dumps(dict(source_sha=source,n=n));(p/'freeze.json').write_text(raw)
     with self.assertRaises(ValueError):final.run(1,4,True)
     self.assertEqual((p/'freeze.json').read_text(),raw)
  finally:final.ROOT=old
 def test_completed_phases_resume_without_native_replay_and_keep_unknown(self):
  old=final.ROOT
  try:
   with tempfile.TemporaryDirectory() as d:
    final.ROOT=Path(d);p=final.ROOT/'1/independent-final';(p/'phases').mkdir(parents=True);source=sha(Path(final.__file__));(p/'freeze.json').write_text(json.dumps(dict(source_sha=source,n=4)))
    for mode in ('previous','control','reset','refined','support','warm'):
     report=dict(mode=mode,digest='fixture-'+mode);data=dict(n=4,source_sha=source,report=report,values=[[0.]*4 for _ in range(10)],finite=dict(full_native_BR_upper=None))
     (p/'phases'/(mode+'.json.gz')).write_bytes(gzip.compress(json.dumps(data).encode()));(p/'phases'/(mode+'.complete.json')).write_text(json.dumps(dict(source_sha=source,digest=report['digest'],n=4)))
    final.run(1,4,True);result=json.loads((p/'result.json').read_text());self.assertEqual(len(result['reports']),6);self.assertIsNone(result['full_native_BR_upper']);self.assertEqual(result['formal_pass'],0);self.assertEqual(result['paired'][0]['EV']['mean'],0)
  finally:final.ROOT=old
