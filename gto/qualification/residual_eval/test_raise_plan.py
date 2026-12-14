"""Fixed raise plan and frontier contract regressions (no asset IO)."""
import unittest
from gto.qualification.residual_eval import raise_plan as p

class RaisePlanTest(unittest.TestCase):
    def test_raise_contexts_and_family(self):
        digests={1:'a'*64,2:'b'*64}
        rows=p.units(1,digests)
        self.assertEqual([(x['prefix'],x['action']) for x in rows],[([],8),([8],23),([8,23],38)])
        self.assertEqual(sum(len(x['labels']) for seed in digests for x in p.units(seed,digests)),p.FAMILY_CELLS)
        with self.assertRaises(ValueError):p.units(True,digests)

    def test_frontier_limits(self):
        rows=p.units(1,{1:'a'*64})
        for u,pre,own in zip(rows,(0,1326,1326),(0,0,26)):
            result=dict(response_rows=own,expanded_public_nodes=1,unresolved_leaves=2)
            sharing=dict(preparation_policy_rows=pre)
            p.check_frontier(u,result,sharing)
            for key,value in (('response_rows',12001),('expanded_public_nodes',9),('unresolved_leaves',130)):
                with self.assertRaises(ValueError):p.check_frontier(u,dict(result,**{key:value}),sharing)
            with self.assertRaises(ValueError):p.check_frontier(u,result,dict(preparation_policy_rows=pre+1))

if __name__=='__main__':unittest.main()
