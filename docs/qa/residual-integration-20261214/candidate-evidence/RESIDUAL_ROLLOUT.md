# Isolated residual native adapter (synthetic validation only)

`Prepared(native,game,policy,analysis,label,expected_digest=...,verify_unchanged=...)`
reuses the existing ResidualMixture law and `frozen_all_action_ev.action_value`.
`draw(random.Random(seed),budget=Budget(...))` returns one internal Fraction net-BB
residual utility. CI inputs: T/Z=`prepared.mixture.terminal/prepared.mixture.z`,
r=`prepared.mixture.residual/prepared.mixture.z`, support=`prepared.support`.
No sample vectors are automatically printed, published or persisted.

A leaf/own/compatible-opponent draw is followed by a fresh uniform permutation
of the other48cards and independent action RNG tape. The existing action_value
replays the nonempty preflop Leaf.prefix, then uses actual native chance/actions,
`exact_row` and exact integer-weight action sampling. Its causal `observation`
passes own holes, board dealt so far and public history only to the policy.
Full private/future world is simulator-only; no future/other hole policy args.
Native net chip returns are zero-sum/integer checked by the existing helper,
then divided by BB exactly. No check/fold completion is introduced.

Identity gates: same declared policy digest and unchanged verifier before/after
rollout and around every policy callback, actual target, game/BB/native SHA,
and producer `nonterminal_ev` source SHA. Native residual support is derived
from HU<=50BB zeroante/rake stacks, never narrowed to an unproved caller value.
An optional declared support must lie inside that ledger. Missing support uses
the derived ledger. This does not certify original native floating CDF execution
against the declared normalized rational action law.

Budgets: default64 attempted paths,5wall seconds,256MiB process peak RSS;
explicit maxpaths<=1024 and cooperative wall<=60seconds. Checks occur before
sampling and around policy calls; base rollout512step cap is retained. A failed
sample returns no value and rolls back the supplied MC RNG. Started resource
attempts remain charged. These are cooperative/RSS observations, NOT an OS
watchdog against a hostile/hung callback. Future protected evaluation requires
its existing caller process timeout and exact-array verifier; no such evaluation
was performed here.

Synthetic native tests: same seed/world repeatability, full52card removal,
owner/other role zero-sum, causal observation, net fold +3.5BB,49.5BB open→50BB
short raise→call, source/frozen identity, path/RSS/deadline stops, RNG rollback,
derived/missing/untrusted support.4tests PASS. Only synthetic CheckCall/JamFold
providers were invoked; no protected checkpoint,48real-policy reuse,learning,
assetGET/write, remote source/commit/push or registry/production integration.

## Explicit batch verification context

`with prepared.batch():` full-verifies once at entry and once in finally, even
when a policy callback/sample raises. Native decision callbacks retain digest
checks before/after each row; unchanged-array witness hashing is deferred to
batch exit. Stable-digest optimizer mutation is therefore detected at exit,
while digest mutation stops immediately after that decision. Discard ALL batch
samples if context exit fails; compute/release CI only AFTER successful exit.
Default draw outside a batch keeps full verification around every row as before.
Nested batches and cross-thread use of an active batch are forbidden. Create
Budget after entry if setup/full-verification CPU is to be recorded separately.

Regression coverage is7 UNIQUE tests (not11 duplicated inherited executions).
Additional checks: constant2full-verifier calls for3native draws, default full
calls preserved, decision digest mutation with exit witness, exception finally,
and stable-digest state mutation rejected at exit. No throughput claim from these
small synthetic fixtures; actual protected snapshot performance unmeasured.
