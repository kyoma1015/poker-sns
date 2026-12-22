"""Fixed non-Fold/non-Jam action: exact preflop branch/private integration.

No optimizer/asset IO. Actual own-history reach is explicit; counterfactual is a
separate target. Unexpanded postflop branches remain unresolved. Rank-prefix
integration is exact for the supplied board, NOT an all-board precision claim.
"""
from fractions import Fraction as F
from dataclasses import dataclass
import math,hashlib,time
from pathlib import Path
from gto.qualification import frozen_all_action_ev as base
from gto.qualification.multiplayer_joint import observation
from gto.qualification.multiplayer_scope import checked_config

RATIO=F(math.comb(52,2)*math.comb(50,2),1070190)
LIVE_FRONTIER='live-frontier-mass-per-cost-v1'

@dataclass
class Leaf:
    ident:int
    prefix:tuple
    own:dict
    opponent:tuple
    kind:str
    coefficients:tuple|None=None

class Decomposition:
    def __init__(self,digest,hero,groups,pairs,den,terminal,mass,leaves,bb,support,target,scope,reads,expanded):
        self.digest,self.hero,self.groups,self.pairs=digest,hero,groups,pairs
        self.den,self.terminal,self.terminal_mass=den,terminal,mass
        self.leaves,self.bb,self.support,self.target,self.scope=leaves,bb,support,target,scope
        self.response_rows,self.expanded=reads,expanded
    def enclose(self,bounds=None):
        """Caller intervals must uniformly cover each remaining fixed-policy leaf.
        Physical fallback is explicit, never a full native quality certificate.
        """
        bounds={} if bounds is None else bounds;rows={};physical_fallback=False
        for label,z in self.den.items():
            if not z:
                rows[label]=dict(status='ZERO_ACTUAL_REACH' if self.target=='actual' else 'ZERO_COUNTERFACTUAL_MASS',EV=None,interval=None,
                                 reach_mass='0',resolved_mass=None,residual_mass=None,mass_partition_verified=None);continue
            lo=hi=self.terminal[label];parts=[];frontier_mass=F(0)
            for leaf in self.leaves:
                m=weighted_mass({label:self.groups[label]},self.pairs,leaf.opponent,leaf.own)[label]
                frontier_mass+=m
                if not m:continue
                supplied=(leaf.ident,label) in bounds
                if not supplied:physical_fallback=True
                a,b=map(F,bounds.get((leaf.ident,label),self.support))
                if not self.support[0]<=a<=b<=self.support[1]:raise ValueError('uniform continuation interval outside ledger')
                lo+=m*a;hi+=m*b
                parts.append(dict(leaf=leaf.ident,kind=leaf.kind,mass=str(m/z),width_contribution=str(m*(b-a)/z),caller_uniform_proof_required=supplied))
            if z<0 or self.terminal_mass[label]<0 or frontier_mass<0 or self.terminal_mass[label]+frontier_mass!=z:
                raise ValueError('independent terminal/frontier mass partition failed')
            native_exact=self.terminal_mass[label]==z
            rows[label]=dict(status='EXACT_TERMINAL_SUM' if native_exact else 'CALLER_CONTINUATION_INTERVAL' if bounds else 'UNRESOLVED_CONTINUATION',EV=str(lo/z) if native_exact else None,exact_without_continuation=native_exact,conditional_point_if_caller_evidence=str(lo/z) if lo==hi and not native_exact else None,
                interval=[str(lo/z),str(hi/z)],reach_mass=str(z),resolved_mass=str(self.terminal_mass[label]/z),
                residual_mass=str(frontier_mass/z),mass_partition_verified=True,parts=parts)
        return dict(policy_digest=self.digest,identity=self.identity,target=self.target,private_law_scope=self.scope,rows=rows,
            response_rows=self.response_rows,expanded_public_nodes=self.expanded,unresolved_leaves=len(self.leaves),
            physical_fallback_used=physical_fallback,caller_uniform_evidence_verified=False,formal_precision_cells=0,full_native_BR_upper=None,
            serving_execution_error_upper=None,arithmetic='exact normalized binary-rational policy rows; native RNG/CDF execution error not certified',
            scope='fixed action EV decomposition; caller evidence required for continuation; no full-game certificate')


class BlockerIndex:
    def __init__(self, pairs, masses, *, max_den_bits=4096):
        if type(max_den_bits) is not int or max_den_bits < 1:
            raise ValueError('positive denominator limit')
        if len(pairs)!=len(masses) or len(set(pairs))!=len(pairs):
            raise ValueError('unique private pairs')
        if any(type(v) not in (int,F) for v in masses):
            raise ValueError('exact opponent weights required')
        for (a,b),v in zip(pairs,masses):
            if not 0<=a<b<52 or v<0:
                raise ValueError('physical nonnegative pair mass')
        scale=1
        for v in masses:
            d=v.denominator
            factor=d//math.gcd(scale,d)
            if scale.bit_length()+factor.bit_length()-1>max_den_bits:
                scale=None;break
            scale*=factor
            if scale.bit_length()>max_den_bits:
                scale=None;break
        self.scale=scale
        inc=[0]*52 if scale is not None else [F(0)]*52
        by={};total=0 if scale is not None else F(0)
        for (a,b),v in zip(pairs,masses):
            n=v.numerator*(scale//v.denominator) if scale is not None else v
            inc[a]+=n;inc[b]+=n;by[a,b]=n;total+=n
        self._inc=tuple(inc);self._by=by;self._total=total

    def mass(self,groups,own):
        inc,by,total,scale=self._inc,self._by,self._total,self.scale
        out={}
        for label,hands in groups.items():
            z=F(0)
            for a,b in hands:
                w=own.get((a,b),F(0))
                if w<0:raise ValueError('negative own reach')
                compatible=total-inc[a]-inc[b]+by.get((a,b),0)
                if compatible<0:raise ValueError('negative removed mass')
                z+=w*compatible
            out[label]=z/scale if scale is not None else z
        return out


def weighted_mass(groups,pairs,masses,own):
    """Exact blocker removal, shared opponent sums for every hero class."""
    if all(type(v) in (int,F) for v in masses) and all(type(v) in (int,F) for v in own.values()):
        return BlockerIndex(pairs,masses).mass(groups,own)
    inc=[F(0)]*52;by={};total=sum(masses,F(0))
    if len(pairs)!=len(masses) or len(set(pairs))!=len(pairs):raise ValueError('unique private pairs')
    for (a,b),v in zip(pairs,masses):
        if not 0<=a<b<52 or v<0:raise ValueError('physical nonnegative pair mass')
        inc[a]+=v;inc[b]+=v;by[a,b]=v
    out={}
    for label,hands in groups.items():
        z=F(0)
        for a,b in hands:
            w=own.get((a,b),F(0))
            if w<0:raise ValueError('negative own reach')
            compatible=total-inc[a]-inc[b]+by.get((a,b),0)
            if compatible<0:raise ValueError('negative removed mass')
            z+=w*compatible
        out[label]=z
    return out


def _state(native,game,prefix):return base.prepare_state(native,game,list(range(52)),prefix)

def _row(native,game,policy,prefix,actor,hole):
    other=tuple(c for c in range(52) if c not in hole)[:2]
    deck=list(hole+other if actor==0 else other+hole)
    s=base.prepare_state(native,game,deck,prefix);o=observation(s)
    if o.actor!=actor or o.round!=0 or o.board:raise ValueError('causal preflop observation only')
    return tuple(o.actions),base.exact_row(policy,o)


def decompose(native,game,policy,prefix,action,*,expected_digest,labels=None,target='actual',
              max_nodes=16,max_edges=512,max_response_rows=30000,private_law=None,priority="mass_per_cost",max_seconds=30):
    from gto.abstract.model import CLASSES,classes
    if policy.policy_digest!=expected_digest or target not in ('actual','counterfactual'):raise ValueError('fixed policy/explicit EV target')
    if type(max_seconds) not in (int,float) or not math.isfinite(max_seconds) or not 0<max_seconds<=300:raise ValueError('bounded cooperative EV time budget')
    deadline=time.monotonic()+max_seconds;original_policy=policy
    class TimedPolicy:
        @property
        def policy_digest(self):return original_policy.policy_digest
        def row(self,o,average=False):
            if time.monotonic()>deadline:raise TimeoutError('nonterminal response time budget')
            value=original_policy.row(o,average)
            if time.monotonic()>deadline:raise TimeoutError('nonterminal response time budget')
            return value
    policy=TimedPolicy()
    if any(type(x) is not int or x<1 for x in (max_nodes,max_edges,max_response_rows)):raise ValueError('positive bounded decomposition budgets')
    if priority not in ('mass_per_cost','fifo',LIVE_FRONTIER):raise ValueError('bounded public work priority')
    # The legacy budget charges every historical edge, including settled
    # terminal children. The opt-in live budget instead caps the number of
    # retained unresolved histories (including published leaves). Atomic
    # row expansion may reclaim slots; node, row and wall caps remain.
    live_frontier=priority==LIVE_FRONTIER
    cfg=checked_config(game)
    if len(cfg['stacks'])!=2 or cfg['rules']['bba'] or F(cfg['rules']['rake_rate']):raise ValueError('HU zero ante/rake proof scope')
    bb=cfg['rules']['bb'];s=_state(native,game,prefix);hero=s.current_player();acts=tuple(s.legal_actions())
    if hero not in (0,1) or action not in acts or action==0 or (action>1 and action==max(acts)):raise ValueError('new non-Fold non-Jam action only')
    allgroups=dict(zip(CLASSES,classes()));labels=tuple(CLASSES if labels is None else labels)
    if not labels or len(set(labels))!=len(labels) or not set(labels)<=set(allgroups):raise ValueError('unique physical classes')
    groups={k:[tuple(sorted(h)) for h in allgroups[k]] for k in labels}
    hands={h for hs in groups.values() for h in hs};own={h:F(1) for h in hands}
    reads=0
    if target=='actual':
        own_steps=[(tuple(prefix[:i]),a) for i,a in enumerate(prefix) if _state(native,game,prefix[:i]).current_player()==hero]
        for h in hands:
            for hist,a in own_steps:
                reads+=1;offered,p=_row(native,game,policy,hist,hero,h);own[h]*=p[offered.index(a)]
    if private_law is None:
        got,_,pairs,weights=base.posterior(native,game,policy,prefix)
        if got!=hero:raise ValueError('posterior owner mismatch')
        scope='full physical opponent history; own reach included only for actual target';reads+=1326*sum(_state(native,game,prefix[:i]).current_player()!=hero for i in range(len(prefix)))
    else:
        pairs,weights=private_law;scope='caller declared private-law fixture; NOT original full52 certificate'
    pairs=tuple(tuple(p) for p in pairs);opponent=tuple(F(x) for x in weights)
    den=weighted_mass(groups,pairs,opponent,own);term={k:F(0) for k in labels};mass=term.copy();leaves=[]
    queue=[(tuple(prefix)+(action,),own,opponent)];expanded=edges=0;priority_scores={};pending_mass={}
    # One exact mass computation per queued history; final partition is independently recomputed.
    def queued_mass(hist,h,o):
        if hist not in pending_mass:pending_mass[hist]=weighted_mass(groups,pairs,o,h)
        return pending_mass[hist]
    while queue:
        if priority in ('mass_per_cost',LIVE_FRONTIER) and len(queue)>1:
            def score(item):
                hist,h,o=item
                if hist in priority_scores:return priority_scores[hist]
                state=_state(native,game,hist)
                if state.is_terminal() or state.is_chance_node():return F(2)
                m=queued_mass(hist,h,o)
                importance=max((m[k]/den[k] for k in labels if den[k]),default=F(0))
                priority_scores[hist]=importance/(1+len(state.legal_actions()))
                return priority_scores[hist]
            i=max(range(len(queue)),key=lambda j:score(queue[j]))
        else:i=0
        hist,h,o=queue.pop(i);m=queued_mass(hist,h,o);pending_mass.pop(hist,None);priority_scores.pop(hist,None)
        if not any(m.values()):continue
        state=_state(native,game,hist)
        if state.is_terminal():
            returns=state.returns()
            if any(int(v)!=v for v in returns) or sum(returns):raise ValueError('exact zero-sum terminal ledger')
            value=F(int(returns[hero]),bb)
            for k in labels:term[k]+=m[k]*value;mass[k]+=m[k]
            continue
        kind='preflop_budget';co=None
        if state.is_chance_node():
            a=state.audit();active=sum(int(r>0 and not f) for r,f in zip(a['remaining'],a['folded']))
            if active<2:
                matched=min(a['live']);co=(F(-matched,bb),F(2*matched,bb));kind='allin_showdown'
            else:kind='postflop_continuation'
        if time.monotonic()>deadline and kind=='preflop_budget':kind='time_budget'
        if kind!='preflop_budget' or expanded>=max_nodes:
            leaves.append(Leaf(len(leaves),hist,h,o,kind,co));continue
        actor=state.current_player();holes=[x for x,w in h.items() if w] if actor==hero else [x for x,w in zip(pairs,o) if w]
        if reads+len(holes)>max_response_rows:
            leaves.append(Leaf(len(leaves),hist,h,o,'response_budget'));continue
        offered=tuple(state.legal_actions());rows={}
        try:
            for x in holes:
                reads+=1;a,p=_row(native,game,policy,hist,actor,x)
                if a!=offered:raise ValueError('native public/action identity mismatch')
                rows[x]=p
        except TimeoutError:
            leaves.append(Leaf(len(leaves),hist,h,o,'time_budget'));continue
        branches=[]
        for j,a in enumerate(offered):
            if actor==hero:
                nh={x:w*rows[x][j] for x,w in h.items() if w and rows[x][j]};no=o
            else:
                nh=h;no=tuple(w*rows[x][j] if w else F(0) for x,w in zip(pairs,o))
            if nh and any(no):branches.append((hist+(a,),nh,no))
        if live_frontier:
            # No partial response row is published. Resolve only proven
            # terminal children, drop only exactly zero blocker-compatible
            # mass, and commit the complete remaining law if it fits.
            pending=[];child_masses={};added={k:F(0) for k in labels};value=added.copy()
            accounted=added.copy()
            expired=False
            for ch,nh,no in branches:
                if time.monotonic()>deadline:expired=True;break
                cm=weighted_mass(groups,pairs,no,nh)
                for k in labels:accounted[k]+=cm[k]
                if not any(cm.values()):continue
                child=_state(native,game,ch)
                if child.is_terminal():
                    returns=child.returns()
                    # Only preflop Fold can settle independent of hidden
                    # cards. Forced showdowns stay in the residual frontier.
                    ledger=state.audit()
                    if (ch[-1]!=0 or ledger['round']!=0 or ledger['board'] or child.audit()['board']
                        or any(ledger['dead']) or any(ledger['folded']) or len(ledger['live'])!=2
                        or any(type(v) is not int or v<0 for v in ledger['live'])
                        or len(returns)!=2 or any(int(v)!=v for v in returns) or sum(returns)):
                        raise ValueError('exact preflop Fold ledger')
                    payoff=F(int(returns[hero]),bb)
                    if payoff!=F(min(ledger['live']),bb)*(-1 if actor==hero else 1):
                        raise ValueError('native Fold settlement mismatch')
                    for k in labels:
                        added[k]+=cm[k];value[k]+=cm[k]*payoff
                else:
                    pending.append((ch,nh,no));child_masses[ch]=cm
            if expired or time.monotonic()>deadline:
                leaves.append(Leaf(len(leaves),hist,h,o,'time_budget'));continue
            if accounted!=m:raise ValueError('atomic live frontier row mass partition')
            if len(queue)+len(leaves)+len(pending)>max_edges+1:
                leaves.append(Leaf(len(leaves),hist,h,o,'edge_budget'));continue
            for k in labels:term[k]+=value[k];mass[k]+=added[k]
            queue.extend(pending);pending_mass.update(child_masses)
            expanded+=1
            continue
        if edges+len(branches)>max_edges:
            leaves.append(Leaf(len(leaves),hist,h,o,'edge_budget'));continue
        queue.extend(branches);edges+=len(branches);expanded+=1
    # Independent partition proof, sharing the opponent blocker calculation across all classes.
    if live_frontier and len(leaves)>max_edges+1:raise ValueError('live frontier capacity exceeded')
    totals=mass.copy()
    for leaf in leaves:
        part=weighted_mass(groups,pairs,leaf.opponent,leaf.own)
        for k in labels:totals[k]+=part[k]
    if totals!=den:raise ValueError('terminal/frontier private reach did not partition original mass')
    if policy.policy_digest!=expected_digest:raise ValueError('policy changed during exact decomposition')
    support=(F(-cfg['stacks'][hero],bb),F(cfg['stacks'][1-hero],bb))
    answer=Decomposition(expected_digest,hero,groups,pairs,den,term,mass,leaves,bb,support,target,scope,reads,expanded)
    answer.identity=dict(policy_digest=expected_digest,source_SHA=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),native_SHA=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest(),game=cfg,public_prefix=list(prefix),forced_native_action=action,native_legal_actions=list(acts),work_priority=priority,max_seconds=max_seconds,time_budget_scope='cooperative policy/public-tree deadline; caller process timeout required for hostile callbacks')
    return answer


def rank_prefix_numerators(holes,ranks,own,opponent,groups,c0,c1):
    """Exact rational private-vector integral on one fixed public board.
    Prefix/tie/card sums replace the dense legal private-pair cross product.
    The board rank IDs must be sorted; this function never sees future policy.
    """
    holes=tuple(tuple(map(int,h)) for h in holes);ranks=tuple(map(int,ranks))
    if len(holes)!=len(ranks) or len(set(holes))!=len(holes) or list(ranks)!=sorted(ranks):raise ValueError('unique rank-sorted private hands')
    weights=[F(opponent.get(h,0)) for h in holes];total=sum(weights,F(0));card=[F(0)]*52
    for h,w in zip(holes,weights):
        if len(h)!=2 or not 0<=h[0]<h[1]<52 or w<0:raise ValueError('physical hole weights')
        for c in h:card[c]+=w
    labels={h:k for k,hs in groups.items() for h in hs};out={k:F(0) for k in groups};below=F(0);before=[F(0)]*52;i=0
    while i<len(holes):
        j=i+1
        while j<len(holes) and ranks[j]==ranks[i]:j+=1
        tie=sum(weights[i:j],F(0));tc=[F(0)]*52
        for h,w in zip(holes[i:j],weights[i:j]):
            for c in h:tc[c]+=w
        for x in range(i,j):
            h=holes[x];a,b=h;hw=F(own.get(h,0))
            if h not in labels or not hw:continue
            m=total-card[a]-card[b]+weights[x]
            win=below-before[a]-before[b]+(tie-tc[a]-tc[b]+weights[x])/2
            if hw<0 or not 0<=win<=m:raise ValueError('exact blocker/tie integral')
            out[labels[h]]+=hw*(F(c0)*m+F(c1)*win)
        below+=tie
        for c in range(52):before[c]+=tc[c]
        i=j
    return out

def board_components(analysis,lib,board):
    """Reuse one board/rank vector for ALL all-in leaves and classes.

    Returns an unbiased board-first COMPONENT under uniform public boards, not
    a finite-board precision certificate. Postflop leaves stay unknown. Samples
    may exceed the physical net-BB range; their exact larger support is emitted.
    """
    from gto.qualification import public_chance_solver as pcs
    if len(board)!=5 or len(set(board))!=5 or any(type(c) is not int or not 0<=c<52 for c in board):raise ValueError('five distinct native board cards')
    block=pcs.block(lib,list(board),1.) if any(l.kind=='allin_showdown' for l in analysis.leaves) else dict(holes=[],ranks=[])
    return _board_components(analysis,block)

def _board_components(analysis,b):
    holes=[tuple(map(int,h)) for h in b['holes']]
    raw={k:F(0) for k in analysis.groups};unknown={k:F(0) for k in raw};width=unknown.copy()
    for leaf in analysis.leaves:
        m=weighted_mass(analysis.groups,analysis.pairs,leaf.opponent,leaf.own)
        if leaf.kind!='allin_showdown':
            for k in raw:unknown[k]+=m[k]
            continue
        v=rank_prefix_numerators(holes,b['ranks'],leaf.own,dict(zip(analysis.pairs,leaf.opponent)),analysis.groups,*leaf.coefficients)
        for k in raw:
            raw[k]+=v[k];width[k]+=m[k]*max(abs(leaf.coefficients[0]),abs(sum(leaf.coefficients)))
    rows={}
    for k,z in analysis.den.items():
        if not z:rows[k]=dict(sample=None,unknown_mass=None);continue
        fixed=analysis.terminal[k]/z;value=fixed+RATIO*raw[k]/z;d=RATIO*width[k]/z
        if not fixed-d<=value<=fixed+d:raise ValueError('board component support')
        rows[k]=dict(sample=str(value) if unknown[k]==0 else None,known_component_sample=str(value),analytic_terminal_EV=str(fixed),showdown_board_component=str(RATIO*raw[k]/z),
            unknown_mass=str(unknown[k]/z),sample_support=[str(fixed-d),str(fixed+d)],complete_action_sample=(unknown[k]==0))
    return dict(policy_digest=analysis.digest,target=analysis.target,rows=rows,ranked_hands=len(holes),
        board_vectors=int(bool(holes)),allin_leaves=sum(l.kind=='allin_showdown' for l in analysis.leaves),
        board_law_required='uniform public five cards; private card removal integrated',
        exact_arithmetic='rational private integration; native rank primitive required',
        original_policy_precision_cells=0,formal_precision_cells=0,full_native_BR_upper=None)


def shared_board_components(analyses,lib,board):
    """Rank only once, while keeping each action's ranges/ledger separate."""
    from gto.qualification import public_chance_solver as pcs
    if not analyses or len(board)!=5 or len(set(board))!=5 or any(type(c) is not int or not 0<=c<52 for c in board):raise ValueError('explicit shared public board/action components')
    first=analyses[0]
    if any(q.digest!=first.digest or q.target!=first.target or q.identity['game']!=first.identity['game'] or q.identity['public_prefix']!=first.identity['public_prefix'] or q.identity['native_SHA']!=first.identity['native_SHA'] or q.identity['source_SHA']!=first.identity['source_SHA'] for q in analyses):raise ValueError('shared EV action context mismatch; no profile transfer')
    needs_rank=any(l.kind=='allin_showdown' for q in analyses for l in q.leaves)
    block=pcs.block(lib,list(board),1.) if needs_rank else dict(holes=[],ranks=[])
    return dict(policy_digest=first.digest,board_vectors=int(needs_rank),action_components=[_board_components(q,block) for q in analyses],formal_precision_cells=0)
