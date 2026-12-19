"""Deterministic card-class relaxed upper for a NEW archived HU50 completion.

The opponent uses the archived class frequencies at its supported preflop
histories. All other histories use fold when facing a bet, otherwise check.
Absent legal sizes have probability zero for this declared opponent only;
the deviator retains every native legal action. This is NOT the original
trained full policy. The opponent class is revealed to the deviator and every
showdown is relaxed to its best physically possible payoff. Native betting
legal actions/ledger depend on public action history, not card identities
(g11_native_state.h State::ranges delegates to its Ledger).
"""
from fractions import Fraction as F
import hashlib,json
from gto.qualification import archived_measured_169 as source,measured_ev as ev

CONTEXTS={():('rfi',0),(9,):('vs_open3p5',1),(8,23):('vs_3bet10p5',0)}

def make_tree(native,game,owner,deck):
    from gto.qualification.multiplayer_scope import checked_config
    from gto.qualification.multiplayer_joint import clone_native
    from gto.qualification.range_continuation import history_action
    c=checked_config(game);rules=c['rules'];bb=rules['bb']
    if c['stacks']!=[100,100] or bb!=2 or rules['bba']!=0 or F(rules['rake_rate'])!=0 or owner not in (0,1):
        raise ValueError('HU50 zero ante/rake only')
    if len(deck)!=52 or set(deck)!=set(range(52)):raise ValueError('complete physical deal')
    opp=1-owner;contexts={k:v[0] for k,v in CONTEXTS.items() if v[1]==opp}
    s=native.NativeState(game)
    for card in deck[:4]:s.apply_action(card)
    nodes=[];counts=dict(expanded=0,legal_edges=0,terminal=0,closed_continuation=0)
    def visit(s):
        while s.is_chance_node() and not s.is_terminal():
            s.apply_action(deck[4+len(s.audit()['board'])])
        a=s.audit();hist=tuple(history_action(h) for h in a['history'])
        if any(100-a['remaining'][p]!=a['live'][p]+a['dead'][p] for p in (0,1)):
            raise ValueError('native contribution ledger mismatch')
        upper=F(100-a['remaining'][opp],bb)
        if not 0<=upper<=50:raise ValueError('physical contribution range')
        k=len(nodes);nodes.append(None)
        if len(nodes)>10000:raise ValueError('finite exact prefix tree cap')
        if s.is_terminal():
            counts['terminal']+=1
            if any(a['folded']):
                value=s.returns()[owner]
                if int(value)!=value:raise ValueError('integer fold settlement')
                upper=F(int(value),bb)
            nodes[k]=('upper',upper)
            return k
        active=any(hist==p[:len(hist)] for p in contexts) and a['round']==0
        if not active:
            # No later history can return to an archived prefix. The declared
            # opponent only checks/folds, never invests another chip. Even a
            # winning showdown cannot yield more than its committed chips.
            if s.current_player()==opp:
                facing=a['price']>a['street'][opp]
                if (0 if facing else 1) not in s.legal_actions():
                    raise ValueError('zero-additional-investment completion illegal')
            counts['closed_continuation']+=1;nodes[k]=('upper',upper)
            return k
        actions=tuple(s.legal_actions());actor=s.current_player()
        if not actions or len(set(actions))!=len(actions) or actor not in (0,1):
            raise ValueError('native complete legal row')
        if actor==opp and hist not in contexts:raise ValueError('unbound opponent at active prefix')
        counts['expanded']+=1;counts['legal_edges']+=len(actions)
        children=[]
        for action in actions:
            child=clone_native(native,game,deck,s);child.apply_action(action);children.append(visit(child))
        nodes[k]=('max' if actor==owner else 'policy',actions,tuple(children),contexts.get(hist))
        return k
    visit(s)
    return nodes,counts

def class_value(nodes,contexts,label):
    values=[None]*len(nodes)
    for k in range(len(nodes)-1,-1,-1):
        node=nodes[k]
        if node[0]=='upper':values[k]=node[1];continue
        kind,actions,children,context=node
        if kind=='max':values[k]=max(values[i] for i in children);continue
        row=contexts[context][label]
        source.frequency(row,row['actions'][0])
        if not set(row['actions'])<=set(actions):raise ValueError('archived policy action outside native legality')
        p=[F(x) for x in row['frequency']];z=sum(p)
        weights={a:v/z for a,v in zip(row['actions'],p)}
        values[k]=sum(weights.get(a,F(0))*values[i] for a,i in zip(actions,children))
    return values[0]

def evaluate(native,game,seed,owner):
    from gto.abstract.model import CLASSES,classes
    archive=source.load_frequency(seed)
    # Independent deals verify the public abstraction on distinct ranks. The
    # source's public-ledger legality is the basis for using the same tree.
    a=list(range(52));b=list(reversed(a))
    nodes,counts=make_tree(native,game,owner,a);other,other_counts=make_tree(native,game,owner,b)
    if nodes!=other or counts!=other_counts:raise ValueError('public upper tree depends on card identities')
    groups=classes()
    if len(groups)!=169 or sum(map(len,groups))!=1326:raise ValueError('complete opponent classes')
    upper=sum(F(len(g),1326)*class_value(nodes,archive['contexts'],label) for label,g in zip(CLASSES,groups))
    if not -50<=upper<=50:raise ValueError('relaxed upper outside HU50 payoff support')
    identity=dict(archive_blob=source.PINS[seed][1],owner=owner,completion='off-tree check/fold; zero omitted opponent probability; all legal deviator actions',relaxation='opponent class revealed; best possible showdown')
    return dict(seed=seed,owner=owner,**counts,opponent_classes=169,opponent_combos=1326,
        upper=ev.outward(upper,True),physical_upper=50.,policy_projection_sha256=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest(),
        sampled_chance=False,formal_pass=False,full_native_BR_upper=None,
        scope='deterministic relaxed upper conditional on declared new completed class projection; no original-policy BR or NashConv certificate')
