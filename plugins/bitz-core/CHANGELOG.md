# 変更の記録

Coreの版は、`doctor`の結果の`core.version`と`bitz --version`の値である。タグは`v<major>.<minor>.<patch>`とする（ADR-090）。

## 1.0.0（2026-12-07）

Core 1.0の最初の版である。

- CLI`bitz`の4つの操作: `doctor`、`context`、`check`、`verify`。`--help`と`--version`（ADR-075）
- 要件の記述言語EARS-AI 1.0の構文解析と意味中間表現
- 文書の一覧、フロントマター、状態遷移、関係とトレース、TASKの境界、承認済みの契約の保護（REQとTECH。ADR-072）
- コンテキストのハッシュ値による、実装の直前の照合
- 複合ワークスペース（カタログ、所有の境界、修飾ID、ワークスペースをまたぐ参照の向き。ADR-073）
- 対象: CPython 3.12以上、Linux（macOSは対象とするが検証しない。ADR-055）、Git 2.30以上
- ランタイムの依存: `ruamel.yaml==0.19.1`
- 受入: 適合fixture 1042件（Gate A、Gate B Step 1〜5）、下限と基準の2環境の証拠、性能、提案25のP0/P1の閉包（Gate C）
- 配布: GitHubのタグとRelease。PyPIへは登録しない。ライセンスはMIT（ADR-090）
