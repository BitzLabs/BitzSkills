---
id: PLAN-012
title: "GitHub の方針ファイルと、読み取りだけの設定のチェックを作る（提案49 S1・S2）"
status: draft
relations:
  related:
    - REQ-016
    - REQ-017
phases:
  - id: P1
    title: "決定と要求"
    exit:
      - spec: {id: REQ-016, status: approved}
      - spec: {id: REQ-017, status: approved}
      - check: clean
      - lint: clean
      - manual: 利用者が ADR-110 を承認して accepted とした
      - manual: 独立の検分で ADR-110・REQ-016・REQ-017・PLAN-012・TASK-046・TASK-047 に重大な指摘が残っていないことを確かめた
  - id: P2
    title: "方針ファイルの規範と読み取り"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
  - id: P3
    title: "設定のチェックとスキル"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: このリポジトリで草案の方針を使ってチェックを実行し、すべての項目の実際の値が、同じ時点の gh api の結果と一致することを確かめた
---

# PLAN-012 GitHub の方針ファイルと、読み取りだけの設定のチェックを作る（提案49 S1・S2）

## 目的

[提案49](../../docs/04.提案資料/49_GitとGitHubの開発の流れを支援するスキルの設計案.md) の最初の2段階を実装する。
方針ファイル `.github/bitz-github.toml` の規範と読み取り（REQ-016）、GitHub の設定を書き換えずに方針と比べるコマンド（REQ-017）、それを使う `github-setup` スキルの初版を作る。

## 非目標

- GitHub の設定の適用と、下見（提案49 の S5）
- `github-issue`、`github-pr` スキル（S3、S4）
- このリポジトリの正式な方針ファイルの配置と、D7（最新の `main` の取り込みの必須化）の適用
- `.agents/skills/` への複製、スキルの発火と行動の評価、公開

## 進め方

- **P1**: ADR-110 と REQ-016・REQ-017 を独立に検分し、利用者が承認する。
- **P2（TASK-046）**: 規範を司令塔が書き、`implementer` が方針の読み取りを実装する。
- **P3（TASK-047）**: 規範に項目と比較の規則を加え、`implementer` がチェックを実装する。スキルの本文は司令塔が書く。
- 規範から試験の期待値を決める。実装の出力を写して期待値にしない。
- `bitz_github` の純粋核と依存の向きは、専用の設定 `tests/tools/arch-config-github.json` で検査する。
  REQ-007、REQ-008、REQ-013 は `unit` の層と検査の対象を `bitz` と `bitz_sdd` に定めているので、変えない。3つの要求を広げるかは、使ってから決める。
- CI には専用のジョブを加える。必須のチェックに加えるかは、D7 の適用のときに利用者が決める。
- `.spec/` を変えたら、独立したコミットで `bitz-sdd doc build` を実行する。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
