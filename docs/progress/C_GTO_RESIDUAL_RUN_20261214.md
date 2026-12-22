# PR120 residual execution and repair — 2026-12-14

Approved source: `9f5a5139ec50b9de45b790dcc10dc6816c158b9e`.
Run: https://github.com/kyoma1015/poker-sns/actions/runs/49223811261 (attempt 2, initiated externally).
Anonymous checks 12/12 and collection succeeded. Both seed jobs failed with
`invalid uncommitted residual aggregate`; no APPROVED_RESIDUAL receipt survived.
Accepted results: 0/16 requested cells. EV, variance, intervals, CPU and RSS are
UNKNOWN. Job wall durations including setup/download/cleanup: 177s and 126s.
These are not evaluation CPU timings. No rerun, learning or asset mutation occurred.

## Confirmed source defect and repair
The restore wrapper appended `restore_timings` AFTER live validation. The entry
boundary passed the extended object into the exact live schema, which rejects
the extra field. This incompatibility is independently reproduced with a
synthetic native-metadata fixture; the logs do not prove it was the only runtime
rejection. Fix: validate exact bounded restore timings, then pass a non-mutating
projection to the unchanged strict live validator. Missing/nonfinite/boolean/
over-budget timings and unknown fields fail. Decoder errors expose only a
static validation phase, never payload contents.

Targeted tests: test_entry + test_remote, 18 PASS in 0.100s locally.
Transport mocks now include actual wrapper metadata. Original snapshot evaluation
was NOT repeated. A new real evaluation needs new SHA approval. Approval variables
remain unchanged.

## Parallel integration
Profile/config/mode/seat/history identity binds 2–9-seat offline previews, without
adopting A1–A7 or approving strategy. Three targeted tests passed.
Existing search screen uses certificate/content/query-validated display data;
missing action EV stays null, distinct from zero. Node contract tests passed.
Local build/lint could not start (missing tools; 23MiB disk). Ordinary UI CI runs
build, lint and browser checks plus the new display contract.

26 independent ZIP sources were unavailable as attachment IDs, local files or
recent PR links. No guessed hotpath/BR integration. A separate 169 residual
partition candidate stays LOCAL and is not included. Complete native BR remains
UNKNOWN: all-chance / omitted-action continuation evidence is missing, not merely
an adapter call. Fixed-policy EV CI is not a BR bound.

Formal acceptance 0/12; verified RFI 0, 3bet 0; formal EV precision cells 0.
Initial release requirements, A1–A7, checkpoints/assets/research/HU1BB preserved.
PR/release Draft; no production changes.
