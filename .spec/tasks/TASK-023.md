---
id: "TASK-023"
title: "純粋な試験を tests/unit/ へ移し、遅い2件の試験を軽くする"
status: "done"
relations: {"requires": ["TASK-022"]}
changes: ["tests/unit/", "tests/bitz-core/test_basecompare_impact_and_selection.py", "tests/bitz-core/test_basecompare_protection.py", "tests/bitz-core/test_basecompare_transitions.py", "tests/bitz-core/test_cli_index.py", "tests/bitz-core/test_cliargs.py", "tests/bitz-core/test_config.py", "tests/bitz-core/test_digest.py", "tests/bitz-core/test_earsai_lexer.py", "tests/bitz-core/test_earsai_parser.py", "tests/bitz-core/test_earsai_scanner.py", "tests/bitz-core/test_frontmatter.py", "tests/bitz-core/test_frontmatter_glob_characters.py", "tests/bitz-core/test_index_data.py", "tests/bitz-core/test_path_lexical_rules.py", "tests/bitz-core/test_performance_generator.py", "tests/bitz-core/test_redact.py", "tests/bitz-core/test_textutil.py", "tests/bitz-core/test_verify_aux_cli.py", "tests/bitz-core/test_writecontent.py", "tests/bitz-core/test_yamlsafe.py", "tests/bitz-sdd/test_yaml_strict.py", "tests/bitz-sdd/sddtestlib.py", ".spec/requirements/REQ-001-earsai-parser.md", ".spec/bitz.yaml", ".spec/extensions/bitz-sdd/TASK-023/", ".spec/extensions/bitz-quality/TASK-023/"]
x-plan: PLAN-004
x-phase: P2
x-risk: Q2
---

# TASK-023 純粋な試験を tests/unit/ へ移し、遅い2件の試験を軽くする

## Objective

提案44 §8.3.3 の候補21ファイル（`tests/bitz-core/` の20ファイルと `tests/bitz-sdd/test_yaml_strict.py`）を、`git mv` で `tests/unit/bitz-core/` と `tests/unit/bitz-sdd/` へ移す（D9）。
`Path(__file__).resolve().parents[2]` を使う3ファイルの参照を直す。遅い2件の試験（`test_redact` のメモリの試験、`test_yaml_strict` の深い入れ子の試験）の入力を軽くし、確かめている内容を保つ（D12）。
REQ-001 の `tests` の2つのパスを移した先に改め、`verify` を unit の bitz-core のコマンドに改める。書き換えの前に、対象と差分を利用者に示す（D9）。
`.spec/bitz.yaml` に、UnitRunner で `tests/unit/bitz-core/` と `tests/unit/bitz-sdd/` の試験を実行する2つのコマンドを加える（REQ-007 AC-14 の中身。AC-14 の試験は TASK-024 で作る）。

## Completion Criteria

- 移した21ファイルが、UnitRunner で遮断に当たらずにすべて成功し、時間の警告が出ない
- 移す前と後で、試験の件数が減っていない（移す前の `tests/bitz-core/` と `tests/bitz-sdd/` の件数と、移した後の4か所の合計を比べる）
- 軽くした2件の試験が、出力を全部保持する実装（`test_redact`）と、再帰で深さの上限を確かめない実装（`test_yaml_strict`）で失敗することを、使い捨ての検証で確かめ、手順と結果を JOURNAL に書く
- REQ-001 の書き換えが `tests` のパスと `verify` のコマンドだけで、受入条件を変えていない
- `quality-plan` の計画と、作業者と別の担当による `quality-review` のレビューが記録してある
