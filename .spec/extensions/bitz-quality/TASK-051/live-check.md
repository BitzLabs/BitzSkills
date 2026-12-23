# TASK-051 実際の GitHub での確認（live-check）

- **実施**: 司令塔。2026-12-23。対象のコード: `e8d05e09892727dc65c1647b6b2084df09468180`。レビューの指摘を直した `8a600c815dea9f5756256de4dd13d08e953d87a2` で、統合済みの4件を実行し直し、結果、止める理由、承認の理由、使える方法が同じことを確かめた
- **コマンド**: `python3 plugins/bitz-github/skills/github-setup/scripts/github_setup.py merge-check <番号> --expect-head <先頭のコミット> --format json`。対象はこのリポジトリ
- **比べ方**: 道具と別に書いたスクリプトで、同じ時点の `gh api` の GET の値から期待する結果を求め、8項目を比べた: 先頭のコミット、遅れ、必須のチェックの状態、必須でないチェック、コメントの件数、使える方法、影響の大きいファイル、止める理由

| PR | 状態 | 結果 | 止める理由 | 承認の理由 | 使える方法 | 照合 |
|---|---|---|---|---|---|---|
| #566 | 開いている。CI の実行中（終わっていないチェック13件） | `blocked` | CHECK-MISSING、CHECK-PENDING | OPTIONAL-CHECKS、POLICY-ASK、UNHANDLED-RULES | merge、rebase | 8項目とも一致 |
| #566 | 開いている。CI の完了後 | `ready` | なし | POLICY-ASK、UNHANDLED-RULES | merge、rebase | 8項目とも一致 |
| #565 | 統合済み | `blocked` | BEHIND、PR-NOT-OPEN | POLICY-ASK、UNHANDLED-RULES | 確かめられない | 8項目とも一致 |
| #561 | 統合済み。`main` を取り込んだマージコミットがある | `blocked` | BEHIND、PR-NOT-OPEN | POLICY-ASK、UNHANDLED-RULES | merge | 8項目とも一致 |
| #560 | 統合済み。方針ファイルを変えた | `blocked` | BEHIND、PR-NOT-OPEN | POLICY-ASK、SENSITIVE-FILES、UNHANDLED-RULES | 確かめられない | 8項目とも一致 |
| #549 | 統合済み。今の必須のチェックの一部がなかった頃のもの | `blocked` | BEHIND、CHECK-MISSING、PR-NOT-OPEN | POLICY-ASK、UNHANDLED-RULES | 確かめられない | 8項目とも一致 |

- 開いている PR の `mergeable_state` は、CI の実行中が `blocked`、完了後が `clean` だった。`require_extra_approval_for_unattributed_changes` が有効な今の設定でも `clean` になるので、`GITHUB-BLOCKED` で常に止まることはない。
- 統合済みの PR では `mergeable` と `rebaseable` が `null` で、確かめられない理由になった。#561 は、マージコミットがあるので、`rebaseable` によらず方法が決まった。

## 確かめていないこと

- レビュー、変更の要求、コメントがある PR、フォークからの PR、競合のある PR、下書きの、実際の GitHub での動作（代役の試験で確かめた）
- 管理者でない利用者での実行、macOS での動作
