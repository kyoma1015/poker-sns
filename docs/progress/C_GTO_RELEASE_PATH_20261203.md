# Release-path実装・独立評価（正式品質BLOCKED）

基点41dc95be038051a5ef178490d25b7b0fd9fe1d4e。正式0/12、RFI0/3bet0、EV正式精度0。初回版全目標を維持。A1〜A7未承認。registry/公開なし。

## 同じactive kernelでの実測

root13→15/99（49/49.5BBを独立dev選択）、4436→4496nodes、共通1707履歴のR/A保持。batch対sequential1+1は同じ15sizeでNC差約.0001/.0009BBに留まり優位なし。45CPU閾値はsetup込みで実学習2〜3更新、完了batch超過により実CPU不一致。厳密同CPUの優位は未証明。

その後、同kernel・同15gameの純学習30→90CPUゲートを実行。旧平均の慣性とcurrentを区別し、選択catalog/最終catalogを分離。seed1 94.520345CPU/14追加更新、seed2 95.077450CPU/15追加更新、どちらも15game計17更新。独立最終fine-private catalog NCは6.819031→4.614111BB、9.151507→4.799424BB。両seed改善だが完全native NCではない。

独立native4096worldsのSB EVは.048959BB、.221935BB。初期との差99.9%区間は[-2.706642,2.052209]、[-2.084492,2.014333]BBで有意改善なし。各逸脱の全CIはsummary.json。riverのR再利用397/398・416/416、historical A398/398・416/416。seed1選択はcurrentなのでA再利用率を配信方策の平均再利用と呼ばない。1024worldsの観測率であり品質証明ではない。

49.5BB一回逸脱のseed2差+8.757890BB、区間[3.179276,14.336503]は増加。ただしForce(candidate,action)は攻撃側の後続方策も候補ごとに変わる。初期priorが大額投入後にfoldする問題と防御の変化を分離するため、候補に依存しないroot固定+全後続call/jam攻撃を追加、32768worlds/独立seed17183701で測定。fixed-attacks/result.json参照。負のCIでも完全BR証明ではない。

## 証明可能な範囲の実コード

interval_br: rationalな有限sequence-plan BR区間、情報集合の一貫性、frontier一様継続区間。3人exact独立oracleと一致、元R/A厳密一致。chance BRはJensen/McDiarmidを独立二項分布oracleで検証。数値誤差envelope未証明のHUにはcertificateを出さない。100BB幅/.05BB半径には保守的iid15201805board、完成予測ではない。

passive_envelope: 指定always-check/call HU postflop・matched remaining rの全合法逸脱合計上界rBB。active/rootへの流用禁止。

call_dominance: uniform52/HU/chipEV/ante0/rake0/preflop terminalCallのみ。8281 private rank対の明示winning/tie board事象から全private suitに対しequity>=1127/95128を証明。最悪20286boardを独立native rankerで照合。最終matchedpot×この下界>callcostならfoldは一様に劣後、callへ置換する一般合法応答を実装。HU50 pot100BB/cost1BBなら下限+.184720BB。相手手札/未来cardを方策へ渡さず、全native zero-sum NCを増やさない局所変換。絶対NC上界/ICM/rake/postflop/有限catalogには適用不可。旧方策は上書きせず、ラッパーは別digest。正式登録なし。

## EV・多人・資源

新選択digest各Fold676厳密、各context169非zero opponent rangeを別途検証、ownreach zeroは別記録。seed1のownreach zeroはvs3bet29/169、4bet-jam100/169、seed2は0。相手rangeが非zeroでもownreach zeroの実際の条件付きEVは未定義で、counterfactual Foldと区別する。非Fold全action精度はUNKNOWN。旧warm13のterminalCallは7→19セル/seed（約240.53/240.94CPU、n2^26、提案半幅.05以内）へ拡張。旧Fold676/Jam90・88を保持し、新digestへ合算しない。private-vector all169の同対象benchmarkはseed1 variance×CPU比.41696、独立262144board/24.26CPUで全169Call推定、半幅.1816〜.4190なので提案精度0。seed2同benchmark未実施。

N人のpositive-target external proposalはK4勾配/ownreach平均/rollback/RNG一致。しかし同5CPU閾値の3人gain合計はcontrol .602244/.601145に対し .617058/.643454で悪化、不採用。6/9人は既存方策を保護したbounded更新のみ。9max row増加と20000capは未解決。旧exact .023738946BBを保持し、多人一般Nash保証なし。

CPU2core/RAM8GiB、今回warm学習peak RSS6,554,681,344／6,095,060,992bytes（約6.10／5.68GiB）。旧peak5.34GBを上回るため並列実行・無条件拡大は禁止。新raw15support数値両seedはLOCAL、seed1 compact約50.47MBはGit実shard厳密復元/再圧縮SHA照合済み。seed2と新selected14/15更新はGitの厳密再計算recipe+SHA/RNGで実復元/次step一致済み、実shard回収とは区別。旧成果削除なし。空き約82MB、追加raw131MB+compact/Git保存は不可。tmp同一witnessのみhardlinkで196349700bytes節約、全path/SHA保持し読み取り専用化。全初回版の正式品質到達計算量/cache miss/app応答はUNKNOWN。40CPU日/635GBを完成予測に使わない。

## 再開・次工程

best current seed1/average seed2、14/15更新をlastや旧best=t0と混同しない。warm-response/best checkpoint、RECOVERY.md、verify-warm.py、source/build/全配列SHA/RNGを照合。自動再開なし。最終catalog/native17183301/17183401/17183701を今後の選択へ流用禁止。

次は局所frontierの厳密継続区間と全合法サイズcoverをinterval BRへ接続し、同digestの非終局EVとN人品質を改善する。各12条件の依存・具体的不足・A1〜A7選択肢はCRITICAL_PATH.md。仕様承認だけでは技術的不足は解除されない。

CIは新pushの自動結果をPR Conversationへ記録する。成功済みCIの手動再実行なし。アプリ変更なしのためnpm/browser QAは未実施。
