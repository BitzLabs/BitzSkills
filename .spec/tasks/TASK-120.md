---
id: "TASK-120"
title: "技術仕様と決定記録を変える PR を通常経路にし、そのリンクを軽い経路でも確かめる"
status: "open"
relations:
  addresses: [REQ-015:AC-03, REQ-015:AC-07, REQ-015:AC-09]
changes:
  - "tests/tools/ci_changes.py"
  - "tests/tools/test_ci_changes.py"
  - "tests/tools/test_self_spec_links_spec.py"
  - "tests/tools/test_repo_wiring.py"
  - ".github/workflows/ci.yml"
  - "agents/verification.md"
  - ".spec/requirements/REQ-015.md"
  - ".spec/extensions/bitz-sdd/TASK-120/"
  - ".spec/extensions/bitz-quality/TASK-120/"
x-plan: PLAN-032
x-phase: P2
x-risk: Q2
---

# TASK-120 技術仕様と決定記録を変える PR を通常経路にし、そのリンクを軽い経路でも確かめる

## Objective

適合 fixture の監査と試験が読む `.spec/technical/` と `.spec/decisions/` を変える PR で、全件の検査を動かす。その文書からのリンクの切れは、先の文書だけを変えた PR でも、統合の前に見つける。理由は ADR-119 にある。

構造メモ:

- 責務: 判定の道具（`ci_changes.py`）は、変更したパスとモードから経路を決める。リンクの試験（`test_self_spec_links_spec.py`）は、技術仕様と承認済みの決定記録の相対リンクの先と見出しがあることを確かめる。
- 境界: パスの判定（`is_spec_only_path`）は、文字列を受け取って真偽を返す純粋な関数のままとし、Git の読取りと出力は今の外殻に置く。リンクの試験では、文書の文字列からリンクと見出しを取り出す処理と、ファイルを読む処理を分ける。
- 試験の層: AC-03 と AC-07 は `tests/tools/test_ci_changes.py`（判定の関数は `unit` に当たる内容、監査の道具のソースの読取りは `integration`）。AC-09 は自己適用の試験（`integration`）と、合成の文書の文字列での取出しの試験。

## Completion Criteria

- `.spec/technical/` か `.spec/decisions/` の変更を1件でも含む PR が通常経路になり、似た名前の置き場と、ほかの `.spec/` の文書だけの変更は、今までどおり軽い経路になる。
- 監査の道具5つのソースに書かれた `.spec/` の置き場が、軽い経路の対象に入っていないことを試験で確かめる。道具は読み込まない。軽い経路の対象の置き場を書き足した写しでは、試験が失敗する。
- 技術仕様と承認済みの決定記録の相対リンクを、監査と同じ拾い方で確かめる試験が、軽い経路と通常経路の両方で動く。先がない、見出しがない、先のページが `docs/specs/` から `docs/archive/` へ移った、のそれぞれで失敗する。
- CI のジョブの構成と必須のチェックを変えていない。
- REQ-015 の `tests` に AC-07 と AC-09 を登録し、`bitz-sdd record verify TASK-120` が `passed` になる。
- 使い捨ての複製で、PLAN-032 の P2 の `manual` の3つの場合を確かめ、結果を残している。
- AC-08（自己適用でない試験が中身を読む文書が、軽い経路の対象にない）を、独立の検分で確かめている。
- Q2 の品質計画と、作業者と別の担当の品質レビューの記録があり、`critical` と `major` の指摘が残っていない。
