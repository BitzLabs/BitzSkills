# 1回目の依頼文

- 種類: 実装。回: 1。担当: 新しい。品質の帯: Q2
- 作業場所: `.worktrees/task-059-scope-ci`、ブランチ `feat/task-059-scope-ci`、PR なし
- 基準: `9436e284e10ba6485689280db51047ec8f4c78ef`（`main`）。対象のコミットは依頼の本文に書く
- 起点: TASK-059、REQ-027 AC-09〜AC-13、PLAN-018 P3。品質計画: `plan.json`。実装の担当の実行 ID: `a29c44f79683a539e`（implementer）。AGENTS.md と提案50 は司令塔が書いた
- 証拠: 取得済み wiring-tests（`wiring-tests.md`）。不足 verify-record、live-check、pr-ci-log（PR の後）。`review.json` は作らない
- 変えたもの: `.github/workflows/ci.yml`（ジョブ `task-scope`）、`tests/tools/scope_report.py` と `test_scope_report.py`（新規）、`AGENTS.md`（検証コマンドの表、CI の説明、コミット・PR 規約）、REQ-027 の `tests`、提案50 §6.3 と一覧、fixture の README の1文、TASK-059 の範囲と構造メモ
- 評価してほしい解釈: 標準エラー出力と読めない標準出力はログだけに出す。AC-09 にない比べないファイルは、要約に件数だけを出す。大きさの上限を超えた一覧は、後ろから一覧ごと省く
- 分かっている限界: ランナーと要約の実際の動作は、PR で確かめる。ほかに、公開しない限界が1件ある（minor。内容は利用者に直接渡す）
- 特に疑ってほしい所: 比べられなかったのに成功に見える道。PR の作成者の文字列が、ワークフローの命令、Markdown、HTML、通知（`@`、`#`）になる道。AGENTS.md の手順を悪く読むと、範囲の外を書かずに済むか、逆に進めなくなるか。提案50 §6.3 が記録と合うか
- 選んだ見方: 悪い読み方を探す、壊して確かめる、記録を事実と突き合わせる
- 場面（AGENTS.md の答えが1つに決まるか）: (1) TASK のない文書だけの PR で終了コード1。(2) TASK の PR で、並行する別の TASK の範囲に入ったファイルがある。(3) 終了コード3。(4) PR を作った後に `main` を取り込んだ。(5) fork からの PR
- 前の回の所見と処置: なし。外の読み取り: 公開の文書（GitHub Actions のランナーの命令と要約の仕様）
