# TASK-052 実際のリポジトリでの確認（live-check）

- **実施**: 司令塔。2026-12-23。対象のコード: `bad3f1bf9f1dda6c2567e77f71d83f0a17b992ba`
- **コマンド**: `python3 plugins/bitz-github/skills/github-setup/scripts/github_setup.py cleanup-check <ブランチ> --format json`。対象は、このリポジトリの手元のすべてのブランチ（9件）
- **比べ方**: 道具と別に書いたスクリプトで、`gh api` の GET（起点、コミットの PR）と `git` の読み取り（祖先の関係、ワークツリーの一覧、`git status`、起点にないコミットの数）から期待する理由と証拠を求め、`unsafe`、人の確認の理由、証拠、使うワークツリーの数、起点にないコミットの数、終了コードと比べた

| ブランチ | 結果 | 消してはならない理由 | 人の確認の理由 | 統合の証拠 | 照合 |
|---|---|---|---|---|---|
| `archive/skill-eval-20261001` | `safe` | なし | なし | PR #333 | 一致 |
| `archive/v1` | `unsafe` | NOT-MERGED | なし |  | 一致 |
| `claude/sharp-cerf-h2tcht` | `safe` | なし | NO-PULL-REQUEST | 履歴 | 一致 |
| `codex/skills-action-evidence` | `unsafe` | NOT-MERGED | IGNORED-FILES |  | 一致 |
| `feat/github-cleanup-check` | `unsafe` | NOT-MERGED | IGNORED-FILES |  | 一致 |
| `main` | `unsafe` | BRANCH-DEFAULT | NO-PULL-REQUEST | 履歴 | 一致 |
| `spec/ms001-p2-glossary-plan` | `unsafe` | NOT-MERGED | なし |  | 一致 |
| `spec_to_doc_conversion` | `safe` | なし | IGNORED-FILES | PR #517 | 一致 |
| `subagent_model_settings_update` | `safe` | なし | なし | PR #527 | 一致 |

- 9件とも一致した。`unresolved` の理由はなかった。
- 道具だけを4つのブランチで動かし、前後で、Git の共通のディレクトリのファイル（オブジェクトを除く。大きさと更新日時）と参照の一覧が変わらないことを確かめた。照合のスクリプトを含めた実行では変化があった。スクリプトの `git status` による索引の更新か、並行する別の作業によるものと考えられるが、特定していない。
- `archive/skill-eval-20261001` は、PR が統合済みなので `safe` になる。残す意図のあるブランチかは、道具では分からない。スキル（TASK-053）で、利用者が残すと決めたブランチと、自分が作っていないブランチを消さないと書く。

## 確かめていないこと

- 途中のリベースと二分探索、ロック、場所のないワークツリー、浅いクローン、部分クローンの、このリポジトリでの動作（実際の Git を使う試験で確かめた）
- macOS での動作、Git 2.43 のほかの版
