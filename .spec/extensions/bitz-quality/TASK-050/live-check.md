# TASK-050 実際のリポジトリでの確認（live-check）

- **実施**: 司令塔。2026-12-23。対象のコード: `19566b196f395b2f296c5b5ced0d80535d9b5278`（TASK-051、TASK-052 を統合した `main`）。P2 の通過のために採り直した。前の版は `7e213cd61` で採った（Git の履歴に残る）
- **コマンド**: `python3 plugins/bitz-github/skills/github-setup/scripts/github_setup.py start-check <名前> --format json`。対象はこのリポジトリ
- **比べ方**: 道具と別に書いたスクリプトで、`gh api` の GET（既定のブランチの先頭、ブランチの一覧）と `git` の読み取り（手元のブランチ、`origin/main`、状態）から期待する理由を求め、`blocked` の理由、起点、手元の起点、変更の有無、始める場所と比べた

| 名前 | 結果 | 理由 | 照合 |
|---|---|---|---|
| `feat/example-name` | `ready` | なし | 一致 |
| `main` | `blocked` | NAME-DEFAULT、NAME-PREFIX | 一致 |
| `feat/PLAN-016-p2-adr-baseline` | `blocked` | NAME-EXISTS | 一致 |
| `archive/v1` | `blocked` | NAME-EXISTS、NAME-PREFIX | 一致 |
| `archive/v1/x` | `blocked` | NAME-CONFLICT、NAME-PREFIX | 一致 |
| `feat` | `blocked` | NAME-CONFLICT、NAME-PREFIX | 一致 |
| `nope/a` | `blocked` | NAME-PREFIX | 一致 |
| `a..b` | `blocked` | NAME-INVALID、NAME-PREFIX | 一致 |

- 8つの名前を、追跡していないファイルが2件ある状態と、変更のない状態の2回で実行し、どちらもすべて一致した。始める場所は、変更があるときは `worktree`、ないときは `current` だった。
- 手元の起点は、既定のブランチの先頭と等しかった。
- 実行の前後で、参照の一覧は変わらなかった。Git のディレクトリのファイルが変わらないことは、前の版で確かめた。

## 列の途中のチェリーピック（前の版 `7e213cd61` で確かめた）

使い捨てのリポジトリ（実際の Git）と `gh` の代役で、2つのコミットのチェリーピックを競合で止め、`git commit` で解決した。`CHERRY_PICK_HEAD` はなく `sequencer` だけが残り、`git status` は途中と示した。
`start-check` は、始める場所を `worktree`、`inProgress` を `cherry-pick` と示した。リモートは SSH の別名（`git@github-work:o/r.git`）で、手元の起点が先頭と等しいので、起点を確かめられたものとした。

## 確かめていないこと

- 手元の起点が古い場合、フォーク、bare のリポジトリの、実際の GitHub での動作（代役の試験で確かめた）
- macOS での動作
