# PR120 A/B/C/D acceleration — 2026-12-11

Base66f83cc57ba2aa6770663dea114df9139fc5497f. Formal0/12, RFI0/3bet0,
formalEV0 unchanged. User's engineering estimate50% is NOT a measured release
readiness score. HU50 remains a milestone, not the initial release. A1–A7 pending.

## A: actual snapshot caller and bounded nonterminal evaluation

frozen_original_eval.restore_and_evaluate(nonterminal_only=True) now reuses the
EXISTING pinned numeric/source/fallback restoration and selected array/RNG/digest
checks, then calls nonterminal_live_eval. It cannot coexist with fixed_task or
any old action/Jam/BR budget. latest_frozen_receipt still reconciles actual bytes
against selected reports. Historical/current selection remains unchanged.

Each of6units/seed runs in a Linux fork child with60s wall limit, oneGiB reserve
check and512MiB additive address-space cap. Child and parent both verify actual
arrays/RNG; checking parent alone cannot detect a mutated child copy. Cooperative
20s decomposition limit remains. Timeout/memory/error produces no fabricated
cell EV. Kernel-only exact terminal rows are distinct from UNKNOWN continuations.
Record restore/setup, transport, verification and evaluation CPU/wall separately,
per-child peak RSS, resolved/residual mass and interval widths. RSS is not summed
across fork processes because pages are shared. No samples/learning/snapshot writes.

approved_nonterminal_eval uses existing pinned ExactDraftGET, complete current
anonymous inventory receipts and credential-free/network-disabled offline restore.
Parent has1200s restore/evaluation timeout. A new dedicated process session is
created and its WHOLE process group (including fork grandchildren) is killed on
timeout/interruption. Only this newly created group can be targeted. Independent
review found the earlier direct-child-only timeout insufficient; regression covers
whole-group cleanup. No POST/PUT/upload/release edits.
New gto-pr120-nonterminal-pilot.yml is DORMANT under a SEPARATE exactSHA variable:
GTO_PR120_APPROVED_NONTERMINAL_SHA must equal the reviewed commit SHA; old READ
and LEARNING approval variables MUST NOT equal it. It exposes only2seed jobs,
not the completed52unit matrix. The private Draft GET job has the same existing
Contents:write scope needed for Draft reads; this declaration is not new approval.
No repository variable/token/scope was changed, no protected read run dispatched.

Concrete activation after owner reviews this published source:
1. Approve this exact commit for the new nonterminal-only read and set the new
   variable, leaving old READ/LEARNING approvals unchanged.
2. Re-run ONLY the new previously-SKIPPED nonterminal-pilot run on this SHA.
   That run has never evaluated data: this is NOT rerunning successful CI or52
   units. workflow_dispatch is also declared but branch/default-workflow discovery
   may restrict it; the new skipped-push run avoids relying on that discovery.
Fresh anonymous36asset receipts are required before a new private read. Existing
successful52units and original Jam/Fold1014cells are never selected by this code.
Independent audit lane should aggregate APPROVED_NONTERMINAL receipts. A completed
unit is not a precision pass. Hard/memory stops and true zero reach remain explicit.

## B: omitted support and the existing BR implementations

omitted_raise_audit reuses one expanded native tree for paired_native_br and
direct_regret_br, provides every legal root action, actual supplied support,
conditional opportunities and cost counters. finite_native connects native
continuation intervals to shared-infoset errorBR with hidden chance/opponent reach
integrated before max. Full native error and allchance bounds remain UNKNOWN.
Single-deal clairvoyant upper opportunities are NOT additive size errors and cannot
certify uniform52 safety. The diagnostic99action/15support/84omitted fixture yields
[0,50.5]BB root support gap and100BB combined bound: useful plumbing, not quality.
No real accepted-policy84size ranking or expanded support has been computed yet.

## C: all-seat read-only evaluator and resources

multiplayer_eval_contract connects existing OfflineProfile/native replay and
independent finite path BR. Full52 fixed-attacker evaluations use same deck/action
RNG between baseline and each single-seat replacement. Fixed-sample family
Hoeffding intervals are suppressed after time-selected early stop. Caller must
provide actual unchanged verifier and external process wall limit. Fixed attackers
are not complete BR; finite exact oracle is not uniform52 certification.

Parallel worker's new8world diagnosis (not accepted research policy): uneven
stacks plus BBante/rake,3/6/9players =>32/56/80native replays,
CPU0.014539/0.031673/0.061497s; process-lifetime peak RSS22.1–22.3MB. Wide intervals
mean no quality improvement claim. These are not fullprofile solve estimates.
Full initial-release CPU/RAM/storage/cache-miss quality cost remains UNKNOWN.
No 9max learning or old policy evaluation was restarted.

## D: product integration preparation without registry admission

release_query_payload prepares4native preflop stages,169frequency rows, all legal
actions, position/stack/rules/history metadata and actual-versus-CF EV. Ownzero
actualEV is null; unknowns are not zero-filled. Exact identity/content lookup is
research-only. Loaded native/config bytes are checked; source/policy pins supplied
by caller are NOT independent provenance proof. Existing TS verified registry
rejects the actual preview even if JSON promotion flags are spoofed. Formal
promotion remains existing trusted review/seal path. No UI renderer/ordinary
registry/prod change. Native0.5BBante support is not claimed.

## Evidence and acceptance

Initial28newtests plus prior related31 =>59PASS36.709s.
Four process/credential safety regressions PASS0.003s (32new tests total). Two final gate-only checks PASS
0.001s after allowing a guarded skipped-push run alongside workflow_dispatch.
New6unit native fixture: wall25.796566s, childCPU25.750205s, peak childRSS37352KiB.
This fixture is NOT either accepted numeric snapshot. Allin/fold after forced
nonterminal actions is a fresh diagnostic, not original Jam/Fold cell recompute.
Original-policy12units/48cells remain NOT EXECUTED pending exactSHA approval.
Initial commit CI adds28tests to previous335 (363); follow-up adds4 (367).
Actual CI results are recorded in PR. A request to cancel the superseded commit
running workflows was rejected by automatic approval review; NOTHING was
cancelled. Wait for those runs to finish before publishing the follow-up, instead
of bypassing rejection or starting overlapping CI.
Node24 is set up for the real TypeScript registry rejection test.

Release gate dependencies, all still unaccepted:
1RFI /2vsopen /3vs3bet: complete quality bounds + accepted solver profiles.
4frequency: exact169rows across approved profiles with certified source/digest.
5EV: original nonterminal pilot -> narrower continuation intervals -> all cells.
6modes /8stacks /10rules: A1–A7 approval plus condition-specific quality evidence.
7players /9positions: integrate real providers into all-seat evaluator, certify
independent unilateral quality; memory gains alone do not qualify strategies.
11sizes: actual84size audit, downstream support training ONLY after approval,
then chance/abstraction/continuation/reach/arithmetic error closure.
12search: only existing formally reviewed/sealed artifacts enter ordinary lookup.

Short path: review/authorize new bounded read -> measure residual mass and widths
on48cells -> select highest shared residual/omitted-error costs -> reduce exact
continuation error and plan any needed learning budget -> independent final
qualification. Do not enlarge worlds blindly or reuse final data for selection.
No promised finish date, no inferred quality convergence from these fixtures.

Standard GitHub ubuntu-latest runners in this PUBLIC repo are free per official
https://docs.github.com/en/billing/concepts/product-billing/github-actions .
No larger runner/selfhosted/paid service or billing change. New live evaluation
is not activated. Cloud~30MBfree is NOT runner work space; no big Git fetch.
No original assets/snapshots/rawJSON/Git history deleted, overwritten or republished.
No prod/SQL/main/deploy/SSO/force push. Old ZIP/DB/unpublished shards still unrecovered.
