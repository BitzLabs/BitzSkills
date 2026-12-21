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
