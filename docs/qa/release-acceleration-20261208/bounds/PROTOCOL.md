# Reach-weighted frontier uncertainty

Acceptance before implementation: error utility is integrated with exact declared
chance and fixed opponent reach BEFORE choosing the owner action at shared
information sets. Its best response bounds the width of the original interval
BR; additive error categories compose through a joint maximization, not an
unweighted sum. Component widths must cover every cut/world interval exactly
under binary-rational arithmetic. Missing categories/frontier/chance evidence
must fail closed, not become a uniform52 certificate. Independent pure-policy
small-game oracles and actual native small-stack full-action trees verify the
bound and refinement priority. No new policy, quality PASS or registry entry.

## Implemented bound

For each allowed owner sequence plan s, let L(s),H(s) be exact normalized
chance/opponent-reach sums of lower/upper cut payoffs. Then
`max_s H(s) - max_s L(s) <= max_s (H(s)-L(s))`. The right-hand side is a new
nonnegative-error-payoff game with the SAME observed information sets. It does
not select separately in hidden worlds. Each named component's nonnegative
per-cut/per-world widths must cover the exact binary-rational original interval
widths; otherwise the code rejects them. Joint error BR avoids separately
maximizing mutually exclusive cuts. Actual reach is not replaced with local
conditional EV or empirical coverage ratios.

`interval_br.enclose` now also reports the exact excess width introduced by
its final outward floating-point display conversion. This excess is propagated
in `native_frontier_intervals.uncertainty` (including the zero-mathematical-width
100BB point case), instead of silently claiming the displayed interval has
zero width. Operation arithmetic for this declared binary-rational finite game
is exact; this is not evidence that native fullchance arithmetic is closed.
`bound(..., quantify_uncertainty=True)` exposes the bound opt-in; ordinary
training/legacy calls gain no new error-BR sweeps. Priority cut queries are
explicit, avoiding an unconditional per-cut sweep.

## Independent/native observations

The independent pure-plan oracle with two shared hidden worlds returns5BB,
versus the10BB clairvoyant relaxation. Two separate component BR bounds sum10BB
while their correctly joint error BR is5BB. A fixed opponent prefix test has
error width0.75BB after0.375 actual reach, not2BB or an unweighted sum.

Actual NativeState all-legal HU[5,4] chips / two-deck explicit law,46nodes40infosets:
for seeds17120101/17120102, SB component sum4BB becomes joint error BR2BB;
BB reach-weighted widths1.0185893696/0.9365505493BB. Exact native/path BR values
are enclosed throughout. One public expansion may improve only the lower bound;
we do not promise the cut priority immediately reduces the BR upper.
This is a finite-law proof propagation improvement, not a HU50-quality result.
Native/source SHA and policy digests are in native-uncertainty.json.

## Native support cost ledger

`native_size_cost.ledger` queries actual native legal actions for all99HU50 root
actions, all first replies, and next-response masks. It never fills omitted-size
utility from stack caps. Different private hole assignments give identical cost
rows. All84omitted-size errors/CF values staynull. Total depth3 public-prefix
count35682 is a LOWER bound on a fully expanded allstreet solver, not its memory
or full solve time. This policy-independent count is referenced to the protected
seed2 digest and actual frequency asset845324110; no new strategy is generated.
Examples of omitted root sizes:10.5BB687prefix nodes,20BB94,30/40/48BB6each.
These are cheap candidates for independent attack screening, NOT safety or gain
rankings. The fullgame upper remainsUNKNOWN until continuation/chance evidence
and all omitted responses are certified.

Reproduce:
`QUALIFICATION_BUILD=/tmp/native-qualification python -B -m unittest gto.qualification.test_interval_br gto.qualification.test_native_frontier_intervals gto.qualification.test_frontier_composition gto.qualification.test_native_tree_bound gto.qualification.test_passive_envelope gto.qualification.test_native_size_cost`
`PYTHONPATH=. python -B docs/qa/release-acceleration-20261208/bounds/run_native_uncertainty.py`
The latter reuses an existing pinned native build and performs no training,
network, secret access, external write, registry publication or large save.
