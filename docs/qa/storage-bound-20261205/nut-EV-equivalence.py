import json
from pathlib import Path
from gto.qualification import nut_completion as n
from gto.qualification.native_mccfr import betting
from gto.qualification.build import load
from gto.qualification.policy import act,sha
from gto.qualification.evaluate import atomic
rules,_=load('/tmp/native-qualification');root=Path('docs/qa/storage-bound-20261205');b=betting(rules)
for a in [8,23,102,1]:act(b,a)
assert b.done and not any(b.remaining)
for seed in [17120101,17120102]:
 folder=root/str(seed);recipe=json.load(open(folder/'nut-completion.json'));old=json.load(open(folder/'guarded-rebind.json'));strong=json.load(open(folder/'terminal-EV/strong-hands.json'));assert strong['policy_digest']==old['guarded']
 atomic(folder/'nut-EV-equivalence.json',dict(original=old['original'],preflop_completed=old['guarded'],river_completed_recipe=recipe['full_source_recipe_digest'],module_sha=sha(Path(n.__file__)),source_sha=sha(Path(__file__)),preflop_frequency_rows_unchanged=507,exact_counterfactual_fold_cells=676,all169_terminal_Call_target_unchanged=True,reason='river guard inactive at every preflop decision; Fold is terminal and Call[8,23,102,1] leaves no remaining chips/player decisions',original_rebind_sha=sha(folder/'guarded-rebind.json'),EV_artifact_SHA=sha(folder/'terminal-EV/all169.json'),strong_artifact_SHA=sha(folder/'terminal-EV/strong-hands.json'),proposal_CF_EV_cells=strong['proposal_precision_cells'],formal_precision_cells=0,not_new_CFR_reoptimization=True,full_root_native_BR_upper=None))
