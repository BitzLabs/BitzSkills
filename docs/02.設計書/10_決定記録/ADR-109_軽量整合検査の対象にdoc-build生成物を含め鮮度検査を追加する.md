---
id: ADR-109
title: 軽量整合検査の対象にdoc-build生成物を含め鮮度検査を追加する
status: accepted
relations:
  related:
    - ADR-033
    - ADR-056
    - ADR-107
---

# ADR-109 軽量整合検査の対象にdoc-build生成物を含め鮮度検査を追加する

## Context

[ADR-107](ADR-107_spec配下のみを変更するPRでCIを軽量整合検査へ切り替える.md) は、`.spec/bitz.yaml` を除く `.spec/` 配下のみを変更する PR について、重い単体試験・適合試験を省略し、リポジトリ自身に対する `bitz check --full` と `bitz-sdd lint` の軽量整合検査（ジョブ `spec-check`）へ切り替える構成を定めた。

一方、[提案43](../../04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md) の第4段として、リポジトリ自身の `.spec/` から `bitz-sdd doc build` で `docs/` へ GFM ドキュメントを生成し、CI で `bitz-sdd doc build --check` による鮮度検査を常時実行する運用を導入する。

しかし、`bitz-sdd doc build` は `.spec/plans/`（MS・PLAN）、Core 文書（REQ・TECH・ADR・TASK）、`.spec/notes/`、`.spec/glossary/`、`.spec/extensions/bitz-doc.yaml` を入力として `docs/` 配下に生成物を出力する。そのため、ADR-107 の対象判定（`.spec/` のみ）と `spec-check`（2 検査のみ）のままでは次の矛盾が生じる。

1. `spec-check` に `bitz-sdd doc build --check` を加えない場合、`.spec/` のみを変更して `docs/` を再生成し忘れた PR が `main` へ統合でき、直後の `main` への push で通常経路の `doc build --check` が `DOC-BUILD-STALE` で失敗する。
2. `spec-check` に `bitz-sdd doc build --check` を加えつつ `ci_changes.py` を `.spec/` のみのままにした場合、PLAN や TASK を変更した PR で `docs/` を再生成しないと `spec-check` が必ず失敗し、`docs/` を含めると通常経路（`run_full=true`）へ落ちて ADR-107 の軽量化目的が失われる。

なお、並行ブランチが `ADR-108` を使用中であるため、衝突回避として `ADR-109` を採番した。

## Decision

[ADR-033](ADR-033_部分改訂ADRの記録規約.md) に従い、[ADR-107](ADR-107_spec配下のみを変更するPRでCIを軽量整合検査へ切り替える.md) の `Decision` の **1 番目（対象判定と安全側の既定）**、**2 番目（軽量整合検査）**、**4 番目（ADR-056 の部分改訂と通常経路への検査追加に関する部分）**、および **5 番目（配線と判定の試験）** と、[ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md) の `Decision` の **5 番目** の例外範囲を次のように部分改訂する。

1. **軽量経路の対象判定の拡張（ADR-107 `Decision` 1 の部分改訂）**:
   - `tests/tools/ci_changes.py` が軽量経路（`spec_only=true`、`run_full=false`）と判定する安全な相対パス（`..`・`.`・空成分・制御文字・バックスラッシュを含まない）に、従来の「`.spec/bitz.yaml` を除く `.spec/` 配下」に加えて、単一ワークスペースの `bitz-sdd doc build`（`outputDir: docs`）が管理・生成する次の 9 種のパスを含める。
     1. `docs/.bitz-doc-manifest.json`
     2. `docs/README.md`
     3. `docs/glossary.md`
     4. `docs/traceability.md`
     5. `docs/roadmap.md`
     6. `docs/review-dashboard.md`
     7. `docs/book/<単一ファイル>.md`（`docs/book/` 直下の `.md` ファイルのみ。サブディレクトリ不可、ファイル名は `.md` 以外に 1 文字以上を含む）
     8. `docs/specs/<単一ファイル>.md`（`docs/specs/` 直下の `.md` ファイルのみ。同上）
     9. `docs/archive/<単一ファイル>.md`（`docs/archive/` 直下の `.md` ファイルのみ。同上）
   - 上記に当たらない `docs/` 配下のパス（既存の手書き・監査対象である `docs/01.検討資料/`、`docs/02.設計書/`、`docs/03.詳細設計/`、`docs/04.提案資料/`、`docs/表記規則.md`、`docs/用語集.md`、および未知のファイル・サブディレクトリ・非 `.md` ファイル）が 1 件でも含まれる場合は、安全側として通常経路（`spec_only=false`、`run_full=true`）とする。
   - 変更前後のファイルモード制限（`000000`・`100644`・`100755` のみ許容し、シンボリックリンクやサブモジュールは除外）、変更 0 件の通常経路倒し、2 親マージコミット検証、`pull_request` 以外のイベントでの通常経路固定は変更しない。

2. **軽量整合検査 `spec-check` への鮮度検査追加と基準版エラー時の安全側停止（ADR-107 `Decision` 2 の部分改訂）**:
   - `spec-check` ジョブは、チェックアウトから基準版 `HEAD^1` を `git rev-parse --verify --end-of-options "HEAD^1^{commit}"` でコミット ID へ解決する。解決できない場合は安全側として後続の検査へ進まずにジョブを失敗にする。
   - 基準版を解決できた場合、次の自己適用 3 検査を途中が 0 以外で終了してもすべて実行し、1 つでも 0 以外の終了コードがあればジョブ `spec-check` を失敗にする。
     1. `uv run --project plugins/bitz-core bitz check --full --base "$base_sha" --format json`
     2. `BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" uv run --project plugins/bitz-sdd bitz-sdd lint --base "$base_sha" --format json`
     3. `BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" uv run --project plugins/bitz-sdd bitz-sdd doc build --check --format json`
   - これにより、軽量経路を通る `docs/` 生成物の手編集・改変・生成し忘れ・管理マニフェスト不正は `spec-check` で確実に検出される。

3. **通常経路（`core-unit`）での自己適用 3 検査の常時実行**:
   - `run_full == 'true'`（通常 PR、`main` への push、定期、手動）でも、`core-unit` ジョブの `ArchCheck と BranchCoverageCheck` 手順より前に同じ自己適用 3 検査を実行する。基準版は `REQ-013` と同じく PR では `HEAD^1`、`main` への push では push 前のコミット、定期・手動では `HEAD` とし、空・先頭 `-`・コミット解決不能のときは安全側として失敗にする。

4. **配線と判定の試験（ADR-107 `Decision` 5 の部分改訂）**:
   - `tests/tools/test_ci_changes.py` に、上記 9 種の `doc build` 生成パスの許可、手書き `docs/`・サブディレクトリ・非 `.md`・非許容モードの除外を検証する試験を加える。
   - `tests/tools/test_repo_wiring.py` に、`spec-check` と `core-unit` の自己適用 3 検査の配線・継続実行・基準版解決不能時の失敗を検証する試験を加える。

5. **ADR-107 `Decision` 4・ADR-056 `Decision` 5 の部分改訂と変えないもの**:
   - [ADR-107](ADR-107_spec配下のみを変更するPRでCIを軽量整合検査へ切り替える.md) の `Decision` 4 および [ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md) の `Decision` 5 について、PR で適合試験 5 分割 1 組を省略する例外範囲を本 ADR の `Decision` 1（`.spec/bitz.yaml` を除く `.spec/` 配下および `doc build` 管理対象パス 9 種）へ拡張し、通常経路の `core-unit` に本 ADR の `Decision` 3（自己適用 3 検査）を追加する点だけを部分改訂する。
   - [ADR-107](ADR-107_spec配下のみを変更するPRでCIを軽量整合検査へ切り替える.md) の `Decision` 3（必須ステータスチェックとの接続）、[ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md) のその他の項目（`main` への push・週次・手動での 5 分割 2 組実行、Gate A / Gate B 認定等）、通常経路の既存の試験対象、`REQ-007`（AC-12 の UnitRunner 実行手順）、および `REQ-013`（`core-unit` の最後のステップとしての `ArchCheck と BranchCoverageCheck`）は変更しない。

## Consequences

- PLAN・REQ・TASK 等の `.spec/` 変更と、その独立コミットによる `bitz-sdd doc build` 再生成のみを含む PR は、軽量経路（`spec-check`）で高速に検査しつつ `docs/` の鮮度と整合を 100% 検証できる。
- 一方で、手書きの `docs/02.設計書/`・`docs/03.詳細設計/`・`docs/04.提案資料/`・`docs/表記規則.md`・`docs/用語集.md` 等を 1 件でも含む PR は確実に通常経路へ入り、適合 fixture 監査（`audit`）を含む全件検査が維持される。
- `spec-check` と `core-unit` の双方で自己適用 3 検査が常時走るため、`main` が `DOC-BUILD-STALE` の状態へ陥ることを防げる。
- 将来 `bitz-doc.yaml` の `outputDir` や `bitz-sdd doc build` の出力ファイル構成（`plugins/bitz-sdd/spec/13_doc_build.md` §4）を変更する場合は、本 ADR の 9 種のパス規則と `ci_changes.py` を同期更新する必要がある。

## Alternatives

1. **ADR-107 を改訂せず、`spec-check` を 2 検査のまま維持して `doc build --check` を `core-unit` のみに置く案**:
   - `.spec/` のみを変更して `docs/` を更新しない PR が `spec-check` を通過して `main` へ統合できてしまい、直後の `main` への push で CI が必ず失敗するため採らない。
2. **`docs/` 配下全体を無条件に軽量経路へ含める案**:
   - `docs/02.設計書/` や `docs/03.詳細設計/` の変更は `validate_conformance.py` のリンク・EBNF・matrix・診断レジストリ監査に直結するため、通常経路（`audit`）を省略してはならず採らない。
3. **`ci_changes.py` が `docs/.bitz-doc-manifest.json` を動的に読んで許可パスを決める案**:
   - PR 内で悪意または誤りにより `docs/.bitz-doc-manifest.json` 自体へ手書きパスを書き加えた場合、`ci_changes.py` の判定が汚染されるおそれがある。固定の 9 種パターンで安全側に絞り込みつつ `spec-check` 内の `doc build --check` で管理マニフェストの整合を検証する方が単純かつ堅牢である。

## Notes

- 本 ADR は [ADR-033](ADR-033_部分改訂ADRの記録規約.md) に従い、[ADR-107](ADR-107_spec配下のみを変更するPRでCIを軽量整合検査へ切り替える.md) の `Decision` 1・2・4・5 および [ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md) の `Decision` 5 の例外範囲を部分改訂する。利用者の承認により `accepted` へ変更する際、ADR-107 と ADR-056 の双方の `Notes` と `Revision History` へ部分改訂の 3 点記録を反映する。
- 関連文書: [ADR-033](ADR-033_部分改訂ADRの記録規約.md), [ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md), [ADR-107](ADR-107_spec配下のみを変更するPRでCIを軽量整合検査へ切り替える.md), [提案43](../../04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md)

## Revision History

| Date | Summary | Reference |
|---|---|---|
| 2026-12-22 | 起票（`proposed`）。PLAN-011 独立レビューの重大-1 指摘を受けて ADR-107 部分改訂案を作成 | 提案43 第4段, PLAN-011 |
| 2026-12-22 | 独立再検分（`CONDITIONAL_PASS`）の指摘を反映し、利用者の承認により `accepted` へ変更。ADR-107・ADR-056 へ部分改訂の 3 点記録を反映 | ADR-033, 独立レビュー |
