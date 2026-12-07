# Completed-policy quality gate — actual results

Produced by44f58247034d96cbcc2d4047e710d98ae3ca9891, PR120 OPEN/Draft.
The original2–9player/20stack/all-seat/RFI+3bet/169+EV/mode/ante/rake/unequal
release scope and all twelve conditions remain unchanged. Formal0/12,
qualified RFI0/3bet0, formal EV precision0. A1–A7 remain unapproved.

## Implemented and measured

The finite private-vector evaluator now applies the same proved terminal Call
completion as native serving, rejects projected probability loss, and records
provider/evaluator/source identity. Candidate-independent attacks freeze the
whole attacking seat's continuation from the initial actual policy. The existing
CFR+/private-vector/streaming kernel is retained; no new learning algorithm or
ordinary registry/UI was introduced. Earlier raw-kernel NC is not used as a
same-digest completed-policy certificate.

| Seed | Setup CPU | Pure learning CPU / trial updates | Adopted point | Evaluation CPU | Save CPU | Study wall |
|---|---:|---:|---|---:|---:|---:|
|17120101|25.7726|303.7116 /45|14updates at91.26785CPU, historical|418.1750|17.1074|883.2376s|
|17120102|19.0128|96.1148 /15|0, previous current preserved|319.8186|1.7096|454.9749s|

CPU is process CPU, not a claimed sum of all decompressor-child CPU or billing
minutes. One update includes its streamed chance-bank construction. Extra
replay updates are not adopted training. Seed1's90CPU selection gate improved
4.404324->4.335042BB and allowed300CPU. The300CPU delta exceeded its73,067,102
byte bounded transaction, so that point was not evaluated/adopted. Its trial
numeric staging is not a recovered persistent snapshot. Seed2's first delta
exceeded its57,406,561byte transaction; no new point was selected. Thus this is
not an equal final learning-budget comparison across seeds.

Same independent final catalog, completed-policy physical BR (finite13stratum
public catalog/support ONLY):

| Seed | Initial NC | Selected NC | Selected BR SB/BB | Selected finite EV |
|---|---:|---:|---|---:|
|17120101|4.564903101|4.434766635|2.370975403 /2.063791232|-.036069568|
|17120102|5.249456679|5.249456679|2.928816615 /2.320640064|.017342175|

These are not full native bounds or measured target-law lower bounds. All
catalog comparisons integrate private pairs/opponent reach before infoset max.
Native2048 paired worlds/seed, family99.9%/200events:

| Seed | SB EV,99.9% interval | Paired EV difference,99.9% interval |
|---|---|---|
|17120101|-.055833 [-2.575104,2.463438]|+.125517 [-3.449163,3.700197]|
|17120102|+.175251 [-2.218772,2.569274]|exact0 because the policy is unchanged|

The seed2 private report retains the generic estimator's conservative interval;
identity proves zero difference, not precision of its individual action EVs.
No significant native improvement is claimed. Fixed attacks3.5BB/8BB/10.5BB/
river jam/nuts have gain99.9% upper endpoints respectively:
- seed1:4.033063 /3.418088 /3.473857 /3.372830 /3.324303BB.
- seed2:3.787274 /3.341383 /3.271038 /3.445159 /2.940711BB.
All remain uncertified. Old-digest attack tolerance and river reuse are not
transferred to the new digest. Current independent river regret/average reuse
was not measured separately. RFI/vs-open3.5/vs3bet10.5 each output169 frequency
rows; frequencies are private Draft assets. New169/action precision remains
unproved, and true zero reach/nonterminal conditional EV is not invented.

## Native mathematical connection and multiplayer

The existing exact Joint now supports all offered native actions at every
street, including short all-in. Native integer chip settlements form outward
rational chip/BB continuation intervals; uncut terminal leaves also receive
arithmetic enclosures. Existing sequence-plan interval BR sums hidden chance
and opponent reach BEFORE shared-information max. A restricted-action game is
rejected. Independent path/regret/average/card/native tests passed.

Declared two-deck games only: HU[5,4]chips46nodes40infosets NC.75->.000360577,
three-player[5,4,3]chips254nodes209infosets unilateral-gain sum
2.173032407->.014937863 at64updates. They do not certify HU50/uniform52.
The old three-player .023738946 result belongs to a DIFFERENT game and remains
protected. No general multiplayer CFR Nash guarantee is asserted.

Six/nine-player12CPU resource pilots were not quality/adoption tests. Six-player
85/82updates reached9960/9594infosets; nine-player55/50 reached14869/13185.
CPU budget caused these stops; each update remained below node20000/time2s,
and the20k-infoset limit was not reached. Cumulative process peak182681600bytes
is distinct from full HU RSS. Existing6max/9max two-seed research is preserved;
no new independent multiplayer quality improvement is claimed.

## Actual persistence and exact resume

Use RESTORE.json. Actual dependency order:
- seed1:839287870 FULL ->843845697 XOR ->844598269 XOR; historical,
  digest a8237edd1d84bb20df4f8321a195ff18044adbe1371a9e032b91d6bf1547b1b7.
  Creator source844598677 SHA5b69401ab5f6896dea14dc39020046b50a6c2e9c40769d8c69a02c8211a8a3e8.
- seed2:839310503 FULL ->843857948 XOR; unchanged current,
  digest39cc5bce98c6687974547108af6b23df621b75feb9f78d002d0565aebf2c7e39.
  Creator source843905004 SHA9bf26fffa46d9a767c2f847d4bb54be9f635c64f89bd3da53772e73f41ddddee.

Source844629607 is the seed2 new STUDY source, not the unchanged policy creator.
The old writer's new_numeric_asset.parent_actual_asset label names its frozen
fallback full asset; actual XOR input is previous_delta_asset. Its chain_length2
is a maximum, not actual depth for unchanged seed2 (depth1). RESTORE.json resolves
both ambiguities without overwriting any old asset. The source fixes now name
actual numeric parent/SHA separately and record actual depth/policy creator.

New seed1 actual XOR asset68823040bytes SHA
f49e0292a7a4713c35f4b7b194f223351d00d37a4e4c445ecf66c997125f4019.
All4arrays/RNG/nextstep replay passed in the isolated credential-free process;
actual uploaded bytes matched readback SHA. Full fallback comes from actual
immutable full bytes; the prior full response witness remains valid. Seed2
reuses its successful prior nextstep witness and this study verified restored
arrays/RNG/digest; no new optimizer was adopted or falsely claimed replayed.

Use exact archived creator source, Python3.12.14/trixie, NumPy2.3.5,zstd and the
pinned binaries. Do not substitute the current helper's source fingerprint.
For seed1, unpack full, unpack843845697 into previous-numeric, place actual
844598269 as selected-learning-numeric.tar and844598765 as learning-report.json,
write learning-config.json with resume_numeric:true, then run exact archived
844598677 source with --verify-numeric FRESH_FOLDER ORIGINAL_REPO. The fresh
isolated verifier rejects original-repository/network/compiler access. For
seed2 use original full+delta/report843858194 and source843905004. Recipes and
unrecovered LOCAL shards are not substituted for these actual bytes. No automatic
resume service is claimed; a new study requires explicit version/data/protocol.

Draft release470806129 remains unpublished in the PUBLIC repository. Seventeen
actual data/source asset API/browser endpoints denied anonymous access404 with
public200/core60 controls, no credentials/cookies/proxy. The probe is checked
separately. Observer remains contents:read. No old asset was changed/deleted.
Total18assets1010800540bytes, remaining62941284bytes of approved1GiB:
seed1 used532001789/536870912, remaining4869123;
seed2 used478798603/536870912, remaining58072309.
New report bytes were also downloaded here and matched the server SHA.

## Resources, certificate gaps and next gate

Standard public-repository ubuntu-latest compute is free under GitHub Actions
billing docs. Actual runner4CPUs/affinity4, cpu.max=max, MemTotal~15.61GiB,
free workspace~90.5GB. Account billing/remaining-quota API403/404: UNKNOWN;
standard public compute does not consume the paid/private included-minute pool.
No larger runner/artifact paid storage/service or billing change was requested.
Studies have35min job limit and1500s training-wall guard; runner is temporary.
Peak study RSS11938816000 /9872904192bytes. Cloud remains2CPU/8GiB/~43MiB free;
external persistence did not increase Cloud disk/RAM.

Current bounded paired scalar estimator has a2.940711BB halfwidth floor at2048
worlds even with zero empirical variance. Its range-correction alone needs
n>=120394 for halfwidth.05 at the same confidence allocation; this is an estimator
planning figure, not a169/action EV guarantee or a required completion budget.
Private-vector/conditional integration should be connected to actual conditional
nonterminal action EV rather than relying on a point estimate or blind sample
count increase. App-level search/cache-miss latency remains unmeasured.

Full native BR/NC and all individual global chance/84omitted-raise-successor/
abstraction/uniform-continuation/conditional-reach/arithmetic error bounds remain
UNKNOWN. Tiny finite native bounds do not close those domains. The next proof
implementation must extend compact private-vector frontier enclosures to real
HU50 histories with complete action/chance evidence; interval validity and
threshold attainment are separate. Pure longer training cannot prove these gaps.

Formal acceptance dependencies are in acceptance.json. Only after same-digest
native quality/action EV plus approved specifications qualify can registry/search
receive a strategy. Full-scope quality-achievement CPU/RAM/storage/cache-miss
requirements remain UNKNOWN: no qualifying representative profile exists to
extrapolate. Equal-stack scope alone has20*(2+...+9)=880seat/stack combinations
before modes/ante/rake/unequal cases. No40CPUday/635GB forecast is reused.

Next learning is blocked by actual owner storage limits, separately from
technical proof and A1–A7 approval. Proposal ONLY: same Draft,768MiB/seed,
1.5GiBtotal (+256MiB/seed), additional cost0JPY; not executed or approved.
Release docs specify <=1000assets, each<2GiB, no total-size/bandwidth limit:
https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases
This provides bounded next-curve headroom, not a promise of full-release resources.
All existing snapshots remain protected. Old ZIP/DB, interrupted CI LOCAL shards,
and unpublished stopped/cap-failed trial values remain unrecovered.
No production/SQL/merge/deploy/SSO/fees/ordinary registration/publication action.

Future controller correction: even a positive selection trend cannot expand
pure CPU when the last complete encoded checkpoint leaves less than8MiB after
the metadata reserve. The observed68.8MB point left only4.24MB within its numeric
transaction; this extra resource gate avoids repeating the known300CPU storage
failure. It does not guarantee arbitrary future compression or relax quality.
