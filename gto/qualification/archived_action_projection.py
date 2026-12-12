"""Pinned class projection of archived RFI/3bet/4bet rows.

A distinct causal policy: exact recorded supported histories, check/fold
elsewhere. Do not equate its EV with the complete original policy.
The 3BB->10.5BB history lacks the BB response to 3BB in these archives;
do not invent it. The 4.5BB->10.5BB chain has both parent rows.
"""
from pathlib import Path
import hashlib,json
from gto.qualification import archived_measured_169 as source
from gto.qualification.frozen_all_action_ev import evaluate_policy

EXTRA={
 17120101:(113306,'0e1595a80677dc5a1e0cc72431b4019cd5386ccc'),
 17120102:(113268,'484b5422d218bdc56470e4c1bc688a7fb89f249b'),
}
CONTEXTS={'rfi':(), 'vs_open3p5':(9,), 'vs_open4p5':(11,),
          'vs_3bet10p5_after4p5':(11,23)}
ROW_NAMES={(): 'rfi',(9,): 'vs_open3p5',(8,23):'vs_3bet10p5',
           (11,):'vs_open4p5',(11,23):'vs_3bet10p5_after4p5'}

class ProjectedPolicy:
    def __init__(self,seed):
        from gto.abstract.model import CLASSES,classes
        self.cid={tuple(sorted(h)):label for label,g in zip(CLASSES,classes()) for h in g}
        if len(self.cid)!=1326:raise ValueError('physical class map')
        archive=source.load_frequency(seed);size,blob=EXTRA[seed]
        p=source.ROOT/str(seed)/'warm/added-size-169.json'
        with p.open('rb') as f:raw=f.read(size+1)
        if len(raw)!=size or hashlib.sha1(f'blob {size}\0'.encode()+raw).hexdigest()!=blob:
            raise ValueError('pinned additional rows mismatch')
        extra=json.loads(raw)
        if extra['policy_digest']!=archive['policy_digest']:raise ValueError('same archived policy required')
        allrows={**archive['contexts'],**extra['contexts']}
        self.rows={}
        for prefix,name in ROW_NAMES.items():
            rows=allrows[name]
            if set(rows)!=set(CLASSES):raise ValueError('all169 source class rows required')
            for label,row in rows.items():source.frequency(row,row['actions'][0])
            self.rows[prefix]=rows
        self.source_policy_digest=archive['policy_digest']
        identity=dict(source=self.source_policy_digest,frequency_blob=source.PINS[seed][1],added_blob=blob,
                      histories=[list(p) for p in ROW_NAMES],completion='fold facing wager else check; exact normalized class rows')
        self.policy_digest=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
        self.stats=dict(archived=0,completion=0)
    def row(self,o,average=False):
        from gto.qualification.range_continuation import history_action
        prefix=tuple(history_action(h) for h in o.history)
        if o.round==0 and prefix in self.rows:
            row=self.rows[prefix][self.cid[tuple(sorted(o.own))]]
            if not set(row['actions'])<=set(o.actions):raise ValueError('archived action outside native legality')
            self.stats['archived']+=1
            by=dict(zip(row['actions'],row['frequency']))
            return [by.get(a,0.) for a in o.actions]
        self.stats['completion']+=1
        a=0 if o.price>o.street[o.actor] else 1
        if a not in o.actions:raise ValueError('explicit check/fold completion not legal')
        return [float(x==a) for x in o.actions]

def evaluate(native,game,seed,*,context,n,max_paths,labels=None):
    if context not in CONTEXTS:raise ValueError('coherent supported prefix required')
    p=ProjectedPolicy(seed)
    result=evaluate_policy(native,game,p,expected_digest=p.policy_digest,contexts={context:CONTEXTS[context]},
                          n=n,seed=seed,max_paths=max_paths,labels=labels)
    return dict(**result,source_policy_digest=p.source_policy_digest,continuation_queries=dict(p.stats),
                original_policy_evaluated=False,missing_original_contexts=['vs_3bet10p5 after 3BB open: BB response row missing'],
                learning_updates=0)
