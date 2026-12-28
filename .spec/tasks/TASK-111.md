---
id: "TASK-111"
title: "このリポジトリの AGENTS.md を、同じひな形の囲みに替える"
status: "open"
relations:
  addresses: [REQ-038:AC-07, REQ-036:AC-01, REQ-036:AC-02, REQ-036:AC-03, REQ-036:AC-04, REQ-036:AC-05]
  requires: [TASK-109, TASK-110]
changes:
  - "AGENTS.md"
  - "CLAUDE.md"
  - "agents/"
  - ".agents/"
  - ".claude/agents/"
  - ".codex/"
  - "tests/tools/test_agent_rules.py"
  - "tests/skills/"
  - ".spec/requirements/REQ-036.md"
  - ".spec/requirements/REQ-038.md"
  - ".spec/decisions/ADR-115.md"
  - "docs/04.提案資料/48_スキルのこのリポジトリへの反映.md"
  - ".spec/extensions/bitz-sdd/TASK-111/"
  - ".spec/extensions/bitz-quality/TASK-111/"
x-plan: PLAN-030
x-phase: P4
x-risk: Q2
---

# TASK-111 このリポジトリの AGENTS.md を、同じひな形の囲みに替える

## Objective

ADR-117 の `Decision` 5〜7 を行う。ADR-115 の `Decision` 5 の順で、正本を最後に変えたコミットへ固定した複製を進めてから、`AGENTS.md` を替える。

- 替える前の `AGENTS.md` と `agents/` の規則の一覧を、元のコミットの ID を付けて作り、行き先を1つずつ付ける。
- `AGENTS.md` に3つの囲みを入れ、外に固有の決まりだけを書く。囲みの決まりを緩める今の許可と、`agents/` の例外は、名前を示した例外の形に書き直す（提案52 §7.4）。新しく緩める例外を加えない。
- 配布するスキルを変える PLAN の通過の条件に「このリポジトリの外で確かめた」を加える決まり（提案52 の Q2）を書く。
- `fixture-author` のモデルと思考レベルの水準を利用者に決めてもらい、`agents/` に書く（TASK-103 の R1-10）。
- REQ-036 を、提案52 §7.2 の案で改める。改めることの承認を得てから `draft` に戻してコミットし、直した文を示して再承認を得る。`approved` に戻るまで、`main` に統合しない。
- 直していない安全の弱点を記録に書かない決まり（`agents/reviewer.md`）を、記録のファイルの名前によらない形に直す（TASK-103 の R3-1）。
- `agents/release.md` の、公開の前に版をそろえる所に、ひな形の目印を加える。
- ADR-115 の `Notes`（節がなければ作る）と `Revision History` に、ADR-117 による改訂を書き足す。

`AGENTS.md` の直した文の全体を示し、利用者の承認を得てから統合する。固定先を進めると、`bitz-sdd` の導入の案内の版も変わる。利用者の環境の `bitz-sdd` は、統合の後に、コマンドを示して利用者が入れ替える。

## Completion Criteria

- 規則の一覧に、行き先のない規則がない。緩んだ規則と、新しい例外がないことを、独立の担当が確かめた。
- REQ-038 の AC-07 と、改めた REQ-036 の試験が `tests` に登録され、`bitz-sdd record verify` が `passed` になる。囲みの1行を変えた写しで失敗する。
- REQ-036 が、直した文について利用者の承認を得て `approved` に戻っている。
- `AGENTS.md` の大きさが、使う CLI の読む上限に収まる（囲みは合わせて約 10 KB ある）。
- 固定した複製が、固定の記録のコミットの内容と一致する。前からある試験が通る。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
