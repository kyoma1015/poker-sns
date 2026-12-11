# Exact zero-opponent-reach pruning gate

Acceptance criteria: retain epsilon>0 external-sampling proposals and all owner
counterfactual updates, including own reach zero. Only an exactly zero OTHER
player target reach makes every descendant owner CF contribution zero. This
permits a zero return before building descendants; upstream target/q cancels it.
No approximate reach thresholds, action removal, prior change or state aliasing.
Analytic lazy averages remain separately updated; sampled-average mode refuses
this optimization and audit enumeration never prunes raw average estimates.

Require independent3player path-oracle gradients/averages, zero-own-reach
non-pruning, fixed-update target-policy agreement (including implicit uniform
unknown rows), atomic cap/RNG rollback, and exact save/resume. Then compare
sameCPU, two seeds on3/6/9player52card native restricted-preflop support. Measure
row growth, revisits, CPU, memory, independent unilateral fixed attacks and
confidence intervals. Adoption requires both-seed quality, not fewer rows alone.
No general multiplayer CFR/Nash guarantee, no fullnative BR/ordinary registry.
All previous checkpoint bytes and rejected on-policy experiments are protected.

Root cause measured from saved9max74-update states: of19809/19729 rows,
18156/18100 have zeroR and18090/18058 have no owner-regret visits. Non-owner
traversals were materializing uniform strategy rows before any owner CF update.
Active lazy mode now stores nonzero new owner-CF rows plus own-parent closure;
other rows stay implicit uniform until first actual update. The existing lazy
retro-average reconstructs all earlier own reaches, using parent timelines.
No information abstraction, action removal, reach threshold or cap increase.

New4regressions PASS5.029s: independent exact3owner CF/average, zero-own-reach,
64update current/average distributions against control over ALL control keys,
common R exact and A agreement1e-11, late discovery, RNG and save/resume.
Existing20regressions PASS6.305s (before active-row addition), expanded23PASS
9.085s (before last active regression). Full final set will be rerun.

9max20kcap control both stop74updates (19809/19729rows). Active30CPU seconds
reaches238/233updates and4944/4837rows, CPU_BUDGET rather than infosetcap.
At64updates row17245→1442 and16896→1407 (91.64/91.67% reduction), pureCPU
14.962→5.923 and14.776→6.723s. Same-process peak237207552bytes is NOT a paired
RSS reduction measurement. PureCPU includes transient batch work, not saving.

3CPU-second finite4deck3player independent path-BR gains both improve:
seed1 control235updates1.646464160→active306updates1.066290584BB;
seed2 control280updates.598375532→active326updates.588585037BB.
Same64/128/256-update gains agree, demonstrating algorithm preservation.
Finite scoped game ONLY; not uniform52 or fullnative GTO proof. Zero-reach
pruning alone is weak (74→77/76updates) and not bundled into active mode.
