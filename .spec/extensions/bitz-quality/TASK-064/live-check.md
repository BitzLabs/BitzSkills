# TASK-064 隔離クローン実地確認（`PLAN-021` P2 `manual` 条件）

- 隔離場所: `.venv/probe-w5-live/`（`git clone --local` で作成し、確認後に削除済み）
- 対象: 隔離クローン上の `open` TASK `TASK-064`

## 1. `--dry-run` 実行
- コマンド: `bitz-sdd task done TASK-064 --workspace .venv/probe-w5-live --base HEAD --only-new-warnings --dry-run --format json`
- 終了コード: `0`
- 結果:
  - `status: "passed"`, `dryRun: true`, `toolVersion: "0.18.0"`
  - `tasks[0]`: `id: "TASK-064"`, `status: "passed"`, `changed: false`, `writtenPaths: []`
  - `docBuild`: `status: "planned"`, `reason: null`, `outputDir: null`, `written: []`, `deleted: []`
  - `lint`: `status: "passed"`, `onlyNewWarnings: true`
  - `diagnostics: []`
  - 実行後の `git status --short`: 空（ファイル・Git 状態とも未変更）

## 2. 本実行
- コマンド: `bitz-sdd task done TASK-064 --workspace .venv/probe-w5-live --base HEAD --only-new-warnings --format json`
- 終了コード: `0`
- 結果:
  - `status: "passed"`, `dryRun: false`, `toolVersion: "0.18.0"`
  - `tasks[0]`: `id: "TASK-064"`, `status: "passed"`, `changed: true`, `writtenPaths: [".spec/tasks/TASK-064.md"]`
  - `docBuild`: `status: "passed"`, `outputDir: "docs"`, `written` 7 件（`README.md`, `archive/TASK-063.md`, `archive/TASK-064.md`, `roadmap.md`, `specs/PLAN-021.md`, `specs/REQ-030.md`, `traceability.md`）, `deleted: ["specs/TASK-064.md"]`
  - `lint`: `status: "passed"`, `onlyNewWarnings: true`
  - `diagnostics: []`
  - 実行後の `git status --short`: `.spec/tasks/TASK-064.md` と `docs/` の生成対象のみ更新
