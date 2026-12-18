# 決定記録（ADR）

## 1. 目的

本ディレクトリは、設計上の重要な決定とその理由を追記型で保持する。設計書本文は「現在の決定内容」を述べ、ADRは「なぜその決定に至ったか」と「検討した代替案」を保持する。

実プロジェクトでは同種の記録を `.spec/decisions/` に置く。本ディレクトリは、Bitz AI-SDDのプラグイン群自身の
開発に対する `.spec/decisions/` 相当物である。「相当」は目的と本文構造を指し、本ディレクトリ固有の
部分改訂ガバナンスまでCoreの共通契約として利用者へ課すことを意味しない。

## 2. 記載規則

- ADRのIDは `ADR-001` 形式の連番とし、再利用・欠番の再割当てを禁止する。
- 各ADRはフロントマター（`id`、`title`、`status`、`relations`）を持ち、状態は
  `proposed`、`accepted`、`rejected`、`superseded` とする。状態と後継関係はフロントマターを正とする。
- H1は `# <id> <title>`、H2は `Context`、`Decision`、`Consequences`、任意の `Alternatives`、
  `Notes`、最終H2の `Revision History` とする。この固定構成は本ディレクトリだけのローカルな規則であり、
  Coreの共通の本文構造の要件ではない。
- 決定を変更する場合は既存ADRの`Decision`を書き換えず、後継ADRを作成する。
- **`Decision`のすべての項目が置き換わる場合**は、後継側の `relations.supersedes` に旧IDを書き、
  旧ADRの `status` を `superseded` にする。
- **`Decision`の項目の一部だけが置き換わる場合**は部分改訂とし、旧ADRは `accepted` のままとする。
  `supersedes` と `superseded` は使わず、次の3点をすべて記録する
  （[ADR-033](ADR-033_部分改訂ADRの記録規約.md)）。
  1. 後継ADRの`Decision`の本文へ、置き換える旧ADRのIDと`Decision`の項目、およびほかの`Decision`を
     変更しないことを明記し、`relations.related` へ旧ADRを含める。
  2. 旧ADRの `Notes` へ、`Decision`のどの項目がどの後継ADRへ移ったかを記載する。
  3. 旧ADRの `Revision History` へ1行追加し、`Summary`の列へ対象の`Decision`の項目、
     `Reference`の列へ後継ADRのIDを書く。
- この部分改訂の規約は`docs/02.設計書/10_決定記録/`に限定する。利用者の`.spec/decisions/`に対してCoreが
  認識する後継化は文書全体の置換だけであり、部分改訂の適用の順序と3点の記録を、検査またはコンテキストへ暗黙に適用しない。
  Coreが保証する範囲で既存の`Decision`を変更する場合は、現行の`Decision`を統合した後継ADRで文書全体を置換する。
- `Decision`が番号付きの箇条書きでないADRでは、`Decision`の項目の代わりに、該当箇所を一意に特定できる
  語句を用いる。番号を後付けするために`Decision`の本文を書き換えない。
- `x-amends` などのフロントマターの拡張キーと、`amends` に相当する新しい関係型は追加しない。
- 非意味的な訂正と後継化は、旧ADRの `Revision History` へ1行で要約する。
- 設計書本文の該当箇所からADRへリンクする。
- 本ディレクトリは `docs/` 配下の設計資料であり、`.spec/` の配置・命名・探索の規則は適用しない。
  適用するのは本文構造の規定だけである（[ADR-020](ADR-020_決定記録を仕様文書の本文構造の規定へ適合させる.md)）。

## 3. 一覧

| ID | 題目 | 状態 | 関連文書 |
|---|---|---|---|
| [ADR-001](ADR-001_EARS-AI旧検討版（v2-v3-v5）の位置づけ.md) | EARS-AI旧検討版（v2/v3/v5）の位置づけ | accepted | EARS-AI規格/07 |
| [ADR-002](ADR-002_Gate語彙の所有権とDiagnosticのcheckpoint一般化.md) | Gate語彙の所有権とDiagnosticのcheckpoint一般化 | superseded | ADR-009 |
| [ADR-003](ADR-003_Diagnostic正本SchemaとDiagnostic-code命名規約.md) | Diagnostic正本SchemaとDiagnostic code命名規約 | superseded | ADR-009, ADR-011 |
| [ADR-004](ADR-004_設定の上書き禁止分類.md) | 設定の上書き禁止分類 | superseded | ADR-009 |
| [ADR-005](ADR-005_規範文IDの階層と記法.md) | 規範文IDの階層と記法 | accepted | 02, EARS-AI規格/01 |
| [ADR-006](ADR-006_runIdの形式と並行実行制御.md) | runIdの形式と並行実行制御 | superseded | ADR-009 |
| [ADR-007](ADR-007_Core実行体の配布形態.md) | Core実行体の実装言語と配布形態 | superseded | ADR-009 |
| [ADR-008](ADR-008_plugin配布とCore実行体の入手経路.md) | plugin配布とCore実行体の入手経路 | superseded | ADR-009 |
| [ADR-009](ADR-009_小規模チーム向け軽量CoreとEARS-AI中核化.md) | 小規模チーム向け軽量CoreとEARS-AI中核化 | accepted | 01〜08, EARS-AI規格, ADR-010・011・016 |
| [ADR-010](ADR-010_型付き依存とコンテキストの解決の中核化.md) | 型付き依存とコンテキストの解決の中核化 | accepted | 01〜05, SPEC file規定/10 |
| [ADR-011](ADR-011_診断の所有者と診断コードの命名規約.md) | 診断の所有者と診断コードの命名規約 | accepted | 01, EARS-AI規格/02・06, SPEC file規定/06 |
| [ADR-012](ADR-012_置換済みREQ・TECHの適用禁止.md) | 置換済みREQ・TECHの適用禁止 | accepted | SPEC file規定/03・04・10 |
| [ADR-013](ADR-013_文書IDとローカルIDの字句規則の訂正.md) | 文書IDとローカルIDの字句規則の訂正 | accepted | ADR-005, EARS-AI規格/01・08 |
| [ADR-014](ADR-014_意味中間表現とコンテキストの段階的な提示.md) | 意味中間表現とコンテキストの段階的な提示 | accepted | ADR-010, EARS-AI規格/06, SPEC file規定/10 |
| [ADR-015](ADR-015_SPEC改訂履歴の必須化.md) | SPEC改訂履歴の必須化 | superseded | ADR-039 |
| [ADR-016](ADR-016_Agent-Plugins準拠の複数プラグインの配布.md) | Agent Plugins準拠の複数プラグインの配布 | accepted | 01, 03, 06〜08, SPEC file規定/11 |
| [ADR-017](ADR-017_複合workspaceをCore-1.0へ含める.md) | 複合workspaceをCore 1.0へ含める | superseded | ADR-039 |
| [ADR-018](ADR-018_正本スキーマの欠落補完と診断の重大度の明示.md) | 正本スキーマの欠落補完と診断の重大度の明示 | accepted | EARS-AI規格/01・02・06, SPEC file規定/02〜04・06・11・12 |
| [ADR-019](ADR-019_検証対象と縮退判定の明確化.md) | 検証対象と縮退判定の明確化 | accepted | 03, EARS-AI規格/02, SPEC file規定/02・06・11・12 |
| [ADR-020](ADR-020_決定記録を仕様文書の本文構造の規定へ適合させる.md) | 決定記録を仕様文書の本文構造の規定へ適合させる | accepted | ADR-015, SPEC file規定/05・08 |
| [ADR-021](ADR-021_診断の重大度・操作の結果の状態・発生元のスキーマの分離.md) | 診断の重大度・操作の結果の状態・発生元のスキーマの分離 | accepted | 01, EARS-AI規格/06, SPEC file規定/06・10〜12 |
| [ADR-022](ADR-022_規範文の候補抽出とIDの構文検証の分離.md) | 規範文の候補抽出とIDの構文検証の分離 | accepted | EARS-AI規格/01・06, SPEC file規定/04・06 |
| [ADR-023](ADR-023_verifyの明示対象とパスによる入力の確定.md) | `verify`の明示対象とパスによる入力の確定 | accepted | 03, SPEC file規定/06・10・12 |
| [ADR-024](ADR-024_仕様文書の状態遷移契約.md) | 仕様文書の状態遷移契約 | accepted | 02, SPEC file規定/03〜05 |
| [ADR-025](ADR-025_Gitの基準版とcheckの明示対象の確定.md) | Gitの基準版と`check`の明示対象の確定 | accepted | 01・03, SPEC file規定/04・06・07 |
| [ADR-026](ADR-026_verifyのテスト割当て・タイムアウト・結果スキーマの確定.md) | `verify`のテスト割当て・タイムアウト・結果スキーマの確定 | accepted | 01・03, SPEC file規定/02・06・10・12 |
| [ADR-027](ADR-027_診断の結果への効果・集約・発生元のワークスペースの確定.md) | 診断の結果への効果・集約・発生元のワークスペースの確定 | accepted | 01, SPEC file規定/06・10〜12 |
| [ADR-028](ADR-028_SDDフローの実装後検査とTASK境界の接続.md) | SDDフローの実装後検査とTASK境界の接続 | accepted | 04・06・08・09, SPEC file規定/05・06 |
| [ADR-029](ADR-029_TASKの先行依存の状態ガード.md) | TASKの先行依存の状態ガード | accepted | 09, SPEC file規定/05・06・10 |
| [ADR-030](ADR-030_verify実行bindingの正規識別子と重複排除単位の統一.md) | verify実行bindingの正規識別子と重複排除単位の統一 | superseded | ADR-039 |
| [ADR-031](ADR-031_変更したコードとテストからの検査対象の選択.md) | 変更したコードとテストからの検査対象の選択 | accepted | 01・02・05, SPEC file規定/06 |
| [ADR-032](ADR-032_ID再利用検出のCore保証範囲.md) | ID再利用検出のCore保証範囲 | superseded | ADR-037 |
| [ADR-033](ADR-033_部分改訂ADRの記録規約.md) | 部分改訂ADRの記録規約 | accepted | ADR-020, 決定記録README |
| [ADR-034](ADR-034_TASKの完了終端とdoneのTASKを起点とする操作の確定.md) | TASKの完了終端と`done`のTASKを起点とする操作の確定 | accepted | ADR-024・028・029, 04・06・08・09, SPEC file規定/05・06・10 |
| [ADR-035](ADR-035_checkの対象が0件の場合とSDDフローの通過状態の確定.md) | `check`の対象が0件の場合とSDDフローの通過状態の確定 | accepted | ADR-019・027・028・031・034, 01・04・05・08・09, SPEC file規定/06 |
| [ADR-036](ADR-036_SDDフローの取止めと不採用履歴の保持.md) | SDDフローの取止めと不採用履歴の保持 | accepted | ADR-024・029・034, 04〜06・08・09, SPEC file規定/03〜06・08・10 |
| [ADR-037](ADR-037_Gitの基準版と現在版の間の仕様文書の同一性と削除規則.md) | Gitの基準版と現在版の間の仕様文書の同一性と削除規則 | accepted | ADR-025・032・036, EARS-AI規格/01・06, SPEC file規定/01・06・07・12 |
| [ADR-038](ADR-038_並行開発のID衝突解決と統合段階.md) | 並行開発のID衝突解決と統合段階 | superseded | ADR-039 |
| [ADR-039](ADR-039_Core-1.0の仕様構造の再編とスコープの縮小.md) | Core 1.0の仕様構造の再編とスコープの縮小 | accepted | 01〜09, 詳細設計全体, 提案11 |
| [ADR-040](ADR-040_複合ワークスペースをCore-1.0へ再導入する.md) | 複合ワークスペースをCore 1.0へ再導入する | accepted | ADR-017・039, 仕様文書モデル/05 |
| [ADR-041](ADR-041_検証対象ごとの証跡とレポートの明示保存の分離.md) | 検証対象ごとの証跡とレポートの明示保存の分離 | accepted | ADR-019・026・039・040, 共通結果, verify仕様 |
| [ADR-042](ADR-042_複合ワークスペースの同一性・所有境界・公開契約を確定する.md) | 複合ワークスペースの同一性・所有境界・公開契約を確定する | accepted | ADR-037・040・041, 仕様文書モデル/05, 共通結果 |
| [ADR-043](ADR-043_複合ワークスペースの継続・TASK境界・適合契約を確定する.md) | 複合ワークスペースの継続・TASK境界・適合契約を確定する | accepted | ADR-028・041・042, 仕様文書モデル/04・05, 操作仕様 |
| [ADR-044](ADR-044_MCPの面をCore-1.0のスコープ外とする.md) | MCPの面をCore 1.0のスコープ外とする | accepted | ADR-009・016, 詳細設計README, 操作仕様, 共通結果 |
| [ADR-045](ADR-045_実行環境と配布物の確定.md) | 実行環境と配布物の確定 | accepted | ADR-009・016, doctor仕様, workspace・設定仕様, 運用手順 |
| [ADR-046](ADR-046_適合harnessの検査対象・実行環境・ランナーを確定する.md) | 適合harnessの検査対象・実行環境・ランナーを確定する | accepted | ADR-043・045, 適合fixture仕様, CLI基盤契約, 実装計画 |
| [ADR-047](ADR-047_複合ワークスペースの識別子をmultiWorkspaceへ改名する.md) | 複合ワークスペースの識別子を`multiWorkspace`へ改名する | accepted | ADR-040・042・043, 用語集, 設定仕様, 結果契約, Diagnostic registry, 適合fixture仕様 |
| [ADR-048](ADR-048_適合fixtureの生成入力とGit構造の準備の処理を確定する.md) | 適合fixtureの生成入力とGit構造の準備の処理を確定する | accepted | ADR-046, 適合fixture仕様, manifest Schema, fixture harness |
| [ADR-049](ADR-049_Coreのソースの配置と試験の構成を確定する.md) | Coreのソースの配置と試験の構成を確定する | accepted | ADR-016・045・046, システム構成, 実装計画 |
| [ADR-050](ADR-050_契約スキーマの正本を詳細設計へ置く.md) | 契約スキーマの正本を詳細設計へ置く | accepted | ADR-045・046・049, 結果契約, Frontmatter仕様, 適合fixture仕様, 詳細設計README |
| [ADR-051](ADR-051_適合fixtureの変更手続きを確定する.md) | 適合fixtureの変更手続きを確定する | accepted | ADR-046・049・050, 適合fixture仕様, 実装計画 |
| [ADR-052](ADR-052_Gate-Bの実行と認定の構成を確定する.md) | Gate Bの実行と認定の構成を確定する | accepted | ADR-046・049・051, 実装計画, steps.json |
| [ADR-053](ADR-053_CPythonの下限を3.12へ引き上げる.md) | CPythonの下限を3.12へ引き上げる | accepted | ADR-045・046・049・051, 実行環境・CLI基盤契約, doctor仕様, 適合fixture仕様, 実装計画 |
| [ADR-054](ADR-054_規範文のlocal-idをフロントマターの参照形式へそろえる.md) | 規範文の`local-id`をフロントマターの参照形式へそろえる | accepted | ADR-005・013・051, EARS-AI言語・Semantic IR仕様 |
| [ADR-055](ADR-055_Core-1.0の対象OSをPOSIXに限定する.md) | Core 1.0の対象OSをPOSIXに限定する | accepted | ADR-007・045・053, 実行環境・CLI基盤契約, 実装計画 |
| [ADR-056](ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md) | 適合試験の分割実行とCIのGate B集約を確定する | accepted | ADR-048・049・051・052, CI, 適合harness |
| [ADR-057](ADR-057_性能基準環境を継続利用可能なWSL2ホストへ更新する.md) | 性能基準環境を継続利用可能なWSL2ホストへ更新する | accepted | ADR-051・053・055, 性能fixture, Gate C |
| [ADR-058](ADR-058_Gate-Cから比較タスクの実測を外す.md) | Gate Cから比較タスクの実測を外す | accepted | ADR-009, 実装計画, Gate C |
| [ADR-059](ADR-059_Gate-CのP0-P1閉包を既存受入証拠で判定する.md) | Gate CのP0/P1閉包を既存受入証拠で判定する | accepted | ADR-049・052・057・058, 実装計画, Gate C |
| [ADR-060](ADR-060_スキルの評価契約と独立検分の境界を固定する.md) | スキルの評価契約と独立検分の境界を固定する | accepted | ADR-016・028・045・049, 提案30, スキル評価 |
| [ADR-061](ADR-061_doctorのプラグイン要求の字句と判定を確定する.md) | `doctor`のプラグイン要求の字句と判定を確定する | accepted | ADR-016・051, doctor仕様, 実装計画 |
| [ADR-062](ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md) | Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する | accepted | ADR-051, 表記規則, 結果・診断・終了コード, 適合fixture仕様 |
| [ADR-063](ADR-063_複合ワークスペースの単独操作の全体事前検査を確定する.md) | 複合ワークスペースの単独操作の全体事前検査を確定する | accepted | ADR-051・062, 複合ワークスペース仕様, 結果・診断・終了コード, doctor仕様 |
| [ADR-064](ADR-064_複合ワークスペースの除外と入れ子の複合ワークスペースを確定する.md) | 複合ワークスペースの除外と入れ子の複合ワークスペースを確定する | accepted | ADR-040・063, 複合ワークスペース仕様, ワークスペース・設定仕様, 診断レジストリ, 用語集 |
| [ADR-065](ADR-065_doctorのGit不在と設定の停止を独立した原因として返す.md) | `doctor`のGit不在と設定の停止を独立した原因として返す | accepted | ADR-063, doctor仕様, 複合ワークスペース仕様 |
| [ADR-066](ADR-066_単独のverifyの上限を実行計画の確定後に判定する.md) | 単独の`verify`の上限を実行計画の確定後に判定する | accepted | ADR-063, 複合ワークスペース仕様 |
| [ADR-067](ADR-067_同一性を構成できない結果のレポートの保存の失敗の発生元を確定する.md) | 同一性を構成できない結果のレポートの保存の失敗の発生元を確定する | accepted | ADR-042, 共通結果 |
| [ADR-068](ADR-068_評価の停止の分類と後継台帳による継続を定める.md) | 評価の停止の分類と後継台帳による継続を定める | accepted | ADR-060, 提案31, スキル評価 |
| [ADR-069](ADR-069_適合試験のCIをdigestで固定したコンテナで実行する.md) | 適合試験のCIをdigestで固定したコンテナで実行する | accepted | ADR-056, 提案33, CI |
| [ADR-070](ADR-070_Gitのないdoctorでルートの設定の本文だけで判定できるカタログの不適合を返す.md) | Gitのない`doctor`でルートの設定の本文だけで判定できるカタログの不適合を返す | accepted | ADR-063・065, doctor仕様, 複合ワークスペース仕様 |
| [ADR-071](ADR-071_パスと所有の境界をGitに倣い強い関係の閉包を辺の向きごとの到達可能性で定める.md) | パスと所有の境界をGitに倣い、強い関係の閉包を辺の向きごとの到達可能性で定める | accepted | ADR-010・023・029・034・036・042・043・051・055・062, 関係・トレースモデル, 複合ワークスペース仕様 |
| [ADR-072](ADR-072_承認済みの契約の保護をTECHへ広げ、途中のコミットの状態で再承認を判定する.md) | 承認済みの契約の保護をTECHへ広げ、途中のコミットの状態で再承認を判定する | accepted | ADR-024・025・037, 提案34, 文書・フロントマター・状態仕様, check仕様 |
| [ADR-073](ADR-073_複合ワークスペースの横断する参照をメンバーからルートへの向きに限る.md) | 複合ワークスペースの横断する参照をメンバーからルートへの向きに限る | accepted | ADR-040・042・043, 提案34, 複合ワークスペース仕様 |
| [ADR-074](ADR-074_入れ子のワークスペースをTASK境界から除き、経過の記録と計画の置き場を予約する.md) | 入れ子のワークスペースをTASK境界から除き、経過の記録と計画の置き場を予約する | accepted | ADR-025・043・064, 提案34, check仕様, ワークスペース・設定仕様 |
| [ADR-075](ADR-075_CLIへ--helpと--versionを加える.md) | CLIへ`--help`と`--version`を加える | accepted | 提案34, 結果・診断・終了コード, Core実行環境・CLI基盤契約 |
| [ADR-076](ADR-076_上限の値を設定で小さくできるようにし、実寸の上限の検証を手動にする.md) | 上限の値を設定で小さくできるようにし、実寸の上限の検証を手動にする | accepted | ADR-048・051・056, 提案34, ワークスペース・設定仕様, 複合ワークスペース仕様, doctor仕様 |
| [ADR-077](ADR-077_Gate-Aの2つのチェックアウトの比較から監査の自己試験を外す.md) | Gate Aの2つのチェックアウトの比較から監査の自己試験を外す | accepted | ADR-048・051・076, 実装計画 §3.1 |
| [ADR-078](ADR-078_承認済みの契約の保護で認める途中の版を変更したコミットに限り、履歴の読取りに上限を設ける.md) | 承認済みの契約の保護で認める途中の版を変更したコミットに限り、履歴の読取りに上限を設ける | accepted | ADR-062・072・076, 文書・フロントマター・状態仕様, check仕様, ワークスペース・設定仕様 |
| [ADR-079](ADR-079_承認済みの契約の保護の途中のコミットの読み方と診断の形を定める.md) | 承認済みの契約の保護の途中のコミットの読み方と診断の形を定める | accepted | ADR-072・078, 文書・フロントマター・状態仕様, 診断レジストリ |
| [ADR-080](ADR-080_適合harnessの準備の処理にコミット、枝、マージ、シャロークローンを加える.md) | 適合harnessの準備の処理にコミット、枝、マージ、シャロークローンを加える | accepted | ADR-048・072・078, 適合fixture仕様 |
| [ADR-081](ADR-081_承認済みの契約の保護で認める途中の版を状態を戻した版に限る.md) | 承認済みの契約の保護で認める途中の版を状態を戻した版に限る | accepted | ADR-072・078・079, 文書・フロントマター・状態仕様 |
| [ADR-082](ADR-082_基準版と途中のコミットの読取りで遅延取得をせず、読めない基準版と保護の設定の版を定める.md) | 基準版と途中のコミットの読取りで遅延取得をせず、読めない基準版と保護の設定の版を定める | accepted | ADR-062・072・078・079・081, Core実行環境・CLI基盤契約, check仕様, 文書・フロントマター・状態仕様 |
| [ADR-083](ADR-083_変更集合をGitの名前の変更の検出なしに求め、Gitの読取りの失敗をblockedにする.md) | 変更集合をGitの名前の変更の検出なしに求め、Gitの読取りの失敗をblockedにする | accepted | ADR-037・062・074・082, check仕様, 診断レジストリ |
| [ADR-084](ADR-084_Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する.md) | Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する | accepted | ADR-048・062・080・083, check仕様, doctor仕様, 複合ワークスペース仕様, 結果・診断・終了コード |
| [ADR-085](ADR-085_適合harnessでUTF-8でない名前とSHA-256のコミットIDを扱い、壊れたリビジョンの設定の診断の形を定める.md) | 適合harnessでUTF-8でない名前とSHA-256のコミットIDを扱い、壊れたリビジョンの設定の診断の形を定める | accepted | ADR-048・080・084, 適合fixture仕様, 複合ワークスペース仕様 |
| [ADR-086](ADR-086_複合ワークスペースでUTF-8でないパスの名前の診断の置き場と、設定の候補の扱いを定める.md) | 複合ワークスペースでUTF-8でないパスの名前の診断の置き場と、設定の候補の扱いを定める | accepted | ADR-074・084・085, 複合ワークスペース仕様, 安全な入出力・互換性, 適合fixture仕様 |
| [ADR-087](ADR-087_入れ子の判定の設定の一覧のUTF-8でないパスを除き、Gitの読取りの失敗のdoctorの形を定める.md) | 入れ子の判定の設定の一覧のUTF-8でないパスを除き、Gitの読取りの失敗のdoctorの形を定める | accepted | ADR-062・074・083・084・086, 安全な入出力・互換性, 診断レジストリ, doctor仕様 |
| [ADR-088](ADR-088_適合試験のCIの分割の数を5に改める.md) | 適合試験のCIの分割の数を5に改める | accepted | ADR-056・069・073, 提案34 |
| [ADR-089](ADR-089_複合ワークスペースの性能データセットを参照の向きに合わせてv2へ改める.md) | 複合ワークスペースの性能データセットを参照の向きに合わせてv2へ改める | accepted | ADR-057・073, 品質属性と安全境界, fixtures/performance |
| [ADR-090](ADR-090_Core-1.0をGitHub-Releaseで配布しMITライセンスとする.md) | Core 1.0をGitHub Releaseで配布しMITライセンスとする | accepted | ADR-009・016・045, 運用手順, Core実行環境・CLI基盤契約 |
| [ADR-091](ADR-091_SDDの拡張をbitz-sddで始め最初にnoteの検査を実装する.md) | SDDの拡張をbitz-sddで始め最初にnoteの検査を実装する | accepted | ADR-045・060・061・074・090, 提案35〜37 |
| [ADR-092](ADR-092_評価基盤を共通実行基盤と3エージェント対応へ再編する.md) | 評価基盤を共通実行基盤と3エージェント対応へ再編する | accepted | ADR-060・068, 提案31・34・38 |
| [ADR-093](ADR-093_評価基盤の条件束縛と原記録照合をSHA-256から構造化条件へ簡素化する.md) | 評価基盤の条件束縛と原記録照合をSHA-256から構造化条件へ簡素化する | accepted | ADR-060・068・092, 提案38 |
| [ADR-094](ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md) | 適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する | accepted | ADR-048・049・050・051・052・057・058・059・062・076・077・092・093, 提案39 |
| [ADR-095](ADR-095_SDDの拡張の段階の通過の確認と記録の扱いを定める.md) | SDDの拡張の段階の通過の確認と記録の扱いを定める | accepted | ADR-033・091, 提案37・40 |
| [ADR-096](ADR-096_実装の失敗の自動の修正を進んでいる間は続けられるようにする.md) | 実装の失敗の自動の修正を、進んでいる間は続けられるようにする | accepted | ADR-033・091, SDDフロー, 提案37・40 |
| [ADR-097](ADR-097_進捗照会と作業記録をsdd-trackに分ける.md) | 進捗照会と作業記録をsdd-trackに分ける | accepted | ADR-033・060・095, 提案41 |
| [ADR-098](ADR-098_仕様文書の探索が完了しないときは操作を止める.md) | 仕様文書の探索が完了しないときは操作を止める | accepted | ADR-073・074・090・094 |
| [ADR-099](ADR-099_全fixtureと確認コマンドをfixtures配下へ統合する.md) | 全fixtureと確認コマンドをfixtures配下へ統合する | accepted | ADR-033・049・091・094, CI, AGENTS.md |
| [ADR-100](ADR-100_Core-1.1で仕様文書を書く操作の範囲を定める.md) | Core 1.1で仕様文書を書く操作の範囲を定める | accepted | ADR-033・038・039・072・098, 提案34・45 |
| [ADR-101](ADR-101_verifyの事前表示と絞り込み実行を全件検証から区別する.md) | verifyの事前表示と絞り込み実行を全件検証から区別する | accepted | ADR-026・035・041・066, 提案42・44・46 |
| [ADR-102](ADR-102_verifyで一部の割当てを起動前に遮断したときの参照を定める.md) | verifyで一部の割当てを起動前に遮断したときの参照を定める | proposed | ADR-026・041・101, 提案42 |
