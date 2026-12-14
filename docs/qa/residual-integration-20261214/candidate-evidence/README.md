# Fixed-policy residual EV integration candidate (ISOLATED)

Remote base 078df6188b774857ffb41ec997e31cdd621073ab, PR120 OPEN/Draft.
No existing source/approved SHA changed. No snapshot reads, 48/52 original-policy
re-evaluation, Jam/Fold recomputation, learning, assets or production operations.
All execution below uses synthetic policies/joint laws and the existing native
build. This is not a formal GTO strategy or an actual-15-cell improvement.

## Complete A path
ResidualMixture -> compatible own/opponent draw with own-history reach ->
uniform remaining future deck -> Leaf.prefix -> native action_value -> exact_row
integer legal action sampling -> causal Observation -> net BB -> finite-look CI.
Full witness runs on declared batch boundaries; digest checks stay inside every
decision. Exit failure discards every sample in that batch and returns no CI.
Failed draws roll back Monte Carlo RNG; original optimizer RNG is not used.

residual_confidence uses empirical Bernstein (Maurer/Pontil2009 Thm4) or Hoeffding,
with declared family/finite looks, one method fixed before sampling, exact
terminal plus residual scaling, and conservative Decimal arithmetic. IID fixed
residual law and certified support are required. Native-CDF error and uniform BR
remain UNKNOWN. Exact terminal mass is never sampled. Zero actual reach is not
filled with invented EV. Skipping failed samples is not permitted.

Synthetic check/call AA-vs-KK native demonstration only:
64 draws, declared looks32/64, family delta0.1, family cells1;
physical width100BB -> interval width34.4975429303BB; mean2.1875BB;
CPU1.303881s, wall1.304043s, peak31520KiB. Proposed halfwidth0.01 target NOT reached.
No extrapolation to protected policy throughput or formal A7 quality.

## Other completed candidates
D: shared opponent posterior once per same identity/prefix; own reach still
recomputed, action frontiers separated. Synthetic 169x2 actions exactly match
independent original decompositions, with168defined+1zero per action. policy row
calls6630->5304. Baseline CPU22.4934s; shared decomposition/package12.2581s plus
prepare4.3142s (total16.5723s). Toy compression36684/38029->1690/1692B does NOT
predict actual169 size. private_law fixture provenance preserved; publishable=False.
C: native multi-seat utility/residual adapter preserves ante/rake/sidepots/refunds,
unequal stacks and each acting seat's public/own information through river.
Finite explicit joint-deck law only; HU product is rejected for N-player use.
3-seat independent ledger oracle and6/9-seat synthetic tests pass; full52 law,
conditional169/action EV, general multiplayer Nash convergence remain UNKNOWN.

## Tests and measured outcomes
- residual_rollout: 7 unique synthetic-native tests PASS0.238s.
- residual_confidence: 4 exact-probability tests PASS0.080s; independent170digit
  reference120conditions found every80digit radius conservative.
- residual_pipeline: 3 tests PASS3.070s after batch connection; additional exit
  witness rejection1 test PASS0.682s. Native->CI reproducibility confirmed.
- witness_adapter: 2 tests PASS0.000s. Existing raise-on-mismatch verifiers are
  actually called; normal None/True return adapts to True, False/exception rejects.
- multiplayer_residual: 5 tests PASS0.020s.
- prefix_shared_transport: 2 tests PASS43.352s.

Reproduction (this command runs all current isolated tests; not rerun just to
repeat known successes):
PYTHONPATH=/tmp/pr120-residual-release-20261213:/tmp/pr120-reconciled:/workspace/poker-sns OPENBLAS_NUM_THREADS=1 QUALIFICATION_BUILD=/tmp/native-qualification python -B -m unittest discover -s /tmp/pr120-residual-release-20261213 -p 'test_*.py' -v
Original four helper source files were copied byte-for-byte into this folder;
the older copies remain protected. All56 imported gto dependency blobs match the
remote base (dependency_identity.json). Existing native binary identity reused.

## Before actual integration/evaluation
Separate approval is required for source integration and new-SHA policy runs.
Synthetic Budget defaults64paths/5seconds/256MiB are NOT valid for the protected
~8GiB restored snapshot. Calibrate explicit RAM reserve/path budget and execute
preparation, sampling and packaging inside the existing absolute child watchdog.
Cooperative guards alone cannot stop a hostile/blocking callback. Do not silently
raise caps. Prefix preparation has no independent hard watchdog in this candidate.
Bind model/source/native/game/prefix/action/class plan, method/family/looks and
frozen-state callback before sampling. Prove exact full-snapshot pre/post hashes,
read-only inventory and unchanged policy again on the authorized new plan.
Actual169 bytes/variance and sampling budget remain UNKNOWN. All169 current
12slots means2028 requested cells, not all legal sizes. N-player conditional
private law and full BR proof are separate critical paths.

External reported BR increment24synthetic/1.97x/92.34% source not recovered in
inspected branches. It is not included or reimplemented from guesses.
Formal acceptance0/12, formal RFI/3bet0 each, formal EV precision0 unchanged.
