import unittest
import numpy as np
from gto.qualification import compact_memory as m

class CompactMemory(unittest.TestCase):
    def test_aliases_inventory_and_allocator_release_preserve_arrays(self):
        a=np.arange(10000,dtype=float);view=a[:];before=a.tobytes()
        report=m.inventory({'first':a,'alias':a,'view':view,'keys':['same','same']})
        self.assertFalse(report['truncated']);self.assertEqual(report['counts']['ndarray'],2)
        result=m.trim();self.assertGreater(result['rss_after'],0);self.assertEqual(before,a.tobytes())
        self.assertTrue(m.inventory([list(range(100))],max_objects=2)['truncated'])
