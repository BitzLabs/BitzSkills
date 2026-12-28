---
id: "TASK-108"
title: "組合せのタグを付け、導入の定義と手順を公開する"
status: "done"
relations:
  addresses: [REQ-037:AC-01, REQ-037:AC-02, REQ-037:AC-06, REQ-037:AC-08]
  requires: [TASK-105, TASK-106, TASK-107]
changes:
  - ".claude-plugin/marketplace.json"
  - "README.md"
  - "AGENTS.md"
  - "agents/release.md"
  - ".spec/technical/TECH-005.md"
  - "docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md"
  - "tests/skills/"
  - ".spec/requirements/REQ-037.md"
  - "docs/04.提案資料/40_SDDの拡張の開発計画と進捗.md"
  - "docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md"
  - ".spec/extensions/bitz-sdd/TASK-108/"
  - ".spec/extensions/bitz-quality/TASK-108/"
x-plan: PLAN-030
x-phase: P3
x-risk: Q2
---

# TASK-108 組合せのタグを付け、導入の定義と手順を公開する

## Objective

ADR-116 の `Decision` 4 の順に、最初の公開を行う。

1. TASK-105〜TASK-107 を `main` に統合し、CI の成功を確かめる。最後に導入を確かめたコミットと、タグを付けるコミットの間で、`plugins/` に差がないことを確かめる。差があれば、導入を確かめ直す。版の検査は、最初の公開では比べる元がないと出る。
2. 同じ名前のタグが手元にもリモートにもないことを確かめる。対象のコミットと、1の結果を示して利用者の承認を得て、注釈付きのタグ `skills-v0.1.0` を付け、push する。付けたタグは動かさない。
3. 別の変更で、`.claude-plugin/marketplace.json` を置き、ルートの README にスキルと2つの CLI の手順を書く。どちらも `skills-v0.1.0`（Core の CLI は `v1.1.0`）を指す。`AGENTS.md` の構成に定義の置き場を加える。TASK-107 の結果が TECH-005 と違えば、利用者の承認を得て `draft` に戻し、直して再承認を得る。
4. 統合の後、README に書いた手順のままで導入する。2つの CLI は一時の置き場に入れ、利用者の環境の `bitz-sdd` は、固定した複製を進めるまで替えない。利用者の設定への登録は、承認を得て行う。このリポジトリの固定した複製と同じ名前のスキルが2つになりうることも示す。結果は、次の変更で記録する。

TASK-107 を終えた後に、導入されるファイル（プラグインの README を含む）の欠陥が見つかれば、この段階に加えた新しい TASK で直し、影響する CLI で導入を確かめ直す。

- タグの前なら、直したコミットを統合してから、1に戻る。
- タグの後なら、付けたタグは動かさない。変えたプラグインの版を上げ、前のタグを指して版の検査を動かし、承認を得て次のタグを付ける。定義と README は、新しいタグだけを指す。導入と使用に影響しない誤字は、利用者が決めれば次の公開に回してよい。

ほかの TASK の証拠が古くなれば、段階の通過の前に採り直す。

## Completion Criteria

- REQ-037 の AC-01、AC-02、AC-06、AC-08 の試験が `tests` に登録され、`bitz-sdd record verify` が `passed` になる。
- タグが、CI の通った `main` のコミットを指している。
- README に書いた手順のままで、CLI ごとにスキルを導入でき、`bitz` と `bitz-sdd` を導入できた結果と、スキルの案内が示す URL を開けた結果が、版と日を付けて提案52 に書かれている。
- 確かめていない CLI が、README と TECH-005 に書かれている。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
