# TASK-028 経過の記録

## 2026-12-21T12:09:24+00:00
- 状態: 進行中
- 行ったこと: 品質の計画（Q2、必須の証拠: requirements、verify-record、mutation-probe、repo-run、pure-core-io-check、wiring-regression、diff-review）を作り、context を caff6d42 で採った
- 次に行うこと: implementer に ArchCheck と changed_lines と設定と試験の実装を委譲する（スキルを使わない）

## 2026-12-21T14:02:39+00:00
- 状態: 進行中
- 行ったこと: implementer が ArchCheck（arch_check.py、changed_lines.py、設定、試験98件）を実装し、司令塔が検収した（54efaa24）。このリポジトリで --base HEAD と --base f1ede5c8 で実行し、循環は {bitz.cli, bitz.writecontent, bitz.writeops} と {bitz.config, bitz.discovery, bitz.index_inputs} の2件だけ、純粋核の違反は0件、終了コード1。--base なしと ruff 0.17.7 は終了コード2。別の worktree で純粋核に subprocess と外殻の import、絶対の形と遅延の import の循環を入れ、すべて検出された。bitz.execfile は os.path.isfile と os.access を直接呼ぶので、利用者の決定で純粋核から外した。作業ツリーにないモジュールを名指す辺は、純粋核からなら AC-01 の違反とし、循環のグラフには入れない設計にした（REQ-008 の Verification が TASK の設計に任せた点。司令塔が採った）。ruff には実行中の Python の版を --target-version で渡す
- 次に行うこと: TASK-030 の変更が終わってから、verify の記録と品質の証拠を集め、独立品質レビューを受ける

## 2026-12-21T15:08:10+00:00
- 状態: 進行中
- 行ったこと: 独立品質レビュー（c1a10a30）は ready_with_conditions。条件 F1（異常と違反が重なると違反を報告しない）は、利用者の判断で REQ-008 を変えずに実装を直した。基準版・ruff・差分の異常では違反と循環を報告し、構文解析できないファイルがあるときは純粋核の違反だけを報告して循環は検査しない。設定の不正では標準出力を空にする。--base を省いた場合も基準版を解決できない場合と同じに扱う。試験 144件 OK、欠陥の写し7とおりを検出。info の F5（ruff の終了コード0と指摘）に試験を足し、F6（違反の並び）を決定的にした。F3（elif TYPE_CHECKING: の本体を除く）は仕様の解釈が要るので、挙動を変えずに利用者に上げる。F2（54efaa24 に PLAN-004 と TASK-028 の変更が混ざった）は push 済みなので記録だけにする
- 次に行うこと: verify を採り直し、独立品質レビューを採り直す

## 2026-12-21T15:18:15+00:00
- 状態: 進行中
- 行ったこと: 独立品質レビューの採り直し（1af0fb06、7d5abda2 でコミット）は ready_with_conditions。F1 は同じパッケージの中では解消した。新しい条件 F7（構文解析の異常がほかのパッケージの循環まで止める）と F8（差分の Git の異常の分岐に試験がない）を、利用者の了承で直した（9fe041f4）。循環を検査するかをパッケージごとに決め、集計の行に検査していないパッケージを書く。差分の異常は changed_lines を差し替えて試験する。試験 146件 OK。欠陥の写し（循環の検査を全体で1つに戻す、差分の GitError だけを読み飛ばす）は、どちらも新しい試験で失敗した。このリポジトリで --base f1ede5c8 は違反0件、終了コード0
- 次に行うこと: verify を採り直し、reviewer に F7 と F8 を短く再確認させる

## 2026-12-21T15:22:56+00:00
- 状態: 訂正
- 行ったこと: 独立品質レビューの再確認（626a5093）は ready。F7 と F8 は解消した。利用者の判断で TASK-028 を done にした。F3（elif TYPE_CHECKING: の本体を import から除く）は、利用者が除いたままにすることに決め、PLAN-004 の決定の行に書いた
- 次に行うこと: TASK-029 と TASK-030 の verify を記録し、独立品質レビューを受ける

## 2026-12-22T03:58:49+00:00
- 状態: 訂正
- 行ったこと: 独立品質レビューの記録（review.json）が、スキーマの外の整合の検査（validate_quality.py）に合格しないことが分かり、reviewer が形を直した。司令塔がレビューの依頼に検査を書き落としたため。未解消の minor に条件が要るので、判定の表記は ready から ready_with_conditions に変わった。条件: F2（54efaa24 に別の関心事が混ざった）は push 済みなので履歴を書き換えず、記録だけにする。指摘の中身と証拠は変わっていない
