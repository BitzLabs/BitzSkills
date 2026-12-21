---
id: TASK-021
title: "bitz-sdd doc build / --check とマニフェスト検査を実装し、単体試験と fixture を通す"
status: open
relations: {"addresses": ["REQ-010:AC-01", "REQ-010:AC-02", "REQ-010:AC-03", "REQ-010:AC-04", "REQ-010:AC-05", "REQ-010:AC-06"], "requires": ["TASK-020"]}
changes: ["plugins/bitz-sdd/src/", "plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/", "plugins/bitz-sdd/pyproject.toml", "plugins/bitz-sdd/plugin.json", "plugins/bitz-sdd/core-compatibility.json", "plugins/bitz-sdd/uv.lock", "plugins/bitz-sdd/README.md", "tests/bitz-sdd/", ".spec/requirements/REQ-010.md", ".spec/extensions/bitz-sdd/TASK-021/", ".spec/extensions/bitz-quality/TASK-021/"]
x-plan: PLAN-006
x-phase: P2
x-risk: Q2
---

# TASK-021 bitz-sdd doc build / --check とマニフェスト検査を実装し、単体試験と fixture を通す

## Objective

P1 で確定した規範・JSON Schema と TASK-020 の受入れ fixture にもとづき（`implementer` へ委譲し）、
`plugins/bitz-sdd/src/` に `.spec/extensions/bitz-doc.yaml` の検査、`bitz index` と E04 グラフ基盤を使った Doc IR 構築、GFM レンダラ、生成管理マニフェストによる安全な `doc build` / `--check` を実装し（版 `0.14.0`）、`tests/bitz-sdd/test_doc_build.py` を作成して `REQ-010.md` の `tests` に登録する。

## Completion Criteria

- `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'` が全件通過する
- `uv run fixtures/bitz-sdd/validate_fixtures.py` と `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6`（ハッシュシード変更を含む）が全件通過する
- `tests/bitz-sdd/test_doc_build.py` が `REQ-010.md` の `tests` に登録され、`bitz-sdd record verify --plan PLAN-006` が通過する
- `quality-plan` の計画と、作業者と別の担当（`reviewer`）による `quality-review` の結果が `.spec/extensions/bitz-quality/TASK-021/` に記録されている
