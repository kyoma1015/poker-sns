"""Reuse the saved 3-owner exact strategy to test a real interval-BR pathway."""
import json, time
from pathlib import Path
import numpy as np
from fractions import Fraction
from gto.qualification.build import load
from gto.qualification.multiplayer_joint import Joint, path_br
from gto.qualification.interval_br import enclose
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha
from gto.qualification.native_mccfr import digest
from gto.native.training import NativeGame


def run():
    path=Path('docs/qa/legal-size-20261124/multiplayer/expanded-3max-checkpoint.json');state=json.load(open(path));i=state['identity'];c=i['config'];r=c['rules'];_,native=load('/tmp/native-qualification')
    rate=Fraction(r['rake_rate']);game=NativeGame(c['stacks'],bba=r['bba'],rake_num=rate.numerator,rake_den=rate.denominator)
    q=Joint(native,game,i['decks'],i['weights'],max_nodes=5000,action_scope='preflop')
    # The old exact CP has a DIFFERENT source/build identity. Do not rewrite it
    # or pretend exact build restoration: recompute its32 exact iterations and
    # compare EVERY R/A array with the actual saved numeric checkpoint.
    if digest({k:v for k,v in state.items() if k!='digest'})!=state['digest']:raise ValueError('old exact CP digest')
    differences={k:[i.get(k),q.identity.get(k)] for k in q.identity if i.get(k)!=q.identity[k]}
    if set(differences)-{'source_sha256','native_binary_sha256'}:raise ValueError('exact game input changed')
    if state['actions']!={k:list(a) for k,a in q.actions.items()}:raise ValueError('exact legal information sets changed')
    for _ in range(state['t']):q.step()
    for field in ('R','A'):
        for key,value in getattr(q,field).items():np.testing.assert_array_equal(value,state[field][key])
    pi=q.policy();rows=[];begin=time.process_time()
    for owner in range(q.N):
        def utility(k):
            n=q.nodes[k]
            if n['actor']<0:return [n['utility'][:,owner]]
            return [x for child in n['children'] for x in utility(child)]
        frontier={}
        for k in q.nodes[0]['children']:
            u=np.array(utility(k));frontier[k]=np.stack((u.min(axis=0),u.max(axis=0)),axis=1)
        curve=[enclose(q,pi,owner,frontier)]
        for k in list(frontier):
            frontier.pop(k);curve.append(enclose(q,pi,owner,frontier))
        exact=path_br(q,pi,owner)
        assert all(x['BR_interval'][0]-1e-10<=exact<=x['BR_interval'][1]+1e-10 for x in curve)
        rows.append(dict(owner=owner,independent_path_BR=exact,curve=curve))
    atomic(Path('docs/qa/release-path-20261203/interval-BR.json'),dict(saved_checkpoint=str(path),checkpoint_sha=sha(path),same_native_build_restored=False,identity_differences=differences,all_saved_R_A_recomputed_exact=True,current_native_sha=sha(Path(native.__file__)),iterations=q.t,point_measure=q.measure(),owners=rows,CPU=time.process_time()-begin,arithmetic='binary-rational normalized model, outward float bounds',frontier_envelopes='verified by exhaustive descendant terminal payoff enumeration in THIS oracle; not on-policy intervals',full_native_BR_upper=None,formal_pass=0))


if __name__=='__main__':run()
