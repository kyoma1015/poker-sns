# Nonterminal EV decomposition after the independent audit — 2026-12-11

Initial release remains BLOCKED0/12,qualified RFI0/3bet0. No change to2–9players,
20stacks/allpositions/RFI+3bet/possible4bet/169frequencies-EV/modes/ante/rake/
unequal stacks or unapproved A1–A7. Published basea79e7bd… is preserved.

The user independently aggregated original run48682735893:65/65jobs,52/52units,
Jam1014/1014,Fold1014/1014,nonFold/nonJam84838evaluated but0precision,0residual
rollouts,5213574227additionalJam samples,5817554003total,512BRdeals. Reported
BRgain UPPER bounds80.04535289242679/86.29873030290379/79.05297215114875/
75.58053138148593BB are not observed exploit gains or formal quality. We only
read-verified65job SUCCESS; this lane did not repeat aggregate/evaluation cells.

## Working implementation, not a change to the completed fixed plan

nonterminal_ev.decompose() forces ONE legal non-Fold/non-Jam action, then sums
positive-probability preflop public branches exactly, using rational normalized
emitted rows and native integer-chip settlement. It factors hero/opponent private
reach and removes both own-card blockers. Immediate opponent folds AND later
hero folds are integrated, instead of all non-immediate folds being sent to a
±50BB rollout. Terminal/frontier masses must exactly partition original reach.
Budgets bound public expansions/edges/response rows. Cooperative time expiry
keeps the WHOLE unexpanded response distribution in the frontier; setup timeout
publishes no normalized EV. A hostile callback still needs caller process timeout.

Target actual includes hero's own sequence reach. Target counterfactual explicitly
omits it, matching the older fixed_action_ev posterior definition. These are not
interchangeable. Actual own-zero reach remains null. No fold fallback is inserted
for unknown histories. Missing provider responses fail, while true unexpanded
postflop leaves remain UNKNOWN. Caller-supplied uniform intervals remain conditional
on the caller's proof, and a supplied point interval is not relabeled native-exact.
Physical fallback presence is reported even when only some leaves get supplied
bounds. Exact arithmetic here does not certify native RNG/CDF execution error.

All-in continuations expose native matched-pot coefficients, including short
all-in/refund. rank_prefix_numerators integrates all compatible private pairs
using rank/tie/card-prefix sums. board_components returns a uniform-public-board
component, NOT full-chance precision; full remaining postflop mass keeps the full
sample null. Importance-scaled board sample support is explicitly wider than
physical utility and is NOT clipped to[-50,50]. Shared action components reuse
one board/rank vector; already analytically terminal actions use ZERO board
vectors. Rules/profile/prefix/digest/native/helper identity must match for sharing.
No strategy is transferred between stacks/profiles.

Nonterminal frontier analyze() combines omitted_raise/continuation tags by shared
infoset BR after hidden chance/opponent reach integration. Finite improved-uniform
interval candidates are ranked by outward-certified BR UPPER reduction, not width
alone or true-error decrease. Priority work is bounded; no unrestricted84size sweep.
Complete native/allchance/source continuation bounds remain UNKNOWN.

profile_resources provides explicit proposed-grid/position query counts, complete
immutable-result identities, analytical/shared work counts, residual-width sample
planning, CPU/row/storage gates and finite campaigns.20stack labels×2placeholder
profiles×8seatcounts=320equal-stack configurations and1760position queries is only
a counting fixture, not an approved profile matrix or320independent seat solves.
Old9max measured row reductions91.64/91.67% at64updates and30CPU238/233updates
are prior saved data, not new learning or RSS savings. Full-quality iterations,
profile-specific residual mass, serialized storage, cache-miss latency and total
initial-release resources remain UNKNOWN. No completion date or paid resources.

## New independent evidence

25new tests PASS17.456s (exact command in fixtures.json). Native/public/private
information checks, actual-vs-CF zero reach, strict partition, timeout integrity,
short all-in/refund, shared ranks and caller-evidence flags are covered.
New fixed-policy fixture, same2expanded nodes:100BB width→50BB by mass/cost
priority; fully resolved preflop terminal fixture100BB→0 without sampling.
Native rank/dense1,070,190legalprivate-pair oracle matches exact rank-prefix for
all169classes. Private-sum CPU0.014230vs0.737381s(~51.8x in this fixture); both
exclude rank preparation/compile. No universal speedup or original-policy cell
precision is inferred. Another finite oracle upper3.75vs clairvoyant5.25, width3
cut improves upper0.75 while width12cut improves0; joint tag bound2vs tag-sum3.
Those are finite fixture bounds, never complete NLH quality certificates.

## Concrete next original-policy pilot — PREPARED, NOT EXECUTED

nonterminal_eval_plan:12action/context units,48actual class/action cells across
both frozen digests. RFI Call/root10.5BB; vs-open3.5BB Call/minraise6BB;
vs3bet10.5BB Call/minraise18BB. LabelsAA/AKs/72o/K7s. Native legality is unit-tested.
8nodes/128edges/12000response rows/20cooperative seconds per callback. No boards,
Jam/Foldcells, optimizer or storage IO. The restored authorized caller MUST supply
actual arrays/RNG-unchanged verification; setup timeout staysnull, not inventedEV.
This pilot is callable with an already-authorized restored provider. It is NOT
hooked into the successful52unit dispatcher, no authorization variable was changed,
and no new private-read workflow/permission was created. Do NOT re-run the old52
plan by moving its approvedSHA. The independent audit lane must review/authorize
a separate nonterminal-only restored call before reporting original-policy gains.

No protected snapshot bytes were read, source policy modified, research strategy
trained, original Jam/Foldcell recomputed or registry data published. Existing36
Draft assets/numeric snapshots are preserved. No production/SQL/main/deploy/SSO/
fee/force-push/delete. Cloud~30MBfree; use small Git Data API source transactions,
not the previously rejected large fetch. Local source overlay is separate from
oldfe87preservation checkout. Npm/browser QA not applicable: no product UI change.
