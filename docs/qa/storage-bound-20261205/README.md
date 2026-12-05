# 保存安全性・native局所上界・終局応答（初回版BLOCKED）

基点 `86cab69d0ef1989a4e2a3aff984dc8ff7688a406`。正式0/12、RFI0/3bet0、正式EV精度0。2〜9人・正式20stack・全位置・RFI/3bet・可能な4bet・169混合頻度/EV・MTT/ring・ante/rake・不均等stackの初回版目標、A1〜A7未承認案、既存受入条件を変更しない。HU50だけを初回版としない。通常registry/公開なし。

## 1 容量を守った実装と限界

起動後の実測: `/workspace`と`/tmp`は同じ約8GB overlay、空き約80MiB。研究成果約4.0GiB、Git objects約3.1GiB（loose2.65GiB、pack452.61MiB）。別の永続volumeは確認できない。tmpfsはRAMで、checkpointの永続保存先に数えない。Cloud変更APIにもdisk増設項目がない。Gitの5大objectのpack試算は284859914→284839877bytesに留まり、実施せず。Git履歴/objectsを削除・pruneしていない。

13組の同一SHAファイルをhardlink共有し、全名前・内容を保って11379674bytes相当を節約。共有inodeは読み取り専用。空き83632128→95047680bytes。before/result台帳を保存。既存raw JSON/DB/ZIP/旧成果を削除しない。

`stream_numeric.py`: 最大1MiB raw XOR shard、zstdへの逐次入力/出力、JSON逐次符号化。巨大raw一時ファイルや配列全体のtobytesを作らない。32MiBの残量を出力64KiBごとに監視。fsync後Linux renameat2 NOREPLACEでdirectoryを原子的公開。親/既存checkpointは上書きしない。失敗stageはUNPUBLISHEDで保持し、正常CPと区別。途中stageの自動resumeは実装していない。

seed1: 実numeric delta37136820bytes（logical arrays225384510bytes）、保存7.795秒、decoder復元7.439秒。親は選択済みt91の**計算recipe**でありstandaloneではない。親の実復元225.850秒を7秒へ省略して報告しない。新stateは保存検証の1更新（t92/8.164541CPU秒）、未採用。actual delta shardは**LOCALのみ**、Gitにはidentity/receipt/再計算source/SHA/RNGを保存。

初回検証は復元2回同士のnext比較だったため、追加で**保存前の元Gameのnext**を再計算して比較。全R/A/prior/visitsとRNGの一致を確認（original-nextstep-replay.json）。この比較の最大RSS7626166272bytes、約7.10GiB。保存検証本体は6447321088bytes、約6.00GiB。0 OOM、拡大しない。

seed2: 既存LOCALのstandalone numeric t76を新decoderで3.731秒で復元し、元batchの全4配列SHA/保存済みnext witness/RNGと一致。選択recipe t91の復元206.397秒とは別CP。追加の新numeric保存/拡大学習は行わない。旧ZIP/DBの回収は未確認。

保存後の空き約55MiB。類似37.1MB delta追加+32MiB reserveだけでも不足し、Gitへの実shard二重保存もできない。既存CPを削除せず大規模学習を停止。両seed保存とGit複製には追加容量が必要。1更新分とGitコピーを基にした不足見積りは全初回版の完成資源予測ではない。

## 2 native frontierと完全品質の区別

`river_frontier.py`: HU50から49BB open/call・flop/turn checkを経たriver root。全native合法actionを9nodeで列挙。1081個の正確なhole pair、1070190合法private pair、card removal、conditional reach、正確なhole情報集合をprivate-vectorで積分し、**相手reachの積分後に自分のactionをmax**。整数policy/Qと範囲をFraction評価し、terminal全子孫の一様区間をfrontierへ接続する。

独立検証: 6card poolの全90private worldsで従来の有理数sequence-plan oracleと一致。C++ NativeStateを別経路で全終端/全world再生し、全合法action/精算/不均等stack/short all-inを照合。policy量子化から元の凍結policyへの差は、各rowのTVとprivate-range TVを外向き丸めで包み、coupling誤差を加える。数値・抽象化誤差を点推定で置換しない。

**重要なscope**: 観測prefix条件付けは量子化後joint range0で停止した。元policyの真のzeroと量子化zeroを同一視しない。その後の数値は、prefixを明示的に介入させたuniform-private **counterfactual river game**。実際の履歴条件付きEVでもroot全体のBRでもない。初期metadataの曖昧な説明は訂正し、元JSONと実行sourceを別名で保持した。original/source SHAを確認すること。

|seed|局所quantized NC|元policyへの局所NC上界|上界transfer誤差合計|
|---|---:|---:|---:|
|17120101|1.4283688324|1.5470400776|0.1186712452BB|
|17120102|23.3571491978|23.3571492133|約1.55e-8BB|

評価は各約1CPU秒。seed2の大きな局所NCは量子化誤差では説明できない。ただしseed/モードが異なるためcurrentとaverageの因果差とは断定しない。両seedのroot品質をこの表で比較・認定しない。

|要因|この局所game|全初期native game|
|---|---|---|
|chance|固定公開board下の全合法private pairを積分|全boardの被覆/一様誤差UNKNOWN|
|サイズ|全native river action、評価省略0|root15/99、84raiseと後続誤差UNKNOWN|
|情報/抽象化|正確なown hole/public history、追加評価抽象化0|全履歴coverとtransfer UNKNOWN|
|継続|river全終端のnative精算、cut全展開で誤差0|多street継続UNKNOWN|
|算術|整数/Fractionと外向き丸めによる局所enclosure|既存fullstreet浮動BRのenvelope UNKNOWN|
|range/reach|介入rangeを明示、カード除去exact|実prefix条件付けとBR counterfactualのglobal接続UNKNOWN|

完全root BR/NC上界はUNKNOWNを維持。局所値や100BB物理上限を正式品質証明へ流用しない。

## 3 既存の証明済み終局Callを実方策へ接続

既存`call_dominance.Policy`を各bestに接続した2つの研究policyを実生成。root支持サイズやCFR頻度を作り直した成果ではない。uniform52/HU/chipEV/ante0/rake0/相手all-inの条件で、全private pairのequity下界1127/95128により、finalpot×下界>callcostの時だけcallへ置換。その他は元policyへ委譲し、未知履歴を一律foldにしない。

候補非依存の固定相手13種、全1326 own holesを統合。固定24.5BB open→次preflop maxraise相手のBB改善下界は**両seed .000280942015BB**、25BBでは**両seed .000430491679BB**。将来board/相手hole全域の一様下界による決定的保証で、MC区間ではない。改善は小さい。全game NCの非増加は相対定理であり、絶対NC上界/正式GTO合格ではない。

guardが全ての先行public decisionと評価decisionで不活性となる3contextを示し、RFI/vs-open/vs3bet各169行（507行）とFold676の同じ数学的targetを新digestへ**等価性証明で**rebind。異なる旧strategyのEVを無条件合算しない。小額jam応答の新しい169 Call100%は解析的生成で、CFR再最適化とは呼ばない。旧warm13のCall19は別digestのまま保護。

free-fold→check/fold案は小規模完全gameでNC36.85BBのままで、短いgate不合格。active solverへ入れず、rejected-free-checkにsource/初期失敗test/理由を保持。

## 4 同target EVと多人

保存済みRFI/vs3bet頻度から終局CallのLを再構成し、全169の旧Bayes range質量と誤差0で一致。guardのprefix等価性により新digestの同terminal Call targetへ結び付ける。CFR復元を繰り返さず既存vector_call/range_evを再利用。

32trial・全169対象のvariance×CPU比は.794298/.754165。以前の.417を一般保証としない。別target間の性能向上とも呼ばない。262144 boards/全169 CF Call半幅はseed1 .201568〜.440940、seed2 .167337〜.417831BBで未達。predeclared AA/KK/QQは独立dyadic推定で各3セルとも提案±.05BBへ到達。各new digestでFold676厳密/Call169測定/うち強手3提案精度、正式精度0。hero own reach0なら実条件付きEVは未定義、CF EVのみ。

`shared_snapshot.py`: N人JSONの同一情報キーをsnapshot内で共有し、全情報と元digestを保存。9max参照Pythonメモリ20.394/19.737MB→16.733/16.258MB。これはretained objectの量でRSSではない。読込CPUは両seed改善せず、速度保証なし。3/6/9人各2seedで全R/A/visits/RNG/次stepが一致。20k row capは変更せず、Nash/一方逸脱の品質改善とは扱わない。旧不採用sampling案は拡大しない。

## 5 初回版クリティカルパス・再開

正式12条件は全て未合格。①RFI②vs-open③vs3betは完全native証拠、④169頻度は全要求profile、⑤EVは全非終局action精度、⑥MTT/ring⑧20stack⑩ante/rake/不均等は承認条件と実戦略、⑦2〜9人⑨全位置は独立品質、⑪サイズは全合法cover/省略誤差、⑫検索は資格済registryと実アプリQAが不足。

最優先は追加課金なしの永続容量を確保し、2seedの選択状態をstandalone実numericとして保持できる状態にすること。旧環境/履歴を残し、移行時はsource/build/各shard SHA/RNG/次stepを照合する。現ツールでは別の永続領域を確保できず、場所/容量の情報をユーザーへ照会中。tmpfsを唯一の原本保存先にしない。

次に、局所frontierを実counterfactual reachへ接続し、ownerの過去reach0と相手reach0を区別し、全合法branch/全chanceの範囲を閉じる。少数catalogのBRや局所uniform-range値をそのまま全native上界へ移さない。current/average/追加学習averageを区別し、元最終seed17183301/17183401/17183701を次の候補選択へ流用禁止。

保存検証1更新のfresh catalog17251201/current NC6.087232→5.983234BBは未採用。前回95CPU秒の両seed独立NC6.819031→4.614111/9.151507→4.799424を今回再選択へ使わない。保存・メモリ制約のため延長せず。全初回版の品質達成計算量/保存量/app cache miss応答はUNKNOWN。40CPU日/635GBを完成予測に使わない。A1〜A7承認待ちと技術BLOCKERは別管理。

再開: source81f43e6、old best追加14/current・15/historicalを保持。seed1新state t92はLOCAL numeric deltaとGit receipt/identity/recipe、未採用。seed2 LOCAL actual t76とbest recipe t91を混同しない。新保存先への上書きやUNPUBLISHEDからの自動再開なし。原本ZIP/DB回収の主張なし。

新CI結果はPR Conversationへ追記（新commitで自動起動したもののみ）。本番/SQL/merge/deploy/SSO/課金/force/成果削除/通常registry変更なし。アプリ変更なしのためnpm/browser QA未実施。

## 6 最大寄与の局所継続方策を解析的に改善

`nut_completion.Policy`は既存preflop Call補完を維持し、riverのterminal Fold/Callだけを追加改善する。公開boardと自分のholeを除く**全990相手hole**の最大native rankを求め、自分がそれ以上なら勝率下界1/2（全てにstrict winなら1）。final matched pot×下界−callcostが正の場合のみCallへ置換。他のrowは元方策へ委譲。相手の実holeや未来card、推定rangeを参照せず、未学習履歴をFoldへ埋めない。任意nativeサイズ/short all-in/返金はpublic ledgerの実cost/potで処理。cacheはinstance内4boardに制限。

同じ局所gameで32response rowsを修正し、原方策への旧TV包絡を保守的に再利用（修正rowはpureCallで量子化と可換、誤差0、非修正rowは同じ）。

|seed|quantized局所NC・前→後|元policy局所NCの新上界|元policyの改善下界|
|---|---|---:|---:|
|17120101|1.4283688324→.3488055396|.4674767847|.8422208025BB|
|17120102|23.3571491978→22.2632126071|22.2632126226|1.0939365596BB|

全private/native actionを積分し、量子化誤差も包んだ決定的なcounterfactual gameの改善で、統計的有意差とは別の証明。全rootの絶対BR/NC上界ではない。標準HU zero-ante/rake chipEVの**全game相対ΔNC≤0**は、全相手strategyに対する終局の一様dominanceから従う。これを未知の絶対NCや正式合格へ置換しない。ante/rake/多人/ICMへの一般化なし。

前回のFold676、terminalCall169/強手3セルは、preflop lawとterminal utilityが変わらず、Call後にplayer decisionがないことを確認して新recipeへrebindする。一般の非終局EVには流用しない。RFI等のCFR頻度再最適化を行ったとは呼ばない。

局所cacheを全policyと混同しない。`nut-completion-study.py --instantiate-full SEED`は元bestをsource/build/全配列SHAで実復元し、同じguardを全履歴の元providerへ接続してID/根row委譲/nut Callを確認する。この小さい確認receiptは追加commitで既存成功CIを再起動する代わりにPR Conversationへ完全JSONとして保存する。checkpoint配列は元bestと同じで、新しいnumeric学習状態の保存という主張ではない。
