---
id: "TECH-007"
title: "結果・診断・終了コード"
status: "approved"
relations:
  related:
    - REQ-019
---

# TECH-007 結果・診断・終了コード

## 1. 本書の範囲

本書は、すべての公開操作が共有する結果の形、状態（status）、診断（Diagnostic）のスキーマ、終了コード、レポートを生成する条件を定める。
Core 1.1 の [文書索引](TECH-028.md) は専用の JSON 形式を使い、状態と終了コードは §3 に従う。
Core 1.1 の `verify-plan`・`verify-selected` は [専用契約](TECH-027.md) の結果形式と保存規則を使う。
診断の条件と公開する値は[診断レジストリ](TECH-012.md)、操作固有のフィールドと検出処理は各操作の仕様が定める。
機械可読な正本は[`schemas/result.schema.json`](../../docs/03.詳細設計/schemas/result.schema.json)とし、
本文の表・例とスキーマが食い違う場合は不適合とし、同じ変更で修正する。

## 2. 結果の形

```json
{
  "schemaVersion": "1.0",
  "operation": "check",
  "status": "passed",
  "scope": "changed",
  "workspace": {"id": "root", "path": "."},
  "revision": {
    "base": "89abcdef0123456789abcdef0123456789abcdef",
    "commit": "0123456789abcdef0123456789abcdef01234567",
    "dirty": true
  },
  "selection": {"changedPathCount": 3, "targetDocumentCount": 1, "excludedCodeTestPathCount": 2},
  "durationMs": 184,
  "diagnostics": []
}
```

| フィールド | 型 | 必須 | 意味 |
|---|---|:--:|---|
| `schemaVersion` | 文字列 | ○ | 結果スキーマのメジャーバージョンとマイナーバージョン |
| `operation` | 列挙値 | ○ | `context`、`check`、`verify`、`doctor` |
| `status` | 列挙値 | ○ | 操作全体の結果の状態 |
| `scope` | 文字列 | `check`または`verify`だけ○ | `check`は`changed`、`selected`、`full`、`all-workspaces`、`verify`は`selected`、`all`、`all-workspaces` |
| `workspace` | オブジェクト | 単独操作で○ | 対象または起点ワークスペースの`id`と`path`。同一性が確定する前だけ`id: null` |
| `multiWorkspace` | オブジェクト | 全体操作で○ | ルートワークスペースの`id`と`path: "."`。ルートの同一性が確定しないときだけ`id: null` |
| `workspaces` | 配列 | 全体操作で○ | 処理順のワークスペース別の結果。操作固有のフィールドを保持する |
| `revision` | オブジェクトまたは`null` | `context`、`check`、`verify`で○ | Gitの基準版と実行時の状態。`doctor`では禁止する |
| `durationMs` | 整数 | ○ | 非負の経過ミリ秒 |
| `diagnostics` | 配列 | ○ | 0件以上の診断 |

Core 1.0の生成側は、スキーマにないフィールドを出力しない。利用側は、同じメジャーバージョンで新しいマイナーバージョンにある未知の
フィールドを保持または無視できる。未知のメジャーバージョンは`blocked`として扱い、処理を続けない。
各公開オブジェクトは未知のフィールドを禁止する。ただし、正規化したフロントマター、診断の`extensions`、`evidence`のように
別の契約または不透明な値が内容を所有するフィールドだけは、その所有契約のキーを許可する。配列の順序は各フィールドを所有する仕様に従い、
適合fixtureでは、キーの有無、`null`、空配列、要素の順序を含めて比較する。

操作と結果の種類ごとの必須のフィールドを次のとおり固定する。下表にない組合せは存在しない。

| 操作 | 結果の種類 | 必須の識別・操作フィールド |
|---|---|---|
| `context` | 単一ワークスペース | `workspace`、`purpose`、`roots`、`contextDigest`、`revision`、`resolution`、`projection`、`documents`、`constraintLedger`、`coverage`。複合ワークスペース固有のフィールドは禁止する |
| `context` | 複合ワークスペース内 | 単一ワークスペースと同じフィールドに加え、`documents[].workspaceId`、`resolution.workspaces`、`resolution.crossWorkspaceEdges`。全体事前検査で停止した結果は、到達ワークスペースを確定しないため、単一ワークスペースと同じフィールドだけを持ち、`roots`は引数をNFCへ正規化し、重複を除き、Unicodeコードポイント順に並べた値とし、修飾しない |
| `check` | ワークスペース単独 | `workspace`、`scope`、`revision`。`changed`は`selection`、`selected`または`full`は完全検査した文書と規範文の件数（`checkedDocumentCount`、`checkedStatementCount`）を持つ |
| `check` | 複合ワークスペース全体 | `multiWorkspace`、`workspaces`、`scope: all-workspaces`、`revision` |
| `verify` | ワークスペース単独 | `workspace`、`scope`、`targetResults`、`commands`、`revision` |
| `verify` | 複合ワークスペース全体 | `multiWorkspace`、`workspaces`、`scope: all-workspaces`、`revision` |
| `doctor` | ワークスペース単独 | `workspace`、`core`、`checks` |
| `doctor` | 複合ワークスペース全体 | `multiWorkspace`、`workspaces`、`core`、`checks` |

`contextDigest`は、完全解決したコンテキストを構成できない場合だけ`null`とする。`revision`の規則は次のとおりである。

- `context`または`verify`の`null`でないオブジェクトは、コミットIDの`commit`と真偽値の`dirty`だけを持つ。コミットIDは、リポジトリのオブジェクトの形式に応じて
  40桁（SHA-1）または64桁（SHA-256）の小文字16進数とする（[ADR-084](../../docs/02.設計書/10_決定記録/ADR-084_Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する.md)）。
- `check`の`null`でないオブジェクトは、同じ形式の`base`、`commit`と真偽値の`dirty`を持つ。
- 単一ワークスペースでGit不在、またはコミットのないリポジトリであれば、`revision: null`とする。`context`と`verify`は、リポジトリのルート、`HEAD`、
  作業ツリーの状態をGitから読めない場合も、推測せず`revision: null`とし、診断を返さない（[ADR-084](../../docs/02.設計書/10_決定記録/ADR-084_Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する.md)）。解決できない明示の`--base`は
  結果を作らない終了コード4であり、`null`へ縮退しない。
- `check`の`scope: changed`は、解決済みのGitの基準版を必要とするため、`revision`を`null`にしない。Git不在、またはコミットのないリポジトリでの縮退結果は、
  `scope: full`とする。
- 複合ワークスペースの`context`、`check`、`verify`は、Gitの境界を確定でき、コミットのあるリポジトリでは、`revision`を`null`にしない。
  Gitを利用できない、またはGitの境界を確定できない状態で全体事前検査が停止した結果と、コミットのないリポジトリの結果は、
  単独結果と`--all-workspaces`の結果のどちらも`revision: null`とする。
- `doctor`は、Gitの状態を検査項目で報告し、`revision`フィールドを出力しない。

非成功でも、選択した種類に必須のフィールドを省略しない。設定を読めないこと（上限の超過、読取りの失敗、文字コードの不正）、設定の構文、型、ID不正などにより、ワークスペースの同一性を構成する前に
停止した単独結果（workspace result）だけ、`workspace.id`を`null`とし、`path`は発見したワークスペースの候補の複合ワークスペースのルートからの相対パス（単一ワークスペースでは`.`）とする。
複合ワークスペースの単独操作が全体事前検査で停止した場合（[複合ワークスペース仕様](TECH-021.md) §7）は、
同仕様 §3で選択した設定がカタログに登録されていて、その設定が明示した有効な`workspace.id`がカタログのIDと一致するとき（ルートワークスペースでは
明示した有効なIDを持つとき）だけ`workspace.id`をそのIDとし、未登録のとき、または有効なIDを構成できないときは`null`とする。`path`は、選択した設定のワークスペースの候補の複合ワークスペースのルートからの相対パスとする。
処理を始める前に停止した場合、派生する配列は空、派生する件数は0とする。`context`は`contextDigest: null`、
`resolution.complete: false`、空の`documents`と制約台帳・カバレッジを返す。これは部分的な結果を成功として返すものではなく、
実際に完了した処理の量だけを表す。同一性が確定した後は、最上位と入れ子のすべてのワークスペースIDを文字列にする。

単一ワークスペースでは、設定した`workspace.id`、省略時は`root`を使い、`path`を`.`とする。複合ワークスペース内のワークスペース単独操作では、
実際のワークスペースIDと複合ワークスペースのルート（[複合ワークスペース仕様](TECH-021.md) §2.1）からの相対パスを返す。`--all-workspaces`の結果は`workspace`を持たず、
`multiWorkspace`と`workspaces`を持つ。最上位の`status`は、最上位の診断とすべてのワークスペースの結果へ、同じ最悪値の集約（worst-status aggregation）の
規則を適用してまとめる。

| `multiWorkspace`のフィールド | 型 | 必須 | 意味 |
|---|---|:--:|---|
| `id` | 文字列または`null` | ○ | 有効なルートワークスペースのID。同一性が確定する前に全体事前検査が失敗したときだけ`null` |
| `path` | 文字列 | ○ | 常に`.` |

`workspaces`は、全体事前検査が非成功で、ワークスペースの処理を始めない場合だけ空配列にできる。`verify`が実行計画を確定した後に判定する上限
（[複合ワークスペース仕様 §10](TECH-021.md#10-上限とgitの前提)）の超過で止まる場合も、この節では全体事前検査の非成功と同じに扱い、
`workspaces`を空配列にして、各ワークスペースの設定の警告も返さない。処理を始めた後は、
ルートワークスペースを先頭に置き、その後はワークスペースIDの辞書順に保持する。

```json
{
  "schemaVersion": "1.0",
  "operation": "check",
  "scope": "all-workspaces",
  "status": "passed",
  "multiWorkspace": {"id": "platform", "path": "."},
  "workspaces": [
    {"id": "platform", "path": ".", "status": "passed", "checkedDocumentCount": 20, "checkedStatementCount": 40, "durationMs": 40, "diagnostics": []},
    {"id": "api", "path": "services/api", "status": "passed", "checkedDocumentCount": 25, "checkedStatementCount": 50, "durationMs": 50, "diagnostics": []},
    {"id": "web", "path": "apps/web", "status": "passed", "checkedDocumentCount": 30, "checkedStatementCount": 60, "durationMs": 52, "diagnostics": []}
  ],
  "revision": {"base": "89abcdef0123456789abcdef0123456789abcdef", "commit": "0123456789abcdef0123456789abcdef01234567", "dirty": true},
  "durationMs": 142,
  "diagnostics": []
}
```

`workspaces`は実行順を保ち、各要素へ操作固有のフィールドを加える。最上位の`diagnostics`は、カタログ、ワークスペースをまたぐ関係、
集約そのものの診断だけを持ち、各ワークスペースの診断を複製しない。全体事前検査を通過した各ワークスペースの設定の警告（`INPUT-BOM-CONFIG`、`CONFIG-SCHEMA-MINOR-NEWER`、
`CONFIG-KEY-PROFILES`、`CONFIG-KEY-UNKNOWN`の4つの条件）は、`doctor`、`check`、`verify`のどの全体操作でも、そのワークスペースの`diagnostics`へ置く。件数と所要時間は単純な合計とし、同じ実行の実体を
重複して加算しない。

| `workspaces[]`のフィールド | 型 | 必須 | 意味 |
|---|---|:--:|---|
| `id` | 文字列 | ○ | ワークスペースID |
| `path` | 文字列 | ○ | 複合ワークスペースのルートからの相対パス。ルートワークスペースは`.` |
| `status` | 列挙値 | ○ | ワークスペース単位の状態 |
| `durationMs` | 整数 | ○ | ワークスペース単位の非負の経過ミリ秒 |
| `diagnostics` | 配列 | ○ | 当該ワークスペースが所有する診断 |

全体操作で操作固有のフィールドとして必須にするものを次に示す。配列は0件でも省略しない。

| 操作 | 最上位のフィールド | `workspaces[]`のフィールド |
|---|---|---|
| `check` | `scope: "all-workspaces"`、`revision` | 非負整数の`checkedDocumentCount`、`checkedStatementCount` |
| `verify` | `scope: "all-workspaces"`、`revision` | `targetResults[]`、`commands[]` |
| `doctor` | `core`、最上位の`checks[]` | ワークスペース固有の`checks[]` |

`check`または`verify`の`revision`は、リポジトリ全体で1件だけを最上位に置き、ワークスペースの要素へ複製しない。`verify`のコマンドは
所有ワークスペースの`commands[]`へ1件だけ置く。最上位に操作固有の件数を重複して持たせず、ワークスペースごとの件数または配列から
導く。各操作の完全な全体結果（multi-workspace result）の例を次に示す。

### 2.1 `check`の全体結果

上のJSONの例を、`check`の全体結果の正規の形とする。`checkedDocumentCount`は当該ワークスペースで完全検査した仕様文書の数、
`checkedStatementCount`は完全検査した規範文の数である。

### 2.2 `verify`の全体結果

```json
{
  "schemaVersion": "1.0",
  "operation": "verify",
  "scope": "all-workspaces",
  "status": "passed_with_warnings",
  "multiWorkspace": {"id": "platform", "path": "."},
  "workspaces": [
    {
      "id": "platform",
      "path": ".",
      "status": "passed_with_warnings",
      "targetResults": [],
      "commands": [],
      "durationMs": 20,
      "diagnostics": [
        {
          "code": "SPEC-VERIFY-BLOCKED-002",
          "severity": "warning",
          "resultStatus": "passed_with_warnings",
          "summary": "検証対象がありません",
          "source": {"kind": "file", "workspaceId": "platform", "path": ".spec/bitz.yaml"}
        }
      ]
    },
    {
      "id": "web",
      "path": "apps/web",
      "status": "passed",
      "targetResults": [
        {
          "target": "web::REQ-001",
          "status": "passed",
          "contextDigest": "sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
          "statements": ["web::REQ-001:AC-01"],
          "bindingRefs": ["web::default"],
          "diagnostics": []
        }
      ],
      "commands": [
        {
          "bindingId": "web::default",
          "workspaceId": "web",
          "name": "default",
          "status": "passed",
          "termination": "exit",
          "cwd": ".",
          "argv": ["pytest", "-q", "tests/test_web.py"],
          "tests": ["tests/test_web.py"],
          "covers": ["web::REQ-001:AC-01"],
          "exitCode": 0,
          "timeoutSeconds": 300,
          "stdoutExcerpt": "1 passed",
          "stderrExcerpt": "",
          "stdoutTruncated": false,
          "stderrTruncated": false,
          "durationMs": 817
        }
      ],
      "durationMs": 842,
      "diagnostics": []
    }
  ],
  "revision": {"commit": "0123456789abcdef0123456789abcdef01234567", "dirty": false},
  "durationMs": 862,
  "diagnostics": []
}
```

### 2.3 `doctor`の全体結果

```json
{
  "schemaVersion": "1.0",
  "operation": "doctor",
  "status": "passed",
  "multiWorkspace": {"id": "platform", "path": "."},
  "core": {
    "version": "1.0.0",
    "apiVersion": "1.0",
    "capabilities": ["context.v1", "check.v1", "verify.v1", "doctor.v1", "multiWorkspace.v1"]
  },
  "checks": [
    {"name": "git", "status": "passed"},
    {"name": "catalog", "status": "passed"}
  ],
  "workspaces": [
    {
      "id": "platform",
      "path": ".",
      "status": "passed",
      "checks": [{"name": "config", "status": "passed"}],
      "durationMs": 15,
      "diagnostics": []
    },
    {
      "id": "web",
      "path": "apps/web",
      "status": "passed",
      "checks": [{"name": "command", "status": "passed"}],
      "durationMs": 18,
      "diagnostics": []
    }
  ],
  "durationMs": 33,
  "diagnostics": []
}
```

全体事前検査が、ルートの設定を読めないこと（上限の超過、読取りの失敗、文字コードの不正）、ルートの設定の構文、型、ID不正が原因で停止し、有効なルートワークスペースのIDを構成できない場合と、
複合ワークスペースのルートの設定が有効な`workspace.id`を明示しない場合（停止の原因によらない。スキーマまたはEARS-AIのメジャーバージョンの非対応、
Gitの境界を確定できないことを含む）だけ、`multiWorkspace`を`{"id": null, "path": "."}`、`workspaces`を空配列にする。
複合ワークスペースでは既定値`root`を有効なIDとみなさない（[複合ワークスペース仕様](TECH-021.md) §2）。それ以外の全体結果の`multiWorkspace.id`は
有効な文字列とする。不正なIDの原文を結果の同一性へ転記しない。

JSONを読む利用側は、`schemaVersion`のメジャーバージョンを確認した後、次の排他的な形で結果の種別を見分ける。

- `workspace`を持ち、`multiWorkspace`と`workspaces`を持たない場合: 単独結果
- `workspace`を持たず、`multiWorkspace`と`workspaces`を持つ場合: 全体結果
- 両方を持つ場合、または必要なフィールドをどちらも持たない場合: スキーマの不適合

修飾IDの`::`、レポートのファイル名、現在のディレクトリから結果の種別を推測しない。複合ワークスペースの生成側を有効にするアダプターまたはCIは、
事前にCoreのAPIまたは`doctor`で対応機能`multiWorkspace.v1`を確認する。Coreは過去のレポートを合否の入力にせず、単一ワークスペースと複合ワークスペースのレポートを
同じ実行結果として集約しない。

## 3. 結果の状態と終了コード

Core 1.1 の [verify の補助操作](TECH-027.md) に限り、正常完了の状態は `planned` または `selected_passed`（終了5）とする。以下の通過状態には含めない。

| 状態 | 意味 | 終了コード |
|---|---|---:|
| `passed` | 問題がない | 0 |
| `passed_with_warnings` | 警告だけがある | 0 |
| `failed` | 入力の成果物またはテストの結果が不適合 | 1 |
| `blocked` | 前提が足りない、または安全に継続できない | 2 |
| `error` | ツール、I/O、プロセスの障害 | 3 |

CLI引数の構文の誤り、排他の違反、未知のオプション、解決できない明示のGitのリビジョン、構文上は正しいもののカタログにない
`--workspace`は、引数不正（invalid invocation）として終了コード4とし、操作の結果とレポートを作らない。
引数列の重複、空の値、値の表記、対象の不在についての共通の境界は
[Core実行環境・CLI基盤契約 §5・§6](TECH-013.md#5-cliの引数列の共通の解析)に従う。

終了コード4は、操作の結果の状態でも診断でもなく、操作を始めなかったことを表す。出力は、
`--format`の指定にかかわらず次のとおり固定する。

- 標準出力へ何も書かない。JSON本体、部分的な結果、空のオブジェクトのいずれも返さない。
- 標準エラー出力へ理由を1行だけ書く。形式は`bitz: <operation-or-argv-context>: <reason>`とし、
  端末の制御文字を無害化する。`<reason>`の書き方は[表記規則](../../docs/表記規則.md) §3.5に従う。
- レポートを作らず、既存のレポートを変えない。

`--help`と`--version`の起動（[Core実行環境・CLI基盤契約 §5.1](TECH-013.md#51---helpと--version)）は、操作を始めず、結果のJSONを作らずに終了コード0で終わる。
これは操作の結果の状態`passed`を表さない。

アダプターとCIは、終了コード4を、状態による分岐の前に終了コードだけで見分ける。標準エラー出力の文言は
人が読むためのものであり、機械の判定には使わない。

結果の状態のうち`failed`、`blocked`、`error`を非成功という（通過状態である`passed`または`passed_with_warnings`の補集合）。検証対象、ワークスペース、テスト割当て、`doctor`の検査項目のように結果の状態を持つ単位にも同じ意味で使う。引数不正（終了コード4）は結果の状態を持たないので非成功に含めないが、SDDフローの次の段階へ進まない点は同じである（ADR-035）。

重大度`info`の診断は状態を変えない。`warning`だけであれば`passed_with_warnings`とする。
複数の結果は、次の最悪値の集約の順にまとめる。

```text
error > failed > blocked > passed_with_warnings > passed
```

最終的な状態だけで個別の原因を隠さず、対象別の結果と診断を保つ。Core 1.0は、`warning`を`failed`へ昇格する
`--strict`を提供しない。

上の表は、操作の状態とワークスペースの状態の語彙であり、Core全体で唯一のものとする。ただし`doctor`の`checks[]`は、
個々の検査の結果に`info`と`warning`を加えた、検査項目の単位の語彙を使う。この語彙と操作の状態への集約の規則は
[`doctor`仕様 §7](TECH-025.md#7-結果)に委ねる。ほかの操作は検査項目の単位の語彙を持たない。

## 4. 診断のスキーマ

```json
{
  "code": "SPEC-RELATION-MISSING-001",
  "severity": "error",
  "resultStatus": "failed",
  "summary": "強い関係の参照先を解決できません",
  "source": {
    "kind": "file",
    "workspaceId": "root",
    "path": ".spec/requirements/REQ-001.md",
    "line": 8,
    "column": 5,
    "key": "relations.requires"
  },
  "specRefs": ["REQ-001"],
  "evidence": "TECH-999",
  "suggestedAction": "存在するIDへ修正してください"
}
```

必須のフィールドは`code`、`severity`、`resultStatus`、`summary`、`source`である。

| フィールド | 型 | 必須 | 意味 |
|---|---|:--:|---|
| `code` | 文字列 | ○ | 永続的な機械可読の識別子 |
| `severity` | 列挙値 | ○ | `info`、`warning`、`error`の表示上の優先度 |
| `resultStatus` | 列挙値 | ○ | この診断が操作の結果へ与える効果 |
| `summary` | 文字列 | ○ | 人に向けた短い説明。書き方は[表記規則](../../docs/表記規則.md) §3.5に従う（[ADR-062](../../docs/02.設計書/10_決定記録/ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md)） |
| `source` | オブジェクト | ○ | `file`、`environment`、`invocation`を判別できる発生元 |
| `specRefs` | 文字列の配列 | — | 関連する仕様文書または規範文のID |
| `evidence` | 文字列またはオブジェクト | — | 秘密情報を含まない最小限の根拠 |
| `suggestedAction` | 文字列 | — | 局所的な修正の案。書き方は`summary`と同じ |
| `extensions` | オブジェクト | — | 所有するプラグイン固有の情報 |

重大度（severity）と操作の結果の状態は別の軸である。たとえば、重大度`error`は、成果物の不適合による`failed`、前提の不足による`blocked`、
ツールの障害による`error`のいずれにも対応できる。重大度`warning`の`resultStatus`は`passed_with_warnings`、`info`は`passed`を
原則とし、`warning`と`blocked`を組み合わせない。

関係のエッジ、または`covers`要素を単位とする診断（`SPEC-RELATION-MISSING-001`、
`SPEC-RELATION-ADVISORY-MISSING-001`、`CTX-RELATION-TYPE-001`、`SPEC-MULTI-REF-001`、`SPEC-MULTI-DIRECTION-001`、
`SPEC-TEST-COVERAGE-001`）は、上の例と同じ形で、`evidence`に参照先を宣言どおりの文字列で持つ。同じ`source.key`を
持つ複数件が生じても、`evidence`により各件を参照先で区別できる。この規則は並べ替えの規則を変えない。

## 5. 発生元

| `kind` | 必須のフィールド | 任意のフィールド | 用途 |
|---|---|---|---|
| `file` | `workspaceId`、`path` | `line`、`column`、`key` | 設定、仕様文書、コード、テスト |
| `environment` | `component` | `identifier` | Core、実行環境、Git、コマンド、キャッシュ、プラグイン |
| `invocation` | なし | `argument` | CLI引数、またはアダプターからの呼出しの引数 |

単一ワークスペースの`file.workspaceId`は、設定した実効IDを使う。複合ワークスペースでは所有ワークスペースのIDを使い、`path`はそのワークスペースからの相対パス、
`line`と`column`は1から始まる番号とする。`workspaceId`と`path`の組で発生元（source）を一意にし、絶対パスを返さない。

設定ファイルを読めないこと（上限の超過、読取りの失敗、文字コードの不正）、設定ファイルの構文、型、ルートIDの不正、または複合ワークスペースのルートの`workspace.id`の省略（§2）により、ワークスペースの同一性をまだ構成できない診断だけは、必須フィールド
`workspaceId`を`null`とする。この場合の`path`は発見済みのワークスペースの候補からの相対パスとし、ルートの設定は`.spec/bitz.yaml`とする。
ただし、複合ワークスペースの全体事前検査が返すメンバーの設定の診断は、どのメンバーの設定かが分かるよう、`path`を複合ワークスペースのルートからの相対パス
（例: `apps/web/.spec/bitz.yaml`）とする（未登録の設定の`SPEC-MULTI-UNREGISTERED-001`と同じ形）。作業ディレクトリがそのメンバーの中にある単独の操作でも同じとする。
ワークスペースの同一性を構成できずに停止した結果（`workspace.id`または`multiWorkspace.id`が`null`の結果）のレポートの保存の失敗（`SPEC-REPORT-WRITE-001`、§8）も、
設定以外の`file`の発生元だが、`workspaceId`を`null`とし、`path`は保存先のワークスペースの候補からの相対パス（`.spec/reports`）とする（[ADR-067](../../docs/02.設計書/10_決定記録/ADR-067_同一性を構成できない結果のレポートの保存の失敗の発生元を確定する.md)）。
同一性が確定した後の`file`の発生元と、これら以外の設定以外の`file`の発生元には`null`を使わない。

## 6. 診断コード

診断コード（Diagnostic code）は`<OWNER>-<AREA>-<NNN>`を基本の形とする。

| `OWNER` | 所有者 |
|---|---|
| `EAI` | EARS-AI言語 |
| `SPEC` | 仕様文書モデルと操作 |
| `CTX` | コンテキストの解決と`context`操作 |

`code`の再利用と意味の変更を禁止する。廃止した`code`は、予約済みとして一覧に残すか、移行表で後継を示す。
同じ原因に対して、ファイル単位と規範文単位の同義の診断を重複して出さない。

関係のエッジは、構文とスキーマ、修飾ID、ワークスペース、参照先、型の順に検査し、最初の主診断（primary Diagnostic）だけを返す。
強い関係の参照先の不在は`SPEC-RELATION-MISSING-001`へ統一し、`CTX-RELATION-MISSING-001`はCore 1.0で使わず予約する。
詳細は[関係・トレースモデル](TECH-020.md#51-関係の診断の優先順位)に従う。

### 6.1 診断の表の閉じた集合

公開する診断の条件の閉じた集合は、[診断レジストリ](TECH-012.md)だけが所有する。
レジストリの各行は、`conditionId`、返しうる操作、`code`、`severity`、`resultStatus`、発生元の種類、継続単位、
主診断の優先順位を1つずつ持つ。各操作の仕様と仕様文書モデルの仕様にある診断の表は検索用の索引であり、レジストリにない`code`や
条件を加えたり、レジストリの値を上書きしたりできない。

同じ元の原因に複数の条件が成り立つ場合は、レジストリの`priority`が最小の1行だけを主診断として返す。
独立した原因はそれぞれ別に返し、共通の診断の並べ替えの規則で並べる。予約済みコードはレジストリの予約表に残すが、公開する結果へは返さない。

`verify`でコンテキストが非成功のときは、検証対象の`diagnostics`へ置き、`bindingRefs`を空にする。全体事前検査、ワークスペース、文書、
対象、テスト割当て、`doctor`の検査項目の停止・継続の境界も、レジストリの`continuation`に従う。

## 7. テキストとJSON

`--format`を省略したときの既定値は、`context`が`markdown`、`check`、`verify`、`doctor`が`text`である。`--format`は表示だけを変え、
結果の内容、状態、終了コード、レポートの内容を変えない。`context`は`text`を提供せず、`markdown`または`json`だけを提供する。

- `text`の出力は、状態、対象の件数、`scope`、所要時間を1行で示す。
- `--format json`は同じ結果を標準出力へ返し、追加のファイルを作らない。
- 診断の順序は、発生元のワークスペースID、`path`、`line`、`column`、`code`、`specRefs`の辞書順とし、同一性が確定する前の
  `workspaceId: null`は文字列のIDより前に置く。ワークスペースIDを持たない発生元（`environment`、`invocation`）は、`workspaceId: null`の発生元の後、
  文字列のIDの前に置く。これらがすべて同じ診断は、生成元の宣言に現れた順
  （関係の配列やテスト対応の要素の順）とする。
- 端末の制御文字を無害化する。
- `text`とJSONで、状態、件数、終了コードを変えない。

`text`の出力は、次の3つの部分からなる。診断が0件であれば要約行（summary line）だけを出す。

```text
<operation> <status> scope=<scope> targets=<n> diagnostics=<n> (<duration>ms)
<workspace-id>:<path>:<line>:<column>: <severity>: <code>: <summary>
  -> <suggestedAction>
```

- 要約行は常に1行目とし、状態と件数をJSONの結果と一致させる。`doctor`は`scope=`を出さない。
- 診断の行は、JSONの`diagnostics`と同じ順序で1件を1行とし、`source.kind`が`file`以外の場合は、
  `<component>`または`invocation`を先頭のフィールドに置く。`line`と`column`を持たない場合は、当該フィールドを省略せず空のままにする。
  `file`以外の行では、`path`、`line`、`column`を空のフィールドのまま残し、`identifier`と`argument`を`text`へ出さない。
- `suggestedAction`を持つ診断だけ、直後に半角スペース2個で字下げした継続行を1行出す。
- 全体操作では、ワークスペースの要素の診断をワークスペースの処理順に続けて出し、最上位の診断を先に置く。
  `verify`の検証対象固有の診断は、所有する最上位またはワークスペースの診断に続けて、検証対象のID順に出す。
- 色、装飾、進捗表示は、Core 1.0の契約に含めない。

`text`は、診断の`evidence`と`extensions`を出力しない。完全な機械可読の情報には`--format json`を使う。

診断の行と`suggestedAction`の継続行を組み立てる前に、表示する各フィールドの中にあるC0（U+0000〜U+001F）、
DEL（U+007F）、C1（U+0080〜U+009F）を、バックスラッシュ1文字と`u`、小文字16進数4桁からなる
ASCII表記へ置き換える。LFは`\u000a`、TABは`\u0009`、ESCは`\u001b`とし、フィールド内の改行やタブも
そのままにせず可視化する。それ以外の文字は変えず、端末の制御シーケンスを解釈しない。
これは`text`表示だけの変換であり、JSONの結果・レポートのフィールドの値や診断の並べ替えの順序は変えない。
行の形式が付ける改行、区切り、継続行の半角スペース2個の字下げは、変換の対象に含めない。

`targets=<n>`と`diagnostics=<n>`は、次のJSONからの導出式に固定し、表示の側で別に数えない。

| 操作／`scope` | `targets` |
|---|---:|
| `check`／`changed` | `selection.targetDocumentCount` |
| `check`／`selected`、`full` | `checkedDocumentCount` |
| `check`／`all-workspaces` | すべての`workspaces[].checkedDocumentCount`の和 |
| `verify`／`selected`、`all` | `targetResults.length` |
| `verify`／`all-workspaces` | すべての`workspaces[].targetResults.length`の和 |
| `doctor`ワークスペース単独 | `checks.length` |
| `doctor`複合ワークスペース全体 | 最上位の`checks.length`とすべての`workspaces[].checks.length`の和 |

`diagnostics`は、結果の木構造に実在する診断の総数である。最上位の`diagnostics`、すべての`workspaces[].diagnostics`、
すべての`targetResults[].diagnostics`の長さを合計する。診断を複製して件数を合わせてはならない。

## 8. レポート

`--report`は値を取らないフラグであり、`check`と`verify`は、状態にかかわらず、指定された場合だけ
`.spec/reports/`へ結果のJSONを保存する。任意の保存先パスは受け付けない。
`--report`がなければ、標準出力と終了コードだけを返し、既存のレポートを変えず、新しいファイルも作らない。
`--format json`は標準出力の形式だけを変え、保存を意味しない。引数不正、`context`、`doctor`はレポートを保存しない。
レポートは排他的に作成し、既存のファイルを上書きしない。原子的な作成の一時ファイルは同じレポートのディレクトリにだけ置き、成功したときに
リネームし、失敗したときに取り除く。操作の終了後に一時ファイルを残さない。
レポートのディレクトリは、ワークスペースのルートから`lstat`でたどり、`.spec`または`.spec/reports`がシンボリックリンクであれば解決せず、
ディレクトリ以外のエントリと同じく保存の失敗とする。リンク先のディレクトリへ、一時ファイルもレポートも作らない。

ワークスペース単独のレポートは対象のワークスペース、全体レポートはルートワークスペースの`.spec/reports/`へ保存する。
複合ワークスペースの単独操作が全体事前検査で停止した結果のレポートは、結果の`workspace.path`が示すワークスペースの候補へ保存する。
ファイル名は`.spec/reports/<YYYYMMDDTHHMMSSZ>-<operation>[-<sequence>].json`とする。同じ秒の衝突は、
安全な排他的作成と1以上の連番で避ける。保存の失敗は、診断`SPEC-REPORT-WRITE-001`（重大度`error`、結果への効果`error`）とするが、
元の結果と診断は端末に保持する。

レポートへ、環境変数の値、秘密情報、標準出力・標準エラー出力の全文を含めない。レポートは、次回の合否判定への入力にしない。
