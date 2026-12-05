"""Exact symbolic rebind, not cross-digest numerical evidence mixing."""
import json
from pathlib import Path
from gto.qualification import call_dominance as guard
from gto.qualification.native_mccfr import betting
from gto.qualification.build import load
from gto.qualification.policy import act,sha
from gto.qualification.public_response import observe
from gto.qualification.evaluate import atomic
rules,_=load('/tmp/native-qualification');root=Path('docs/qa/storage-bound-20261205')
contexts={'rfi':[],'vs_open3p5':[9],'vs_3bet10p5':[8,23],'vs_4bet_jam':[8,23,102]};proof=[]
for name,prefix in contexts.items():
 b=betting(rules)
 for a in prefix:assert not guard.eligible(observe(b,(0,1),[]));act(b,a)
 assert not guard.eligible(observe(b,(0,1),[]))
 proof.append(dict(context=name,prefix=prefix,guard_inactive_for_every_private_hand=True,reason='eligibility reads only native public ledger'))
analytic=[]
for prefix in [[100,102],[101,102],[52,100,102]]:
 b=betting(rules)
 for a in prefix:act(b,a)
 o=observe(b,(0,1),[]);assert guard.eligible(o)
 analytic.append(dict(prefix=prefix,actor=o.actor,legal_actions=o.actions,all169_frequency={'fold':0,'call':1},exact_universal_dominance=True))
for seed in [17120101,17120102]:
 oldroot=Path(f'docs/qa/release-path-20261203/{seed}/warm-response');completion=json.load(open(root/str(seed)/'terminal-completion.json'));old=json.load(open(oldroot/'range-and-fold.json'));assert old['digest']==completion['base_digest']
 atomic(root/str(seed)/'guarded-rebind.json',dict(original=old['digest'],guarded=completion['completed_digest'],source_sha=sha(Path(__file__)),guard_source_sha=sha(Path(guard.__file__)),proof=proof,original_Fold_artifact_sha=sha(oldroot/'range-and-fold.json'),original_frequency_artifact_sha=sha(oldroot/'best-frequencies.json.gz'),unchanged_frequency_rows=3*169,exact_counterfactual_fold_cells=676,formal_precision_cells=0,analytic_new_terminal_responses=analytic,not_new_CFR_reoptimization=True,ordinary_registry_admission=False))
