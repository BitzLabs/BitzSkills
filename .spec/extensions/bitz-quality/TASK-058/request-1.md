# 1回目の依頼文

- 種類: 実装。回: 1。担当: 新しい（TASK-057 を見た担当とは別）。品質の帯: Q2
- 作業場所: `.worktrees/task-057-scope`、ブランチ `feat/task-057-scope`、PR なし
- 基準: TASK-058 の着手の直前の `05fa5d7e1`。ブランチ全体の基準は `origin/main` の `897757425`。対象のコミットは依頼の本文に書く
- 起点: TASK-058、REQ-027 AC-01〜AC-08、PLAN-018。品質計画: `plan.json`。実装の担当の実行 ID: `afbcb3f8b51285af9`（implementer）
- 証拠: 取得済み unit-tests、integration-tests、conformance（`conformance.md`）、arch（`arch.md`）、branch-coverage（`branch-coverage.md`）、live-check（`live-check.md`）。不足 verify-record（レビューの後に採る）、pr-ci-log（PR の前）。最終の証拠の回ではないので、`review.json` は作らない
- 変えたもの:
  - `plugins/bitz-sdd/src/bitz_sdd/`: `scope_rules.py`（純粋核）、`scope.py`、`scope_tasks.py`、`scope_generated.py`、`scope_text.py`、`doc_manifest.py` は新規。`changes.py`、`basever.py`、`gittree.py`、`doc_config.py`、`doc_build.py`、`schemas.py`、`cli.py` は既存
  - `plugins/bitz-sdd/spec/14_scope.md`、`01_共通契約.md`: 実装で見つかった点の規範の追記（`d6481ef6a`）
  - 版の 0.16.0、README、`tests/tools/arch-config.json`、試験、REQ-027 の `tests`
- 評価してほしい解釈: 3つの Git のどれかが標準エラー出力に何かを書けば止まり、`git diff` には `core.safecrlf=false` を付ける。一覧を取れない TASK のディレクトリは `SCOPE-TASK-UNREADABLE` とする
- 分かっている限界: `plan status` など、`ChangeSets` を使う既存のコマンドにも、`git diff` の警告で変更が抜ける同じ穴がある見込みで、この TASK では直さない。`cli.py` の複雑度は、前からの超過に1つずつ足した
- 特に疑ってほしい所: 範囲の外の変更があるのに終了コード0になる道。既にあるコマンド（`lint`、`plan status`、`doc build`）の動作が、切り出しで変わっていないか。試験の assert が、登録した AC の句を本当に確かめているか
- 選んだ見方: 自分で再現する、壊して確かめる、前の版と比べる
- 前の回の所見と処置: なし
- 実行する検査: `quality-review` が求めるもののうち、変えた所に関わるもの。fixture の全件は並行で実行する（`--jobs 8` で数分かかる）。外の読み取り: なし
