"""Exact PRIVATE-vector interval BR in a complete native river subgame.

All legal actions and all disjoint private pairs for the declared card pool.
Own information is the exact hole pair/public history. Opponent ranges/reach
are integrated BEFORE maximization; no opponent cards enter policy calls.
Integer policy counts / Q and factorized integer ranges define an exact game.
This is a conditional subgame certificate, NOT an initial-deal native bound.
"""
import bisect,copy,hashlib,itertools,json,math
from fractions import Fraction as F
from gto.qualification.native_mccfr import betting,digest
from gto.qualification.policy import act,legal
from gto.qualification.public_response import observe


def up(x):return math.nextafter(float(x),math.inf)
def down(x):return math.nextafter(float(x),-math.inf)
def upper_sum(xs):return up(math.fsum(xs))
def lower_sum(xs):return down(math.fsum(xs))


def probabilities(row):
    """Outward bounds for exact binary-rational normalized input weights."""
    lo,hi=lower_sum(row),upper_sum(row)
    if lo<=0:raise ValueError('positive normalized policy sum required')
    return [(max(0.,down(v/hi)),min(1.,up(v/lo))) for v in row]


def tv_upper(intervals,counts):
    total=sum(counts)
    return min(1.,up(upper_sum(up(max(abs(lo-up(float(F(c,total)))),abs(hi-down(float(F(c,total)))))) for (lo,hi),c in zip(intervals,counts))/2))


def quantize(row,Q):
    if not Q or any(not math.isfinite(x) or x<0 for x in row):raise ValueError('policy probabilities')
    p=[F.from_float(float(x)) for x in row];z=sum(p)
    if not z:raise ValueError('no implicit prior')
    x=[v*Q/z for v in p];counts=[int(v) for v in x]
    for i in sorted(range(len(x)),key=lambda i:(-(x[i]-counts[i]),i))[:Q-sum(counts)]:counts[i]+=1
    return counts


class River:
    def __init__(self,rules,native,board,pool=None,stacks=(100,100)):
        if len(board)!=5 or len(set(board))!=5:raise ValueError('complete public board')
        self.board=list(board);self.rules=rules;self.native=native;self.N=2
        self.pool=list(pool) if pool is not None else [c for c in range(52) if c not in board]
        if len(set(self.pool))!=len(self.pool) or set(self.pool)&set(board) or not set(self.pool)<=set(range(52)):raise ValueError('card removal')
        self.hands=list(itertools.combinations(sorted(self.pool),2));self.H=len(self.hands)
        self.rank=[native.rank7(list(h)+self.board) for h in self.hands]
        self.order=sorted(range(self.H),key=lambda h:self.rank[h]);self.sortedrank=[self.rank[h] for h in self.order]
        self.bycard={c:[h for h in self.order if c in self.hands[h]] for c in self.pool}
        b=betting(rules,stacks);act(b,100);act(b,1)
        while b.round<3 and not b.done:act(b,1)
        if b.done or b.round!=3:raise ValueError('declared low-SPR river root')
        self.root=copy.deepcopy(b);self.nodes=[]
        def walk(b):
            if len(self.nodes)>200:raise ValueError('bounded complete public tree')
            k=len(self.nodes);node=dict(state=b,actor=-1 if b.done else b.actor,children=[]);self.nodes.append(node)
            if b.done:
                node['payoff']=[[F(b.settle(r,True)['net'][p],b.rules.bb) for r in ([0,1],[1,1],[1,0])] for p in (0,1)]
                # Outcome order always refers to OWNER loss/tie/win.
                node['payoff'][1]=node['payoff'][1][::-1]
            else:
                node['actions']=legal(b)
                for a in node['actions']:
                    child=copy.deepcopy(b);act(child,a);node['children'].append(walk(child))
            return k
        walk(b)

    def policy(self,provider,Q=256,*,prior_mode='observed'):
        if prior_mode not in ('observed','intervened'):raise ValueError('explicit observational or counterfactual range law')
        self.prior_mode=prior_mode
        tables={};ranges=[[1]*self.H for _ in (0,1)]
        original=[[[1.,1.] for _ in self.hands] for _ in (0,1)];self.nodeTV={}
        b=betting(self.rules,(self.root.live[0]+self.root.remaining[0],self.root.live[1]+self.root.remaining[1]))
        while len(b.history)<len(self.root.history):
            # Replay original public actions; observed history includes public rounds.
            entry=self.root.history[len(b.history)]
            from gto.qualification.range_continuation import history_action
            a=history_action(entry);p=b.actor;public=self.board[:0 if b.round==0 else b.round+2]
            for h,own in enumerate(self.hands) if prior_mode=='observed' else ():
                o=observe(b,own,public);raw=provider.row(o,True);counts=quantize(raw,Q);intervals=probabilities(raw)
                lo,hi=intervals[o.actions.index(a)];oldlo,oldhi=original[p][h]
                original[p][h]=[max(0.,down(oldlo*lo)),min(1.,up(oldhi*hi))]
                ranges[p][h]*=counts[o.actions.index(a)]
            act(b,a)
        for k,node in enumerate(self.nodes):
            if node['actor']>=0:
                rows=[provider.row(observe(node['state'],h,self.board),True) for h in self.hands]
                tables[k]=[quantize(row,Q) for row in rows]
                self.nodeTV[k]=max(tv_upper(probabilities(row),counts) for row,counts in zip(rows,tables[k]))
        if not self.mass(ranges):raise ValueError('zero conditional range, no fabricated EV')
        self.original_range_intervals=original
        return tables,ranges,Q

    def transfer(self,ranges):
        """Deterministic coupling bound to ORIGINAL normalized frozen policy.

        All displayed range/sampling probabilities are interval enclosed. TV for
        product priors <=sum marginalTV; conditioning on disjoint cards costs
        at most2*TV/P(legal). Policy changes telescope along a public path.
        This changes neither policy inputs nor the conditional native game.
        """
        marginal=[];normal=[]
        for rows,counts in zip(self.original_range_intervals,ranges):
            total_lo=lower_sum(x[0] for x in rows);total_hi=upper_sum(x[1] for x in rows)
            if total_lo<=0:return dict(original_conditional_bound=None,reason='conditioning denominator not bounded away from zero')
            norm=[(max(0.,down(lo/total_hi)),min(1.,up(hi/total_lo))) for lo,hi in rows]
            normal.append(norm);marginal.append(tv_upper(norm,counts))
        lows=[x[0] for x in normal[1]];tot=lower_sum(lows)
        card={c:upper_sum(lows[h] for h in hs) for c,hs in self.bycard.items()}
        legalmass=[]
        for h,(a,b) in enumerate(self.hands):
            legal=max(0.,down(down(down(tot-card[a])-card[b])+lows[h]))
            legalmass.append(max(0.,down(normal[0][h][0]*legal)))
        mass=lower_sum(legalmass)
        if mass<=0:return dict(original_conditional_bound=None,reason='private legality mass not bounded away from zero')
        priorTV=min(1.,up(up(2*upper_sum(marginal))/mass))
        def path(k,owner):
            n=self.nodes[k]
            if n['actor']<0:return 0.
            return upper_sum([self.nodeTV[k] if n['actor']==owner else 0.,max(path(c,owner) for c in n['children'])])
        reach=[min(1.,path(0,p)) for p in (0,1)];width=[]
        for owner in (0,1):
            u=[x for row in self.envelope(0,owner) for x in row];width.append(up(float(max(u)-min(u))))
        BRerror=[up(width[p]*min(1.,upper_sum([priorTV,reach[1-p]]))) for p in (0,1)]
        return dict(original_conditional_bound='available by exact BR upper + transfer',
                    original_prior_marginal_TV_upper=marginal,private_legality_mass_lower=mass,
                    conditional_private_TV_upper=priorTV,path_policy_TV_upper=reach,
                    original_BR_transfer_error_upper=BRerror,
                    original_EV_transfer_error_upper=[up(w*min(1.,upper_sum([priorTV,*reach]))) for w in width],
                    numeric_method='binary64 outward every operation; fsum enclosed by adjacent representable endpoints; exact integer policy BR',
                    range_law=self.prior_mode,
                    scope='original frozen continuation at declared river range law; intervened is COUNTERFACTUAL, not actual conditional EV; never full initial-deal game',full_root_native_BR_upper=None)

    def legal_totals(self,weights):
        total=sum(weights);card={c:sum(weights[h] for h in hs) for c,hs in self.bycard.items()}
        return [total-card[a]-card[b]+weights[h] for h,(a,b) in enumerate(self.hands)]

    def mass(self,ranges):return sum(a*b for a,b in zip(ranges[0],self.legal_totals(ranges[1])))

    def terminal(self,weights,payoff):
        prefix=[F(0)]
        for h in self.order:prefix.append(prefix[-1]+weights[h])
        cp={};cr={}
        for card,hs in self.bycard.items():
            p=[F(0)]
            for h in hs:p.append(p[-1]+weights[h])
            cp[card]=p;cr[card]=[self.rank[h] for h in hs]
        loss,tie,win=payoff;out=[]
        for h,(a,b) in enumerate(self.hands):
            rank=self.rank[h];lt=prefix[bisect.bisect_left(self.sortedrank,rank)];le=prefix[bisect.bisect_right(self.sortedrank,rank)]
            for c in (a,b):
                lt-=cp[c][bisect.bisect_left(cr[c],rank)];le-=cp[c][bisect.bisect_right(cr[c],rank)]
            le+=weights[h]
            total=prefix[-1]-cp[a][-1]-cp[b][-1]+weights[h]
            out.append(loss*total+(win-loss)*lt+(tie-loss)*(le-lt))
        return out

    def envelope(self,k,owner):
        n=self.nodes[k]
        if n['actor']<0:return [n['payoff'][owner]]
        return [p for c in n['children'] for p in self.envelope(c,owner)]

    def bound(self,tables,ranges,Q,owner,frontier=()):
        if owner not in (0,1) or Q<=0:raise ValueError('owner/Q')
        cuts=set(frontier);used=set();mass=self.mass(ranges)
        if not mass:raise ValueError('zero reach')
        def walk(k,weights):
            n=self.nodes[k]
            if k in cuts or n['actor']<0:
                pay=self.envelope(k,owner) if k in cuts else [n['payoff'][owner]]
                if k in cuts:used.add(k)
                lo=self.terminal(weights,[min(p[j] for p in pay) for j in range(3)])
                hi=self.terminal(weights,[max(p[j] for p in pay) for j in range(3)])
                return lo,hi,lo,hi
            policy=tables[k]
            if len(policy)!=self.H or any(len(p)!=len(n['children']) or any(type(x)!=int or x<0 for x in p) or sum(p)!=Q for p in policy):raise ValueError('exact integer policy')
            children=[walk(c,weights if n['actor']==owner else [F(w*p[a],Q) for w,p in zip(weights,policy)]) for a,c in enumerate(n['children'])]
            if n['actor']!=owner:return tuple([sum(c[j][h] for c in children) for h in range(self.H)] for j in range(4))
            return ([max(c[0][h] for c in children) for h in range(self.H)],
                    [max(c[1][h] for c in children) for h in range(self.H)],
                    [sum(F(policy[h][a],Q)*c[2][h] for a,c in enumerate(children)) for h in range(self.H)],
                    [sum(F(policy[h][a],Q)*c[3][h] for a,c in enumerate(children)) for h in range(self.H)])
        v=walk(0,[F(x) for x in ranges[1-owner]])
        if cuts!=used:raise ValueError('overlapping/unreachable frontier')
        value=[sum(F(r)*x for r,x in zip(ranges[owner],row))/mass for row in v]
        outward=lambda a,b:[math.nextafter(float(a),-math.inf),math.nextafter(float(b),math.inf)]
        return dict(BR_interval=outward(*value[:2]),EV_interval=outward(*value[2:]),
                    gain_interval=outward(max(F(0),value[0]-value[3]),max(F(0),value[1]-value[2])),
                    exact_rational=[str(x) for x in value],all_legal_actions=True,
                    private_pairs=self.H*math.comb(len(self.pool)-2,2),
                    arithmetic_error_upper=0,conditional_continuation_error_upper=0 if not cuts else None,
                    information_abstraction_error_upper=0,omitted_size_error_upper=0,
                    root_chance_error_upper=None,full_root_native_BR_upper=None,
                    scope='conditional fixed-board quantized-policy/range native subgame only',formal_pass=False)
