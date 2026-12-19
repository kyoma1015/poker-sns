"""Generate actual native finite-law continuation witnesses, never uniform52 proof.
No sampling, optimizer step, snapshot IO or protected policy access.
"""
import hashlib,json,time
MAX_WORLDS=32
MAX_WORLD_NODES=200000
from gto.qualification.multiplayer_joint import Joint
from gto.qualification.native_frontier_intervals import envelopes,uncertainty
from gto.qualification.interval_br import enclose


def generate(native,game,decks,weights,policy=None,*,max_nodes=10000,max_seconds=10,cut_depth=None,quantify_uncertainty=False):
    """Enumerate native legal subtree to integer settlement before issuing cuts.
    An exhausted cap raises; a partial tree cannot produce a witness. Policy is
    explicit finite infoset rows, or the new fixture's uniform rows (not GTO).
    max_seconds bounds Joint construction ONLY. Interval/uncertainty propagation
    needs a caller-enforced process hard deadline.
    Each cut records every world's min/max descendant native payoff. The same
    exact binary-rational law is integrated before shared-infoset maximization.
    """
    if cut_depth is not None and (type(cut_depth) is not int or cut_depth<0):raise ValueError('nonnegative cut depth')
    if type(max_nodes) is not int or not 1<=max_nodes<=100000:raise ValueError('bounded native node cap')
    if not 1<=len(decks)<=MAX_WORLDS or len(weights)!=len(decks) or len(decks)*max_nodes>MAX_WORLD_NODES:
        raise ValueError('bounded finite worlds and world-node product required')
    if type(quantify_uncertainty) is not bool:raise ValueError('explicit uncertainty flag')
    cpu=time.process_time();wall=time.monotonic()
    q=Joint(native,game,decks,weights,max_nodes=max_nodes,max_seconds=max_seconds,action_scope='native')
    pi=q.policy() if policy is None else policy
    cuts=[]
    def visit(k,depth):
        n=q.nodes[k]
        if n['actor']<0 or cut_depth is not None and depth>=cut_depth:cuts.append(k)
        else:
            for c in n['children']:visit(c,depth+1)
    visit(0,0)
    witnesses=[];results=[]
    for owner in range(q.N):
        bounds=envelopes(q,owner,cuts)
        record={str(k):v.tolist() for k,v in bounds.items()}
        witnesses.append(dict(owner=owner,uniform_descendant_payoff_intervals=record))
        result=enclose(q,pi,owner,bounds)
        if quantify_uncertainty:result['uniform_frontier_uncertainty']=uncertainty(q,pi,owner,bounds)
        results.append(result)
    body=dict(schema='native-finite-exact-continuation-witness-v1',identity=q.identity,
              nodes=len(q.nodes),infosets=len(pi),cuts=cuts,witnesses=witnesses,results=results,
              policy={k:list(v) for k,v in pi.items()},
              finite_native_action_complete=True,integer_native_settlement=True,
              scope='explicit finite whole-deck law only; native all-action tree enumerated to settlement',
              resource_scope='max_seconds limits tree construction ONLY; caller process hard deadline required for total witness',
              max_worlds=MAX_WORLDS,max_world_nodes=MAX_WORLD_NODES,
              error_scope='optional information-constrained finite uniform frontier error BR and arithmetic export excess; no full-chance/abstraction certificate',
              information_constraint='opponent reach and hidden worlds integrated before shared-infoset max',
              full_native_BR_upper=None,full_native_NashConv_upper=None,all_chance_error_upper=None,
              formal_pass=False,learning_updates=0)
    # Identity uses existing native/source hashes; no private-policy promotion.
    encoded=json.dumps(body,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    body['witness_SHA256']=hashlib.sha256(encoded).hexdigest()
    body['cpu_seconds']=time.process_time()-cpu;body['wall_seconds']=time.monotonic()-wall
    return body
