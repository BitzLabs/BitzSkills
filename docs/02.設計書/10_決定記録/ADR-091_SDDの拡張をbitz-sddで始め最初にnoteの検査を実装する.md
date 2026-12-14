---
id: ADR-091
title: SDDの拡張をbitz-sddで始め最初にnoteの検査を実装する
status: accepted
relations:
  related:
    - ADR-045
    - ADR-060
    - ADR-061
    - ADR-074
    - ADR-090
---

# ADR-091 SDDの拡張をbitz-sddで始め最初にnoteの検査を実装する

## Context

Core 1.0は`v1.0.0`として公開した（ADR-090）。Coreの上に載せるSDDの拡張（NOTE、MS、PLAN、JOURNAL、spike）は、
[提案35](../../04.提案資料/35_SDDの拡張の文書の種類と関係.md)〜[提案37](../../04.提案資料/37_SDDの拡張のMS・PLAN・JOURNAL・spikeの設計.md)で
全項目を利用者が決定し、独立検分を3回受けて承認された。提案は非規範であり、実装の根拠にするには規範と決定記録が要る。

提案35は、所有を段階的に移すと決めた。拡張（`plugins/bitz-sdd`）で始め、Coreの結果に関わる部分などを、条件を満たしてからCore 1.1へ移す。
1系では、使う前に全体を作り込み、出口条件が動かなくなった。最初は小さな単位で、規範、fixture、実装、実地の利用を一通り回す。

`plugins/bitz-sdd`は、現在スキルだけを持ち、READMEは「CLI、独自の診断器、状態管理を同梱しない」と説明している。
ADR-060は、スキルの評価の境界と、Coreの内部APIに依存しないこと（Decision 6）を決めているが、プラグインがCLIを持つことは禁じていない。

ADR-090はCoreのタグ（`v<major>.<minor>.<patch>`）だけを決めており、拡張のタグの形は決めていない（提案35 §11.3）。

## Decision

1. **設計の採用**: 提案35〜37の決定を、SDDの拡張の設計として採用する。拡張の規範は`plugins/bitz-sdd/spec/`に、
   機械が読む形はJSON Schemaで`plugins/bitz-sdd/schemas/`に書き直す。スキーマを規則の唯一の正本とし、CLIは規則の定数を別に持たない。
   提案35〜37は経緯として残し、規範と食い違う場合は規範を正とする。
2. **CLIと配布物**: `plugins/bitz-sdd`に、Pythonの配布物を置く。配布物名は`bitz-sdd`、importのパッケージ名は`bitz_sdd`、CLIの実行体名は`bitz-sdd`とし、
   プラグインID（ADR-016、ADR-045）とタグ（Decision 6）の名前と揃える。Coreの実行体`bitz`のサブコマンドにはしない（Coreの公開の操作を広げることになり、
   Coreの変更を要するため）。提案35〜37が書く`sdd lint`、`sdd report`などのコマンドは、`bitz-sdd lint`、`bitz-sdd report`と読み替える。
   対象はCoreと同じく、CPython 3.12以上、LinuxとmacOS（macOSは検証しない。ADR-055）とする。
   ランタイムの依存は、`ruamel.yaml==0.19.1`（Coreと同じ版）と`jsonschema==4.23.0`（スキーマを正本として検査するため。
   リポジトリのスキルの検査と同じ版）に限る。Coreの内部APIに依存せず、Coreは公開のCLIとJSONの結果だけを使う（ADR-060のDecision 6）。
3. **最初の範囲（第1段）**: 提案36のnoteと、その検査に要る共通の部分（提案35の§3、§7、§11.2、§11.5、§11.6、§13のうちnoteに関わるもの）を実装する。
   `bitz-sdd lint`の対象は、NOTEの規則、`ADR-ACCEPT-*`、`ADR-SIZE`、`TASK-SIZE`、`EXT-ID-DUPLICATE`（NOTE）、`EXT-SCHEMA`、
   `LINK-BROKEN`（NOTEの本文）、`DOC-ORPHAN`（NOTE）とする。`bitz-sdd report --stale`はNOTEだけを対象にする。
   `bitz-sdd links`と`bitz-sdd graph`、MS、PLAN、JOURNAL、spikeは後の段で、それぞれ同じ手順で加える。
4. **受入れ**: 規範（司令塔）、fixture（`fixture-author`。規範だけを根拠にし、実装を読まない）、実装（`implementer`）、独立検分の順に進める（AGENTS.md）。
   fixtureは`tests/bitz-sdd/fixtures/`に、入力の`.spec/`と期待する結果のJSONを置く。CIで単体試験とfixtureを実行する。
   Coreの適合fixtureとGate A・Bの認定は求めない（提案35 §11.3）。
5. **結果の形**: `bitz-sdd lint`の結果は、決定的なJSON（`--format json`）と人が読む形で出す。終了コードは、Coreに揃え、
   `0`は通過、`1`は error の診断がある、`3`は実行の誤り、`4`は引数の誤りとする。
6. **版とタグ**: 拡張の版はCoreと別のSemVerで管理する。`plugin.json`と配布物の版を揃え、第1段は`0.4.0`とする。
   タグは`bitz-sdd-v<major>.<minor>.<patch>`とする（ADR-090はCoreのタグだけを決めたので、本項で補う）。
   必要なCoreのAPIの範囲は`core-compatibility.json`の`coreApi`に書き、CLIの起動時に`bitz doctor`のプラグインの要求（ADR-061）で確かめる。
7. **READMEの改訂**: `plugins/bitz-sdd/README.md`の「CLI、独自の診断器、状態管理を同梱しない」を、本ADRに合わせて改める。

## Consequences

- 拡張は、Core 1.0を変えずに、規範からCLIまでを一通り持つ。Core 1.0の制約（`.spec/notes/`の未知のエントリの警告、TASKの境界の違反）は、
  提案35 §8の回避（TASKの`changes`に入れる）で扱い、Core 1.1の候補として別のADRで扱う。
- `jsonschema`への依存が、拡張のランタイムに入る。Coreの依存（ADR-045）は変わらない。
- 第1段で、置き場、スキーマの正本、YAMLの読み方、fixtureでの受入れの形が実際に回るかを確かめる。不具合が見つかれば、後の段の前に規範を直す。

## Alternatives

- **最初から全種類を実装する案**: 規範の誤りが後で見つかったときの手戻りが大きく、1系の失敗の型に近いので採らない。
- **依存を`ruamel.yaml`だけにして、検査を手で書く案**: スキーマと実装の二重定義になり、1系で回帰を出した型なので採らない。
- **拡張のタグを別のADRで決める案**: 最初の配布で必要になり、本ADRの範囲と一体なので、本ADRで決める。
- **実行体名を`sdd`とする案**（提案35〜37の名前）: 一般的な名前でほかの道具と衝突しうり、Coreの拡張であることが名前から分からないので、利用者の判断で採らない。
- **Coreの`bitz`のサブコマンド（`bitz sdd lint`）とする案**: Coreにプラグインのコマンドを呼び出す仕組みが要り、Core 1.0の公開の操作の範囲（ADR-039）を広げるので採らない。
  必要になれば、`bitz-sdd`を呼び出す形で後から足せる。

## Notes

- 部分改訂（2026-12-14、[ADR-095](ADR-095_SDDの拡張の段階の通過の確認と記録の扱いを定める.md)）: `Decision` 1が採用した設計のうち、提案37 §3.7の「Q0とQ1は知らせるだけ」（`plan pass`について）と、§3.10の`plan status --run-verify`を、
  ADR-095の`Decision` 1〜4へ移した。ほかの`Decision`の項目は変更しない。
- 部分改訂（2026-12-14、[ADR-096](ADR-096_実装の失敗の自動の修正を進んでいる間は続けられるようにする.md)）: `Decision` 1が採用した設計のうち、提案37 §3.10.1（同じ失敗の定義、変えない検査の範囲、`selfRepair`の設定）を、
  ADR-096の`Decision` 1〜5へ移した。ほかの`Decision`の項目は変更しない。

## Revision History

| Date | Summary | Reference |
|---|---|---|
| 2026-12-07 | 起票（`proposed`） | 提案34 §13.5、提案35〜37 |
| 2026-12-07 | 起票の後、利用者の判断でCLIの実行体名を`sdd`から`bitz-sdd`に改めた | — |
| 2026-12-07 | 利用者の承認により`accepted`へ変更 | — |
| 2026-12-14 | `Decision` 1（採用した設計のうち、提案37 §3.7と§3.10の一部）を[ADR-095](ADR-095_SDDの拡張の段階の通過の確認と記録の扱いを定める.md)で部分改訂 | ADR-095 |
| 2026-12-14 | `Decision` 1（採用した設計のうち、提案37 §3.10.1）を[ADR-096](ADR-096_実装の失敗の自動の修正を進んでいる間は続けられるようにする.md)で部分改訂 | ADR-096 |
