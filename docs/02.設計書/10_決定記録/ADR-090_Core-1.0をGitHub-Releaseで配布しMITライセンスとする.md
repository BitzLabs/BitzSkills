---
id: ADR-090
title: Core 1.0をGitHub Releaseで配布しMITライセンスとする
status: accepted
relations:
  related:
    - ADR-009
    - ADR-016
    - ADR-045
---

# ADR-090 Core 1.0をGitHub Releaseで配布しMITライセンスとする

## Context

[ADR-045](ADR-045_実行環境と配布物の確定.md)の`Decision`の2番目の項目は、PyPIの配布物名、`import`のパッケージ名、CLIの実行体名を
`bitz`とした。[運用手順 §1](../04_運用手順.md#1-導入)は、CLIだけを使う場合の導入を`uv tool install bitz`と書いている。

2026-12-07に、Core 1.0の公開の準備として配布物を調べた。

- `uv build`で、`bitz-1.0.0`のwheelとsdistを作れた。隔離した環境にwheelから導入すると、`bitz --version`は`bitz 1.0.0`を返し、
  最小の設定（`schemaVersion`、`language`、`earsAi`）だけを置いたリポジトリでの`bitz doctor`は`passed`だった。
- PyPIの`bitz`には、別の作者のプロジェクト（版1.0.0）がすでに登録されている。運用手順のとおり`uv tool install bitz`を実行すると、
  Coreではない別のパッケージが入る。
- リポジトリは公開されているが、ルートにライセンスのファイルがない。配布物のメタデータにも、ライセンスの記載がない。

Gate Cは、`main`のコミット`a6316e0f`で`Passed`になった（[Gate C認定記録](../../../tests/bitz-core/Gate-C認定記録.md)）。

## Decision

1. **配布の経路**: Core 1.0は、PyPIへ登録しない。GitHubのリポジトリ`BitzLabs/BitzSkills`のタグとReleaseで配布する。
   Agent Pluginsの経路（プラグインID`bitz-core`）は、ADR-045のとおりとする。
   本項は、[ADR-016](ADR-016_Agent-Plugins準拠の複数プラグインの配布.md)の`Decision`の「3. 実行体の配布」のうち、
   「Python + PyPI + `uv`のスタンドアロン配布」を「Python + GitHub Release + `uv`のスタンドアロン配布」に置き換える。
   スタンドアロン配布を代替経路として維持することと、同じ節のほかの文は変えない。
2. **配布物の名前**: Pythonの配布物名（パッケージのメタデータの`Name`）、`import`のパッケージ名、CLIの実行体名は、ADR-045のとおり`bitz`のままとする。
   PyPIの`bitz`は別のプロジェクトなので、導入の手順に`pip install bitz`や`uv tool install bitz`を書かない。
   [Core実行環境・CLI基盤契約 §2](../../03.詳細設計/00_共通契約/06_Core実行環境・CLI基盤契約.md#2-実行環境と配布物)の
   「PyPIの配布物名」を「Pythonの配布物名」に改める。本項は、ADR-045の`Decision`の2番目の項目の「PyPIの配布物名」を
   「Pythonの配布物名」に置き換える。ADR-045のほかの`Decision`の項目と、2番目の項目のほかの文は変えない。
3. **タグ**: タグの名前は`v<major>.<minor>.<patch>`とし、1.0は`v1.0.0`とする。タグは注釈付きのタグとし、`main`のコミットに付ける。
   1系を凍結したタグ`v1-final`は変えない。`v1-final`は1系の最終形であり、Core 1.0の版ではない。
4. **公開物**: Releaseには、タグのコミットから`uv build --project plugins/bitz-core`で作ったwheelとsdist、およびその2つのSHA-256を並べた
   `SHA256SUMS`を添える。公開物は、タグのコミットとこのビルドの手順に対応する（ADR-045の`Decision`の6番目の項目）。
5. **リリースの受入**: タグを付けるコミットで、Gate Cの2環境の証拠を採り直して集約し、`gateC: "Passed"`を得てから、タグとReleaseを作る。
   Gate Cが`Passed`だったコミット`a6316e0f`の後に、ライセンス、メタデータ、文書を変えるためである。
6. **導入の手順**: 運用手順と`plugins/bitz-core/README.md`には、Releaseのwheelを指定する導入と、タグを指定したGitのURLによる導入を書く。
7. **ライセンス**: リポジトリをMITライセンスとする。ルートに`LICENSE`を置き、配布物に同じ内容の`LICENSE`を含め、メタデータに`MIT`を記載する。
   著作権者は`BitzLabs`とする。`.claude/hooks/japanese-guard/`のように、個別のライセンスのファイルを持つ取込み物は、そのライセンスに従う。

## Consequences

- 利用者は、PyPIの別のプロジェクトを誤って導入しない。
- PyPIの名前を使わないので、`uv tool install bitz`のような短い導入はできない。導入にはReleaseのURLかGitのURLを使う。
- CLI基盤契約は診断の意味の網羅表がハッシュ値を固定している仕様なので、網羅のレビューをやり直し、Gate Aを再認定する。

## Alternatives

- **別名でPyPIへ登録する案**（例: `bitz-core`）: 登録は取り消しが難しく、名前を慎重に決める必要がある。1.0の公開を急がないので、利用者の判断で採らない。
- **タグを`bitz-core-v1.0.0`とする案**: `v1-final`との混同は避けられるが、利用者の判断で`v1.0.0`の形を採る。
- **`v1-final`を`pre-final`へ改める案**: リモートのタグの削除が要り（`AGENTS.md`で禁止）、Codexのマーケットプレイスの登録が
  `v1-final`を参照しているので、利用者の判断で採らない。

## Notes

- PyPIの`bitz`の登録は、2026-12-07に`https://pypi.org/pypi/bitz/json`で確かめた（プロジェクトのURLは`github.com/insanum/bitz`、版1.0.0）。

## Revision History

| Date | Summary | Reference |
|---|---|---|
| 2026-12-07 | 起票（`proposed`） | 提案34 §13.3 |
| 2026-12-07 | 起票の前の検討で、利用者の判断によりタグの形を`v<major>.<minor>.<patch>`とし、`v1-final`を変えないことにした（起票の版に反映済み） | — |
| 2026-12-07 | 利用者の承認により`accepted`へ変更 | — |
| 2026-12-07 | 統合の前に、ADR-033の規約に従い、置き換えるADR-016とADR-045の項目とほかを変えないことを明記し、`Context`の`doctor`の条件を正した（意味の変更なし） | 独立レビュー |
