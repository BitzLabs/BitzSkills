---
id: TASK-027
title: "複合ワークスペースの doc build / --check を実装し、単体試験と fixture を通す"
status: done
relations: {"addresses": ["REQ-011:AC-01", "REQ-011:AC-02", "REQ-011:AC-03", "REQ-011:AC-04", "REQ-011:AC-05", "REQ-011:AC-06", "REQ-011:AC-07"], "requires": ["TASK-026"]}
changes: ["plugins/bitz-sdd/src/", "plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/", "plugins/bitz-sdd/pyproject.toml", "plugins/bitz-sdd/plugin.json", "plugins/bitz-sdd/core-compatibility.json", "plugins/bitz-sdd/uv.lock", "plugins/bitz-sdd/README.md", "tests/bitz-sdd/", ".spec/requirements/REQ-011.md", ".spec/extensions/bitz-sdd/TASK-027/", ".spec/extensions/bitz-quality/TASK-027/"]
x-plan: PLAN-007
x-phase: P2
x-risk: Q2
---

# TASK-027 複合ワークスペースの doc build / --check を実装し、単体試験と fixture を通す

## Objective

P1 で確定した規範・JSON Schema と TASK-026 の受入れ fixture にもとづき（`implementer` へ委譲し）、
`plugins/bitz-sdd/src/` に複合ワークスペースのワークスペース決定（入れ子複合ワークスペース・除外範囲を含む）、Core 1.1 の `doctor`・`check --all-workspaces`・`index --all-workspaces` 連携、`<multiWorkspaceRoot>/<outputDir>/<workspace-id>/` 生成と全体表紙・横断リンク・逆引き・テスト対応・用語集独立処理・安全共存検査を実装する（版 `0.15.0`）。
あわせて、`tests/bitz-sdd/test_doc_build.py` の `REQ-010:AC-05` 改訂に伴う更新と新規単体試験 `tests/bitz-sdd/test_doc_build_multi.py` を作成し、`REQ-011.md` の `tests` に登録する。

## Completion Criteria

- `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'` が全件通過する
- `uv run fixtures/bitz-sdd/validate_fixtures.py` と `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6`（ハッシュシード変更を含む）が全件通過する
- `tests/bitz-sdd/test_doc_build_multi.py` が `REQ-011.md` の `tests` に登録され、`bitz-sdd record verify --plan PLAN-007` が通過する
- `quality-plan` の計画と、作業者と別の担当（`reviewer`）による `quality-review` の結果が `.spec/extensions/bitz-quality/TASK-027/` に記録されている
