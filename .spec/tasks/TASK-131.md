---
id: "TASK-131"
title: "固定した複製を更新し、P5 を含む版を公開して更新を確かめる"
status: "open"
relations:
  addresses: [REQ-037:AC-07, REQ-039:AC-03, REQ-039:AC-04]
  requires: [TASK-130]
changes:
  - ".agents/"
  - "AGENTS.md"
  - ".claude-plugin/marketplace.json"
  - "README.md"
  - "tests/skills/"
  - "tests/tools/test_agent_rules.py"
  - "docs/04.提案資料/48_スキルのこのリポジトリへの反映.md"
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
x-plan: PLAN-030
x-phase: P5
x-risk: Q2
---

# TASK-131 固定した複製を更新し、P5 を含む版を公開して更新を確かめる

## Objective

PLAN-030 の進め方と `agents/release.md` の手順に従い、TASK-129〜TASK-130 の変更を固定した複製に反映し、次の組合せのタグ（`skills-v0.1.2`）を付けて公開し、更新を確かめる。

1. **固定した複製の更新**: TASK-129〜TASK-130 を統合した `main` で、`.agents/skills/` と `.agents/skills-pin.json` を正本の最新コミットへ進め、`AGENTS.md` の `bitz-sdd` 囲みの版と実行体の案内、および提案48 を更新する（`AGENTS.md` の変更は、事前に差分を示して利用者の承認を得る）。
2. **タグの作成と公開**: `main` の CI 成功、`skills_release_check.py`（`skills-v0.1.1` と比べて `checked`）、導入を確かめたコミットとの `plugins/` の差、同じ名前のタグの不在を確かめ、対象のコミットを示して利用者の承認を得て、注釈付きタグ `skills-v0.1.2` を付けて push する。
3. **定義と README の更新**: 別の変更で `.claude-plugin/marketplace.json` と `README.md` を `skills-v0.1.2` に進める。
4. **更新の確認**: 統合の後、リポジトリ外の一時置き場（事前承認を得て終了後に削除）で、`skills-v0.1.1` から `skills-v0.1.2` への更新（CLI ごとのプラグインと `bitz-sdd` CLI）を確かめ、結果を提案52 に書く。利用者の設定は変えない。
5. **証拠の再確認**: P5 の変更で古くなった P3〜P5 の verify と品質の証拠を採り直す。

タグの後に欠陥が見つかれば、付けたタグは動かさず、この段階に加えた新しい TASK で直して、次のタグを付ける。

## Completion Criteria

- 固定した複製が固定の記録のコミットと一致し、`AGENTS.md` の囲みの版・実行体の案内および関連試験（`test_agent_rules.py`・`test_repo_skills.py`・`test_standing_rules.py`）が通っている。
- 版の検査（`skills_release_check.py`）が、前のタグと比べて `checked` で通った。
- `skills-v0.1.2` が公開され、`skills-v0.1.1` から `skills-v0.1.2` へ、書いた手順のままで更新できた結果が提案52 に書かれている。利用者の設定は変わっていない。
- この段階の変更で古くなった、P3〜P5 の TASK の `bitz-sdd record verify` が `passed` になり、品質の証拠の再確認が完了している。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
