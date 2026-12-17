# PR120 deterministic integration / conditional native bounds

Base fb05b0e52ce1a3cda81a8826a247f76a66c5d289. PR comment7741853394 correctly
identified a nonzero finite-sample confidence floor even at zero variance. This
candidate closes deterministically enumerated branches, rather than spending more
samples under the same100BB range. Kept on a separate branch; no PR120 ref,
approval variable, protected evaluation, optimizer step or release asset changed.
The previous c82a2ad kernel was already integrated; it is reused, not recreated.

## Acceptance criteria before changes
- Native remaining-card law and positive fixed-policy branches are integrated
  with exact rational mass/cashflow. Terminal mass + residual mass =1 exactly.
- Resource stops give no certified EV/support; observed extrema are not used as
  bounds for unvisited branches. Zero reach cannot be invented as zero EV.
- Conditional BR retains hidden-chance/opponent integration before shared-infoset
  max, and all native legal actions in the enumerated subgame.
- Ledger support is conditional on a globally check-only policy proof, never a
  BR envelope. Reference rules/public ledger must match real native state.
- Rational-to-binary policy conversion must be bounded uniformly over owner
  strategies, not by fixed-policy statistical confidence intervals.
- No new learning/profile adoption/normal registry data; full-release scope stays.

## Implemented
1. residual_eval/deterministic_continuation.py: bounded streaming traversal of a
   declared conditional private law, all remaining native card chance actions and
   every positive fixed-policy action. Exact terminal cashflow/moments, bounded
   row cache, native/public replay, card removal, source/provider identity and
   witness checks. A completed traversal returns exact EV and certified payoff
   support; incomplete traversal only reports exact known/residual masses, with
   EV/support=None. Requires a pure frozen provider and correct actual posterior
   supplied by the outer caller. Outer process deadline/RAM guards remain needed.
2. Joint optional public_prefix/public_board permits exact conditional roots.
   Defaults and all later solver methods are preserved. turn_rivers() covers all
   44 river cards given fixed private4/turn4, and all native action continuations
   through integer settlement, infoset BR and error propagation. Conditional
   chance error0 is NOT global fullchance error0. Proof hashes bind claims/source.
3. ledger_continuation_support.py: sidepots/refunds/dead ante/rake and unequal
   stacks under no-extra-investment checkdown. Extreme ranks bound all showdown
   ranks/ties; strict game/rules/price/actor/history/ledger parity. Global future
   check-only support remains an explicit caller obligation.
4. rational_policy_envelope.py: exact row/chance TV, uniform coupling max-path
   bounds for opponent-only BR and all-seat baseline EV. The bound survives
   strategic sup. Corrected gain/all-owner finite gain-sum intervals, canonical
   target/source binding, bounded large-rational wire; only aggregate errors
   leave the helper. No multiplayer Nash convergence claim.

## Measured evidence (new native/synthetic models only)
20 regressions PASS,0 failure/error/skip. CPU2.1252s,wall2.1278s,
process-lifetime peak RSS66660KiB. Exact command/module list is in validation.json.
- HU50 fixed-checkdown / one declared private pair / known flop:
  1980 ordered turn-river outcomes,6078nodes; EV412/495BB,point interval;
  residual mass0; payoff support[-1,1]BB; CPU1.4911s.
  Independent990 unordered checkdown-board oracle agrees. This is NOT the
  protected frozen policy or a formal-precision cell.
- Turn example:44rivers,135nodes,EV10/11BB,variance21/121,residual0.
- Conditional all-action BR example:44worlds/17nodes,BR0.25/0.5BB;
  unilateral gains0.40625/0.34375BB. These are uniform-fixture strategy metrics,
  NOT BR measurements for the checkdown example or original policy digest.
- Ledger example:120BB physical payoff width becomes4BB under the explicit
  checkdown condition; global policy proof is not inferred from sampled rows.
- Fixed-policy exact continuation matches native settlement for2 through9seats
  with unequal stacks,BBante and rake. No formal20stack values are adopted.

## Boundaries / next integration
Global native BR/NashConv, initial private/chance law, global omitted-size,
abstract/continuation uniform error remain UNKNOWN. Formal0/12,RFI0/3bet0 and
formal EV precision0 remain. The independently reported original12/24accepted,
11EV and widths9.57–25.63BB were not re-evaluated here.
Independent side owns actual evaluation wiring, evaluator plans and integration
quality audit. Its c86bb156a7321b9ef47f283a00919ae1b634c6b7 changes do not overlap
these9source paths; this candidate is NOT merged into that head. New source needs
review and explicit integration/evaluation authorization. Existing full-source,
array/RNG/digest,reach and registry gates must wrap these mathematical kernels.
A1–A7,all2–9/20stack/positions/RFI/3bet/4bet goals,old assets/research/HU1BB retained.
