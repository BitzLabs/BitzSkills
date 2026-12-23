# TASK-050 実際のリポジトリでの確認（live-check）

- **実施**: 司令塔。2026-12-23。対象のコード: `853d3a38d75025a360e2eea735bfa93492b4211f`（レビューの指摘を直した後に実行し直した）
- **コマンド**: `python3 plugins/bitz-github/skills/github-setup/scripts/github_setup.py start-check <名前> --format json`。対象はこのリポジトリ
- **比べ方**: 道具と別に書いたスクリプトで、`gh api` の GET（既定のブランチの先頭、ブランチの一覧）と `git` の読み取り（手元のブランチ、`origin/main`、状態）から期待する理由を求め、`blocked` の理由、起点、手元の起点、変更の有無、始める場所と比べた

| 名前 | 結果 | 理由 | 照合 |
|---|---|---|---|
| `feat/example-name` | `ready` | なし | 一致 |
| `main` | `blocked` | NAME-DEFAULT、NAME-PREFIX | 一致 |
| `feat/GITHUB-START-CHECK` | `blocked` | NAME-EXISTS | 一致 |
| `archive/skill-eval-20261001` | `blocked` | NAME-EXISTS、NAME-PREFIX | 一致 |
| `archive/skill-eval-20261001/x` | `blocked` | NAME-CONFLICT、NAME-PREFIX | 一致 |
| `feat` | `blocked` | NAME-CONFLICT、NAME-PREFIX | 一致 |
| `nope/a` | `blocked` | NAME-PREFIX | 一致 |
| `a..b` | `blocked` | NAME-INVALID、NAME-PREFIX | 一致 |

- 作業ツリーには、検証の記録のファイルが1件あり、始める場所はどれも `worktree` だった。
- 手元の起点は、既定のブランチの先頭と等しかった。
- 実行の前後で、このワークツリーの Git のディレクトリのファイル（大きさと更新日時）と、参照の一覧は変わらなかった。

## 列の途中のチェリーピック

使い捨てのリポジトリ（実際の Git）と `gh` の代役で、2つのコミットのチェリーピックを競合で止め、`git commit` で解決した。`CHERRY_PICK_HEAD` はなく `sequencer` だけが残り、`git status` は途中と示した。
`start-check` は、始める場所を `worktree`、`inProgress` を `cherry-pick` と示した。リモートは SSH の別名（`git@github-work:o/r.git`）で、手元の起点が先頭と等しいので、起点を確かめられたものとした。

## 確かめていないこと

- 手元の起点が古い場合、フォーク、bare のリポジトリの、実際の GitHub での動作（代役の試験で確かめた）
- macOS での動作
