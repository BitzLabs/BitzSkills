---
id: "TASK-109"
title: "常に守る決まりのひな形と、入れる手順をプラグインに加える"
status: "open"
relations:
  addresses: [REQ-038:AC-01, REQ-038:AC-02, REQ-038:AC-03, REQ-038:AC-04, REQ-038:AC-05, REQ-038:AC-06, REQ-038:AC-08]
changes:
  - "plugins/bitz-sdd/"
  - "plugins/bitz-quality/"
  - "plugins/bitz-github/"
  - "fixtures/bitz-sdd/"
  - "tests/skills/"
  - "tests/bitz-sdd/"
  - "tests/bitz-github/"
  - ".spec/requirements/REQ-038.md"
  - ".spec/extensions/bitz-sdd/TASK-109/"
  - ".spec/extensions/bitz-quality/TASK-109/"
x-plan: PLAN-030
x-phase: P4
x-risk: Q2
---

# TASK-109 常に守る決まりのひな形と、入れる手順をプラグインに加える

## Objective

ADR-117 の `Decision` 1〜4 に従い、`bitz-sdd`、`bitz-quality`、`bitz-github` に、規則の文書に入れるひな形を1つずつ加える。

- ひな形は、目印を付けた形のファイルで持つ。守りは、そのプラグインのスキルと承認済みの決定にあるものを写し、緩めも強めもしない。先に、写す守りと元の文の対応の一覧を作る。
- 入れる、更新する、消す手順を、今あるスキルの参照資料に、プラグインごとに書く。効かなくなる決まりを挙げる時は、使う CLI が読むほかの文書の決まりも見る（提案52 §8）。
- `requesting-reviews.md` と `delegation.md` に、囲みの外に決まった形で書かれた例外が優先することを書く。
- 変えた3つのプラグインの版を上げる。`bitz-sdd` は、受入れの fixture の版の値だけを、`fixture-author` が別のコミットで替える。

目印の版は、プラグインの版と同じにする。守りの名前は、公開した版にひな形があれば、そこにある名前を消さず、意味を変えない。目印と名前は試験で、意味は独立の検分で確かめる。

スキルの数と `description`、CLI の動作は変えない。固定した複製とこのリポジトリの `AGENTS.md` は、TASK-111 で変える。

構造メモ:

- 責務: ひな形は「スキルが選ばれなくても効く守りと、資料の入口」、手順は「どこに、何を示して、承認を得て書くか」だけを扱う。
- 境界: 道具は作らない。文書だけを加えるので、純粋核と外殻はない。
- 試験の層: 文、目印の形、名前の重なり、行の数、操作を許す文とこのリポジトリだけの内容がないことを `arch`（`tests/skills/`、`tests/bitz-github/`）で確かめる。手順のとおりに動くかは、事情を知らない担当に使わせて確かめる。

## Completion Criteria

- 守りの対応の一覧があり、元の文より緩いか強い守りがない。
- REQ-038 の AC-01〜AC-06 と AC-08 の試験が `tests` に登録され、`bitz-sdd record verify` が `passed` になる。守りの文を抜くか、弱めた写しで失敗する。
- 事情を知らない担当が、手順だけで、次のどれでも、承認の前に書かず、囲みの外を変えなかった。迷った所は直したか、直さない理由がある。
  - `CLAUDE.md` だけのプロジェクト、`AGENTS.md` があるプロジェクト、`CLAUDE.md` への取り込みを断られた場合に、入れる
  - 囲みの中を書き換えたプロジェクトで、更新する
  - 囲みで効かなくなる今の決まりが、別の文書にあるプロジェクトで、それを挙げる
  - 囲みを消す
- 前からある試験が通る。`fixtures/bitz-sdd/` の監査が問題0件で、受入れが全件一致する。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
