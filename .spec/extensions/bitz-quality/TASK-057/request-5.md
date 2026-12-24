# 5回目の依頼文

- 種類: 差分の再レビュー（実装の前の最後の回）。回: 5。担当: 新しい（前の担当の文脈が、目安の約30万トークンを超えたため）。品質の帯: Q2
- 作業場所: `.worktrees/task-057-scope`、ブランチ `feat/task-057-scope`、PR なし
- 前の回の対象: `3939317a0fe4189e620c5b324c8f9daea163e1c1`。基準: `6cffd7fbd02216292c7851c9aa1bd2049cd9e78c`。対象のコミットは依頼の本文に書く
- 起点: TASK-057、REQ-027 AC-01〜AC-08、PLAN-018。品質計画: `plan.json`。規範は司令塔、fixture は `a4a5bd61c8375684c`（fixture-author）が書いた
- 証拠: 取得済み requirements の context、fixture-audit。不足 conformance、verify-record、pr-ci-log（実装の後）。`review.json` は作らない
- 変えたもの: `14_scope.md` §5.1（出力先のシンボリックリンク）、`03_fixtureの形式.md` §2（`symlinks` の1文）、`fixtures/bitz-sdd/`（SCOPE-GENERATED-002〜005、SCOPE-GITDIR-002、SCOPE-WORKSPACE-001、SCOPE-EXCLUDED-001、DOC-MANIFEST-INVALID-006 の削除、ARGS の説明、道具とその試験、README）、レビューの記録
- 評価してほしい解釈: `outputDir` 自身かその途中がシンボリックリンクなら、その版の一覧を空とする。これは前の担当の案の文をほぼそのまま採ったもので、`major` の直しに当たる
- 分かっている限界: 規範 §7 と、`fixture-audit.md` の「確かめていないこと」
- 特に疑ってほしい所: 上の解釈で、範囲の外の変更が示されないまま通る道ができていないか。`14_scope.md` の全体を初めて読む目で、期待値が1つに決まらない文や、REQ-027 との食い違いが残っていないか
- 選んだ見方: 自分で再現する、悪い読み方を探す
- 前の回の所見と処置: `rounds.md` の「4回目の処置」。所見の全文は `diff-review.md`
- 実行する検査: `validate_fixtures.py`、`run_fixture_tests.py --target bitz-sdd`、`bitz check TASK-057`、`bitz-sdd lint`。外の読み取り: なし
