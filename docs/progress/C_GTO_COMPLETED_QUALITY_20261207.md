# C GTO completed-policy quality continuation (2026-12-07)

Base: 632e22ac6f674c2428e38fbb2b1b47d933e5ebc2, PR120 OPEN/Draft
confirmed read-only. All existing eleven Draft assets preserved, 941171157 bytes.
No manual successful-CI rerun. Owner-approved storage budget unchanged.

Implemented same served-policy finite-catalog private-vector evaluator and latest
actual XOR restart, completed-policy selection, fresh data namespaces and pure
90/300 CPU budget gate. See docs/qa/completed-quality-20261207/PROTOCOL.md.
This is an evaluation-target correction and controlled extension of the existing
active solver, not an adopted new solver or formal quality certificate.

Local verification:
`QUALIFICATION_BUILD=/tmp/native-qualification OPENBLAS_NUM_THREADS=1 python -B -m unittest gto.qualification.test_completed_vector gto.qualification.test_frontier_composition gto.qualification.test_interval_br gto.qualification.test_aligned_policy gto.qualification.test_expanded_average -v`
12 PASS, 18.939s. AST parsing and git diff --check PASS. No application files
changed; npm build/lint not applicable. New push CI and learning results pending.

Full-native BR and all missing global error terms remain UNKNOWN. Formal 0/12,
RFI0/3bet0, formal EV precision0. Multiplayer previous exact/K4 and 6/9 research
preserved; no new multiplayer quality result. A1–A7 unapproved. No production,
SQL, merge, deployment, fees, asset deletion/overwrite/publication performed.

Second implementation unit: exact all-action native finite-game Joint scope,
rational native chip/BB frontier envelopes and completion rank/ledger sharing.
HU tiny-game NC .75 -> .000360577; 3-player sum unilateral gains
2.173032407 -> .014937863 at64 updates. Finite explicit2deck law only.
Four new native-frontier tests PASS. Existing multiplayer17 tests PASS,
completion6-test combined check PASS. Current runner source006b934 is in flight;
new source preserves completed immutable reports and uses a fresh namespace
if no report exists. Detailed CPU/MP measurements are in QA JSON; no global
native certificate or multiplayer release strategy is claimed.

Operational correction: source006b934 unfinished slow trial cancelled; seed1
16updates/92.668394CPU were trial-only and unpublished numeric shards remain
unrecovered. Original selected actual assets unchanged. Source520a471 then
failed before learning at NumPy2.3.5 int32/Python mask boundary. Fixed by explicit
Python int conversion plus a regression; frozen policy code/digest preserved.
Also removed candidate-dependent attacker-continuation confounding with an
immutable whole-seat attacker composition. Corrected data namespace20261210;
results pending new ordinary push. No successful CI manually rerun.

Completed measured results (producer44f58247034d96cbcc2d4047e710d98ae3ca9891):
seed1 303.7116pureCPU/45trial updates, selected14historical at91.26785CPU;
independent finite completed NC4.564903->4.434767BB. Native pairedEV+.125517
99.9%[-3.449163,3.700197], not significant. Seed2 96.1148CPU/15trial updates,
no adoption because encoded checkpoint exceeded owner cap; current unchanged,
same-final NC5.249457. New numeric844598269 passed all4/RNG/nextstep/readback.
Seed1 actual chain full839287870->843845697->844598269, seed2 unchanged
full839310503->843857948. Metadata parent/depth/source ambiguities fixed and
explicit corrected RESTORE.json added; actual older assets remain immutable.

Code44 CI8families/9runs allSUCCESS/attempt1. Final metadata/source fixes add an
actual wrong-parent fail-closed regression, PASS7.164s. New-head CI pending normal
push. All numerical and privacy evidence/proposals are in QA/FINAL.md,summary.json,
acceptance.json,RESTORE.json and sanitized seed projections; private RNG/frequencies
not committed. Total18assets1010800540bytes; seed1 remaining4869123,seed2
58072309bytes. No further learning forced. Same Draft768MiB/seed1.5GiBtotal,
0JPY extension is a proposal requiring owner approval, not adopted. Formal0/12,
RFI0/3bet0,EVprecision0. Full native proof/full-release resources remain UNKNOWN.
