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
