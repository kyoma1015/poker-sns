C isolated adapter (synthetic tests only)
=======================================
multiplayer_residual.py reuses existing multiplayer_scope.OfflineProfile/replay,
NativeGame and actual native state. No old source is changed. B-owned
residual_rollout.py is not imported/edited; its HU leaf law is NOT an N law.

NativeResidualAdapter.pair freezes one common52card deck/action tape and returns
all-seat target/control/residual root netBB Fractions, rake/refund/pot records and
config/policy identity. Required trusted callbacks must recompute the full frozen
strategy/fallback/source digest, not just echo cached strings. Before/after checks
reject mutation/config drift. Native/reference public action and settlement checks
are reused. No real saved policy/asset/checkpoint was opened or evaluated.

finite_joint accepts only positive normalized Fraction-weighted JointDeck objects.
Each is an immutable complete permutation, so holes for labelledN seats are joint,
without replacement, and board starts at2N. The exact identity is vector-wise
E_finite[target]=E_finite[control]+E_finite[residual]. A N-vector is not a HU scalar.
General-sum rake is retained: sum(residual)=(rake_control-rake_target)/BB, not zero.

Independent3seat cashflow: stacks30/22/12, BBante2,5%rake. Live30/20/12:
refund10 toseat0, main38/side16, rake2 frommain. AAseat2 wins36, KKseat1 wins16;
QQseat0 getsrefund10. Exact netchips[-20,-6,24], controlfold[-1,1,0].
A swapped private winner produces netBB[16,-11,-6]. Finite weights1/3,2/3 give
[22/3,-25/3,0]BB. Two initial test expectations were corrected by this independent
cashflow: weighted seat0/2 arithmetic, and an already-allinBB legitimately has no
policy query. Separate6/9 unequal-stack fixtures now cover every acting seat plus
BB-exhausted shortstack cases. Separate passive6/9 paths exercise all rounds0/1/2/3; observations contain only own holes and the correct2N-indexed public board prefix.

Tests: PYTHONPATH=/workspace/poker-sns:/tmp/pr120-residual-release-20261213 QUALIFICATION_BUILD=/tmp/native-qualification python -B /tmp/pr120-residual-release-20261213/test_multiplayer_residual.py
5PASS0.020s after explicit6/9 all-street observation checks.
No training, old48 reevaluation, assetGET/write, integration or approval-SHA change.

UNKNOWN/not provided: true full52 conditional N-private law, conditioning on actual
history/hero reach, nonterminal action/169EV, continuation/abstraction/chance error,
fullnative BR/NashConv, allante/rake profiles, general multiplayer Nash guarantee.
The provider information boundary is checked synthetically, not a proof about an
arbitrary callback that secretly closes over external hidden cards.
