# TASK-052 実際のリポジトリでの確認（live-check）

- **実施**: 司令塔。2026-12-23。対象のコード: `3e2cf9e305d306c03ad8e0b4f79d11d498a794b3`
- **コマンド**: `python3 plugins/bitz-github/skills/github-setup/scripts/github_setup.py cleanup-check <ブランチ> --format json`。対象は、このリポジトリの手元のすべてのブランチ（10件）
- **採り直した理由**: 独立レビュー（対象 `7217e4259`、不合格）の指摘を直したため。1回目は `bad3f1bf9` で9件を照合した（Git の履歴に残る）
- **比べ方**: 道具と別に書いたスクリプトで、`gh api` の GET（起点、コミットの PR）と `git` の読み取り（祖先の関係、ワークツリーの一覧、`git status`、起点にないコミットの数）から期待する理由と証拠を求め、`unsafe`、人の確認の理由、証拠、使うワークツリーの数、起点にないコミットの数、終了コードと比べた

| ブランチ | 結果 | 消してはならない理由 | 人の確認の理由 | 統合の証拠 | 照合 |
|---|---|---|---|---|---|
| `archive/skill-eval-20261001` | `safe` | なし | なし | PR #333 | 一致 |
| `archive/v1` | `unsafe` | NOT-MERGED | なし |  | 一致 |
| `claude/sharp-cerf-h2tcht` | `safe` | なし | NO-PULL-REQUEST | 履歴 | 一致 |
| `codex/skills-action-evidence` | `unsafe` | NOT-MERGED | IGNORED-FILES |  | 一致 |
| `feat/github-cleanup-check` | `unsafe` | NOT-MERGED | CURRENT-WORKTREE、IGNORED-FILES |  | 一致 |
| `main` | `unsafe` | BRANCH-DEFAULT | NO-PULL-REQUEST | 履歴 | 一致 |
| `spec/ms001-p2-glossary-plan` | `unsafe` | NOT-MERGED | なし |  | 一致 |
| `spec/plan-016-p1-adr-baseline` | `unsafe` | CHANGES | IGNORED-FILES、NO-PULL-REQUEST | 履歴 | 一致 |
| `spec_to_doc_conversion` | `safe` | なし | IGNORED-FILES | PR #517 | 一致 |
| `subagent_model_settings_update` | `safe` | なし | なし | PR #527 | 一致 |

- 10件とも一致した。`unresolved` の理由はなかった。
- 道具だけを10件のブランチで動かし、前後で参照の一覧とワークツリーの一覧が変わらないことを確かめた。Git の共通のディレクトリのファイルが変わらないことは、1回目の版で4つのブランチについて確かめた。
- 使い捨てのリポジトリの3つのワークツリーで、`git status` がどれも何も示さない状態を作り、作業ツリーの読み取りの部分を動かした。取り出していないサブモジュールの場所に置いたファイルと、追跡しているディレクトリの中の別のリポジトリをそれぞれ1件と数え、何も加えていないワークツリーではどれも0件だった。
- `archive/skill-eval-20261001` は、PR が統合済みなので `safe` になる。残す意図のあるブランチかは、道具では分からない。スキル（TASK-053）で、利用者が残すと決めたブランチと、自分が作っていないブランチを消さないと書く。

## 確かめていないこと

- 途中のリベースと二分探索、ロック、場所のないワークツリー、浅いクローン、部分クローンの、このリポジトリでの動作（実際の Git を使う試験で確かめた）
- macOS での動作、Git 2.43 のほかの版
