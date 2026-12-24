# TASK-051 実際の GitHub での確認（live-check）

- **実施**: 司令塔。2026-12-23。対象のコード: `19566b196f395b2f296c5b5ced0d80535d9b5278`（TASK-052 を統合した `main`）。P2 の通過のために採り直した。前の版は `e8d05e098` と `8a600c815` で採った（Git の履歴に残る）
- **コマンド**: `python3 plugins/bitz-github/skills/github-setup/scripts/github_setup.py merge-check <番号> --expect-head <先頭のコミット> --format json`。対象はこのリポジトリ
- **比べ方**: 道具と別に書いたスクリプトで、同じ時点の `gh api` の GET の値と方針ファイルから期待する結果を求め、4項目を比べた: 止める理由（PR の状態、遅れ、必須のチェックの有無と状態）、影響の大きいファイルの有無、人の承認の要否、終了コード。使える方法は、マージコミットの有無と合うことを目で確かめた

| PR | 状態 | 結果 | 止める理由 | 承認の理由 | 使える方法 | 照合 |
|---|---|---|---|---|---|---|
| #571 | 開いている。CI の実行中 | `blocked` | CHECK-MISSING | OPTIONAL-CHECKS、POLICY-ASK、SKIPPED-CHECKS、UNHANDLED-RULES | merge、rebase | 一致 |
| #571 | 開いている。CI の完了後 | `ready` | なし | POLICY-ASK、SKIPPED-CHECKS、UNHANDLED-RULES | merge、rebase | 一致 |
| #570 | 統合済み。仕様と生成物だけの変更 | `blocked` | BEHIND、PR-NOT-OPEN | POLICY-ASK、SKIPPED-CHECKS、UNHANDLED-RULES | 確かめられない | 一致 |
| #569 | 統合済み。仕様と生成物だけの変更 | `blocked` | BEHIND、PR-NOT-OPEN | POLICY-ASK、SKIPPED-CHECKS、UNHANDLED-RULES | 確かめられない | 一致 |
| #568 | 統合済み。`main` を取り込んだマージコミットがある | `blocked` | BEHIND、PR-NOT-OPEN | POLICY-ASK、UNHANDLED-RULES | merge | 一致 |
| #561 | 統合済み。`main` を取り込んだマージコミットがある | `blocked` | BEHIND、PR-NOT-OPEN | POLICY-ASK、UNHANDLED-RULES | merge | 一致 |
| #560 | 統合済み。方針ファイルを変えた | `blocked` | BEHIND、PR-NOT-OPEN | POLICY-ASK、SENSITIVE-FILES、UNHANDLED-RULES | 確かめられない | 一致 |

- #571、#570、#569 は、仕様だけの変更で必須のチェックが省略された。道具は、省略を成功と同じに扱わず、`SKIPPED-CHECKS` で人の承認を求めた。
- 統合の直前の #568（先頭 `62929faff`）は、道具だけで確かめ、`ready`、すすめる方法は `merge` だった。GitHub の `mergeStateStatus` は `CLEAN` で、その後、マージコミットで統合できた。
- #571 では、すすめる方法が `rebase` になった。この PR はコミットの ID を記録するので、リポジトリの規則（AGENTS.md）ではマージコミットを使う。道具はこの規則を知らないので、スキル（TASK-053）で、リポジトリの規則を優先すると書く。
- 統合済みの PR では `mergeable` と `rebaseable` が `null` で、確かめられない理由になった。

## 確かめていないこと

- レビュー、変更の要求、コメントがある PR、フォークからの PR、競合のある PR、下書きの、実際の GitHub での動作（代役の試験で確かめた）
- 管理者でない利用者での実行、macOS での動作
