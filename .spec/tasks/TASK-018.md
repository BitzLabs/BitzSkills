---
id: TASK-018
title: "bitz-sdd lint へ用語集検査を実装し、単体試験と fixture を通す"
status: done
relations: {"addresses": ["REQ-009:AC-01", "REQ-009:AC-02", "REQ-009:AC-03", "REQ-009:AC-04", "REQ-009:AC-05", "REQ-009:AC-06"], "requires": ["TASK-017"]}
changes: ["plugins/bitz-sdd/src/", "plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/", "plugins/bitz-sdd/pyproject.toml", "plugins/bitz-sdd/plugin.json", "plugins/bitz-sdd/core-compatibility.json", "plugins/bitz-sdd/uv.lock", "plugins/bitz-sdd/README.md", "tests/bitz-sdd/", ".spec/requirements/REQ-009.md", ".spec/extensions/bitz-sdd/TASK-018/", ".spec/extensions/bitz-quality/TASK-018/"]
x-plan: PLAN-005
x-phase: P2
x-risk: Q2
---

# TASK-018 bitz-sdd lint へ用語集検査を実装し、単体試験と fixture を通す

## Objective

P1 で確定した規範・JSON Schema と TASK-017 の受入れ fixture にもとづき（`implementer` へ委譲し）、
`plugins/bitz-sdd/src/` に `.spec/glossary/*.yaml` の読込み・検証・`bitz index` 照合・禁止語検出を実装し、`tests/bitz-sdd/test_glossary.py` を作成して `REQ-009.md` の `tests` に登録する。

## Completion Criteria

- `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'` が全件通過する
- `uv run fixtures/bitz-sdd/validate_fixtures.py` と `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6`（ハッシュシード変更を含む）が全件通過する
- `tests/bitz-sdd/test_glossary.py` が `REQ-009.md` の `tests` に登録され、`bitz-sdd record verify TASK-018` が通過する
- `quality-plan` の計画と、作業者と別の担当（`reviewer`）による `quality-review` の結果が `.spec/extensions/bitz-quality/TASK-018/` に記録されている
