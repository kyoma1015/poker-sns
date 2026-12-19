"""Streaming private-integrated action EV intervals, not native GTO certificates.

One independent public batch is one observation. Public boards within a
systematic batch are dependent; they NEVER count as separate IID samples.
Each batch integrates all legal private pairs and the current fixed policy's
own/opponent reach before forming a conditional ratio. Numerator and mass are
averaged separately: averaging board-conditional EVs is biased for this target.
The statistical claim is conditional on a declared unbiased uniform52 batch law
and exact finite-support integration. Missing native action/continuation,
abstraction and floating arithmetic error remain UNKNOWN.
"""
import math
import numpy as np
from gto.abstract import model

LAW='uniform52-public-board-and-compatible-private-pairs'


def _radius(mean,squares,n,width,delta):
    if n<2:return math.inf
    variance=np.maximum(0.,(squares-n*mean*mean)/(n-1))
    log=math.log(2/delta)
    return np.sqrt(2*variance*log/n)+7*width*log/(3*(n-1))


class Accumulator:
    """Bounded empirical Bernstein/union intervals on normalized joint moments.

    Predeclare max_looks before inspecting evaluation outcomes. Every report
    spends one of those looks, including incomplete/UNKNOWN reports. Calls to
    ``update`` accept a caller-supplied unique independent batch identifier.
    IID/no-reused-final-data is a caller obligation, not inferred from IDs.
    """
    def __init__(self,policy_digest,*,family=.999,max_looks=1,utility=(-50.,50.),
                 batch_law=LAW,law_proved=False,evaluator_identity=None,known_masses=None):
        if not isinstance(policy_digest,str) or not policy_digest:raise ValueError('fixed policy digest')
        if not 0<family<1 or type(max_looks) is not int or max_looks<1:raise ValueError('predeclared family/looks')
        if tuple(utility)!=(-50.,50.):raise ValueError('HU50 net utility proof scope only')
        if batch_law!=LAW or type(law_proved) is not bool:raise ValueError('explicit public chance law')
        self.digest=policy_digest;self.family=family;self.max_looks=max_looks;self.looks=0
        self.utility=tuple(utility);self.batch_law=batch_law;self.law_proved=law_proved
        self.evaluator_identity=evaluator_identity;self.known_masses=known_masses;self.schema=None;self.data={};self.batches=set();self.n=0
        self.bound=np.array([6 if len(label)==2 else 4 if label.endswith('s') else 12 for label in model.CLASSES],dtype=float)/1081.

    def update(self,report,*,batch_id):
        if report.get('policy_digest')!=self.digest:raise ValueError('fixed policy digest changed')
        if not isinstance(batch_id,(str,int)) or batch_id in self.batches:raise ValueError('unique independent batch id')
        if self.known_masses is not None and self.known_masses.get('policy_digest')!=self.digest:raise ValueError('known mass policy identity')
        records=report.get('conditional_action_EV')
        if not records:raise ValueError('joint private/action components required')
        schema={k:(tuple(v['classes']),tuple(v['native_actions']),v['owner']) for k,v in records.items()}
        if self.schema is not None and schema!=self.schema:raise ValueError('history/class/action identity changed')
        pending={}
        for k,r in records.items():
            if tuple(r['classes'])!=tuple(model.CLASSES):raise ValueError('complete169 class identity')
            if self.known_masses is not None:
                known=self.known_masses['records'].get(k)
                if known is None or known.get('native_prefix')!=r.get('native_prefix') or not set(r['native_actions'])<=set(known['legal_native_actions']):raise ValueError('known mass exact public history/actions')
            d=np.asarray(r['history_joint_mass'],dtype=float)
            x=np.asarray(r.get('joint_action_value_bb'),dtype=float)
            if d.shape!=(169,) or x.shape!=(169,len(r['native_actions'])) or not np.all(np.isfinite(x)) or not np.all(np.isfinite(d)):raise ValueError('finite joint moment shapes')
            if np.any(d<0) or np.any(d>self.bound+1e-12) or np.any(x<self.utility[0]*d[:,None]-1e-12) or np.any(x>self.utility[1]*d[:,None]+1e-12):raise ValueError('uniform52 compatible-private/utility bounds')
            pending[k]=(x/self.bound[:,None],d/self.bound)
        # Validate the complete batch before mutating accumulated evidence.
        for k,(x,d) in pending.items():
            if k not in self.data:self.data[k]=dict(x=np.zeros_like(x),xx=np.zeros_like(x),d=np.zeros_like(d),dd=np.zeros_like(d))
            v=self.data[k];v['x']+=x;v['xx']+=x*x;v['d']+=d;v['dd']+=d*d
        self.schema=schema;self.batches.add(batch_id);self.n+=1

    def report(self):
        if self.n<1:raise ValueError('at least one independent batch required')
        if self.looks>=self.max_looks:raise ValueError('predeclared evaluation looks exhausted')
        self.looks+=1;events=sum(169*(len(v[1])+1) for v in self.schema.values())
        delta=(1-self.family)/(self.max_looks*events);out={}
        for k,v in self.data.items():
            x=v['x']/self.n;d=v['d']/self.n
            # The ratio's denominator interval is shared across actions. Do not
            # pretend these actions or the two moments are independent.
            xr=_radius(x,v['xx'],self.n,100.,delta);dr=_radius(d,v['dd'],self.n,1.,delta)
            dlo=np.maximum(0.,d-dr);dhi=np.minimum(1.,d+dr)
            zero=np.zeros(169,dtype=bool)
            if self.known_masses is not None:
                from fractions import Fraction as F
                exact=self.known_masses['records'][k]
                if tuple(exact['classes'])!=self.schema[k][0] or exact['owner']!=self.schema[k][2]:raise ValueError('known mass history/class/owner identity')
                fractions=[F(v) for v in exact['vector_joint_mass_rational']]
                counts=[6 if len(h)==2 else 4 if h.endswith('s') else 12 for h in model.CLASSES]
                fixed=np.array([float(v*F(1081,c)) for v,c in zip(fractions,counts)])
                zero=np.array([v==0 for v in fractions])
                # Directed one-ULP enclosure for exact rational conversion and
                # normalization by the represented bound. Arithmetic in the
                # numerator remains separately UNKNOWN, never certified away.
                dlo=np.nextafter(fixed,-np.inf)
                dhi=np.nextafter(fixed,np.inf)
                dlo[zero]=0.;dhi[zero]=0.;d=fixed
            low=np.full_like(x,-50.);high=np.full_like(x,50.)
            nxlo=np.maximum(-50.,x-xr);nxhi=np.minimum(50.,x+xr)
            good=dlo>0
            for h in np.flatnonzero(good):
                corners=np.stack([nxlo[h]/dlo[h],nxlo[h]/dhi[h],nxhi[h]/dlo[h],nxhi[h]/dhi[h]])
                low[h]=np.maximum(-50.,np.min(corners,axis=0));high[h]=np.minimum(50.,np.max(corners,axis=0))
            point=np.divide(x,d[:,None],out=np.full_like(x,np.nan),where=d[:,None]>0)
            out[k]=dict(owner=self.schema[k][2],classes=list(self.schema[k][0]),native_actions=list(self.schema[k][1]),
                action_EV_bb=[[float(a) if np.isfinite(a) else None for a in row] for row in point],
                statistical_interval_bb=np.stack([low,high],axis=2).tolist(),
                positive_denominator_proved=good.tolist(),
                status=['UNDEFINED_ZERO_REACH_DECLARED_VECTOR_LAW' if z else 'STATISTICAL_INTERVAL' if g else 'UNKNOWN_REACH_OR_DENOMINATOR_PRECISION' for g,z in zip(good,zero)],
                observed_joint_mass=(d*self.bound).tolist(),formal_precision_cells=0)
        return dict(policy_digest=self.digest,independent_batches=self.n,predeclared_max_looks=self.max_looks,
            looks_used=self.looks,family=self.family,union_events_per_look=events,
            batch_law=self.batch_law,uniform52_batch_law_proved=self.law_proved,evaluator_identity=self.evaluator_identity,
            scope='fixed-policy finite-action continuation; joint ratio over target chance only if declared batch law is proved',
            denominator_full_private_integrated=self.known_masses is not None,records=out,formal_precision_cells=0,full_native_BR_upper=None,
            floating_arithmetic_error_upper=None,omitted_size_error_upper=None,continuation_error_upper=None,
            full_target_chance_intervals_valid_if_exact_integration=self.law_proved)


def independent_batch(q,provider,rules,action_nodes,*,audit_stride=101):
    """Existing complete private-vector EV, without unused best-response work.

    Caller builds q from an independently drawn batch and the SAME frozen
    provider. No learning occurs. Native policy audit retains its stated stride;
    a sampled audit is never an all-infoset native equivalence proof.
    """
    from gto.qualification import completed_vector
    if not q.blocks or any(b['weight']<=0 for b in q.blocks) or not math.isclose(sum(b['weight'] for b in q.blocks),1.,abs_tol=1e-12):raise ValueError('normalized positive public batch')
    return completed_vector.measure(q,provider,rules,audit_stride=audit_stride,
        action_nodes=action_nodes,best_response=False,conditional_components=True)


def preflop_masses(provider,rules,contexts):
    """Full52 private removal/ranges, without future board sampling.

    A preflop public history depends only on each seat's own hole and public
    actions. Integrate all1326*1225 legal ordered seat pairs (1624350), using
    exact rational inclusion/exclusion. The policy sees NO opponent hole or
    future board. Report float-vector and actual53-bit cumulative-choice laws
    separately; their discrepancy is not silently discarded.
    """
    import itertools
    from fractions import Fraction as F
    from gto.qualification.native_mccfr import betting
    from gto.qualification.policy import act
    from gto.qualification.public_response import observe
    holes=list(itertools.combinations(range(52),2));index={h:i for i,h in enumerate(holes)}
    classes=[model.CLASSES.index(model.hand_class([model.card_name(c) for c in h])) for h in holes]
    grid=1<<53
    def cdf_probabilities(values):
        prev=0;total=0.;out=[]
        for i,p in enumerate(values):
            total+=float(p)
            threshold=grid if i==len(values)-1 else min(grid,max(0,math.ceil(F.from_float(total)*grid)))
            out.append(F(max(0,threshold-prev),grid));prev=threshold
        if sum(out)!=1:raise ValueError('served CDF probability law')
        return out
    records={}
    for name,history in contexts.items():
        b=betting(rules);r=[[F(1)]*1326 for _ in (0,1)];served=[[F(1)]*1326 for _ in (0,1)]
        maxrow=F(0)
        for action in history:
            if b.done or b.round!=0 or b.actor is None:raise ValueError('preflop decision history only')
            p=b.actor
            for i,h in enumerate(holes):
                o=observe(b,h,[]);row=np.asarray(provider.row(o,True),dtype=float)
                if row.shape!=(len(o.actions),) or not np.all(np.isfinite(row)) or np.any(row<0) or np.any(row>1) or not math.isclose(float(row.sum()),1.,abs_tol=1e-12):raise ValueError('normalized private-only served row')
                if action not in o.actions:raise ValueError('legal native preflop history')
                exact=[F.from_float(float(v)) for v in row];maxrow=max(maxrow,abs(sum(exact)-1));at=o.actions.index(action)
                r[p][i]*=exact[at];served[p][i]*=cdf_probabilities(row)[at]
            act(b,action)
        if b.done or b.round!=0 or b.actor is None:raise ValueError('preflop target decision required')
        owner=b.actor
        def marginal(reaches):
            opp=reaches[1-owner];total=sum(opp);card=[F(0)]*52
            for (a,c),v in zip(holes,opp):card[a]+=v;card[c]+=v
            mass=[F(0)]*169
            for i,(a,c) in enumerate(holes):
                compatible=total-card[a]-card[c]+opp[i]
                if compatible<0:raise ValueError('exact card-removal marginal')
                mass[classes[i]]+=reaches[owner][i]*compatible/F(1624350)
            return mass
        exact=marginal(r);actual=marginal(served)
        records[str(name)]=dict(owner=owner,classes=list(model.CLASSES),native_history=list(history),
            native_prefix=[list(h[:3]) for h in b.history],legal_native_actions=list(observe(b,holes[0],[]).actions),
            vector_joint_mass_rational=[str(v) for v in exact],served53_joint_mass_rational=[str(v) for v in actual],
            vector_zero_reach=[v==0 for v in exact],served53_zero_reach=[v==0 for v in actual],
            max_abs_vector_served53_mass_difference=str(max(abs(a-c) for a,c in zip(exact,actual))),
            max_row_rational_normalization_residual=str(maxrow))
    return dict(policy_digest=provider.policy_digest,private_pairs=1624350,public_future_cards_used=False,
        exact_rational=True,records=records,scope='HU50 preflop full52 reach; float-vector and served53 CDF distinct',
        full_native_BR_upper=None,formal_precision_cells=0)
