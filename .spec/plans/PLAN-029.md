---
id: PLAN-029
title: "レビューと委譲の手順を配布するスキルへ移し、AGENTS.md を絞る（提案50 の段3）"
status: active
relations:
  related:
    - REQ-035
    - REQ-036
    - ADR-115
phases:
  - id: P1
    title: "決定と要求"
    exit:
      - spec: {id: REQ-035, status: approved}
      - spec: {id: REQ-036, status: approved}
      - spec: {id: ADR-115, status: accepted}
      - check: clean
      - lint: clean
      - manual: "独立の検分で、ADR-115・REQ-035・REQ-036・PLAN-029 の草案に `critical` と `major` の指摘が残っていないことを確かめた"
    passed:
      commit: "1e3bead4c5af7201b752f7794ee4372f38b89b87"
      at: "2026-12-27"
      by: "Hide"
      manual:
        - condition: "独立の検分で、ADR-115・REQ-035・REQ-036・PLAN-029 の草案に `critical` と `major` の指摘が残っていないことを確かめた"
          result: "確認した。問題ない"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 確認した。問題ない"
  - id: P2
    title: "正本をスキルの参照資料に加える"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "事情を知らない担当が、加えた資料だけを読んで、合成した材料でレビューの依頼、レビュー、委譲を行い、その結果を独立の担当が判定した"
      - manual: "7つのスキルの入口の数と `description` が、c0d2b3907 と同じであることを確かめた"
    passed:
      commit: "442eaec8a5d5ccad5c7967ef427f4346235510d0"
      at: "2026-12-27"
      by: "Hide"
      manual:
        - condition: "事情を知らない担当が、加えた資料だけを読んで、合成した材料でレビューの依頼、レビュー、委譲を行い、その結果を独立の担当が判定した"
          result: "確認した。問題ない"
        - condition: "7つのスキルの入口の数と `description` が、c0d2b3907 と同じであることを確かめた"
          result: "確認した。問題ない"
      notes:
        - "検査の変更（.spec/requirements/REQ-035.md、tests/bitz-github/test_pr_skill.py、tests/skills/test_review_delegation.py）: 確認した。問題ない"
  - id: P3
    title: "固定した複製を進め、AGENTS.md と agents/ を参照に替える"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "移す前の規則の一覧と突き合わせ、残す、移した、消した理由のどれかが、すべての規則に付いていることを確かめた"
      - manual: "替えた後の文書で、本書の場面 a〜d の答えが1つに決まることを、独立の担当が確かめた"
    passed:
      commit: "3d569f2f07eeee4171ded7cd5b33ce610acd6f6f"
      at: "2026-12-27"
      by: "Hide"
      manual:
        - condition: "移す前の規則の一覧と突き合わせ、残す、移した、消した理由のどれかが、すべての規則に付いていることを確かめた"
          result: "確認した。問題ない"
        - condition: "替えた後の文書で、本書の場面 a〜d の答えが1つに決まることを、独立の担当が確かめた"
          result: "確認した。問題ない"
      notes:
        - "検査の変更（.spec/requirements/REQ-036.md、tests/tools/test_agent_rules.py）: 確認した。問題ない"
---

# PLAN-029 レビューと委譲の手順を配布するスキルへ移し、AGENTS.md を絞る（提案50 の段3）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) §6 の段3を、ADR-115 の方法で行う（REQ-035、REQ-036）。

## 移すものの一覧

| 今の場所 | 内容 | 行き先 |
|---|---|---|
| `agents/review-process.md` | 要否と例外、後に回せる条件、種類、深さと次へ進めない条件、担当の替え方、見方の選び方、渡し方、記録と公開しないもの | `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate の扱い、記録の置き場は、差分として残す |
| `agents/reviewer.md` | 担当の行動、見方、報告の形 | 同 `reviewer-conduct.md`。使い捨ての置き場と、Core の fixture の検分は、差分として残す |
| `CLAUDE.md`、`.codex/instructions.md`、提案51 §6 | 会話を継がせない起動、水準、定義のひな形 | 同 `agent-definitions.md`。このリポジトリの設定の値と、`fixture-author` と事情を知らない担当の `fork_turns="none"` は残す |
| `AGENTS.md`「サブエージェントへの委譲」、`agents/implementer.md` | 指示に書くこと、範囲の守り方、自己点検の一般の部分、報告、検収の仕方 | `sdd-implement` の `delegation.md`。役割の表、委譲の守り、fixture と Core の順序、`fixtures/` を変えない禁止、Core に固有の自己点検、軽微な作業の扱い、同時起動の数は残す |
| `AGENTS.md`「レビューの実施」 | 統合する変更はすべてレビューを受ける決まり | 残す |
| `agents/document-ids.md` | 番号の確かめ方と付け替え方 | `sdd-implement` の `extension-cli.md` の節。このリポジトリの実行体の呼び方は差分として、確かめる時点は `AGENTS.md` に残す |
| `AGENTS.md`「コミット・PR 規約」 | 範囲の比較の読み方、記録を含む PR の統合の方法の一般の部分 | `extension-cli.md`（一部は記載済み）と `github-pr`。`scope` を実行する時点、フォークの PR の扱い、コミットの題の形、fixture と実装を分けること、rebase を既定とすること、マージコミットにする条件は残す |
| `AGENTS.md`「スキルの利用」の置き場と版、評価の作業場所 | このリポジトリの設定の説明 | `agents/skills.md`（新設。配布しない）。固定した複製を直接編集しない決まりは残す |
| `AGENTS.md`「実行体」 | 導入のコマンド2行と版の表示、補足 | コマンドと版の表示は残す（REQ-006 AC-04）。補足は `agents/skills.md` |
| `AGENTS.md`「使い捨ての検証」 | 置き場と消し方 | 置き場と、外に書かない決まりを残し、細かい手順は `agents/verification.md` へ |
| `AGENTS.md`のほかの節（役割、構成、ガードレール、検証コマンド、文書の作法、使う範囲、呼ぶ時点、`github-*`、並行開発） | 常に守る決まりと、このリポジトリの説明 | 残す |

ここにない規則は残す。P2 の最初の TASK で、`AGENTS.md`、`CLAUDE.md`、`.codex/instructions.md`、`agents/` の規則を1つ1行で並べた一覧を、元のコミットの ID を付けて作り、行き先を1つずつ付ける。一覧は、その TASK の品質の記録の置き場に置く。P3 では書き換えず、突き合わせの結果を P3 の TASK の記録に書く。

## 進め方

- **P1**: ADR-115、REQ-035、REQ-036、本書を独立に検分し、利用者が承認する。承認と同じ作業で、章立ての設定に加え、本書を `active` にする。
- **P2 と P3 は、1つのブランチと1つの PR で行う**。正本を加えたコミットを固定先にし、同じ PR で参照に替える（ADR-115 の `Decision` 5）。TASK は承認の後に作る。本文は司令塔が書く。
- **P2** の予定の TASK は次の2つとする。
  1. 規則の一覧、レビューの資料3つ、委譲の資料、番号の節、4つのスキル（`quality-review`、`sdd-implement`、`sdd-plan`、`github-pr`）の本文、試験（Q2、REQ-035）。分けると、後の TASK の試験の登録が先の TASK の証拠を古くするので、1つにまとめる（PLAN-010 と同じ）
  2. 事情を知らない担当による確認（Q1）。1 の本文と試験をコミットした後、1 の独立のレビューの前に行い、結果を依頼文の証拠に書く。`requires` に 1 を入れない（互いに待って止まるため）。レビューで手順の意味を直したら、直した手順だけをもう一度行う。
     このリポジトリの `AGENTS.md`、`CLAUDE.md`、`agents/` が写されない場所で行い、写されたものを結果に書く。写されると、資料の書き漏れがあっても正しく動いてしまうためである。
     `.venv/probe-<名前>/` の中で `git init` しても、CLI が親の `CLAUDE.md` か `AGENTS.md` を読むかは確かめていないので、本番の前に、写されたものを1回確かめる。資料と合成した材料は、その場所に写して渡し、このリポジトリの中のファイルを読ませない。ファイルを読んだ時に途中で写されることもあるので、写されたものは、始めと終わりの両方で確かめる。
     写されるなら、リポジトリの外の作業場所を、書き込みの承認を得て使う。避けられなければ、その限界を依頼文に書く。
     Claude Code で行い、Codex でも1回行う。CLI の起動は、その前に回数と書き込む場所を示して承認を得る
- **P3** の予定の TASK は次の2つとし、どちらも Q2 とする。
  1. 固定した複製と導入の案内を、P2 を通過した後の、正本を最後に変えたコミットへ進める（提案48 §7。`bitz-sdd` は `ids` のある版になる）
  2. `AGENTS.md` と `agents/` を、参照と差分に替え、守りの設定に新しい場所を加える（REQ-036）。`AGENTS.md`、`CLAUDE.md`、`.codex/instructions.md`、`agents/*.md`（`worker.md` と `fixture-author.md` を含む）から、移した節と節の番号を指す文を検索し、新しい場所に直す

  どちらも `AGENTS.md` を変えるので、2 の `requires` に 1 を入れず、両方のコミットがそろった後に、レビューを受け、verify と品質の記録を採る。
- P3 で正本を直したら、P2 の記録を採り直し、固定先と複製を進め直す。統合の承認を求める直前に、次の出力が空であることを確かめる（`'plugins/*/skills'` の形では、差があっても0件になる）。

  ```text
  git diff --stat <固定先> HEAD -- plugins/bitz-core/skills plugins/bitz-sdd/skills plugins/bitz-quality/skills plugins/bitz-quality/schemas plugins/bitz-quality/examples
  ```

- 新しい版の `bitz-sdd` の導入は、統合の後に行う。PR の本文にも書く。
- `main` を取り込む時と、統合の承認を求める直前に、移す元の文書が `main` で変わっていないかを `git diff` で確かめ、変わっていれば、正本に加えるか差分として残すかを決める。
- 7つのスキルの `description` は変えない。並行する PLAN-026 は、評価の基盤の整備の段階にある。正式な評価の開始の判断（同 P5）の前に統合を終え、評価の対象を移した後の版にする。間に合わなければ、どちらの版を測るかを利用者に尋ねる。
- `TASK` の番号は、並行する作業が続けて使っているので、`TASK-100` から取る。
- verify と段階の通過の記録を含む PR は、マージコミットで統合する。

## 非目標

- 新しいスキルの追加、`bitz-sdd` と Core の動作、品質の記録のスキーマの変更
- `.claude/agents/`、`.codex/agents/`、`.agents/plugins/` の定義の作り直し
- 定型作業と fixture の担当の配布
- Antigravity での動作の確認（利用枠が戻った後に行う。提案51 §8）。確かめていないことを資料に書いて配る
- スキルの正式な評価

## 決めたこと（利用者）

- 2026-12-27: 仕分けの方針と、参照資料だけを読む形で対象外の作業と両立させること
- 2026-12-27: 提案51 の S1〜S9 と、§8 に残る確認を、この計画の草案を始める妨げにしないこと

## 場面

替えた後の文書で、答えが1つに決まることを確かめる（P3）。

- a. Core の実装の TASK をレビューに出す。頼む側と担当は、それぞれどの文書を読むか
- b. レビューの規則に穴が見つかり、今日から効かせたい
- c. `bitz-sdd` だけを導入したほかのプロジェクトで、Q2 の実装を委譲し、独立のレビューを頼む
- d. PLAN で管理しない小さな修正の PR を統合する
