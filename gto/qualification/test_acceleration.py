import json,unittest
from pathlib import Path
from gto.qualification.acceleration import settings,next_archive_estimate
class Acceleration(unittest.TestCase):
 def test_latest_pins_extend_actual_chains_without_changing_parents(self):
  root=Path(__file__).parent;old=json.loads((root/'capacity_restore_pins.json').read_text());new=json.loads((root/'acceleration_restore_pins.json').read_text())
  for a,b,n in zip(old['seeds'],new['seeds'],(845385356,845323782)):
   self.assertEqual(a['numeric_restore_order'],b['numeric_restore_order'][:-1]);self.assertEqual(b['numeric_restore_order'][-1]['id'],n);self.assertTrue(b['selected_numeric_report']);self.assertEqual(b['actual_XOR_depth'],len(b['numeric_restore_order'])-1)
 def test_planning_is_bounded_not_an_authority_to_exceed_storage(self):
  self.assertEqual(settings('acceleration')['targets'],[300,900,1800,3600]);self.assertNotEqual(settings('capacity')['namespace'],settings('acceleration')['namespace'])
  self.assertGreater(next_archive_estimate(100,100),100)
  self.assertGreater(next_archive_estimate(200,100),next_archive_estimate(100,100))
  with self.assertRaises(ValueError):next_archive_estimate(0,100)
  with self.assertRaises(ValueError):settings('reuse-final-data')
 def test_saved_selected_values_restore_after_optimizer_release(self):
  import tempfile,random
  import numpy as np
  from gto.qualification import stream_sampling as ss,public_chance_solver as pcs,active_chance as ac,stream_numeric as sn
  from gto.qualification.snapshot_learning import delta_archive,restore_selected_stage
  from gto.qualification.policy import sha
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);lib=ac.build(str(root/'lib'));nodes=[dict(actor=0,children=[1,2],round=0),dict(actor=-1,children=[],round=0,c0=-.5),dict(actor=-1,children=[],round=3,c0=-3,c1=6)]
   blocks=[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,0,0))];parent=ss.Game(lib,nodes,blocks);q=ss.Game(lib,nodes,blocks);q.step()
   ident=dict(frozen_fallback_asset=123,sources={str(Path(sn.__file__)):sha(Path(sn.__file__))},binary_sha256=sha(Path(lib._name)))
   for seed in (17120101,17120102):
    rng=random.Random(seed);archive=root/f'{seed}.tar'
    with archive.open('xb') as out:delta_archive(q,parent,out,ident,rng,10000000)
    expected={f:sn.array_sha(getattr(q,f)) for f in sn.FIELDS}
    saved=restore_selected_stage(archive,root/f'decoded{seed}',parent,rng.getstate())
    self.assertEqual(expected,{f:sn.array_sha(getattr(saved,f)) for f in sn.FIELDS});self.assertTrue(np.all(parent.R==0))
    q.step();saved.step()
    for f in sn.FIELDS:np.testing.assert_array_equal(getattr(q,f),getattr(saved,f))
