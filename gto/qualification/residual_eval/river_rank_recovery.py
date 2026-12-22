"""Lossless evaluator-only river dominance short circuit; no policy or asset writes.

The frozen provider computes minimum equity over every legal opponent hand.
An opponent strictly beating the hero is a sufficient witness that the minimum
is zero. Otherwise all compatible opponents MUST be checked, including ties.
The exact existing Policy.row and superclass fallback remain the only row
selectors. The original provider, its digest, arrays, RNG and cache are not
modified. No hidden/opponent sample or future card enters this calculation.
"""
from collections import OrderedDict
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import hashlib

from gto.qualification import nut_completion, call_dominance

CONTEXTS=('rfi','vs_open3')
PROVIDER_SHA='b0a934563ade118ddf1a0524dd14ae6db94f6f6ac205ff8add66f13baba8572e'
PARENT_SHA='2bc61b164f90bd296655914b435c36a7c6edebb28fb50d56dedbcfa0d204f037'
CACHE_LIMIT=64


def _sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def manifest():
    return dict(algorithm='exact-native-river-worst-opponent-early-witness-v1',contexts=list(CONTEXTS),
        source_SHA=_sha(__file__),provider_source_SHA=PROVIDER_SHA,parent_source_SHA=PARENT_SHA,
        cache_entries=CACHE_LIMIT,policy_digest_unchanged=True,global_mass_credit=False)


def minimum_equity(native,own,board):
    own=tuple(sorted(own));board=tuple(board)
    # Identical legal-card precondition to original minimum_equity.
    if len(own)!=2 or len(set(own))!=2 or len(board)!=5 or len(set(board))!=5 or set(own)&set(board) or not set(own+board)<=set(range(52)):
        raise ValueError('legal own/public cards required')
    # Native comparison is identical to the original ordered rank vectors.
    # Descending physical card order prioritizes high ranks without weighting,
    # pruning, projecting, or assuming any opponent range.
    rank=native.rank7(list(own)+list(board));blocked=set(own+board)
    tie=False
    for h in combinations((c for c in range(51,-1,-1) if c not in blocked),2):
        other=native.rank7(list(reversed(h))+list(board))
        if other>rank:return F(0)
        if other==rank:tie=True
    return F(1,2) if tie else F(1)


class _View(nut_completion.Policy):
    """Evaluator-local view reuses original row implementation and frozen base."""
    def minimum_equity(self,own,board):
        key=(tuple(sorted(own)),tuple(board))
        if key in self._river_memo:
            self._river_memo.move_to_end(key);return self._river_memo[key]
        result=minimum_equity(self.native,*key)
        self._river_memo[key]=result
        if len(self._river_memo)>CACHE_LIMIT:self._river_memo.popitem(last=False)
        return result


def bind(native,policy):
    # Fail closed for a substituted provider, monkey-patched instance, or
    # digest/source drift. The normal child/parent identity and array/RNG
    # witnesses still wrap all evaluation draws.
    if (_sha(nut_completion.__file__)!=PROVIDER_SHA or _sha(call_dominance.__file__)!=PARENT_SHA
        or type(policy) is not nut_completion.Policy or policy.native is not native
        or any(name in vars(policy) for name in ('row','minimum_equity','river_gain_lower'))):
        raise ValueError('exact pinned frozen river provider required')
    view=object.__new__(_View)
    view.__dict__.update(vars(policy))
    view.cache=OrderedDict() # never share mutable provider memoization
    view._river_memo=OrderedDict()
    return view
