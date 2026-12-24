---
id: PLAN-018
title: "変えたファイルを TASK の変更範囲と比べるコマンド scope を作る（提案50 W1）"
status: active
relations:
  related:
    - REQ-027
phases:
  - id: P1
    title: "要求"
    exit:
      - spec: {id: REQ-027, status: approved}
      - check: clean
      - lint: clean
      - manual: 独立の検分で REQ-027・PLAN-018・TASK-057・TASK-058・TASK-059 に重大な指摘が残っていないことを確かめた
    passed:
      commit: "5becf052a322aa4ed5b548c8e3ae0fa6195a2867"
      at: "2026-12-24"
      by: "Hide"
      manual:
        - condition: "独立の検分で REQ-027・PLAN-018・TASK-057・TASK-058・TASK-059 に重大な指摘が残っていないことを確かめた"
          result: "独立の検分を4回行った。1回目の重大な指摘4件はすべて直り、2〜4回目は重大な指摘が0件だった。残る info は、--base を省いた場合の fixture を TASK-057 に含めることと、その申し送りの記録である"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 生成する仕様書の章に REQ-027 を加え、章の説明を合わせただけで、検査は弱めていない"
  - id: P2
    title: "規範と実装"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "PR #580 の変更で範囲の外の3つをすべて示し、TASK として進めた過去の PR で範囲の外の件数が「調べたこと」より増えていないことを確かめた"
    passed:
      commit: "fce9fa998673973ce0dd3bfdb078cd5dc289997f"
      at: "2026-12-24"
      by: "Hide"
      manual:
        - condition: "PR #580 の変更で範囲の外の3つをすべて示し、TASK として進めた過去の PR で範囲の外の件数が「調べたこと」より増えていないことを確かめた"
          result: "PR #580 の3つのファイルをすべて示し、TASK として進めた PR を含む19件で、範囲の外の件数が「調べたこと」と一致し、増えていない（TASK-058 の live-check.md）"
      notes:
        - "検査の変更（.spec/requirements/REQ-027.md、tests/bitz-sdd/test_scope.py、tests/unit/bitz-sdd/test_scope_rules.py）: REQ-027 の AC-01〜AC-08 に試験を登録し、新しい試験を2つ加えただけで、検査は弱めていない"
        - "通過の条件の変更（条件の履歴 2 件）: 条件の文は承認の時から変えていない。引用符がなく、# から後が読まれていなかったのを直した"
  - id: P3
    title: "このリポジトリでの利用"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: 実際の PR の CI で、ジョブの要約に結果が示され、範囲の外のファイルがあっても必須のチェックが落ちないことを確かめた
    passed:
      commit: "4f78075c769f6ffb1d593c4ca7645edad8ac0030"
      at: "2026-12-24"
      by: "Hide"
      manual:
        - condition: "実際の PR の CI で、ジョブの要約に結果が示され、範囲の外のファイルがあっても必須のチェックが落ちないことを確かめた"
          result: "確認用の PR #589 の CI で、要約に結果が示され、範囲の外のファイルが62個あっても、必須のチェック6件が落ちなかった。要約の画面も見て、表示に問題がなかった"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/requirements/REQ-027.md、tests/tools/test_scope_report.py）: CI のジョブと試験を加え、REQ-027 の AC-09〜AC-13 に登録しただけで、今ある検査は弱めていない"
---

# PLAN-018 変えたファイルを TASK の変更範囲と比べるコマンド scope を作る（提案50 W1）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) の W1 を実装する（REQ-027）。
`bitz-sdd` に読み取りだけのコマンド `scope` を加え（0.16.0）、PR の前と CI で使う。

## 非目標

- 範囲の外の変更で CI を落とすこと。理由は下の「決めたこと」の1にある
- Core の `bitz check <TASK-ID>` の変更
- 複合ワークスペースへの対応
- `.agents/skills/` の複製と、スキルの本文の変更。複製の更新は提案48 §7 により別の TASK とする
- `plan.json` と `review.json` の道具（W4）

## 決めたこと（2026-12-24、利用者）

| # | 論点 | 決定 | 理由 |
|---|---|---|---|
| 1 | CI での扱い | 要約に注意として示し、落とさない | TASK のない変更（提案資料、方針ファイルなど）は、ほとんどが範囲の外になる。下の調べで確かめた |
| 2 | TASK を指定しない時に比べる相手 | 進行中の TASK のうち、`requires` がすべて `done` のもの。同じ変更で作って `done` にした TASK も含む | 経過の記録がある TASK に絞ると、記録を書く前の正しい変更まで外になる。前提が終わっていない TASK まで含めると、まだ始めていない作業の範囲が、ほかの変更を隠す |
| 3 | 並行する別の TASK の範囲に、偶然入る変更 | 入った TASK の ID を、コマンドと CI の要約に示し、人が見る。確実に比べたい時は TASK を指定する | 自動では、どの TASK の作業か決められない |
| 4 | 範囲を同じ PR の中で広げた場合 | 今の版で比べ、広げた項目を示す | 正当な見直しを妨げず、後から範囲を合わせたことが見える |
| 5 | 入れ子のワークスペースの中のファイル | ほかと同じく比べる | `fixtures/` の多くは入れ子の中にあり、Core と同じく除くと、fixture の無関係な変更が隠れる |

## 調べたこと（2026-12-24）

`main` の `687d839b4` から前の60のコミット（1番目の親の側）に、REQ-027 の定義を使い捨てのスクリプトで当てた。コマンドの実装ではないので、P2 で確かめ直す。

| 変更 | 範囲の外の件数 | 内容 |
|---|---|---|
| PR #580 | 3 | 変えた3つのすべて。見つけたかった例である |
| TASK の実装の PR #545、#548、#555、#556、#564、#565、#566、#568、#575 | 0 | — |
| TASK の実装か記録の PR #544 | 4 | ADR と提案資料 |
| 同 #557、#572、#581 | 2ずつ | 提案資料 |
| 仕様だけの PR #552、#561 | 6、7 | 待っている TASK の範囲の REQ、章立て、ADR、提案資料 |
| PR #546、#547、#542 | 6、12、8 | TASK のない作業 |
| 提案資料と方針ファイルだけの変更 | ほとんどすべて | `ea9484a58` の `AGENTS.md` は、別の作業の TASK-045 の範囲に入り、外にならなかった |

## 進め方

- **ADR**: 起こさない。ADR-091 の範囲の中で、読み取りだけのコマンドを加える。決定を変える必要が出たら、PLAN-016 の完了を待って起こす。
- **P1**: 要求を独立に検分し、利用者が承認する。承認と同じ PR で、REQ-027 を `.spec/extensions/bitz-doc.yaml` の `sdd-extension` の章に加え、PLAN-018 を `active` にし、
  `doc build` で生成し直して、`tests/tools/test_self_*_spec.py` を手元で実行する。
- **P2**: 規範とスキーマは司令塔、fixture は `fixture-author`（TASK-057）、実装と単体試験は `implementer`（TASK-058）が受け持つ。`verify` の記録は、2つの TASK が終わってからまとめて採る。
  2つの TASK は1つの PR で統合する。スキーマを加えると、`schemas.py` に登録するまで wheel の試験が失敗し、fixture も実装まで通らないためである。
- **P3（TASK-059）**: CI のジョブと `AGENTS.md` の手順を加え、実際の PR で確かめる。
- **提案50 の段2**: TASK-058 で、`agents/review-process.md` の方法を最初から試し、提案50 §5.7 の項目を記録する。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
