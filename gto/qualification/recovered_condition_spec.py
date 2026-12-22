"""Recovered 2026-10-11 owner numeric conditions / 2026-10-12 workbook.

Source is the preserved PokerID_プリフロップソルバー比較.xlsx, 合法サイズ
sheet, 15,600 enumeration rows, SHA256 recorded below. This recovers numeric
sets, not completed training, original per-seat stack allocation, or a full
strategy certificate. No source workbook upload. No legal-action pruning.
"""
from fractions import Fraction as F
import math
STACKS=(5,6,7,8,9,10,12,15,20,25,30,40,50,60,80,100,125,150,200,300)
OPEN=tuple(map(F,('2','2.2','2.5','3','4')))
THREEBET=tuple(map(F,('2.5','3','3.5','4','4.5','5')))
FOURBET=tuple(map(F,('2','2.25','2.5','2.75','3')))
RAKE=((F(0),None),*((r,c) for r in (F(1,20),F(1,10)) for c in (5,10,None)))
WORKBOOK_SHA256='f38031513c63d246ec28bc473e1347d676c9534f970c1d3d8576230b8112d6dd'
PROVENANCE=dict(owner_stack_values_date='2026-10-12 JST',
                workbook='PokerID_プリフロップソルバー比較.xlsx',
                sheet='合法サイズ',rows=15600,sha256=WORKBOOK_SHA256,
                status='numeric sets recovered; research source comparison, not strategy qualification')
UNRESOLVED=('authoritative per-seat unequal-stack allocation and context mapping',
            'confirmation of full RFI sizing / raise-to and all-in semantic coverage by stage',
            'complete five-bet continuation sizes beyond recorded shove query',
            'exact-condition policy coverage and continuation/BR/EV validation')

def targets():
    two=OPEN
    three=tuple(x*y for x in two for y in THREEBET)
    four=tuple(x*y for x in three for y in FOURBET)
    return two,three,four

def minimum_exact_bb_chips():
    # SB half-blind and every listed multiplication are exact integer chips.
    return math.lcm(2,*(x.denominator for stage in targets() for x in stage))

def target_action(target_bb,bb):
    if type(bb) is not int or bb<=0 or bb%2:
        raise ValueError('positive even integer BB units required')
    if not isinstance(target_bb,F) or target_bb<=0:
        raise ValueError('exact rational positive raise-to amount')
    v=target_bb*bb
    if v.denominator!=1:raise ValueError('fractional chip target; do not round')
    return int(v)+2

def map_targets(values,*,bb,legal_actions,stack_cap_chips):
    """Report each configured raise-to target against full native legal list.
    No conversion of invalid over-cap sizes to all-in; explicit all-in separate.
    All original native legal actions retained in result for deviation evaluation.
    """
    if type(stack_cap_chips) is not int or stack_cap_chips<=0 or not legal_actions:
        raise ValueError('actual native cap and legal actions required')
    legal=tuple(legal_actions)
    if any(type(x) is not int or x<0 for x in legal) or len(set(legal))!=len(legal):
        raise ValueError('unique native legal actions')
    out=[]
    for v in values:
        a=target_action(v,bb)
        status='OVER_CAP' if a-2>stack_cap_chips else ('LEGAL' if a in legal else 'NOT_LEGAL_IN_STATE')
        out.append(dict(target_bb=str(v),action=a,status=status))
    jam=stack_cap_chips+2
    return dict(configured=out,all_in=dict(action=jam,status='LEGAL' if jam in legal else 'NOT_LEGAL_IN_STATE'),
                all_native_legal_actions=list(legal),formal_pass=False)

def receipt():
    sizes=targets()
    return dict(provenance=PROVENANCE,stacks_bb=list(STACKS),open_bb=list(map(str,OPEN)),
        threebet_multipliers=list(map(str,THREEBET)),fourbet_multipliers=list(map(str,FOURBET)),
        fourbet_all_in=True,fivebet_shove_query=True,minimum_exact_bb_chips=minimum_exact_bb_chips(),
        raw_size_combinations=[len(x) for x in sizes],cash_rake=[dict(rate=str(r),cap_bb=c) for r,c in RAKE],
        ante_modes=['no ante','BB ante'],players=[2,3,4,5,6,7,8,9],
        unresolved=list(UNRESOLVED),formal_pass=False,formal_acceptance_complete=0)
