"""Isolated candidate: reuse exact nonterminal leaf mass across public boards.

No optimizer, native deal rollout, IO, registry or original-policy evaluation.
Only board-independent algebra is cached. No width, precision or policy change.
Caller must still prove board law and continuation bounds; formal precision0.
"""
import copy,hashlib,json
from fractions import Fraction as F
from types import SimpleNamespace
from gto.qualification import nonterminal_ev as n


class Prepared:
    def __init__(self,analysis):
        # Own an immutable-by-convention numeric copy; later mutation of the
        # live decomposition cannot silently mix old masses with new ranges.
        self.digest=analysis.digest;self.target=analysis.target
        self.identity=copy.deepcopy(analysis.identity)
        self.groups={k:tuple(tuple(h) for h in hs) for k,hs in analysis.groups.items()}
        self.den={k:F(v) for k,v in analysis.den.items()}
        self.terminal={k:F(v) for k,v in analysis.terminal.items()}
        self.leaves=[];self.unknown={k:F(0) for k in self.groups};self.width=self.unknown.copy()
        self.opp_maps=[];total={k:F(analysis.terminal_mass[k]) for k in self.groups}
        for leaf in analysis.leaves:
            own={tuple(h):F(v) for h,v in leaf.own.items()}
            opponent=tuple(F(v) for v in leaf.opponent)
            mass=n.weighted_mass(self.groups,analysis.pairs,opponent,own)
            coeff=None if leaf.coefficients is None else tuple(F(v) for v in leaf.coefficients)
            saved=SimpleNamespace(kind=leaf.kind,coefficients=coeff,own=own)
            self.leaves.append(saved);self.opp_maps.append(dict(zip(analysis.pairs,opponent)))
            for k in self.groups:
                total[k]+=mass[k]
                if leaf.kind=='allin_showdown':
                    if coeff is None or len(coeff)!=2:raise ValueError('complete all-in ledger')
                    self.width[k]+=mass[k]*max(abs(coeff[0]),abs(sum(coeff)))
                else:self.unknown[k]+=mass[k]
        if total!=self.den:raise ValueError('exact terminal/frontier mass partition')
        self.signature=hashlib.sha256(json.dumps(dict(identity=self.identity,groups=self.groups,den=self.den,terminal=self.terminal,leaves=[dict(kind=l.kind,coefficients=l.coefficients,own=sorted(l.own.items()),opponent=sorted(o.items())) for l,o in zip(self.leaves,self.opp_maps)]),sort_keys=True,default=str).encode()).hexdigest()

    def from_block(self,block):
        """Exactly the existing component output; no new sampled mean or CI."""
        holes=[tuple(map(int,h)) for h in block['holes']]
        raw={k:F(0) for k in self.groups}
        for leaf,opponent in zip(self.leaves,self.opp_maps):
            if leaf.kind!='allin_showdown':continue
            values=n.rank_prefix_numerators(holes,block['ranks'],leaf.own,opponent,self.groups,*leaf.coefficients)
            for k in raw:raw[k]+=values[k]
        rows={}
        for k,z in self.den.items():
            if not z:rows[k]=dict(sample=None,unknown_mass=None);continue
            fixed=self.terminal[k]/z;v=fixed+n.RATIO*raw[k]/z;d=n.RATIO*self.width[k]/z
            if not fixed-d<=v<=fixed+d:raise ValueError('board component support')
            rows[k]=dict(sample=str(v) if self.unknown[k]==0 else None,known_component_sample=str(v),analytic_terminal_EV=str(fixed),showdown_board_component=str(n.RATIO*raw[k]/z),unknown_mass=str(self.unknown[k]/z),sample_support=[str(fixed-d),str(fixed+d)],complete_action_sample=(self.unknown[k]==0))
        return dict(policy_digest=self.digest,target=self.target,rows=rows,ranked_hands=len(holes),board_vectors=int(bool(holes)),allin_leaves=sum(l.kind=='allin_showdown' for l in self.leaves),board_law_required='uniform public five cards; private card removal integrated',exact_arithmetic='rational private integration; native rank primitive required',original_policy_precision_cells=0,formal_precision_cells=0,full_native_BR_upper=None)
