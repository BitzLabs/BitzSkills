---
id: "TASK-133"
title: "P5 を含む版（skills-v0.1.2）を公開し、更新と証拠を確かめる"
status: "open"
relations:
  addresses: [REQ-037:AC-01, REQ-037:AC-02, REQ-037:AC-06, REQ-037:AC-08]
  requires: [TASK-131]
changes:
  - ".claude-plugin/marketplace.json"
  - "README.md"
  - "tests/skills/"
  - "tests/tools/test_skills_release_check.py"
  - ".spec/technical/TECH-005.md"
  - "docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md"
  - ".spec/extensions/bitz-sdd/TASK-105/"
  - ".spec/extensions/bitz-sdd/TASK-106/"
  - ".spec/extensions/bitz-sdd/TASK-107/"
  - ".spec/extensions/bitz-sdd/TASK-108/"
  - ".spec/extensions/bitz-sdd/TASK-109/"
  - ".spec/extensions/bitz-sdd/TASK-110/"
  - ".spec/extensions/bitz-sdd/TASK-111/"
  - ".spec/extensions/bitz-sdd/TASK-112/"
  - ".spec/extensions/bitz-sdd/TASK-129/"
  - ".spec/extensions/bitz-sdd/TASK-130/"
  - ".spec/extensions/bitz-sdd/TASK-131/"
  - ".spec/extensions/bitz-sdd/TASK-133/"
  - ".spec/extensions/bitz-quality/TASK-105/"
  - ".spec/extensions/bitz-quality/TASK-106/"
  - ".spec/extensions/bitz-quality/TASK-107/"
  - ".spec/extensions/bitz-quality/TASK-108/"
  - ".spec/extensions/bitz-quality/TASK-109/"
  - ".spec/extensions/bitz-quality/TASK-110/"
  - ".spec/extensions/bitz-quality/TASK-111/"
  - ".spec/extensions/bitz-quality/TASK-112/"
  - ".spec/extensions/bitz-quality/TASK-129/"
  - ".spec/extensions/bitz-quality/TASK-130/"
  - ".spec/extensions/bitz-quality/TASK-131/"
  - ".spec/extensions/bitz-quality/TASK-133/"
x-plan: PLAN-030
x-phase: P5
x-risk: Q2
---

# TASK-133 P5 を含む版（skills-v0.1.2）を公開し、更新と証拠を確かめる

## Objective

PLAN-030 の進め方と `agents/release.md` の手順に従い、TASK-129〜TASK-131 を統合した `main` に組合せのタグ（`skills-v0.1.2`）を付けて公開し、更新と P3〜P5 の証拠を確かめる。

1. **タグの作成と公開**: TASK-129〜TASK-131 を統合した `main` の確定コミットについて、CI の成功、`skills_release_check.py`（`skills-v0.1.1` と比べて `checked`）、TASK-130 で導入を確かめたコミットとの `plugins/` の差が 0 であること、同じ名前のタグの不在を確かめ、対象のコミットを示して利用者の承認を得て、注釈付きタグ `skills-v0.1.2` を付けて push する。
2. **定義と README の更新**: 別の変更で `.claude-plugin/marketplace.json` と `README.md` を `skills-v0.1.2` に進めて統合する。
3. **更新の確認と README の更新**: 統合の後、リポジトリ外の一時置き場（事前に回数・場所・戻し方を示して承認を得て、終了後に削除）で、`skills-v0.1.1` から `skills-v0.1.2` への更新（CLI ごとのプラグインと `bitz-sdd` CLI）を確かめ、結果を提案52 に書く。結果に合わせて `README.md` の「確かめた CLI」の日付、版、確かめ方を更新する（確認に使った CLI の版が変わった場合は `TECH-005.md` の改訂要否も確認し、改める場合は承認を得て `draft` に戻す手順による）。利用者の設定は変えない。
4. **証拠の再確認**: P5 の変更で古くなった P3〜P5 の verify と品質の証拠を採り直す。

タグの後に欠陥が見つかれば、付けたタグは動かさず、この段階に加えた新しい TASK で直して、次のタグを付ける。

## Completion Criteria

- 版の検査（`skills_release_check.py`）が、前のタグと比べて `checked` で通った。
- `skills-v0.1.2` が公開され、`skills-v0.1.1` から `skills-v0.1.2` へ、書いた手順のままで更新できた結果が提案52 に書かれている。利用者の設定は変わっていない。
- `README.md` の「確かめた CLI」の日付、版、確かめ方が結果に合っている（CLI の版が変わった場合は `TECH-005.md` の扱いも確定している）。
- この段階の変更で古くなった P3〜P5 の全 TASK の `bitz-sdd record verify` が `passed` になり、品質の証拠の再確認が完了している。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
