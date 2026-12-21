---
id: "TASK-024"
title: "CI と Gate C と文書を unit の層に合わせる"
status: "open"
relations: {"addresses": ["REQ-007:AC-12", "REQ-007:AC-13", "REQ-007:AC-14"], "requires": ["TASK-023"]}
changes: [".github/workflows/ci.yml", "tests/bitz-core/certify_gate_c.py", "tests/bitz-core/test_gate_c.py", "tests/bitz-core/run_test_files.py", "tests/tools/test_repo_wiring.py", ".spec/requirements/REQ-007.md", "AGENTS.md", "agents/fixture-author.md", ".claude/agents/implementer.md", ".codex/agents/implementer.toml", ".agents/plugins/bitz-subagents/agents/implementer.md", "plugins/bitz-core/README.md", "plugins/bitz-sdd/README.md", ".claude/settings.json", ".spec/extensions/bitz-sdd/TASK-024/", ".spec/extensions/bitz-quality/TASK-024/"]
x-plan: PLAN-004
x-phase: P2
x-risk: Q2
---

# TASK-024 CI と Gate C と文書を unit の層に合わせる

## Objective

CI の単体試験の手順で、`tests/unit/bitz-core/` と `tests/unit/bitz-sdd/` の試験を UnitRunner で実行し、`tests/tools/` の UnitRunner 自身の試験も実行する（REQ-007 AC-12、D16）。
UnitRunner の手順では、終了コードに加えて、出力の最後の行が `OK` で始まることを確かめる（`os._exit` で報告なしに終了コード0になる場合に備える。PLAN-004 の決めたこと、2026-12-21）。
Gate C の認定の単体試験の手順が実行する試験ファイルに、`tests/unit/bitz-core/` の試験を加える（AC-13）。件数（`testsRun`）は、従来の `tests/bitz-core/` と合わせて1つの数として出す。
AC-12〜14 を、`ci.yml`、Gate C の認定の道具、`.spec/bitz.yaml` を読む試験（`tests/tools/test_repo_wiring.py`、Gate C の手順は `tests/bitz-core/test_gate_c.py`）で確かめる。
AGENTS.md の検証コマンドと構成の図、`agents/fixture-author.md`（`tests/unit/bitz-core/` も変更しない対象）、implementer の3つの定義、2つの README を改める。
`.claude/settings.json` に UnitRunner のコマンドの許可を足す。変える前に差分を利用者に示す（AGENTS.md の検証コマンドと対応させる）。

## Completion Criteria

- CI と Gate C の認定の道具が集める単体試験のファイル（ファイル名で対応付ける）と試験の件数（Gate C の `testsRun` を含む）が、移す前と後で減っていないことを確かめ、結果を JOURNAL に書く
- CI の UnitRunner の手順が、出力の最後の行が `OK` で始まらなければ失敗することを、`tests/tools/test_repo_wiring.py` か、使い捨ての検証で確かめてある
- REQ-007 の AC-12〜14 が `tests` に登録してあり、引数を付けない `bitz verify` が終了コード0で終わる
- AGENTS.md の検証コマンドをそのまま実行して、すべて成功する
- `quality-plan` の計画と、作業者と別の担当による `quality-review` のレビューが記録してある
