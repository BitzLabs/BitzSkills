---
id: PLAN-012
title: "GitHub の方針ファイルと、読み取りだけの設定のチェックを作る（提案49 S1・S2）"
status: active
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
    passed:
      commit: "e5726e50bec9588353b5cada1d28305941b74163"
      at: "2026-12-23"
      by: "hide"
      manual:
        - condition: "利用者が ADR-110 を承認して accepted とした"
          result: "2026-12-23 に利用者が ADR-110 を承認し、accepted とした"
        - condition: "独立の検分で ADR-110・REQ-016・REQ-017・PLAN-012・TASK-046・TASK-047 に重大な指摘が残っていないことを確かめた"
          result: "独立の検分を2回行い、高の指摘は0件。2回目の中2件・低4件は b6fab6009 で直した。その修正は再検分を受けていない"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: .spec/extensions/bitz-doc.yaml の章に REQ-016 と REQ-017 を加えただけで、検査は弱めていない"
  - id: P2
    title: "方針ファイルの規範と読み取り"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
    passed:
      commit: "b09e4b773751c74540c9d63a36f2bad26b23b24b"
      at: "2026-12-23"
      by: "hide"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/bitz.yaml、.spec/requirements/REQ-016.md、ほか 9 件）: 新しい試験、コマンド、CI の専用のジョブを加えた。既存の試験の変更は、検査の手順の数をジョブごとに厳密に比べる形に改めた2件だけで、独立レビューで弱まっていないことを確かめた"
  - id: P3
    title: "設定のチェックとスキル"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: このリポジトリで草案の方針を使ってチェックを実行し、すべての項目の実際の値が、同じ時点の gh api の結果と一致することを確かめた
      - manual: 利用者が選んだ非公開のリポジトリと、管理者の権限がない公開リポジトリでもチェックを実行し、確かめられない項目が一致になっていないことを確かめた
    passed:
      commit: "6c89098c546373d2354afaf893d873d4aa24951a"
      at: "2026-12-23"
      by: "hide"
      manual:
        - condition: "このリポジトリで草案の方針を使ってチェックを実行し、すべての項目の実際の値が、同じ時点の gh api の結果と一致することを確かめた"
          result: "27項目のうち26項目は gh api の値と一致した。残る必須のチェックの報告は、test という報告がないことを独立レビューで確かめた"
        - condition: "利用者が選んだ非公開のリポジトリと、管理者の権限がない公開リポジトリでもチェックを実行し、確かめられない項目が一致になっていないことを確かめた"
          result: "利用者が選んだ非公開のリポジトリ（利用不可7・確認不能4）と cli/cli（確認不能16）で、確かめられない項目が一致になっていないことを確かめた"
      notes:
        - "検査の変更（.spec/requirements/REQ-017.md、tests/bitz-github/test_check_command.py、tests/bitz-github/test_check_e2e.py、ほか 9 件）: 試験の追加と、機能の追加に合わせた既存の試験の更新、REQ-017 の試験の登録。独立レビューで試験が有効なことを確かめた"
---

# PLAN-012 GitHub の方針ファイルと、読み取りだけの設定のチェックを作る（提案49 S1・S2）

## 目的

[提案49](../../docs/04.提案資料/49_GitとGitHubの開発の流れを支援するスキルの設計案.md) の最初の2段階を実装する。
方針ファイル `.github/bitz-github.toml` の規範と読み取り（REQ-016）、GitHub の設定を書き換えずに方針と比べるコマンド（REQ-017）、それを使う `github-setup` スキルの初版を作る。

## 非目標

- GitHub の設定の適用と、下見（提案49 の S5）
- `github-issue`、`github-pr` スキル（S3、S4）
- このリポジトリの正式な方針ファイルの配置と、D7（最新の `main` の取り込みの必須化）の適用
- 自動化の値（`auto`、`ask`、`deny`）に従って書き込みを行うこと。方針がない場合にすべてを `ask` とする扱い（提案49 §4.2）も、書き込みを行う S3 以降で要求にする
- `.agents/skills/` への複製、スキルの発火と行動の評価、公開

## 進め方

- **P1**: ADR-110 と REQ-016・REQ-017 を独立に検分し、利用者が承認する。
- **P2（TASK-046）**: 規範を司令塔が書き、`implementer` が方針の読み取りを実装する。
- **P3（TASK-047）**: 規範に項目と比較の規則を加え、`implementer` がチェックを実装する。スキルの本文は司令塔が書く。
- 規範から試験の期待値を決める。実装の出力を写して期待値にしない。
- `bitz_github` の純粋核と依存の向きは、専用の設定 `tests/tools/arch-config-github.json` で検査する。
  REQ-007、REQ-008、REQ-013 は `unit` の層と検査の対象を、`bitz` と `bitz_sdd` に定めているので、変えない。3つの要求を広げるかは、使ってから決める。
- 評価の道具（`evals/skills/`）は、`plugins/*/skills/` のスキルが7つであることを前提にしている。TASK-047 で `github-setup` を置く前に、集める範囲を評価の対象のプラグインに限る。評価の契約と過去の結果は変えない。
  `evals/skills/` はほかの作業でも変わっているので、TASK-047 を始めるときに `origin/main` で確かめ直す。
- CI には専用のジョブを加える。`unit`、`integration`、依存の向き、変えた行の分岐カバレッジを、そのジョブで確かめる。必須のチェックに加えるかは、D7 の適用のときに利用者が決める。
- 承認の後、REQ-016 と REQ-017 を `.spec/extensions/bitz-doc.yaml` の章に加える。PLAN の手入れとして、TASK と別のコミットにする。
- `.spec/` を変えたら、独立したコミットで `bitz-sdd doc build` を実行する。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
