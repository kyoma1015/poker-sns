"""Single-deal perfect-information BR relaxation with exact ledger arithmetic.
All native actions retained. Opponent probabilities are frozen before chance.
No claim of a causal BR strategy or formal full-game acceptance.
"""
from fractions import Fraction as F
import hashlib,json,math,random
from gto.qualification.clairvoyant_br_upper import sample_upper

def deal_upper(q,owner,policy):
    if q.W!=1 or q.action_scope!='native' or type(owner) is not int or not 0<=owner<q.N:
        raise ValueError('single complete-action native deal required')
    bb=q.identity['config']['rules']['bb']
    if type(bb) is not int or bb<=0:raise ValueError('integer big blind')
    values=[None]*len(q.nodes)
    for k in range(len(values)-1,-1,-1):
        node=q.nodes[k];actor=node['actor']
        if actor<0:
            chip=node['utility_chips'][0,owner]
            if int(chip)!=chip:raise ValueError('exact ledger chips')
            values[k]=F(int(chip),bb)
            continue
        children=node['children']
        if not children or any(type(c) is not int or not k<c<len(values) or values[c] is None for c in children):
            raise ValueError('ordered complete native tree')
        child=[values[c] for c in children]
        if actor==owner:
            values[k]=max(child)
        else:
            actions=tuple(node['actions']);key=node['keys'][0]
            a,p=policy.get(key,(actions,tuple(F(1,len(actions)) for _ in actions)))
            if a!=actions or len(p)!=len(child) or any(x<0 for x in p) or sum(p)!=1:
                raise ValueError('fixed normalized legal opponent row')
            values[k]=sum(x*y for x,y in zip(p,child))
    if not values:raise ValueError('empty native tree')
    return values[0]

def evaluate(native,game,owner,frozen_rows,*,n,seed,delta,max_nodes,max_seconds):
    from gto.qualification.multiplayer_joint import Joint
    from gto.qualification.multiplayer_scope import checked_config
    config=checked_config(game);players=len(config['stacks'])
    if (type(owner) is not int or not 0<=owner<players or type(n) is not int or not 2<=n<=512
        or type(seed) is not int or not 0<delta<1):
        raise ValueError('bounded new independent evaluation required')
    policy={}
    for key,row in frozen_rows.items():
        a=tuple(row['actions']);p=tuple(F(x) for x in row['prob'])
        if not isinstance(key,str) or not a or len(set(a))!=len(a) or len(a)!=len(p) or any(x<0 for x in p) or abs(float(sum(p))-1)>1e-12:
            raise ValueError('explicit fixed legal rows')
        policy[key]=(a,tuple(x/sum(p) for x in p))
    identity={k:[a,[[x.numerator,x.denominator] for x in p]] for k,(a,p) in policy.items()}
    policy_sha=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    stacks=config['stacks'];bb=config['rules']['bb']
    support=(F(-stacks[owner],bb),F(sum(stacks)-stacks[owner],bb))
    rng=random.Random(seed);values=[];nodes=0
    for _ in range(n):
        deck=rng.sample(range(52),52)
        q=Joint(native,game,[deck],[1.],max_nodes=max_nodes,max_seconds=max_seconds,action_scope='native')
        v=deal_upper(q,owner,policy)
        if not support[0]<=v<=support[1]:raise ValueError('physical support violated')
        values.append(v);nodes+=len(q.nodes)
    return dict(**sample_upper(values,support,delta),nodes=nodes,seed=seed,owner=owner,policy_sha256=policy_sha,
                missing_rows='exact uniform legal',formal_pass=False,full_native_BR_upper=None,
                scope='independent sampled clairvoyant all-action upper for declared fixed opponent policy; no causal BR or formal policy provenance')
