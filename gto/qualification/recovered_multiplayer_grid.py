"""Recovered numeric condition coverage on actual native 2..9-seat rules.

Equal-stack diagnostic grid, not a reconstruction of unknown unequal-stack
assignment. All 20 stacks x 2 ante x 7 rake per player count. Full legal list
is compared with the preserved reference ledger; sizing selection is reporting
only, never a pruned solver tree. No learned policy or optimizer involved.
"""
from fractions import Fraction as F
import copy,itertools,json,time
from gto.qualification import recovered_condition_spec as spec

BB=spec.minimum_exact_bb_chips()

def game_for(players,stacks,ante,rate,cap):
    from gto.native.training import NativeGame
    if type(players) is not int or not 2<=players<=9 or len(stacks)!=players or any(type(x) is not int or x not in spec.STACKS for x in stacks):
        raise ValueError('explicit recovered stack values per seat')
    if type(ante) is not int or ante not in (0,1) or (rate,cap) not in spec.RAKE:
        raise ValueError('recovered ante/rake condition')
    return NativeGame([v*BB for v in stacks],bb=BB,bba=ante*BB,rake_num=rate.numerator,rake_den=rate.denominator,
                      rake_cap=None if cap is None else cap*BB)

def root(native,game):
    from pokerid_rules import Betting,Rules
    from gto.qualification.multiplayer_scope import checked_config
    c=checked_config(game)
    rules={k:F(v) if k=='rake_rate' else v for k,v in c['rules'].items() if k!='version'}
    b=Betting(list(c['stacks']),Rules(**rules))
    s=native.NativeState(game);n=game.num_players()
    for x in range(2*n):s.apply_action(x)
    return b,s

def checked_actions(b,s):
    from gto.qualification.policy import legal
    if s.is_terminal() or s.is_chance_node() or b.done:
        raise ValueError('expected live decision')
    a=s.audit();p=s.current_player();actions=list(s.legal_actions())
    if p!=b.actor or a['round']!=b.round or actions!=legal(b):
        raise ValueError('native/reference full legal list mismatch')
    for k in ('street','live','dead','remaining','folded'):
        if list(a[k])!=list(getattr(b,k)):raise ValueError('native/reference ledger mismatch '+k)
    return p,actions,a

def apply(b,s,a):
    from gto.qualification.policy import act
    act(b,a);s.apply_action(a)

def scan(b,s,targets,counts,stage):
    p,actions,a=checked_actions(b,s);legal=set(actions)
    cap=a['street'][p]+a['remaining'][p]
    m=spec.map_targets(targets,bb=BB,legal_actions=actions,stack_cap_chips=cap)
    if m['all_native_legal_actions']!=actions:raise ValueError('legal actions pruned')
    counts[stage+'_decisions']+=1
    counts['native_legal_entries']+=len(actions)
    counts['largest_legal_row']=max(counts['largest_legal_row'],len(actions))
    for row in m['configured']:
        expected='OVER_CAP' if row['action']-2>cap else ('LEGAL' if row['action'] in legal else 'NOT_LEGAL_IN_STATE')
        if row['status']!=expected:raise ValueError('configured size mapping')
        counts[stage+'_'+expected]+=1
    counts['jam_legal']+=int(m['all_in']['status']=='LEGAL')
    return [x['action'] for x in m['configured'] if x['status']=='LEGAL']

def root_positions(native,game,counts):
    b,s=root(native,game);seen=[]
    while not s.is_terminal() and not s.is_chance_node():
        p,actions,_=checked_actions(b,s)
        if p in seen:raise ValueError('RFI position loop')
        seen.append(p);scan(b,s,spec.OPEN,counts,'rfi')
        if 0 not in actions:break
        apply(b,s,0)
    # After all other players fold, the BB wins; no phantom BB RFI decision.
    if len(seen)!=game.num_players()-1:raise ValueError('RFI position coverage')
    counts['root_positions']+=len(seen)

def terminal_replay(native,game,counts,kind):
    b,s=root(native,game);n=game.num_players();steps=0
    while not s.is_terminal():
        if steps>128:raise ValueError('bounded settlement path')
        if s.is_chance_node():
            s.apply_action(2*n+len(s.audit()['board']))
        else:
            p,actions,_=checked_actions(b,s)
            a=max(actions) if kind=='jam' and not b.history and max(actions)>1 else 1
            if a not in actions:raise ValueError('reference call/check unavailable')
            apply(b,s,a)
        steps+=1
    audit=s.audit();board=list(audit['board'])
    ranks=[native.rank7(list(range(2*p,2*p+2))+board) for p in range(n)] if len(board)==5 else [0]*n
    result=b.settle(ranks,len(board)>=3);net=list(s.returns())
    if not b.done or net!=result['net'] or sum(net)!=-result['rake']:
        raise ValueError('native/reference settlement mismatch')
    if any(not -game.stacks[p]<=net[p]<=sum(game.stacks)-game.stacks[p] for p in range(n)):
        raise ValueError('physical return')
    counts['settlements']+=1;counts['raked_settlements']+=int(result['rake']>0)
    counts['rake_chips']+=result['rake']

def branches(native,game,counts):
    from gto.qualification.multiplayer_joint import clone_native
    deck=list(range(52));b,s=root(native,game)
    actor,legal,_=checked_actions(b,s)
    for op in spec.OPEN:
        a=spec.target_action(op,BB)
        if a not in legal:continue
        c=copy.deepcopy(b);t=clone_native(native,game,deck,s);apply(c,t,a)
        if t.is_terminal() or t.is_chance_node():continue
        three=[op*m for m in spec.THREEBET]
        for x in scan(c,t,three,counts,'threebet'):
            d=copy.deepcopy(c);u=clone_native(native,game,deck,t);apply(d,u,x)
            # Original opener must face the three-bet. Intermediate live
            # players fold; this is one explicit history, not every history.
            while not u.is_terminal() and not u.is_chance_node() and u.current_player()!=actor:
                _,acts,_=checked_actions(d,u)
                if 0 not in acts:raise ValueError('intermediate fold unavailable')
                apply(d,u,0)
            if u.is_terminal() or u.is_chance_node():continue
            if u.audit()['round']!=0:continue
            scan(d,u,[F(x-2,BB)*m for m in spec.FOURBET],counts,'fourbet')

def run(native,players):
    stages=('rfi','threebet','fourbet')
    counts={k:0 for k in ('configs','root_positions','native_legal_entries','largest_legal_row','jam_legal','settlements','raked_settlements','rake_chips','branch_configs')}
    for stage in stages:
        for name in ('decisions','LEGAL','OVER_CAP','NOT_LEGAL_IN_STATE'):counts[stage+'_'+name]=0
    start=time.monotonic()
    for stack,ante,(rate,cap) in itertools.product(spec.STACKS,(0,1),spec.RAKE):
        g=game_for(players,[stack]*players,ante,rate,cap)
        root_positions(native,g,counts)
        terminal_replay(native,g,counts,'checkdown')
        terminal_replay(native,g,counts,'jam')
        counts['configs']+=1
        # Bet sizing legality is independent of rake in this ledger. Explicit
        # deep history scan at zero rake, every stack and both ante settings.
        if rate==0:
            branches(native,g,counts);counts['branch_configs']+=1
    if counts['configs']!=280 or counts['root_positions']!=280*(players-1) or counts['branch_configs']!=40 or counts['settlements']!=560:
        raise ValueError('full declared grid required')
    return dict(players=players,bb_chips=BB,**counts,seconds=time.monotonic()-start,
                scope='equal-stack diagnostic grid; all RFI positions; first-actor open/next-seat threebet/original-opener fourbet zero-rake histories',
                strategy_datasets=0,learning_updates=0,formal_pass=False)
