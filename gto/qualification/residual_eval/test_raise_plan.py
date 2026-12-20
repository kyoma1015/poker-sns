"""Fixed raise plan and frontier contract regressions (no asset IO)."""
import unittest
from gto.qualification.residual_eval import raise_plan as p

class RaisePlanTest(unittest.TestCase):
    def test_live_frontier_plan_reuses_slots_with_fixed_wall_rows_and_family(self):
        e=p.estimator_plan
        before=p.budget_manifest(e.PAIR_STREET);after=p.budget_manifest(e.PAIR_REUSE)
        for ctx in before:
            for k in ('max_edges','max_seconds','max_response_rows'):
                self.assertEqual(after[ctx][k],before[ctx][k])
            self.assertEqual(after[ctx]['priority'],p.LIVE_FRONTIER)
            self.assertEqual(after[ctx]['max_nodes'],48 if ctx=='vs_3bet10p5' else 24)
        self.assertEqual(e.look_manifest(e.PAIR_REUSE),e.look_manifest(e.PAIR_STREET))
        self.assertEqual(e.path_cap(e.PAIR_REUSE),8192)
        self.assertEqual(e.looks_for(e.PAIR_REUSE),e.DEEP_LOOKS)
        for u in p.units(1,{1:'a'*64}):
            budget=p.budget_for(e.PAIR_REUSE,u)
            sharing=dict(preparation_policy_rows=0 if u['context']=='rfi' else 1326)
            result=dict(response_rows=budget['max_response_rows'],expanded_public_nodes=budget['max_nodes'],unresolved_leaves=129)
            p.check_frontier(u,result,sharing,plan_name=e.PAIR_REUSE)
            with self.assertRaises(ValueError):p.check_frontier(u,dict(result,unresolved_leaves=130),sharing,plan_name=e.PAIR_REUSE)

    def test_street_plan_expands_exact_frontier_without_increasing_wall_or_edges(self):
        e=p.estimator_plan
        previous=p.budget_manifest(e.PAIR_POPULATION);new=p.budget_manifest(e.PAIR_STREET)
        for ctx in previous:
            self.assertEqual(new[ctx]['max_seconds'],previous[ctx]['max_seconds'])
            self.assertEqual(new[ctx]['max_edges'],previous[ctx]['max_edges'])
            self.assertGreater(new[ctx]['max_nodes'],previous[ctx]['max_nodes'])
            self.assertGreater(new[ctx]['max_response_rows'],previous[ctx]['max_response_rows'])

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

    def test_recovery_preserves_existing_frontier_and_runout_budget(self):
        e=p.estimator_plan
        self.assertEqual(p.budget_manifest(e.RECOVERY),p.budget_manifest(e.DEEP_4BET))
        for u in p.units(1,{1:'a'*64}):
            self.assertEqual(p.budget_for(e.RECOVERY,u),p.budget_for(e.DEEP_4BET,u))

    def test_deep_4bet_only_budget_and_receipt_limits(self):
        e=p.estimator_plan
        units=p.units(1,{1:'a'*64})
        manifest=p.budget_manifest(e.DEEP_4BET)
        for u,pre in zip(units,(0,1326,1326)):
            ctx=u['context']
            self.assertEqual(p.budget_for(e.RUNOUT_DEEP,u),p.BUDGET)
            budget=p.budget_for(e.DEEP_4BET,u)
            self.assertEqual(budget,manifest[ctx])
            expected=p.DEEP_4BET_BUDGET if ctx=='vs_3bet10p5' else p.BUDGET
            self.assertEqual(budget,expected)
            result=dict(response_rows=budget['max_response_rows'],expanded_public_nodes=budget['max_nodes'],unresolved_leaves=129)
            sharing=dict(preparation_policy_rows=pre)
            p.check_frontier(u,result,sharing,plan_name=e.DEEP_4BET)
            for key in ('response_rows','expanded_public_nodes','unresolved_leaves'):
                with self.assertRaises(ValueError):
                    p.check_frontier(u,dict(result,**{key:result[key]+1}),sharing,plan_name=e.DEEP_4BET)
            if ctx=='vs_3bet10p5':
                with self.assertRaises(ValueError):p.check_frontier(u,result,sharing,plan_name=e.RUNOUT_DEEP)
            budget['max_nodes']=1
            self.assertEqual(p.budget_for(e.DEEP_4BET,u),expected)
        with self.assertRaises(ValueError):p.budget_for(e.DEEP_4BET,dict(units[-1],action=1))
        with self.assertRaises(ValueError):p.budget_for('invalid',units[-1])
        with self.assertRaises(ValueError):p.budget_manifest(e.RUNOUT_DEEP)

if __name__=='__main__':unittest.main()
