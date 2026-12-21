# TASK-024 使い捨て複合・入れ子複合ワークスペース実地確認記録

- 対象コミット: `f99ae3cfefc6ccf922c72365d25096cff2303720`（`5c9e24a9dfd47bf3d2418953dfe55cab2de84bfc` で実装差分なし）
- 実行ツール: Core 1.1.0（`bitz 1.1.0`）＋開発版 `bitz-sdd 0.15.0`（`plugins/bitz-sdd/.venv/bin/bitz-sdd`）

## 1. 司令塔による実地確認（`.venv/probe-multi-doc-build/`）

- 構成:
  - 外側複合ワークスペース: ルート `platform` + メンバー `web`（`apps/web`）+ メンバー `api`（`services/api`）、`multiWorkspace.exclude: [sandbox]`、手書きファイル `docs/manual.md`、ルート用語集（`TERM-ROOT-001`）・`web` 用語集（`TERM-WEB-001`）・`api` 用語集なし、同名ローカル ID `REQ-001`（`platform` / `api`）
  - 入れ子複合ワークスペース: `sandbox/nested/`（ルート `inner` + メンバー `worker`［`pkgs/worker`］）
  - 除外範囲内の独立単一ワークスペース: `sandbox/single/`
- 実測結果:
  1. 外側ルートから `doc build --format json`: 終了コード 0、`status: "passed"`、21 ファイル生成。手書き `docs/manual.md` 無傷、`sandbox/nested/docs` および `sandbox/single/docs` 未作成。
  2. 外側メンバーサブディレクトリ `apps/web/src` から `doc build --check --format json`: 終了コード 0、`status: "passed"`、`written: []`、`deleted: []`、`unchanged` 21 件完全一致。
  3. 生成 GFM 確認:
     - `docs/web/specs/TECH-001.md`: `[platform::REQ-001:AC-01](../../platform/specs/REQ-001.md)` あり、`TERM-WEB-001` あり、`TERM-ROOT-001` なし。
     - `docs/platform/specs/REQ-001.md`: `[web::TECH-001](../../web/specs/TECH-001.md)`・`` `web::tests/login.sh` ``・`TERM-ROOT-001` あり、`TERM-WEB-001` なし。
     - `docs/platform/traceability.md`: `[web::TECH-001](../web/specs/TECH-001.md)`・`` `web::src/login.ts` ``・`✅ \`web::tests/login.sh\`` あり。
     - `docs/api/specs/REQ-001.md`: `web::TECH-001` の誤結合なし、`docs/api/glossary.md` 未生成。
  4. 入れ子複合ワークスペースのメンバー `sandbox/nested/pkgs/worker` から `doc build`: 終了コード 0、13 ファイル独立生成（`inner/`・`worker/`、`platform` 混入なし）、直後の `--check` 終了コード 0。
  5. 除外範囲内単一ワークスペース `sandbox/single` から `doc build`: 終了コード 0、6 ファイル独立生成、直後の `--check` 終了コード 0。
- 後片付け: `shutil.rmtree('.venv/probe-multi-doc-build')` で削除済み。

## 2. 独立レビュー担当による再確認（`.venv/probe-review-multi/`）

- 実行 ID: `dbae05eb-ce91-4c98-a725-15037dca1a10`
- 実測結果: 外側複合 22 ファイル生成・メンバー配下 `--check` 22 件一致（exit 0）・横断リンク/逆引き/`implements`/`tests[].covers` 集約・用語集完全独立・手書きファイル保護・入れ子複合 13 ファイル（`--check` exit 0）・除外単一 6 ファイル（`--check` exit 0）・差分 `--check` で `DOC-BUILD-STALE`（exit 1）。
- 後片付け: `shutil.rmtree('.venv/probe-review-multi')` で削除済み。
