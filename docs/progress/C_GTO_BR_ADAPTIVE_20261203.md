# C GTO BR-guided adaptive support — release BLOCKED

Base ca4b6075b4ef5b7ec1fef9cc679004793ba88224. Full initialrelease scope/12criteria/A1..A7 unchanged. Actual native13support warm strategy generated bothseeds,formal0/12/RFI0/3bet0.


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

Evidence: docs/qa/br-adaptive-20261128/README.md,summary.json,acceptance.json,artifact-manifest.json. Manualresume only; no production/SQL/merge/deploy/SSO/fees/force/data deletion.

## CI execution budget correction
HEAD ca2ad8f qualification job144007590549 reported213testsOK216.999s, thencancelled at5minute whole-job boundary (checkout61s plus setup/build). Numerical tests were not failed. Increase only bounded job allowance5->8minutes; same213tests/acceptance criteria. New automatic CI is required; no manual successful-run replay. Detailed record: ci-time-budget-20261203.json.
