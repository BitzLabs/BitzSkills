---
id: PLAN-029
title: "レビューと委譲の手順を配布するスキルへ移し、AGENTS.md を絞る（提案50 の段3）"
status: draft
relations:
  related:
    - REQ-035
    - ADR-115
phases:
  - id: P1
    title: "決定と要求"
    exit:
      - spec: {id: REQ-035, status: approved}
      - spec: {id: ADR-115, status: accepted}
      - check: clean
      - lint: clean
      - manual: "独立の検分で、ADR-115・REQ-035・PLAN-029 の草案に `critical` と `major` の指摘が残っていないことを確かめた"
  - id: P2
    title: "正本をスキルの参照資料に加える"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "事情を知らない担当が、加えた資料だけを読んで、合成した材料でレビューの依頼、レビュー、委譲を行い、その結果を独立の担当が判定した"
  - id: P3
    title: "固定した複製を進め、AGENTS.md と agents/ を参照に替える"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "移す前の規則の一覧と突き合わせ、残す、移した、消したのどれかがすべてに付いていることを確かめた"
---

# PLAN-029 レビューと委譲の手順を配布するスキルへ移し、AGENTS.md を絞る（提案50 の段3）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) §6 の段3を、ADR-115 の方法で行う（REQ-035）。

## 移すものの一覧

| 今の場所 | 内容 | 行き先 |
|---|---|---|
| `agents/review-process.md` | 要否と例外、種類、深さ、担当の替え方、見方の選び方、渡し方、記録 | `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate の扱い、記録の置き場は `agents/` に差分として残す |
| `agents/reviewer.md` | 担当の行動、見方、報告の形 | 同 `reviewer-conduct.md`。使い捨ての置き場と、Core の fixture の検分は差分として残す |
| `CLAUDE.md`、`.codex/instructions.md`、提案51 §6 | 会話を継がせない起動、水準、定義のひな形 | 同 `agent-definitions.md`。このリポジトリの設定の値は残す |
| `AGENTS.md`「サブエージェントへの委譲」、`agents/implementer.md` | 指示に書くこと、範囲の守り方、自己点検、報告、検収 | `sdd-implement` の `delegation.md`。役割の表、fixture と Core の順序、同時起動の数は残す |
| `agents/document-ids.md` | 番号の確かめ方と付け替え方 | 同 `extension-cli.md` の節。このリポジトリの実行体の呼び方と、確かめる時点は残す |
| `AGENTS.md`「コミット・PR 規約」 | 範囲の比較の読み方、記録を含む PR の統合の方法 | `extension-cli.md`（一部は記載済み）と `github-pr`。コミットの題の形、fixture と実装を分けること、rebase を既定とすることは残す |
| `AGENTS.md`「スキルの利用」の置き場と版、実行体、評価の作業場所 | このリポジトリの設定の説明 | `agents/skills.md`（新設。配布しない） |
| `AGENTS.md`「使い捨ての検証」 | 置き場と消し方 | 置き場と禁止の1文を残し、細かい手順は `agents/verification.md` へ |
| `AGENTS.md`のガードレール、役割の表、使う範囲、呼ぶ時点 | 常に守る決まり | 残す |

## 進め方

- **P1**: ADR-115、REQ-035、本書を独立に検分し、利用者が承認する。承認と同じ作業で、章立ての設定に加え、本書を `active` にする。
- **P2**: TASK は承認の後に作る。予定は次の3つで、正本の本文は司令塔が書く。1つの PR で統合する。
  1. レビューの資料3つと試験（Q2）
  2. 委譲の資料、番号の節、`github-pr` の文と試験（Q2）
  3. 事情を知らない担当による確認。Claude Code で行い、Codex でも1回行う。Codex の起動は、その前に回数と書き込む場所を示して承認を得る（Q1）
- **P3**: P2 を `main` に統合した後に行う。予定は次の2つで、1つの PR で統合する。
  1. 固定した複製と導入の案内を P2 の統合コミットへ進める（提案48 §7。`bitz-sdd` は `ids` のある版になる）
  2. `AGENTS.md` と `agents/` を、参照と差分に替える
- 7つのスキルの `description` は変えない。並行する PLAN-026 は、評価の基盤の整備の段階にある。正式な評価の開始の判断（同 P5）の前に P3 を終え、評価の対象を移した後の版にする。間に合わなければ、どちらの版を測るかを利用者に尋ねる。
- `TASK` の番号は、並行する作業が続けて使っているので、`TASK-100` から取る。
- verify と段階の通過の記録を含む PR は、マージコミットで統合する。

## 非目標

- 新しいスキルの追加、`bitz-sdd` と Core の動作、品質の記録のスキーマの変更
- `.claude/agents/`、`.codex/agents/`、`.agents/plugins/` の定義の作り直し
- 定型作業と fixture の担当の配布
- Antigravity での動作の確認（利用枠が戻った後に行う。提案51 §8）
- スキルの正式な評価

## 決めたこと（利用者）

- 2026-12-27: 仕分けの方針と、参照資料だけを読む形で対象外の作業と両立させること
- 2026-12-27: 提案51 の S1〜S9 と、§8 に残る確認を、この計画の妨げにしないこと
