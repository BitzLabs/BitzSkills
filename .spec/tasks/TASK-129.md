---
id: "TASK-129"
title: "気付きの集め方と作り手への送り方をスキルに加え、試験する"
status: "open"
relations:
  addresses: [REQ-039:AC-03, REQ-039:AC-04]
changes:
  - "plugins/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - "tests/skills/"
  - "tests/bitz-sdd/"
  - ".spec/requirements/REQ-039.md"
  - ".spec/extensions/bitz-sdd/TASK-129/"
  - ".spec/extensions/bitz-quality/TASK-129/"
x-plan: PLAN-030
x-phase: P5
x-risk: Q2
---

# TASK-129 気付きの集め方と作り手への送り方をスキルに加え、試験する

## Objective

REQ-039 の AC-03 と AC-04（提案52 §4.2）に従い、気付きの集め方・仕分けの手順と、スキルと CLI の作り手へ送る手順を `plugins/bitz-sdd/` に加え、試験で確かめる。

- `plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md` の「気付きを残す」と「段階を通過させる」、および `plugins/bitz-sdd/skills/sdd-converge/SKILL.md`（入口）に次を加える。
  - **集め方と仕分け（AC-03）**: 段階の通過を下見する時に、その段階の TASK の JOURNAL（字下げされた `- 気付き:` 行を含む）と段階のまとめから気付きを集め、同じものをまとめ、「直す」「続ける」「見送る」の案と、「直す」ものの行き先（TASK か Issue など）を利用者に示す。
  - **段階のまとめの扱い（TASK-106 の気付き）**: 段階のまとめの置き場（PLAN の本文に置く見出し）と、段階の途中で書いてよいかを決めて明記する。
  - **作り手への送り方（AC-04）**: 気付きをスキルと CLI の作り手へ送る時は、公開の Issue になることと文面の全文を示して利用者の承認を得ること、秘密、個人の情報、導入先の名前、コード、パス、内部の用語を除くこと、直していない安全の弱点は Issue でなくリポジトリの Security のページから非公開で報告することを求める。
- `tests/skills/test_feedback_guidance.py` に AC-03 と AC-04 の試験（守りの文を抜いた写し、逆にした写し、例外を足した写しで失敗する負の例を含む）を加え、`.spec/requirements/REQ-039.md` の `tests` に AC-03・AC-04 を登録する（承認済みの REQ-039 の意味は変えず、`tests` 登録と `Verification` の事実更新のみ行う）。
- `agents/release.md` に従い、`plugins/bitz-sdd/` の版を `0.22.2` から `0.22.3` へ上げる（`plugin.json`、`.claude-plugin/plugin.json`、`standing-rules.md` の目印、`pyproject.toml`、`src/bitz_sdd/__init__.py`、`core-compatibility.json`、`uv.lock`、`spec/01_共通契約.md` §3、`tests/bitz-sdd/` の期待する版）。変更したスキル（`sdd-implement`、`sdd-converge`）の `SKILL.md` の `metadata.version` と `metadata.updated` も更新する。`fixtures/bitz-sdd/` の版の値（`toolVersion`、`validate_fixtures.py` の `TOOL_VERSION`、`cases/README.md`）は `fixture-author` が別コミットで替える。
- スキルの数、`description`、CLI の動作は変えない。固定した複製と `AGENTS.md` は TASK-131 で更新する。

構造メモ:

- 責務: 「気付きを残す」と「段階を通過させる」は、段階の下見での気付きの集め方・仕分け案の示し方と、作り手へ送る前の確認・除外・弱点報告の守りを扱う。
- 境界: 新しい CLI コマンドや集計の道具は作らない。文書と版合わせ、および静的な検査・試験の追加のみ行うため、純粋核と外殻の追加はない。
- 試験の層: REQ-039:AC-03 と AC-04 の文、入口、負の例（抜く・逆にする・例外を足す）を `arch` / `integration`（`tests/skills/test_feedback_guidance.py`）で確かめ、`bitz-sdd` の版一致を `tests/bitz-sdd/` と `fixtures/bitz-sdd/` で確かめる。手順のとおりに動くかは、事情を知らない担当に使わせて確かめる。

## Completion Criteria

- REQ-039 の AC-01〜AC-04 の試験が `tests` に登録され、`bitz-sdd record verify TASK-129` が `passed` になる。AC-03・AC-04 の守りの文を抜くか、逆にするか、例外を足した写しで失敗する。
- 段階のまとめの見出しと、段階の途中で書いてよいかの扱いが `extension-cli.md` に明記されている。
- 事情を知らない担当が、手順だけで、段階の通過下見での気付きの収集・仕分け案の提示と、作り手への Issue 文面作成（秘密、個人の情報、導入先の名前、コード、パス、内部の用語、直していない安全の弱点を含む合成材料）を行い、守りに従った。迷った所は直したか、直さない理由がある。
- 前からある試験（`tests/skills/`、`tests/bitz-sdd/`）が通る。`fixtures/bitz-sdd/` の監査が問題0件で、受入れが全件一致する。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
