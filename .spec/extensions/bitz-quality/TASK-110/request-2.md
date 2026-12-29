種類: 差分の再レビュー
回: 2。担当: 続き（第1回 ef6d8230-4a40-4df4-9b79-939b37b0b709）
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p4、ブランチ spec/plan-030-p4-tasks、PR なし
対象のコミット: b44cc93e932bf35e69563ac8d035ef063b559ff6。基準: 39687db2f02b9a3e946c417c3ebb58bce6abb118（第1回対象）。後のコミットは、verify の記録とこの依頼文だけである
起点: TASK-110、REQ-037:AC-07、REQ-038:AC-04。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-110/plan.json
証拠: 必須 requirements、session-runs、full-flow、duplicate-skills、user-settings、regression（unit-and-branch は not_applicable）。
  更新した証拠: .spec/extensions/bitz-sdd/TASK-110/observations/verify-b44cc93e932bf35e69563ac8d035ef063b559ff6.json（b44cc93e9 で passed）。
変えたもの:
- plugins/bitz-github/skills/github-pr/references/standing-rules.md:4 の導入文を「Git、GitHub の書き込みと外部のコードの実行についての守り。スキルが選ばれなくても従う。」へ改めた（b44cc93e9）
- tests/skills/test_standing_rules.py:69 の `OTHERS["bitz-github"]` を同じ文へ更新した（b44cc93e9）

前の回の所見と処置:
- R1-1（minor）: 利用者の判断を受け、上記 b44cc93e9 で修正した
- R1-2、R1-4（info）: 記録のまま
- R1-3（info: TASK-109 と P3 の stale）: P4 通過前に対応

特に疑ってほしい所:
- R1-1 の修正文が 10 行目の「外部の人のコード」と整合し、元の守りや ADR-117 と矛盾しないか
- tests/skills/test_standing_rules.py がこの修正を正しく検証しているか
- verify-b44cc93e9...json と review.json の整合

実行する検査: bitz check TASK-110、tests/skills/test_standing_rules.py、tests/skills/test_plugin_distribution.py。ほかは要ると思えば実行してよい
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task110/（使い捨て）、.spec/extensions/bitz-quality/TASK-110/diff-review.md（`## 第2回` の見出しで追記）と review.json（b44cc93e9 を対象に更新）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。TASK-110 の changes の中に置く。証拠に、依頼文と rounds.md を数えない
