"""Exact fixed-policy EV partition enclosure, with explicit proof boundary.

This combines verified *conditional mean* bounds, not sample ranges inferred
from observed minima/maxima. A trusted independent verifier must bind every
accepted bound to its exact stratum identity and mass. Unverified/missing
strata retain their full physical interval. No solver or registry promotion.
"""
from fractions import Fraction as F
import hashlib
import json
from . import rational_wire as wire


MAX_STRATA = 129
MAX_CERTIFICATES = 129


def number(x):
    if type(x) not in (str, int, F):
        raise ValueError('exact rational required')
    return wire.parse(x)


def key_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def prepare(identity, *, denominator, terminal_mass, terminal_value, masses, physical_support):
    """Prepare immutable-by-content exact mass plan before evidence selection."""
    required = {'policy_digest', 'source_sha256', 'build_sha256', 'config_sha256', 'prefix', 'action', 'label', 'target'}
    if not isinstance(identity, dict) or set(identity) != required or identity['target'] != 'actual':
        raise ValueError('exact actual conditional EV identity required')
    for k in ('policy_digest', 'source_sha256', 'build_sha256', 'config_sha256'):
        x = identity[k]
        if type(x) is not str or len(x) != 64 or any(c not in '0123456789abcdef' for c in x):
            raise ValueError('exact SHA256 identity required')
    if type(identity['action']) is not int or identity['action'] < 0 or not isinstance(identity['prefix'], (list, tuple)) or any(type(a) is not int or a < 0 for a in identity['prefix']):
        raise ValueError('explicit native action history required')
    if not isinstance(identity['label'], str) or not identity['label'] or len(identity['label']) > 3:
        raise ValueError('explicit hand class required')
    z, tm, tv = map(number, (denominator, terminal_mass, terminal_value))
    a, b = map(number, physical_support)
    if not a < b or not 0 <= tm <= z or not a * tm <= tv <= b * tm:
        raise ValueError('exact terminal contribution outside physical support')
    if not isinstance(masses, dict) or len(masses) > MAX_STRATA or any(type(k) is not int or k < 0 for k in masses):
        raise ValueError('bounded unique frontier leaf ids')
    m = {k: number(v) for k, v in masses.items()}
    if any(v <= 0 for v in m.values()) or tm + sum(m.values(), F(0)) != z:
        raise ValueError('complete exact mass partition required')
    body = dict(identity=dict(identity, prefix=list(identity['prefix'])), denominator=wire.text(z), terminal_mass=wire.text(tm), terminal_value=wire.text(tv), physical_support=list(map(wire.text,(a,b))), masses={str(k):wire.text(v) for k,v in sorted(m.items())})
    return dict(body, plan_sha256=key_hash(body))


def from_mixture(identity, mixture, *, physical_support):
    """Use the already independently partition-checked ResidualMixture mass law.

    Callers must establish the mixture's actual native/source provenance. This
    bridge neither runs a policy nor proves a caller's supplied identity.
    """
    if identity.get('policy_digest') != mixture.digest or identity.get('label') != mixture.label:
        raise ValueError('mixture policy/hand identity mismatch')
    if mixture.terminal_mass + mixture.residual != mixture.z or sum(mixture.mass.values(), F(0)) != mixture.residual:
        raise ValueError('mixture mass partition mismatch')
    return prepare(identity, denominator=mixture.z, terminal_mass=mixture.terminal_mass,
                   terminal_value=mixture.terminal, masses=mixture.mass, physical_support=physical_support)


def enclose(plan, certificates, *, verify, max_family_error='1/1000', width_goal='1/10'):
    """Combine deterministic or simultaneous confidence intervals exactly.

    verify(record) must establish external provenance AND coverage of the
    conditional mean for the entire stratum (not a finite fixture). A return
    of False leaves no result; it is not silently treated as missing evidence.
    Family error is a conservative union bound even with dependent strata.
    The budget is for this cell only: a full multi-cell family must separately
    allocate error across cells. This result cannot admit any registry entry.
    """
    if not callable(verify):
        raise ValueError('independent evidence verifier required')
    if not isinstance(plan, dict) or set(plan) != {'identity','denominator','terminal_mass','terminal_value','physical_support','masses','plan_sha256'}:
        raise ValueError('exact partition plan shape')
    canonical = prepare(plan['identity'], denominator=plan['denominator'], terminal_mass=plan['terminal_mass'], terminal_value=plan['terminal_value'], masses={int(k):v for k,v in plan['masses'].items()}, physical_support=plan['physical_support'])
    if canonical != plan:
        raise ValueError('partition plan changed')
    plan = canonical
    risk, goal = map(number, (max_family_error, width_goal))
    if not 0 < risk < 1 or goal <= 0:
        raise ValueError('positive precision and error limits required')
    if not isinstance(certificates, (list,tuple)) or len(certificates) > MAX_CERTIFICATES:
        raise ValueError('bounded certificate collection required')
    z, tm, tv = map(number, (plan['denominator'],plan['terminal_mass'],plan['terminal_value']))
    a,b = map(number,plan['physical_support'])
    leaves = plan['masses']; accepted = {}; risk_used=F(0)
    for c in tuple(certificates):
        if not isinstance(c,dict) or set(c) != {'plan_sha256','leaf_id','mass','interval','family_error','kind','evidence_sha256'}:
            raise ValueError('exact continuation certificate shape')
        k=c['leaf_id']; ev=c['evidence_sha256']
        if type(k) is not int or str(k) not in leaves or k in accepted or c['plan_sha256'] != plan['plan_sha256'] or number(c['mass']) != number(leaves[str(k)]):
            raise ValueError('certificate must bind same stratum and mass')
        if type(ev) is not str or len(ev)!=64 or any(x not in '0123456789abcdef' for x in ev):
            raise ValueError('explicit evidence digest')
        l,h=map(number,c['interval']); d=number(c['family_error'])
        if not a<=l<=h<=b or c['kind'] not in ('deterministic','confidence') or not (d==0 if c['kind']=='deterministic' else 0<d<1):
            raise ValueError('invalid continuation bounds or risk')
        # Pass an independent copy to the verifier, preventing caller mutation
        # of the local arithmetic after the proof check.
        if verify(json.loads(json.dumps(c,allow_nan=False))) is not True:
            raise ValueError('continuation evidence not independently verified')
        accepted[k]=(l,h,d,ev); risk_used+=d
    if risk_used>risk:
        raise ValueError('combined family error exceeds declared budget')
    if not z:
        return dict(status='ZERO_ACTUAL_REACH',interval=None,width=None,formal_pass=False,ordinary_registry_admission=False)
    lo=hi=tv; unknown=F(0); parts=[]
    for s,w in leaves.items():
        k=int(s); w=number(w)
        if k in accepted:
            l,h,_,ev=accepted[k]
        else:
            l,h,ev=a,b,None;unknown+=w
        lo+=w*l;hi+=w*h
        parts.append(dict(leaf_id=k,conditional_mass=wire.text(w/z),width_contribution=wire.text(w*(h-l)/z),evidence_sha256=ev))
    lo/=z;hi/=z
    return dict(status='FIXED_POLICY_ENCLOSURE',plan_sha256=plan['plan_sha256'],interval=list(map(wire.text,(lo,hi))),width=wire.text(hi-lo),unverified_mass=wire.text(unknown/z),family_error_upper=wire.text(risk_used),proposed_width_met=hi-lo<=goal,all_strata_have_evidence=not unknown,parts=parts,formal_precision_cells=0,formal_pass=False,ordinary_registry_admission=False,full_native_BR_upper=None)
