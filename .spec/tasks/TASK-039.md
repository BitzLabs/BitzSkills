---
id: "TASK-039"
title: "書込みの操作の --help が UTF-8 のバイト列を書くことの試験を加える"
status: "open"
changes: ["tests/bitz-core/test_cli_help_version.py", ".spec/extensions/bitz-sdd/TASK-039/", ".spec/extensions/bitz-quality/TASK-039/"]
x-plan: PLAN-009
x-phase: P2
x-risk: Q1
---

# TASK-039 書込みの操作の --help が UTF-8 のバイト列を書くことの試験を加える

## Objective

書込みの操作（`init`、`new`、`edit`、`status`）の `--help` は、`cli.py` と別の経路（`writecontent.py`）で標準出力へ書く。
UTF-8 でないロケールの下でも UTF-8 のバイト列を書くこと（Core実行環境・CLI基盤契約 §5.1）を、別のプロセスで起動して確かめる試験を加える。

- Core のソース、適合 fixture、CI は変えない
- Core の単体試験なので、AGENTS.md の「スキルの利用」の「使う範囲」の外として扱い、スキルの手順に従わない
- `--help` の文言、行の構成、並びは契約でないので、試験で固定しない

## Completion Criteria

- 4つの操作のそれぞれで、`PYTHONIOENCODING=ascii` などの UTF-8 でない環境で、終了コード0、標準エラー出力が空、標準出力が空でない UTF-8 のバイト列で改行で終わることを確かめる試験がある
- `writecontent.py` の `--help` をテキストの層へ書くように崩した写しで、加えた試験が失敗する
- Core の単体試験（AGENTS.md の検証コマンド）が通り、実行した結果が JOURNAL に書いてある（この TASK は `addresses` を持たないので、verify の記録は試験を実行したことを示さない）
- 作業者と別の担当が検分した
