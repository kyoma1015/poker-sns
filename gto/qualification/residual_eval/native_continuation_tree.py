"""Deterministic HU fixed-policy continuation, with explicit private/chance law.

Input must be an unconditioned original decomposition (not a Fold-refined
mixture). No protected restore, asset IO, or ordinary registry admission.
Full 52-card enumeration is expensive: a work-limited result is an enclosure,
not a point estimate or a BR certificate.
"""
from fractions import Fraction as F
from dataclasses import dataclass
import time
from . import continuation_tree as tree, residual_rollout as old, rational_wire as wire, forced_runout
from gto.qualification.multiplayer_joint import observation


@dataclass(frozen=True)
class Position:
    leaf: int
    own: tuple = ()
    opponent: tuple = ()
    history: tuple = ()


class NativeLaw:
    def __init__(self,native,game,policy,prepared,check,max_runouts=0):
        self.native,self.game,self.policy=native,game,policy
        self.m=prepared.mixture;self.hero=prepared.hero;self.support=prepared.support
        self.cfg=old._config(game);self.check=check
        if type(max_runouts) is not int or not 0<=max_runouts<=990:raise ValueError('bounded runout budget')
        self.max_runouts=max_runouts
        if self.hero not in (0,1) or self.m.residual<=0:
            raise ValueError('positive unconditioned native HU residual required')

    def expand(self,node):
        self.check();m=self.m
        if node is None:
            return [(w/m.residual,Position(k)) for k,w in m.mass.items()]
        ow,op,marginal,prefix=m.leaves[node.leaf]
        if not node.own:
            return [(w/m.mass[node.leaf],Position(node.leaf,h)) for h,w in marginal.items() if w]
        if not node.opponent:
            compatible=[(h,w) for h,w in zip(m.pairs,op) if w and not set(h)&set(node.own)]
            z=sum((w for _,w in compatible),F(0))
            if z<=0 or ow[node.own]*z!=marginal[node.own]:raise ValueError('exact private conditional law')
            return [(w/z,Position(node.leaf,node.own,h)) for h,w in compatible]
        private=node.own+node.opponent if self.hero==0 else node.opponent+node.own
        if len(private)!=4 or len(set(private))!=4 or any(type(c) is not int or not 0<=c<52 for c in private):
            raise ValueError('disjoint physical private cards')
        s=old.base.prepare_state(self.native,self.game,private,prefix)
        seen=set(private);board=[]
        for kind,a in node.history:
            self.check()
            if s.is_terminal():raise ValueError('history after terminal')
            if kind=='chance':
                if not s.is_chance_node() or a in seen or not 0<=a<52:raise ValueError('invalid chance history')
                seen.add(a);board.append(a)
            elif kind!='action' or s.is_chance_node() or a not in s.legal_actions():raise ValueError('invalid decision history')
            s.apply_action(a)
        self.check()
        if tuple(s.audit()['board'])!=tuple(board):raise ValueError('native board identity')
        if s.is_terminal():
            v=s.returns();self.check()
            if len(v)!=2 or any(int(x)!=x for x in v) or sum(v):raise ValueError('exact native zero-sum settlement')
            return tree.Terminal(F(int(v[self.hero]),self.cfg['rules']['bb']))
        def child(kind,a):return Position(node.leaf,node.own,node.opponent,node.history+((kind,a),))
        if s.is_chance_node():
            if len(board)>=5:raise ValueError('unexpected public chance')
            if self.max_runouts:
                v=forced_runout.value(self.native,s,private,hero=self.hero,stacks=self.cfg['stacks'],bb=self.cfg['rules']['bb'],max_runouts=self.max_runouts,check=self.check)
                if v is not None:return tree.Terminal(v)
            cards=[c for c in range(52) if c not in seen]
            return [(F(1,len(cards)),child('chance',c)) for c in cards]
        o=observation(s);acts=tuple(s.legal_actions())
        if tuple(o.actions)!=acts or not acts or len(set(acts))!=len(acts) or o.actor not in (0,1):raise ValueError('complete native legal row')
        p=old.base.exact_row(self.policy,o);self.check()
        return [(w,child('action',a)) for a,w in zip(acts,p) if w]


def evaluate(native,game,policy,analysis,label,*,expected_digest,verify_unchanged,max_nodes=4096,max_frontier=8192,seconds=15.,max_runouts=0):
    """Use the same native residual mixture, deterministically integrate chance
    and policy actions, and return a conservative full conditional-EV interval.
    Caller must provide original, unconditioned decomposition provenance and
    a process watchdog. No samples or private cards in the result.
    """
    if not callable(verify_unchanged) or type(seconds) not in (int,float) or not 0<seconds<=30:
        raise ValueError('explicit bounded native continuation witness')
    if type(max_runouts) is not int or not 0<=max_runouts<=990:raise ValueError('bounded runout budget')
    start=time.monotonic();deadline=start+seconds
    def check():
        if time.monotonic()>=deadline:raise TimeoutError('native continuation hard deadline')
        if policy.policy_digest!=expected_digest:raise ValueError('frozen policy identity changed')
        return True
    if verify_unchanged() is not True:raise ValueError('frozen policy witness failed')
    check()
    p=old.Prepared(native,game,policy,analysis,label,expected_digest=expected_digest,verify_unchanged=verify_unchanged)
    m=p.mixture
    try:
        t=m.terminal/m.z;r=m.residual/m.z
        if not r:
            result=dict(interval=(t,t),resolved=F(1),unresolved=F(0),terminal_value=t,nodes=0,frontier=0,stop_reason='exact_terminal',formal_pass=False)
        else:
            law=NativeLaw(native,game,policy,p,check,max_runouts=max_runouts)
            result=tree.enclose(None,law.expand,support=p.support,max_nodes=max_nodes,max_frontier=max_frontier,priority='depth_mass',check=check,stop=lambda:time.monotonic()>=start+seconds*.8)
            result.update(interval=tuple(t+r*v for v in result['interval']),resolved=1-r*result['unresolved'],unresolved=r*result['unresolved'],terminal_value=t+r*result['terminal_value'])
        if result['resolved']+result['unresolved']!=1:raise ValueError('complete conditional EV mass')
        lo,hi=result['interval']
        result.update(interval=[wire.text(lo),wire.text(hi)],interval_width=wire.text(hi-lo),policy_digest=expected_digest,label=label,formal_precision_cells=0,ordinary_registry_admission=False,full_native_BR_upper=None)
        for key in ('resolved','unresolved','terminal_value'):result[key]=wire.text(result[key])
        return result
    finally:
        if verify_unchanged() is not True:raise ValueError('post-evaluation frozen witness failed')
        check()
