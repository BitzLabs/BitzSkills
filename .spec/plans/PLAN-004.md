---
id: PLAN-004
title: "試験の層と構造の検査をこのリポジトリに入れる（提案44 Step 2）"
status: active
phases:
  - id: P1
    title: "計測と方針"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - manual: 計測の結果をもとに、純粋核と外殻の分け方、tests/unit/ の置き場、閾値の扱いを利用者が決めた
      - spec: {id: REQ-007, status: approved}
      - manual: 方針と要求を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
  - id: P2
    title: "unit の層"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: bitz verify --dry-run、unit のコマンドを指定した bitz verify --command（終了コード5）、引数を付けない bitz verify（終了コード0）を、このリポジトリで実行して結果を記録した
      - manual: CI と Gate C の認定の道具が集める単体試験のファイルの一覧と件数が、移す前と後で減っていないことを確かめた
  - id: P3
    title: "arch と分岐カバレッジ"
    exit:
      - spec: {id: REQ-008, status: approved}
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: 純粋核として列挙するモジュールと循環の例外を、利用者が決めた
      - manual: arch とコードの分岐カバレッジの検査を、このリポジトリで実行して結果を記録した
  - id: P4
    title: "記録"
    exit:
      - tasks: done
      - lint: clean
      - manual: 計測と導入の結果を提案44 と提案40 に書いた
---

# PLAN-004 試験の層と構造の検査をこのリポジトリに入れる（提案44 Step 2）

## 目的

[提案44](../../docs/04.提案資料/44_共通テスト運営と構造化設計制度の設計.md) §8.2 の Step 2 を、このリポジトリで行う。`bitz-core` と `bitz-sdd` の試験に、
unit の層（プロセスの起動とソケットの接続の遮断、時間の警告）と、`arch`（依存の向き、循環、複雑度、引数の数）とコードの分岐カバレッジの検査を入れ、
Core 1.1.0 の `verify --dry-run` と `verify --command` を実際に使う。

## 決めたこと（2026-12-20、利用者）

詳細は提案44 §9.1 の D9〜D16 にある。

| 項目 | 決定 |
|---|---|
| 試験の置き場 | 既存の純粋な試験を `tests/unit/bitz-core/` と `tests/unit/bitz-sdd/` へ移す（D9。提案44 の D6 の「既存の試験を大きく移さない」を、純粋な試験の範囲で改める） |
| PLAN の範囲 | 計測と方針（P1）、unit の層（P2）、arch と分岐カバレッジ（P3）、記録（P4）。`arch` の CI への組み込みと Step 3（ADR とスキルの規範）は後の PLAN に回す |
| REQ の登録の書き換え | 移した試験を登録している承認済みの REQ（計測の時点では REQ-001 だけ）の `tests` のパスと `verify` のコマンドを変えることは、受入条件を変えないので意味の変更としない（D9）。書き換える前に、対象と差分を利用者に示す |
| 複雑度と引数の数 | 変えた関数だけに当て、超えたら警告にする（D10） |
| 純粋核と循環 | 純粋核は設定に列挙する。既存の2つの循環は例外として列挙して報告だけにし、それ以外の循環は違反にする（D11）。列挙は P3 で利用者が決める |
| 遅い2件の試験 | 入力を軽くして unit に移す。確かめている内容は保つ（D12） |
| コードの分岐カバレッジ | 分岐の単位で測る道具を作る（D13） |
| REQ-008 の承認 | P3 の初めに判断する（D14） |
| 速度の目安の「全体」 | UnitRunner を1回実行するごとの合計（D15） |
| CI での遮断 | CI の単体試験の手順でも UnitRunner で実行する（D16） |

## 進め方

- 提案資料、REQ、AGENTS.md、`agents/` の役割定義の文言は、司令塔が書く
- 試験の移動、`parents[2]` の直し、遅い2件の試験の軽量化、UnitRunner と ArchCheck と BranchCoverageCheck の実装とその単体試験は、`implementer` へ委譲する。
  委譲の指示には、Skill ツールとスキルを使わないことを書く。Core の fixture と `plugins/*/src/` には触れない
- P2 の TASK の `changes` には、次を含める: `tests/unit/`、UnitRunner の置き場、移す前の試験ファイル、REQ-001、REQ-007、`.spec/bitz.yaml`、`.github/workflows/ci.yml`、
  `tests/bitz-core/certify_gate_c.py`、`tests/bitz-core/run_test_files.py`、AGENTS.md（検証コマンドと構成の図）、`agents/fixture-author.md`（`tests/unit/bitz-core/` も変更しない対象にする）、
  implementer の定義（`.claude/agents/implementer.md`、`.codex/agents/implementer.toml`、`.agents/plugins/bitz-subagents/agents/implementer.md`）、`plugins/bitz-core/README.md`、
  `plugins/bitz-sdd/README.md`、`tests/bitz-sdd/sddtestlib.py`、verify と品質の記録の置き場
- 遅い2件の試験を軽くしたときは、軽くした試験が、出力を全部保持する実装や再帰で落ちる実装で失敗することを確かめ、検分で示す（D12）
- 提案資料を、verify と quality の条件を持つ段階（P2、P3）の TASK の `changes` に入れない（提案40 §3.4 の発見13）。結果は、それらの条件を持たない P4 の TASK で書く。
  P2 と P3 の経過は、JOURNAL とこの PLAN の本文に書く
- この PLAN の作業で、PLAN-003 の P3 の観察（sdd-track に照会だけを頼む、0.12.0 の改良と提案40 の発見1・4 の運用、AGENTS.md との食い違い、範囲の外でのスキルの選択）を行い、TASK-013 の JOURNAL に書く

## 経過の記録

- 2026-12-20: P1 の方針と要求の草案を reviewer が独立に検分し、FAIL（重大3件、中11件）。重大の S1（Gate C の範囲）と S3（循環の扱い）と中の指摘を直し、
  S2（REQ-008 の承認の時点）、中 M10（5秒の範囲）、中 M11（CI での遮断）は利用者が決めた（D14〜D16）。中 M8 の指摘で、REQ の登録の書き換えの対象を REQ-001 に改めた

## 確かめていないこと

- 移した後に、CI と Gate C の認定の道具が、移す前と同じ件数の単体試験を集めること（P2 で確かめる）
- 基準版の既定の値と、`.spec/bitz.yaml` の `arch` などのコマンドの形（P3 の設計で決める）
