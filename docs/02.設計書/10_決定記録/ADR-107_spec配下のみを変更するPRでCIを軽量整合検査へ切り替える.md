---
id: ADR-107
title: .spec配下のみを変更するPRでCIを軽量整合検査へ切り替える
status: accepted
relations:
  related:
    - ADR-033
    - ADR-056
    - ADR-088
---

# ADR-107 `.spec/`配下のみを変更するPRでCIを軽量整合検査へ切り替える

## Context

[ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md)の`Decision`の5番目の項目（[ADR-088](ADR-088_適合試験のCIの分割の数を5に改める.md)で5分割へ部分改訂）は、PRのCIで適合試験の5分割1組を実行すると定めている。現在、`.github/workflows/ci.yml`は変更内容によらず、適合fixture監査、Coreと`bitz-sdd`の単体試験、受入れ試験2条件、適合試験5分割、スキル評価契約監査をすべてのPRで実行している。

一方、リポジトリの自己適用ワークスペースである`.spec/`では、PLANの新規作成・更新、TASKの新規登録、複数ブランチでの担当取得や経過の記録（JOURNAL）など、管理文書だけを変更するPRが頻繁に発生する。既存のCIジョブのうち、リポジトリ自身の`.spec/`を読む試験は`tests/tools/test_repo_wiring.py`が参照する`.spec/bitz.yaml`だけであり、`.spec/bitz.yaml`を除く`.spec/`配下（`.spec/plans/`、`.spec/tasks/`、`.spec/journal/`、`.spec/requirements/`、`.spec/extensions/`等）のみを変更するPRで単体試験・適合試験・受入れ試験を実行しても検証対象は変わっていない。

このため、PLANやTASKの登録・担当取得のたびに重いCIの完了待ちが発生し、並行開発の回転を妨げている。他方、ブランチ保護の必須ステータスチェック（`適合fixtureの監査`、`Coreの単体試験`、`Coreの適合試験`）をワークフローの`paths`フィルタで起動しない形にすると、必須チェックが待ち状態のまま統合できなくなる。また、`.spec/`配下の書式誤りや関係不整合、承認済みREQの無断変更（`safety.protectApprovedRequirements`）、PLAN通過後の回帰はPRの段階で機械的に検出できることが望ましい。

## Decision

1. **対象判定と安全側の既定（ジョブ`changes`）**:
   - `pull_request`で起動したCIに限り、先頭のジョブ`changes`が`tests/tools/ci_changes.py`を実行し、PRのマージコミットの第1親（`HEAD^1`）から`HEAD`までの変更ファイル一覧とファイルモードを`git -c core.quotepath=false diff --raw --no-renames -z`で取得する。既定の`HEAD^1`と`HEAD`を使う場合は`HEAD^2`の存在も検証し、2親のマージコミットでなければ異常終了とする。
   - 比較元の`base`と比較先の`head`はともに先頭`-`と制御文字を拒否したうえで`git rev-parse --verify --end-of-options`でコミットIDへ解決してから差分を取得する。
   - 変更エントリが1件以上あり、すべてのエントリが次の2条件を満たす場合に限り、軽量経路（`spec_only=true`、`run_full=false`）と判定する。
     1. パスが`.spec/`配下の安全な相対パス（`..`・`.`・空成分・制御文字・バックスラッシュを含まない）であり、`.spec/bitz.yaml`でないこと。
     2. 変更前後のファイルモードがいずれも通常ファイルまたは不在（`000000`、`100644`、`100755`）であること（シンボリックリンク`120000`やサブモジュール`160000`等は安全側で除外する）。
   - 変更ファイルが0件の場合、対象外のファイル（`.spec/bitz.yaml`、ソース、試験、fixture、設計文書、ワークフロー定義等）が1件でも含まれる場合、および`main`へのpush・週次・手動の起動では、安全側として通常の全件実行（`spec_only=false`、`run_full=true`）とする。
   - Gitの差分取得または判定処理が異常終了した場合はジョブ`changes`を失敗させ、誤って試験を省略しない。`GITHUB_STEP_SUMMARY`へ出力する文字列は改行・制御文字を無害化する。ジョブ出力のうち`base_sha`と`changed_count`は診断および後続の拡張用として公開する。

2. **軽量整合検査（ジョブ`spec-check`）**:
   - `spec_only == 'true'`のPRでは、`fetch-depth: 0`（`ref`指定なし）でチェックアウトし、自身のチェックアウトから基準版を`git rev-parse --verify HEAD^1^{commit}`として、リポジトリ自身に対する次の2つの整合検査を実行する。
     1. `uv run --project plugins/bitz-core bitz check --full --base <基準版> --format json`
     2. `BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" uv run --project plugins/bitz-sdd bitz-sdd lint --base <基準版> --format json`
   - 1つ目が失敗しても2つ目を続けて実行して両方の診断をログへ出力し、いずれか一方でも終了コード0以外であればジョブ`spec-check`を失敗とする。

3. **既存ジョブの省略と必須ステータスチェックの接続**:
   - 軽量経路では、`audit`、`core-unit`、`fixture-unit`、`sdd-unit`、`sdd-acceptance`、`sdd-acceptance-seed`、`bitz-sdd`、`plan`、`conformance-shards`、`conformance`、`skill-eval-audit`の各ジョブを、ジョブ条件（`if`）によりスキップする。ワークフローレベルの`paths` / `paths-ignore`は使わない。集約ジョブ`bitz-sdd`と`conformance`は`needs.changes.result == 'success'`も条件に含める。
   - `main`の必須ステータスチェックの1つである集約ジョブ`unit`（`Coreの単体試験`）は、`changes`・`spec-check`・`core-unit`・`fixture-unit`に依存し、`if: always()`で必ず実行する。
     - `changes`が`success`でなければ失敗とする。
     - 軽量経路（`spec_only == 'true'`）では、`run_full == 'false'`、`spec-check`が`success`、かつ`core-unit`と`fixture-unit`が`skipped`のときだけ成功とする。
     - 通常経路（`run_full == 'true'`）では、`spec_only == 'false'`、`spec-check`が`skipped`、かつ`core-unit`と`fixture-unit`がどちらも`success`のときだけ成功とする。
   - これにより、GitHub側の必須ステータスチェック設定を変更せずに、`.spec/`の整合検査が失敗したPRの統合を確実に止める。

4. **ADR-056の部分改訂と変えないもの**:
   - 本決定は、[ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md)の`Decision`の5番目の項目（[ADR-088](ADR-088_適合試験のCIの分割の数を5に改める.md)で5分割へ改訂済み）のうち「PRは5分割の1組を実行する」に、上記1の条件を満たす`.spec/`配下のみのPRを除く例外を加える部分改訂である。
   - ADR-056のほかの`Decision`の項目（計測と判定の分離、選択と分割、独立した2組、集約、既存の契約）および5番目の項目のほかの文（`main`へのpush・週次・手動での5分割2組の実行、通常の適合試験が1組目を兼ねること、Gate Aを独立したジョブで実行すること、全体認定にGate AとGate Bの両方が必要なこと、同時に動かすワーカーの数）は変更しない。
   - `REQ-007`（AC-12）が定める単体試験ジョブ内でのUnitRunner実行手順、および通常経路における試験対象は変更しない。

5. **配線と判定の試験**:
   - `tests/tools/test_ci_changes.py`で`ci_changes.py`のパス判定・モード判定・イベント判定・Git差分取得（`--raw --no-renames`、マージコミット検証、オプション注入拒否、日本語パス、`.spec/bitz.yaml`除外、シンボリックリンク除外、空差分、要約無害化、異常終了）を検証する。
   - `tests/tools/test_repo_wiring.py`で、`ci.yml`の`changes`・`spec-check`・集約ジョブ`unit`・各スキップ対象ジョブの配線と、`unit`および`spec-check`のシェルの動作を検証する。

## Consequences

- PLANやTASKの新規登録・更新、担当取得など`.spec/`（`.spec/bitz.yaml`を除く）のみを変更するPRのCI待ち時間が大幅に短縮され、複数ブランチでの並行作業が詰まりにくくなる。
- 同時に、`.spec/`内の書式違反、関係不整合、承認済みREQの無断変更、PLAN通過後の回帰がPRのCIで自動検出されるようになる。
- `main`へのpush・週次・手動では従来どおり全試験とGate A / Gate B認定が実行されるため、`main`の認定保証は維持される。
- `core-unit`等の単体試験ジョブと`plan` / `conformance-shards`は先頭ジョブ`changes`の完了（数秒）を待ってから開始するようになる。

## Alternatives

1. **ワークフローの`on.pull_request.paths-ignore`で`.spec/**`を除外する案**:
   - ワークフロー自体が起動せず、GitHubの必須ステータスチェックが未報告のまま統合不能になるため採らない。また、`.spec/bitz.yaml`の変更や`.spec/`の整合違反を見逃す。
2. **`.spec/`のみPRで整合検査を行わず完全スキップする案**:
   - 最も速いが、複数ブランチでのTASK競合やフロントマター不整合、承認済みREQの誤変更をマージ前に機械検出できないため採らない。
3. **最初から`docs/`・`bitz-sdd`・スキルなど複数領域の細かな出し分けまで導入する案**:
   - コンポーネント間の依存（Core変更時の`bitz-sdd`・スキル試験への波及、規範文書変更時の`audit`への波及）の保守コストが増える。まず最も頻度が高く独立性が明確な`.spec/`配下のみに絞り、必要に応じて同じ`changes`ジョブを拡張する方針とする。

## Notes

- 本ADRは[ADR-033](ADR-033_部分改訂ADRの記録規約.md)に従い、[ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md)の`Decision`の5番目の項目を部分改訂する。
- 関連文書: [ADR-033](ADR-033_部分改訂ADRの記録規約.md), [ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md), [ADR-088](ADR-088_適合試験のCIの分割の数を5に改める.md)
- `Decision`の1・2・4・5番目の項目は、[ADR-109](ADR-109_軽量整合検査の対象にdoc-build生成物を含め鮮度検査を追加する.md)で部分改訂した（軽量経路の対象に単一ワークスペースの`doc build`管理対象パス9種を追加し、`spec-check`と通常経路`core-unit`の双方で`bitz-sdd doc build --check`を含む自己適用3検査を実行する）。

## Revision History

| Date | Summary | Reference |
|---|---|---|
| 2026-12-22 | 起票（`proposed`） | — |
| 2026-12-22 | 独立レビュー指摘を受け、表記規則（検査）、2親マージ検証、モード検査、要約無害化、集約条件を反映 | 独立レビュー |
| 2026-12-22 | 利用者の承認により`accepted`へ変更し、ADR-056へ部分改訂の3点記録を反映 | ADR-033 |
| 2026-12-22 | Decision 1・2・4・5を部分改訂（`doc build`管理対象パス9種の軽量経路追加と自己適用3検査） | ADR-109 |
