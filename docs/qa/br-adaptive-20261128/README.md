# BR-guided refinement + native adaptive support — release BLOCKED

Continued from ca4b6075b4ef5b7ec1fef9cc679004793ba88224. Initial work Nov28,
Cloud resumed Dec3 UTC with actual untracked code/data intact. New runtime was
starting/offline then ready; no automated resume service is claimed.
Full initial release2..9 players/20stacks/allpositions/RFI+3bet/(4bet)/169mix+EV/
MTT/ring/ante/rake/unequal retained. A1..A7 proposals are unchanged/unapproved.
HU50 is only a milestone. No ordinary registry entries, formal0/12, RFI0/3bet0.
No production/SQL/mainmerge/deploy/SSO/billing/force/history rewrite.

## Solver implementation and controlled comparison

Same active private-vector CFR+ kernel and13-stratum fresh public-board stream.
`br_refine.py` uses bottom-up fine-information BR continuation CF values against
frozen opponent sigma, exact finite-catalog chance/card removal/opponent reach.
The current player's own sigma reach is diagnostic, not a spurious extra CF
multiplier. Causal made-rank/draw/nut-suit blocker features and full own selected
history remain. Local Jensen residuals are NOT additive global BR upper bounds.
Cost proxy counts additional active feature groups. Only top8 cells/seed were
selected; this narrow pilot is not proof that refinement generally cannot work.

`reset_only` resets the corresponding coarse owner rows/own descendants with
exact old frozen behavior as prior, without extra information. New fine rows
startR/A0; unchanged rows retain actual optimizer history. Fresh chance prefixes
and4-update comparisons are exact. The separate45CPU threshold stops at a
complete batch: actual budgets45.8..56.1seconds, different complete-update counts;
do not describe those actual times as identical. Independent final matches
control/reset/refined update counts before paired native comparison.

Development4-update physicalBR NC (control/reset/refined):
seed1 4.423445117 /4.423411879 /4.423494080;
seed2 3.965223024 /3.965272219 /3.965211248.
No >=.01BB improvement gate; no90CPU refinement expansion or adoption.

## Actual legal-size support and minimum warm correction

All87 omitted root sizes were probed on1024 fresh development worlds/seed.
Generic gain-proxy/budget selector chose native action11(4.5BB) both seeds;
not a hand-coded size exception. Broad development intervals are not safety.
Root12/99->13/99;86raises remain omitted. Native public nodes3923->4436.
Every old1707decision history/action and causal key prefix was preserved exactly
(metadata audit and initial128worlds/seed on-policy equality). New off-tree
responses are explicitly supported, legal and jointly trained, never blanketfold.

The cold expansion reset all optimizer history and used uniform priors at NEW
public histories. Initial selfplay equality does not prevent large BR gain on
new branches. Cold4-update finite fineNC11.545044/10.927183 was poor.
`support_warm.py` is the minimum correction: copy common-action R/A/visits by
public history + causal key + action, never by shifted node number. New actions
and new public rows have zero historical counters. This is explicit warm
initialization in a NEW game, not a claim that unobserved new-action regrets
were learned historically. All old actions remain; no hidden mass projection.
New public-history priors are explicit uniform on supported legal actions,
including native serving, so training/evaluation defaults agree. Their quality
is unverified. Unknown public histories outside support retain protected Sparse.
No transfer between different stack/rake/ante/profile configurations was done.

Warm selection fineNC:
seed1 10.182896->7.098432(4updates)->6.661673(48.36CPU)->5.541287(94.19CPU);
seed2 9.911233->7.232550(4updates)->6.584628(54.32CPU)->4.919821(95.23CPU).
Only warm passed the predeclared development extension screen. Final uses10
updates and matched cold10updates/same chance prefix; budgets are reported.
Warm remains a research candidate, not a normal GTO registry entry.

## Independent final / proof scope

Training, priority selection and final are distinct: development catalog
17170101+seed, chance17170201+seed; final catalog17170301+seed and native17170401,
32768 common paired worlds/seed. Native data are independent of training and
selection; the two policy seeds share evaluation worlds for CRN pairing.
No final data selected/retrained candidates. Final datasets must never select
future candidates.300 preallocated native events, familyconfidence99.9%.
Restricted NC, fine finite BR and native deviation estimates are distinct from
complete native BR/NashConv upper, which remainsUNKNOWN.
Represented terminal payoff basis is checked against native settlement; all
omitted branches/chance/info/continuation full-target errors remainUNKNOWN.
Finite-catalog BR can exploit its particular chance law and future aliases;
not a uniform52 upper. Cross12/13support NC is not an identical action game.

Per-policy native values/finite BR/paired intervals/feature counts are in
`*/independent-final/result.json` and immutable `phases/*.json.gz`.
Observed parent delegation, newly refined rows and new support histories are
reported separately. Nonzero R and updated A are not GTO proof. No-query feature
reuse denominators are UNKNOWN, not success or fabricated0%.
Known seed2 oldlast8BB regression +1.361353BB is prior evidence, unresolved;
oldlast was not relabeled as this task's remeasurement.

## EV target / precision

Frozen same-digest conditional EV; exact card removal and opponent public-history
likelihood. Hero own past reach is excluded from decision EV. Do not label it
root contribution. `range_ev` dyadic confidence spending and CDF error allowance
are reused. Existing qualified-proposal cells are reused only under exact same
policy digest, not summed across policy seeds/digests.
`terminal_call.py` adds Call after [8,23,102]:3BB open,10.5BB3bet,4betjam.
[8,102] has true zero probability in these bounded policies; no conditional EV
was invented for that zero-range context. The chosen4betjam history is reachable.
Native HU50 zeroante/rake fullallin Call closes the hand; net100*equity-50BB.
Fold is exactly-10.5BB at this history. All169range checks precede exact Fold.
All169 old3contexts and new Call-context exact Fold/7targethand Call estimates
are recorded separately; unapproved A7 proposal attainment is not formalPASS.
Other nonterminal Call/Raise EV and complete error envelopes remain unqualified.

## Capacity / checkpoint preservation

All old8candidates/frozen/HU1BB/checkpoints/rawJSON retained. Old6 numerical delta
CPs plus2parentt64 decoded with source/build/shard/whole-array SHA and RNG checks
in `prior-recovery.json`; old nextstep receipts are prior evidence, not rerun.
All new refined/cold/warm actual nextfreshRNG/R/A/visit replays passed.
Exact immutable checkpoint hardlinks recovered182039144physicalbytes; every
path/content SHA unchanged. This is local reversible dedup, not Git history
size reduction. Original1.63GB+451MB evidence remains protected.

Git tracks actual XOR shards for the TWO warm candidates. New unadopted refined/
cold numeric shards remain LOCAL, not falsely claimed uploaded. Git preserves
identity archives, exact source/build/RNG/chance recipes, arrays SHA and actual
recovery receipts. `br_adaptive_final.recipe` reconstructs those numerical arrays
WITHOUT reading numeric shards and checks all four whole-array SHA and RNG.
This is computational checkpoint encoding; it is not recovery of original ZIP
or compressed shard bytes. The original old checkpoints remain fully tracked.

`added-size-reader.py` reads only new-history zero-basis delta slices. No full
training matrices/engine are needed for extraction. Contexts [11] and[11,23],
all169frequencies, A/R/CF flags are checked against full native policy by
`added-size-oracle.py`. This is checkpoint lookup, NOT app E2E latency or fresh
cache-miss solving. It does not qualify a profile or reuse strategy across rules.

CPU2quota/RAM8GiB/disk7.9GB. Final RSS, compressed bytes, per-cell samples and
wall/CPU measurements are in receipts. Full-release quality compute/storage/
fresh solve cachemiss and free-resource feasibility remainUNKNOWN. Old40CPUday/
635GB linear replication is an UNQUALIFIED illustrative workload, not a forecast.
Same-game joint solving covers all positions;20*8playercounts*2representative
modes=320 equal-stack game cases before ante/rake/unequal multipliers, rather
than1760 separately replicated seat cases. Different N costs are not assumed
HU costs; this is no measured5.5x speedup and no quality resource bound.

## N-player work

Public committed-chip control variate b+sigma(a)/q(a)*(child-b) preserves raw
expectation.3owner K4 independent path oracle verifies gradient/average;
transactional budget rollback/RNG is checked.128trial fixed-policy variance*time
improves one seed but worsens the other, so no scale-up or adoption.20k9max
cap remains unresolved; unique public branching dominates, not only duplicate
strings. Existing3exact .023738946BB/K4 and6/9 two-seed policies are preserved.
No general multiplayer Nash convergence is claimed.

## Manual restore / continuation

Use the final committed source/build versions; verify artifact/source ledger.
`support_warm_study.restore(seed)` restores actual warm XOR CP from immutable
parentt64 and exact common-row basis. Source/build/SHA/RNG guards are mandatory.
Resume an interrupted FINAL evaluation only with the same source and sampleN:
`python -B -m gto.qualification.br_adaptive_final --seed 17120101 --n 32768 --resume`
Likewise17120102. Each complete native policy phase and each EV cell persists.
A prephase evaluation attempt was stopped to add those bounded restart units;
its source/log/EV contexts are archived. Same-digest completed EV cells were
reused; lost in-memory native samples were recomputed once, not double-counted.
There is no automatic resume service. `--resume` is an explicit manual command.

Next: qualify the13size warm candidate with both-seed native/fine evidence;
continue adaptive downstream support and certified size/chance/info/continuation
bounds. Revisit BR-occupancy-weighted refinement only with meaningful matched
improvement and reset control. Keep full initial release targets and A1..A7.

## Final measured results — independent diagnostic, no formal adoption

4-update /45CPU threshold refinement did not materially beat control/reset. Final matched-update fineNC:

seed17120101: control5.894979416, reset5.894944737, refined5.894968643BB.
Same13-action game/matched10updates: cold11.331113201->warm6.769688196BB. Old12-action previous5.768692358 is a different action game; do not directly call this a global NC improvement.
Native warm SB EV -0.027014723 [-0.37954024542456055, 0.32551079996902865]; previous paired EV delta 0.030269738 [-0.3255879876907555, 0.3861274644899979] (not significant).
4.5gain delta vs previous -1.039632701 [-1.8563093767053689, -0.2229560251155751] (significant reduction); absolute -0.534951451 [-1.163412200093931, 0.09350929839629063] (not completeBR).
River jam -0.492919922 [-0.9345782978813699, -0.05126154586863013];8BB -0.708753258 [-1.2212523502642747, -0.1962541663175591].
River A/R reuse 99.645961/98.970068%; child-only A/R 99.645961/98.970068%; parent delegations 40, parent exactA/R 0.000000/0.000000%. New-public river queries/A/R/CF 60/60/60/60.
Warm new4.5 root action positive in 166/169classes. Previous precision Fold676,Jam141,Call7; warm Fold676,Jam90,Call7. All formal0, no cross-digest sums.
Checkpoint reader cold/cached 4.499335/0.013381s, bytesread10015054,RSS332103680; full restore reference65.524844s;338rows exact(maxerror0.0). Scope is checkpoint extraction, not fresh solving/application.

seed17120102: control4.529260264, reset4.529925531, refined4.529289093BB.
Same13-action game/matched10updates: cold9.413644090->warm5.224087695BB. Old12-action previous4.566461662 is a different action game; do not directly call this a global NC improvement.
Native warm SB EV 0.091195309 [-0.2598488573050629, 0.4422394749068622]; previous paired EV delta 0.003693436 [-0.35886926767836863, 0.3662561399410344] (not significant).
4.5gain delta vs previous -0.954299811 [-1.7507621448386859, -0.15783747748316546] (significant reduction); absolute -0.594404895 [-1.203393324533228, 0.014583534740772008] (not completeBR).
River jam -0.677841187 [-1.1388678125122786, -0.21681456053459647];8BB -0.824082577 [-1.3494310481328, -0.2987341056018118].
River A/R reuse 99.683330/99.449597%; child-only A/R 99.683330/99.449597%; parent delegations 29, parent exactA/R 0.000000/0.000000%. New-public river queries/A/R/CF 55/55/55/55.
Warm new4.5 root action positive in 159/169classes. Previous precision Fold676,Jam148,Call7; warm Fold676,Jam88,Call7. All formal0, no cross-digest sums.
Checkpoint reader cold/cached 0.550836/0.007249s, bytesread8285269,RSS133574656; full restore reference46.461830s;338rows exact(maxerror0.0). Scope is checkpoint extraction, not fresh solving/application.

Native n32768/seed, common newworlds17170401, family99.9%. Formal0/12, verified RFI0/3bet0. New prior,86 omitted raises,full nativeBR/chance/info/continuation bounds remainUNKNOWN. New warm is retained as a research continuation point; no old policy overwritten or ordinary registry admission.

## CI execution budget correction
HEAD ca2ad8f qualification job144007590549 reported213testsOK216.999s, thencancelled at5minute whole-job boundary (checkout61s plus setup/build). Numerical tests were not failed. Increase only bounded job allowance5->8minutes; same213tests/acceptance criteria. New automatic CI is required; no manual successful-run replay. Detailed record: ci-time-budget-20261203.json.
