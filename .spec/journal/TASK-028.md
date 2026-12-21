# TASK-028 経過の記録

## 2026-12-21T12:09:24+00:00
- 状態: 進行中
- 行ったこと: 品質の計画（Q2、必須の証拠: requirements、verify-record、mutation-probe、repo-run、pure-core-io-check、wiring-regression、diff-review）を作り、context を caff6d42 で採った
- 次に行うこと: implementer に ArchCheck と changed_lines と設定と試験の実装を委譲する（スキルを使わない）

## 2026-12-21T14:02:39+00:00
- 状態: 進行中
- 行ったこと: implementer が ArchCheck（arch_check.py、changed_lines.py、設定、試験98件）を実装し、司令塔が検収した（54efaa24）。このリポジトリで --base HEAD と --base f1ede5c8 で実行し、循環は {bitz.cli, bitz.writecontent, bitz.writeops} と {bitz.config, bitz.discovery, bitz.index_inputs} の2件だけ、純粋核の違反は0件、終了コード1。--base なしと ruff 0.17.7 は終了コード2。別の worktree で純粋核に subprocess と外殻の import、絶対の形と遅延の import の循環を入れ、すべて検出された。bitz.execfile は os.path.isfile と os.access を直接呼ぶので、利用者の決定で純粋核から外した。作業ツリーにないモジュールを名指す辺は、純粋核からなら AC-01 の違反とし、循環のグラフには入れない設計にした（REQ-008 の Verification が TASK の設計に任せた点。司令塔が採った）。ruff には実行中の Python の版を --target-version で渡す
- 次に行うこと: TASK-030 の変更が終わってから、verify の記録と品質の証拠を集め、独立品質レビューを受ける
