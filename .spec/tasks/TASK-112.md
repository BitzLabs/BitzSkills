---
id: "TASK-112"
title: "ひな形を含む版を公開し、利用者の設定に2系を登録する"
status: "open"
relations:
  addresses: [REQ-038:AC-09]
  requires: [TASK-111]
changes:
  - ".claude-plugin/marketplace.json"
  - "README.md"
  - "tests/skills/"
  - ".spec/requirements/REQ-038.md"
  - ".spec/technical/TECH-005.md"
  - "docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md"
  - ".spec/extensions/bitz-sdd/TASK-112/"
  - ".spec/extensions/bitz-quality/TASK-112/"
x-plan: PLAN-030
x-phase: P4
x-risk: Q2
---

# TASK-112 ひな形を含む版を公開し、利用者の設定に2系を登録する

## Objective

`agents/release.md` の手順で、TASK-109〜TASK-111 を統合した `main` に、次の組合せのタグを付けて公開する。

1. タグの前の確認（試験の CI の名前とジョブ、版の検査、導入を確かめたコミットとの `plugins/` の差、同じ名前のタグ）を行い、対象のコミットを示して利用者の承認を得て、タグを付ける。
2. 別の変更で、定義と README を新しいタグに進める。同じ変更で、README の導入、更新、取り除く手順に、囲みを入れる、更新する、消すことと、その手順を持つ資料を書く。
3. 統合の後、公開したタグから次の公開したタグへの更新を含めて、書いた手順のままで確かめる。
4. TASK-110 の結果を示し、利用者の承認を得て、利用者の設定に2系を登録する。登録を確かめた後に、承認を得て、1系の控えを消す。登録しないと利用者が決めれば、その理由と、控えの扱いを書く。

CLI の起動、利用者の設定への書き込み、控えの削除は、その前に、回数、対象、戻し方を示して承認を得る。
タグの後に欠陥が見つかれば、付けたタグは動かさず、この段階に加えた新しい TASK で直して、次のタグを付ける。

## Completion Criteria

- REQ-038 の AC-09 の試験が `tests` に登録され、`bitz-sdd record verify` が `passed` になる。
- 版の検査が、前のタグと比べて `checked` で通った。
- 前の公開したタグから新しいタグへ、書いた手順のままで更新できた結果が、CLI ごとに提案52 に書かれている。
- 利用者の設定への登録と、控えの扱いの結果が書かれ、承認した対象のほかは変わっていない。
- README と TECH-005 の確かめた CLI の文が、結果に合っている。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
