import json,os,sys,time,unittest
from fractions import Fraction as F
from gto.qualification import frozen_all_action_ev as e, archived_action_projection as p

class ExactPosterior(unittest.TestCase):
    def test_blocker_and_hero_mass(self):
        group=[(0,1),(2,3)];pairs=[(0,4),(1,5),(2,5),(6,7)]
        rows,cum,z=e.conditioned_group(group,pairs,[3,5,7,11])
        self.assertEqual(cum,[18,37]);self.assertEqual(z,37)
        self.assertEqual(rows[0][1],[(2,5),(6,7)])
        self.assertEqual(rows[1][1],[(0,4),(1,5),(6,7)])
    def test_exact_fold_and_sample_variance(self):
        r=e.summarize(2,-2,2,F(1,1000),exact=True)
        self.assertEqual(r['interval'],[-.5,-.5]);self.assertTrue(r['proposal_precision_pass'])
        r=e.summarize(2,-2,2,F(1,1000))
        self.assertFalse(r['proposal_precision_pass']);self.assertFalse(r['formal_precision_pass'])
    def test_five_pinned_rows_and_distinct_identity(self):
        for seed in p.EXTRA:
            policy=p.ProjectedPolicy(seed)
            self.assertEqual(len(policy.rows),5)
            self.assertNotEqual(policy.source_policy_digest,policy.policy_digest)
            self.assertTrue(all(len(r)==169 for r in policy.rows.values()))

def run(seed,context):
    from gto.qualification.build import load
    from gto.native.training import NativeGame
    _,native=load(os.environ['QUALIFICATION_BUILD'])
    start=time.monotonic()
    report=p.evaluate(native,NativeGame([100,100]),seed,context=context,n=2,max_paths=35000)
    c=report['contexts'][context];rows=list(c['rows'].values())
    evaluated=[r for r in rows if r['status']=='EVALUATED']
    if not evaluated:raise ValueError('no positive opponent range')
    actions=c['legal_actions'];count=sum(len(r['EVs']) for r in evaluated)
    if len(rows)!=169 or any(set(r['EVs'])!=set(map(str,actions)) for r in evaluated):
        raise ValueError('all169 legal action coverage required')
    if report['paths']!=2*count or report['formal_pass'] or report['original_policy_evaluated']:
        raise ValueError('scope accounting')
    exact=sum(x['exact'] for r in evaluated for x in r['EVs'].values())
    precision=sum(x['proposal_precision_pass'] for r in evaluated for x in r['EVs'].values())
    print('ALL_ACTION_QA',json.dumps(dict(seed=seed,context=context,legal_actions=len(actions),
          legal_raises=sum(a>1 for a in actions),evaluated_classes=len(evaluated),zero_range_classes=len(rows)-len(evaluated),
          cells=count,paths=report['paths'],exact_cells=exact,proposal_precision_cells=precision,
          completion_queries=report['continuation_queries']['completion'],archived_queries=report['continuation_queries']['archived'],
          seconds=time.monotonic()-start,formal_precision_cells=0,learning_updates=0),sort_keys=True),flush=True)

if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2])
