import json,unittest,copy
from gto.qualification import fixed_eval_aggregate as a,fixed_eval_plan as p

def fixture(seed,task,job):
    u=p.unit(seed,task);r=dict(seed=seed,task=task,kind=u['kind'],policy_digest=u['policy_digest'],plan_sha256=a.PLAN,actual_restore_verified=True,arrays_RNG_unchanged=True,formal_pass=False,learning_updates=0,uploaded_assets=0)
    if u['kind']=='jam':
        n=len(u['jam_labels']);r.update(context=u['context'],requested_cells=n,unknown_cells=0,precision_cells=n,samples=2*n,max_halfwidth=.04)
    elif u['kind']=='action':
        n=len(u['labels']);f=len(u['fold_labels']);m=n*len(u['action_indices'])
        r.update(context=u['context'],requested_classes=n,unknown_classes=0,cells=m+f,exact_fold_cells=f,precision_nonfold_cells=0,precision_cells=f,paths=0,response_rows=0)
    else:r.update(owner=u['owner'],n=u['n'],gain_upper=80.,paired_gain_upper=80.,marginal_gain_upper=100.,mean_paired_gain_upper=60.,BR_relaxed_upper=50.,baseline_EV_lower=-50.,confidence=.999)
    return dict(run_id=a.RUN,head_sha=a.HEAD,job_id=job,conclusion='success',status='completed',log=a.PREFIX+json.dumps(r))

class Aggregate(unittest.TestCase):
    def test_partial_and_complete(self):
        rows=[fixture(x['seed'],x['task'],i+1) for i,x in enumerate(p.matrix())]
        partial=a.aggregate(rows[:1]);self.assertEqual(partial['completed_units'],1)
        self.assertEqual(len(partial['pending_units']),51)
        r=a.aggregate(rows)
        self.assertEqual(r['completed_units'],52);self.assertEqual(r['jam_precision'],996)
        self.assertEqual(r['total_jam_precision_with_prior'],1014)
        self.assertEqual(r['fold_exact'],996);self.assertEqual(r['nonfold_evaluated'],84838)
        self.assertEqual(r['nonfold_precision'],0);self.assertEqual(r['br_decks'],512)
        self.assertTrue(r['all_units_completed']);self.assertFalse(r['formal_pass'])
    def test_duplicate_and_wrong_provenance(self):
        row=fixture(17120101,'jam-rfi-0',1)
        for key,value in [('run_id',1),('head_sha','x'),('status','in_progress'),('conclusion','failure')]:
            with self.subTest(key=key),self.assertRaises(ValueError):a.aggregate([dict(row,**{key:value})])
        with self.assertRaises(ValueError):a.aggregate([row,row])
        with self.assertRaises(ValueError):a.aggregate([row,dict(row,job_id=2)])
        with self.assertRaises(ValueError):a.aggregate([row,fixture(17120102,'jam-rfi-0',1)])
    def test_impossible_precision_and_mutation_refused(self):
        for task,key,value in [('jam-rfi-0','max_halfwidth',.06),('jam-rfi-0','uploaded_assets',1),('action-rfi-0','precision_cells',999999),('br-0','gain_upper',79.),('br-0','arrays_RNG_unchanged',False)]:
            row=fixture(17120101,task,1)
            r=json.loads(row['log'].split(a.PREFIX)[1]);r[key]=value
            row['log']=a.PREFIX+json.dumps(r)
            with self.subTest(key=key),self.assertRaises(ValueError):a.aggregate([row])
    def test_empty_never_marks_complete(self):
        r=a.aggregate([]);self.assertEqual(r['completed_units'],0)
        self.assertEqual(r['total_jam_precision_with_prior'],18);self.assertFalse(r['all_units_completed'])
