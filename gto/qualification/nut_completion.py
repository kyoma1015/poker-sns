"""Range-INDEPENDENT native river terminal-Call dominance.

Preflop completion is reused unchanged. On river, rank every legal opponent
hole pair after exact own/board removal, not the opponent's actual hidden hand.
If own rank >=maximum opponent rank, minimum equity is1/2 (or1 if strictly
greater). A strictly positive finalpot*minimum_equity-cost certifies Call over
Fold for EVERY opponent range. All other actions delegate to the existing
policy. No posterior guess, future card, size projection or implicit fold.

Replacing terminal dominated actions cannot increase ideal full-game HU
zero-sum NashConv; this is a RELATIVE theorem, not an absolute BR certificate.
"""
import itertools
from collections import OrderedDict
from fractions import Fraction as F
from pathlib import Path
from gto.qualification.call_dominance import Policy as Preflop
from gto.qualification.native_mccfr import digest
from gto.qualification.policy import sha


class Policy(Preflop):
    def __init__(self,base,game,*,native,chance_law='uniform52'):
        super().__init__(base,game,chance_law=chance_law)
        self.native=native;self.cache=OrderedDict()
        self.policy_digest=digest(dict(preflop_completed=self.policy_digest,
            river_source_sha=sha(Path(__file__)),native_binary_sha=sha(Path(native.__file__)),
            kind='terminal-call exact worst-opponent rank with card removal',formal_pass=False))

    def minimum_equity(self,own,board):
        own=tuple(sorted(own));board=tuple(board)
        if len(own)!=2 or len(set(own))!=2 or len(board)!=5 or len(set(board))!=5 or set(own)&set(board) or not set(own+board)<=set(range(52)):raise ValueError('legal own/public cards required')
        if board not in self.cache:
            hands=list(itertools.combinations([c for c in range(52) if c not in board],2))
            ranks={h:self.native.rank7(list(h)+list(board)) for h in hands}
            ordered=sorted(((rank,(1<<h[0])|(1<<h[1])) for h,rank in ranks.items()),reverse=True)
            self.cache[board]=(ranks,ordered)
            if len(self.cache)>4:self.cache.popitem(last=False)
        else:self.cache.move_to_end(board)
        ranks,ordered=self.cache[board];mask=(1<<own[0])|(1<<own[1]);maximum=next(rank for rank,opponent in ordered if not opponent&mask)
        return F(0) if ranks[own]<maximum else F(1,2) if ranks[own]==maximum else F(1)

    def river_gain_lower(self,o):
        if (o.round!=3 or len(o.board)!=5 or len(o.live)!=2 or any(o.dead)
            or any(o.folded) or set(o.actions)!={0,1} or o.remaining[1-o.actor]):return None
        cost=min(o.remaining[o.actor],o.price-o.street[o.actor])
        if cost<=0:return None
        matched=min(o.live[o.actor]+cost,o.live[1-o.actor])
        return self.minimum_equity(o.own,o.board)*F(2*matched,self.config['rules']['bb'])-F(cost,self.config['rules']['bb'])

    def row(self,o,average=False):
        if len(o.live)!=2 or any(o.live[i]+o.remaining[i]+o.dead[i]!=self.config['stacks'][i] for i in (0,1)):raise ValueError('completion game identity')
        lower=self.river_gain_lower(o)
        if lower is not None and lower>0:return [float(a==1) for a in o.actions]
        return super().row(o,average)
