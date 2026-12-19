# Gate C認定記録

## 2026-09-27: フェーズ1（2環境の適合試験・単体試験の証拠の基盤）

Gate Cの状態は`Pending`である。フェーズ1は最終認定ではなく、次の自動検査の基盤を実装する。

- `minimum`と`reference`の2つの環境のロールを、別々の新しいチェックアウトで実行する
- 証拠を同じ40桁のコミットのSHAへ結び付け、実行の前と後でチェックアウトがクリーンであることを要求する
- CPython 3.12／Linux以外の証拠を拒否する
- Step 1〜5のすべてのfixtureについて、集合、順序、件数、終了コード、`allPassed`、各差分のないことを照合する
- Coreの単体試験が実行され、終了コード0であることを照合する
- 環境固有のパスとツールの情報を除いた適合試験の結果が、2環境で一致することを要求する
- 欠落、重複、未知のfixture、偽の件数、クリーンでないチェックアウト、失敗を成功とした証拠を、陰性対照で拒否する

実装は次の3ファイルが所有する。

| ファイル | 責務 |
|---|---|
| `certify_gate_c.py` | 新しいチェックアウトでの1環境の実行と、2環境の証拠を集約する入口 |
| `gate_c.py` | 証拠の検証、環境間の照合、フェーズ1の結果の構築 |
| `test_gate_c.py` | 成功する経路と、失敗時に通さない扱いの陰性対照 |

2環境の証拠を集約できた場合も、フェーズ1の結果は`gateCFoundation: "Passed"`、
`gateC: "Pending"`とする。次の3項目は後続のフェーズで実証する。

1. 性能のベースラインとSLO
2. 簡易フローと、通常のMarkdownを使う条件との比較
3. 未解決P0/P1の閉包

実行例:

```text
uv run tests/bitz-core/certify_gate_c.py run \
  --role minimum --environment-id minimum-cpython-3-12 --python 3.12 \
  --output /path/to/minimum.json
uv run tests/bitz-core/certify_gate_c.py run \
  --role reference --environment-id core-1-linux-wsl2-ryzen-9-9900x --python 3.12 \
  --output /path/to/reference.json
uv run tests/bitz-core/certify_gate_c.py collect \
  --input /path/to/minimum.json --input /path/to/reference.json
```

基準環境のマニフェストは`fixtures/performance/environments/core-1-reference.json`である。
フェーズ1でも、OS、プラットフォームの種別、アーキテクチャ、CPU、論理コア数、RAM、ストレージ、ファイルシステム、Python、Git、cgroup v2を実測し、
マニフェストのハッシュ値と比較条件が一致しない`reference`の証拠、および環境フィンガープリントが同じ2つのロールを拒否する。
ネットワークの無効化などの隔離の条件は
性能ランナーで制御するため、性能のベースラインとともに引き続き未認定である。

## 2026-09-28: フェーズ2（初回の性能ベースライン）

基準環境`core-1-linux-wsl2-ryzen-9-9900x`で、Coreのコミット
`4b3d95982e33bf77486068df57faf3111a1c1152`をクリーンな状態から測定した。
ランナーが`PrivateNetwork`を強制し、`HOME`、キャッシュ、`TMP`をそれぞれ専用にし、cgroup v2のプロセスの木構造のメモリ、
Coreの永続キャッシュなし、レポートなし、逐次実行を強制し、観測した環境はマニフェストの比較キーと一致した。

| ケース | 中央値 | 最大ピークRSS | 判定 |
|---|---:|---:|---|
| `single-changed-check` | 734.527 ms | 29,028,352バイト | `passed` |
| `single-context-20` | 259.796 ms | 18,722,816バイト | `passed` |
| `single-full-check` | 729.439 ms | 29,876,224バイト | `passed` |
| `single-doctor` | 122.267 ms | 16,662,528バイト | `passed` |
| `single-verify-overhead` | 260.130 ms（Coreのオーバーヘッド） | 22,917,120バイト | `passed` |
| `multi-workspace-full-check` | 1,948.049 ms | 31,956,992バイト | `passed` |
| `multi-workspace-context-20` | 315.664 ms | 25,251,840バイト | `passed` |

受入の成果物は
`fixtures/performance/baselines/core-1-linux-wsl2-ryzen-9-9900x/4b3d95982e33bf77486068df57faf3111a1c1152.json`
であり、ファイルのSHA-256は
`7f46db745fe9a7f8fe87bce8b9e5f4e87124cd87dcf990e7fa3de7c90c61f72a`である。

`validate_benchmarks.py`は、スキーマへの適合だけでなく、パスの環境IDとコミット、コミットの祖先関係、
観測した環境、データセットのハッシュ値、ケースの集合と順序、中央値、最大RSS、`verify`のオーバーヘッド、固定のSLOを
測定値の配列から再計算する。改変した`status: passed`だけでは監査を通過できない。

初回のベースラインと固定のSLOの受入は完了した。Gate Cの集約処理へ、このベースラインの監査を直接接続するまでは
`accepted performance baseline integration`を未完了として残す。簡易フローと通常のMarkdownの条件の
比較証拠、および未解決P0/P1の閉包も残るため、Gate C全体は`Pending`を維持する。

## 2026-09-28: フェーズ3（性能ベースラインのGate Cの集約への統合）

`certify_gate_c.py collect`は、`minimum`と`reference`の証拠と同じ対象コミットを新しくチェックアウトし、
`validate_benchmarks.py`を直接実行する。監査は、受入済みのベースラインのスキーマ、来歴、基準環境、データセットのハッシュ値、
測定値の再計算、固定のSLO、データセット生成の決定性、形状の陰性対照を検査する。

Gate Cの集約は、監査の対象コミット、新しいチェックアウトのクリーンな状態、終了コード、レポートのハッシュ値、監査の件数、
ベースラインの環境ID・Coreのコミット・ケースの件数・ファイルのハッシュ値を、失敗時に通さない扱いで照合する。
監査の欠落、失敗、偽の`Passed`、重複したベースラインは拒否する。通過した場合は`gateCPerformance: "Passed"`を記録する。

性能ベースラインのGate Cの集約への統合は完了した。残件は次の2項目であり、Gate C全体は`Pending`を維持する。

1. 簡易フローと通常のMarkdownの条件の比較証拠
2. 未解決P0/P1の閉包

## 2026-09-29: フェーズ4（比較タスクの実測をGate Cから除外）

管理者が[ADR-058](../../docs/02.設計書/10_決定記録/ADR-058_Gate-Cから比較タスクの実測を外す.md)を承認し、
簡易フローと通常のMarkdownによる比較タスクの実測をGate Cの条件から外した。比較タスクの固定済みの資産は
任意研究用として保持し、有効な結果を取得するまで生産性の優位性を主張しない。

Gate Cの集約の未完了項目から、比較証拠を除いた。残件は未解決P0/P1の閉包だけであり、
Gate C全体は`Pending`を維持する。

1. 未解決P0/P1の閉包

## 2026-09-29: フェーズ5（P0/P1閉包の監査）

管理者が[ADR-059](../../docs/02.設計書/10_決定記録/ADR-059_Gate-CのP0-P1閉包を既存受入証拠で判定する.md)を承認した。
Core用の正式な仕様文書と継続的な課題の追跡は、Coreを利用する`bitz-sdd`などの作成支援を利用可能にした後へ移行する。
Gate Cでは、提案25が識別した次の11件を、既存の受入の証拠へ対応付けて閉包する。

| 優先度 | ID | Gate Cで再監査する証拠 |
|---|---|---|
| P0 | `FIN-FIX-001` | Step 1〜5のすべての適合fixtureの集合、順序、完全一致 |
| P0 | `FIN-DIAG-001` | `SINGLE-089`〜`095`、診断の意味の網羅のレビュー |
| P0 | `FIN-EAI-001` | `SINGLE-096`〜`103` |
| P0 | `FIN-OUT-001` | `SINGLE-104`〜`106` |
| P0 | `FIN-TARGET-001` | `SINGLE-107`〜`113` |
| P0 | `FIN-FM-001` | `SINGLE-114`〜`120` |
| P1 | `FIN-DIGEST-001` | `SINGLE-042`、`MULTI-002-01`、`SINGLE-121`〜`124` |
| P1 | `FIN-IO-001` | `SINGLE-125`群 |
| P1 | `FIN-PROC-001` | `SINGLE-126`群 |
| P1 | `FIN-CLI-001` | `SINGLE-127`群 |
| P1 | `FIN-PERF-001` | 受入済みの性能ベースラインと固定のSLOの監査 |

`priority_closure.py`は、提案25のP0／P1の見出しが上記11件と一致すること、各fixture群がmatrix全体に存在すること、
診断の意味の網羅のレビューが`Passed`かつ未解決0件であることを検査する。`certify_gate_c.py collect`は、
対象コミットの新しいチェックアウトでこの監査を再実行し、コミット、クリーンな状態、終了コード、レポートのハッシュ値、fixtureの件数、
11件の個別の証拠を`gate_c.py`で独立に照合する。欠落、未知のID、偽の件数、未解決のレビュー、改変した個別の証拠は拒否する。

フェーズ5で閉包の監査の基盤は実装したが、変更を確定した後の同じコミットに対する、下限／基準の2環境の証拠は、まだ集約していない。
その最終の集約が`gateC: "Passed"`を返すまでは、Gate Cの記録上の状態を`Pending`とする。

下限環境の証拠の採取は通常のCIから分離し、`.github/workflows/gate-c-minimum.yml`の
`workflow_dispatch`で対象のGitの参照を選んだ場合だけ起動する。PR、`main`へのプッシュ、定期実行では採取しない。

## 2026-12-06: 性能のデータセットのv2と、性能ベースラインの測り直し

基準環境`core-1-linux-wsl2-ryzen-9-9900x`で、Coreのコミット`975ac016`（main）の性能を測り直したところ、`core-multi-workspace-v1`を使う
2つのケースが、5回とも終了コード1で`failed`だった。v1はルートからメンバーへの`requires`を持ち、ADR-073の後は`SPEC-MULTI-DIRECTION-001`になる。
[ADR-089](../../docs/02.設計書/10_決定記録/ADR-089_複合ワークスペースの性能データセットを参照の向きに合わせてv2へ改める.md)で、データセットを
`core-multi-workspace-v2`へ改め、フェーズ2の初回のベースライン（コミット`4b3d959`、SHA-256`7f46db74…`）を`fixtures/performance/baselines/`から外した。

v2を加えたコミット`830424209c695ec41865e8ec5f2de988ba6be714`を、クリーンな状態から測定した。Coreの実装は`975ac016`から変わっていない。
観測した環境は比較キーと一致し（`comparable`）、7ケースすべてが`passed`だった。

| ケース | 中央値 | 最大ピークRSS | 判定 |
|---|---:|---:|---|
| `single-changed-check` | 393.104 ms | 24,059,904バイト | `passed` |
| `single-context-20` | 300.948 ms | 20,004,864バイト | `passed` |
| `single-full-check` | 387.828 ms | 23,769,088バイト | `passed` |
| `single-doctor` | 163.483 ms | 19,656,704バイト | `passed` |
| `single-verify-overhead` | 286.277 ms（Coreのオーバーヘッド） | 24,805,376バイト | `passed` |
| `multi-workspace-full-check` | 1,011.647 ms | 27,598,848バイト | `passed` |
| `multi-workspace-context-20` | 377.239 ms | 26,980,352バイト | `passed` |

受入の成果物は`fixtures/performance/baselines/core-1-linux-wsl2-ryzen-9-9900x/830424209c695ec41865e8ec5f2de988ba6be714.json`で、
ファイルのSHA-256は`d697ae259f7e38fecfd9af29ec20e787da128bf207094ea8cb010743a26fc0ed`である。`uv run fixtures/validate_benchmarks.py`は
`status: Passed`（ベースライン1件、ケース7件）だった。

単一ワークスペースのケースをフェーズ2のベースラインと比べると、`single-changed-check`と`single-full-check`は約46〜47%速くなり、
`single-context-20`（+41.153 ms）、`single-doctor`（+41.216 ms）、`single-verify-overhead`（+26.147 ms）は遅くなった。
悪化はどれも`benchmark-plan.json`の回帰の規則の絶対的な誤差の許容（50ミリ秒）の範囲内である。Gate C全体は、2環境の証拠を集約するまで`Pending`を維持する。

## 2026-12-07: 最終の集約（Gate C `Passed`）

対象のコミットは、ADR-089の実施を統合した`main`のマージコミット`a6316e0f7f1365ecd222263cf7f13f8a882e5568`（PR #459）である。
PR #459は、性能ベースラインが記録した測定コミット`830424209c`を`main`の祖先として残すため、利用者の決定でマージコミットで統合した
（rebase mergeではコミットのIDが変わり、`validate_benchmarks.py`の祖先の検査が通らなくなる）。

| 項目 | 下限（`minimum`） | 基準（`reference`） |
|---|---|---|
| 採取 | GitHub Actionsの`gate-c-minimum.yml`を`main`で手動で起動（run `47669443480`、結論`success`） | 基準環境の機械で`certify_gate_c.py run --role reference` |
| 環境ID | `minimum-cpython-3-12` | `core-1-linux-wsl2-ryzen-9-9900x` |
| 観測した環境 | CPython 3.12.3、git 2.56.1、Linux（native-linux、Intel Xeon 6975P-C、4論理コア） | CPython 3.12.3、git 2.43.0、Linux（WSL2、AMD Ryzen 9 9900X、24論理コア） |
| 適合fixture | 1042件すべて`passed`、終了コード0 | 1042件すべて`passed`、終了コード0 |
| Coreの単体試験 | 1697件、終了コード0 | 1697件、終了コード0 |
| 適合の結果のSHA-256 | `bdcf66cb…`（両環境で一致） | `bdcf66cb…`（両環境で一致） |
| 環境のフィンガープリント | `c026066c…` | `8d40512e…` |
| 証拠のファイルのSHA-256 | `bc8932cd1835896c954c87db95cb188d757c175fdeca57a0ee11bc5c84904c98` | `52d4a38e662f895f1d227fbbd6f4bddf3ddb82a85021a2b60b35600d23657c58` |

`uv run tests/bitz-core/certify_gate_c.py collect --input <minimum> --input <reference> --commit a6316e0f…`は、終了コード0で次を返した
（集約の結果のファイルのSHA-256は`873c78e6cbb91d303ddf2fe89c21a1f1d41f14b6689413a9a31e0f1487a3156e`）。

- `gateC: "Passed"`、`gateCFoundation: "Passed"`、`gateCPerformance: "Passed"`、`gateCPriorityClosure: "Passed"`、`errors: []`、`pending: []`、`fixtureCount: 1042`
- 性能: 受入済みのベースライン1件（`830424209c`、7ケース、SHA-256`d697ae25…`）を、対象のコミットの新しいチェックアウトで監査した
- P0/P1の閉包: 提案25の11件（P0の6件、P1の5件）を個別の証拠で照合した

作業者と独立した検分（reviewer）で、次を実行して判定を確かめた。

- 下限の成果物を取り直し、作業者のファイルとバイト単位で一致することと、runの`headSha`が`a6316e0f`、イベントが`workflow_dispatch`、結論が`success`であることを確かめた
- 同じ入力で集約を再実行し、同じ判定を得た（違いは集約ごとに振る`performance.checkoutId`だけ）
- 対象のコミットの独立したクローンで基準環境の証拠を採り直し、1042件のfixtureのID、結果、差分の並びが一致し、その証拠での集約も`Passed`になることを確かめた
- 集約が見ない条件: 対象のコミットのGate Bは、`main`へのpushのCI（run `47669419982`）の`ci_gate_b.py collect`が2組×5分割で`Passed`を返した。
  2回実行したときのバイト単位の一致は`SINGLE-042`と`MULTI-002-01`（`FIN-DIGEST-001`）が受け持ち、どの実行でも通過した。
  簡易フローは2026-09-26に完走済みで、対象のコミットでも自己適用の`check --full`、`check`、`verify`が`passed`だった

以上により、Gate Cを`Passed`とする。

検分で、集約の改善の候補が2つ見つかった。判定には影響しない。

- `collect`は、下限と基準の証拠の構造を検査するが、来歴（CIの成果物であること）は検証しない。今回は、成果物の取り直しと基準環境の採り直しで外から確かめた
- `collect`は、fixtureの集合を対象のコミットではなく実行した作業ツリーから読み、作業ツリーの`HEAD`が`--commit`と一致することを確かめない

## 2026-12-07: リリースのコミットでの採り直し（ADR-090）

[ADR-090](../../docs/02.設計書/10_決定記録/ADR-090_Core-1.0をGitHub-Releaseで配布しMITライセンスとする.md)の決定5に従い、タグ`v1.0.0`を付けるコミットで
Gate Cの2環境の証拠を採り直した。対象は`main`のコミット`d136a3e708263ce48b38f3f2f77cf50cbd24c003`（PR #461）である。
前回の`a6316e0f`からの差分は、ライセンス、配布物のメタデータ、文書、網羅表のハッシュ値、記録だけで、Coreの実装と適合fixtureは変えていない。

| 項目 | 下限（`minimum`） | 基準（`reference`） |
|---|---|---|
| 採取 | `gate-c-minimum.yml`を`main`で手動で起動（run `47712557719`、結論`success`） | 基準環境の機械で`certify_gate_c.py run --role reference` |
| 観測した環境 | CPython 3.12.3、git 2.56.1、Linux（native-linux、Intel Xeon Platinum 8573C、4論理コア） | CPython 3.12.3、git 2.43.0、Linux（WSL2、AMD Ryzen 9 9900X、24論理コア） |
| 適合fixture | 1042件すべて`passed` | 1042件すべて`passed` |
| Coreの単体試験 | 1697件、終了コード0 | 1697件、終了コード0 |
| 環境のフィンガープリント | `80bcbdc8…` | `8d40512e…` |
| 証拠のファイルのSHA-256 | `29e901701f2bbdc4f0faa2498c3e472bc1eaa25d4de3d7487343f2f1d6efe21f` | `0543ed87e52564d31248e5b64981e6ed489d9590deeeb42c4b64cb5b05a80aa8` |

集約（`certify_gate_c.py collect --commit d136a3e7…`）は終了コード0で、`gateC`、`gateCFoundation`、`gateCPerformance`、`gateCPriorityClosure`がすべて`Passed`、
`errors: []`、`pending: []`、`fixtureCount: 1042`、適合の結果のSHA-256は`bdcf66cb…`（両環境と前回で一致）だった。集約の結果のファイルのSHA-256は
`cef114cbf05b521e8f0dd1442bdf27ea6e1f668d3a1c37b92f7d5bcd66aca17b`である。性能は受入済みのベースライン（`830424209c`）、P0/P1の閉包は11件を照合した。

作業者と独立した検分（reviewer）で、下限の成果物を取り直してバイト単位で一致することを確かめ、集約を再実行して同じ判定を得た。
対象のコミットの独立したクローンで基準環境の証拠を採り直し、1042件のfixtureのID、結果、差分の並びが一致し、その証拠での集約も`Passed`だった。
このコミットのGate Bは、`main`へのpushのCI（run `47712542487`）の`ci_gate_b.py collect`が2組×5分割で`Passed`を返し、同じrunでGate Aは`Allowed`だった。
公開物のwheelとsdistを独立にビルドし直し、同じSHA-256になることも確かめた。以上により、このコミットでGate Cを`Passed`とする。

このコミットから`uv build --project plugins/bitz-core`で作った公開物のSHA-256は次のとおりである。

```text
529037e46b0503c139531e1c661e202bdc37a6c17bc71f7f0dfd4dc7a0b7b0fc  bitz-1.0.0-py3-none-any.whl
8aa5690bdeaa6a7a1bd84775c1635759e92221830632e8823734e2bc755920a4  bitz-1.0.0.tar.gz
```

## 2026-12-16　Core 1.0.1 の公開判定（ADR-090・098）

[公開タグ v1.0.1](https://github.com/BitzLabs/BitzSkills/releases/tag/v1.0.1) の対象は
`main` の `0c134f3591162d585025d3a2b5a807008169396d`（[PR #500](https://github.com/BitzLabs/BitzSkills/pull/500)）。
[CI](https://github.com/BitzLabs/BitzSkills/actions/runs/49615597838) は成功した。
同じコミットを環境ごとに新しくチェックアウトし、実行前後に変更がないことを確認した。

| 項目 | 下限環境 | 基準環境 |
|---|---|---|
| 採取元 | [手動実行 49615602934](https://github.com/BitzLabs/BitzSkills/actions/runs/49615602934)、成果物 16916941202 | `core-1-linux-wsl2-ryzen-9-9900x`、`probe` は `comparable` |
| CPython | 3.12.3 | 3.12.3 |
| 適合試験 | 1042件合格 | 1042件合格 |
| Core 単体試験 | 1703件合格 | 1703件合格 |
| 証拠 JSON の SHA-256 | `26dd5515f47eca0a0a99b199893e0707cbf06c7daa7107a1bb87e930d8d76c06` | `68cd49e555c40e158b026e7d195c2693d50dcfcda0a8ff7a91252fe8465eeeac` |

`certify_gate_c.py collect` と独立した再集約で `gateC: Passed` を確認した。
両環境の適合結果の SHA-256 は `bdcf66cbb01bd2a0bb9a97d4a7cd4877d3eb341f90cd39968519810110b01fc4` で一致した。
基盤、受入済み性能ベースラインの監査、P0・P1 の11件の閉包はすべて `Passed`。未完了とエラーは0件。

実寸上限は公開対象と同一のツリー `b51cc57cd7a7c6d9a683b2ddaaff44af5491e275` で確認した。
初回の監査は一時リポジトリの後片付けで3件が失敗した。実寸確認用の Git に限り `gc.autoDetach=false` として
`uv run fixtures/core/validate_scale.py` を再実行し、28件ともエラーなし。
`uv run fixtures/core/run_conformance.py --core plugins/bitz-core --step 5 --suite scale` も28件すべて通過した。

タグのクリーンなチェックアウトから作った公開物は事前ビルドと同じ SHA-256 だった。
公開後に3ファイルを再取得し、`sha256sum -c SHA256SUMS` で照合した。
新しい仮想環境に公開版の wheel を導入し、最小設定の Git リポジトリで `bitz --version` は `bitz 1.0.1`、
`bitz doctor` は `passed`（診断0件）を確認した。

```text
85035798ce48e177f58d3d59a881f35061c6b808d17224b6061fe3044431a02f  bitz-1.0.1-py3-none-any.whl
c60b232fe69821e30cb25dd37f6200ec95630c34101b8debb448691f95bf2523  bitz-1.0.1.tar.gz
```

## 2026-12-19　Core 1.1.0 の公開判定（ADR-090・105）

[公開タグ v1.1.0](https://github.com/BitzLabs/BitzSkills/releases/tag/v1.1.0) は main の
`2fc12ceb6ad9993f8dc77cfc1111435254d3d37d` に付けた注釈付きタグである。[CI](https://github.com/BitzLabs/BitzSkills/actions/runs/50458846090) は17件成功。
下限・基準ともこのコミットから独立したクローンを作り、実行前後に変更がないことを確認した。

| 項目 | 下限環境 | 基準環境 |
|---|---|---|
| 採取元 | [手動実行 50458848052](https://github.com/BitzLabs/BitzSkills/actions/runs/50458848052)、成果物 17297644000 | `core-1-linux-wsl2-ryzen-9-9900x`、`probe` は `comparable` |
| CPython | 3.12.3 | 3.12.3 |
| 従来の適合試験 | 1,042件合格 | 1,042件合格 |
| 書込み・検証補助・予約と索引 | 21・40・47件合格 | 21・40・47件合格 |
| Core 単体試験 | 1,807件合格 | 1,807件合格 |
| 証拠 JSON の SHA-256 | `644eb5eccc2aefa2066c32611b9be5d121582fb54286a4eb4c6215e9a1a84f7a` | `ec42b22e256f0a71c4ba385494ee002235f8c155807ad58fa5e53caddec6bd4f` |

`uv run tests/bitz-core/certify_gate_c.py collect --input <下限> --input <基準> --commit <公開対象>` と
下限環境の成果物を別途取得した独立検分で、いずれも終了0、`gateC: Passed` を確認した。
適合結果の SHA-256 は `bdcf66cbb01bd2a0bb9a97d4a7cd4877d3eb341f90cd39968519810110b01fc4` で一致した。
追加3群は両環境で対象コミットの試験定義と一致した。基盤、受入済み性能ベースライン7件の監査、
P0・P1 の11件の閉包はすべて `Passed`。未完了とエラーは0件。

### 実寸上限

[PR #507](https://github.com/BitzLabs/BitzSkills/pull/507) 統合前の `882e978dd` と公開対象の Git ツリーは
ともに `57884574e7a83022128cb47e1c6638d98d644461`。初回の監査では `MULTI-020-03` と `MULTI-021-02` の
一時リポジトリの後片付けで `Directory not empty` となった。実寸試験用の Git に限り `gc.autoDetach=false` を指定し、
`uv run fixtures/core/validate_scale.py` の再実行で28件、エラー0件。
`uv run fixtures/core/run_conformance.py --core plugins/bitz-core --step 5 --suite scale` は28件合格、失敗・エラー0件。
両方の対象 ID が一致し、差分はなかった。

### 公開後の照合

タグのクリーンなチェックアウトで `uv build --offline --project plugins/bitz-core` を実行した。
事前ビルドと SHA-256 が一致した。公開後に3ファイルを取得し、`SHA256SUMS` の一致と `sha256sum -c SHA256SUMS` の成功を確認した。
取得した wheel を新しい仮想環境に導入し、`bitz --version` は `bitz 1.1.0`、最小設定の Git リポジトリで
`bitz doctor --format json` は `passed`、API 版 `1.0`、診断0件だった。公開版で追加3群108件が通過した。

```text
99be89f966c8055780a8c03cb270d1b611ce989099bcce0e3da4937fd2de0c6f  bitz-1.1.0-py3-none-any.whl
7a2ee9aa282be8d92aa3da1638dbb0f0defd4a0cbaab08a6f7a7c2a8f78c0335  bitz-1.1.0.tar.gz
```
