# bitz-sdd の受入れの fixture

`bitz-sdd` の第1段（note の検査）の受入れの fixture である。形と道具の契約は
[`plugins/bitz-sdd/spec/03_fixtureの形式.md`](../../../plugins/bitz-sdd/spec/03_fixtureの形式.md) による。
期待値は、規範（`plugins/bitz-sdd/spec/01_共通契約.md`、`02_note.md`）と `plugins/bitz-sdd/schemas/` だけを根拠に決め、実装を読んで合わせていない。

## 道具

| 目的 | コマンド |
|---|---|
| 形と網羅の監査（CLI と Core を呼ばない） | `uv run --no-project --with jsonschema==4.23.0 python tests/bitz-sdd/validate_fixtures.py` |
| CLI で実行して比べる | `uv run --no-project --with jsonschema==4.23.0 python tests/bitz-sdd/run_fixtures.py` |
| `PYTHONHASHSEED` を変えて比べる | `uv run --no-project --with jsonschema==4.23.0 python tests/bitz-sdd/run_fixtures.py --hash-seed 1` |
| 各 fixture の Core の `check --full` の状態を確かめる | `uv run --no-project --with jsonschema==4.23.0 python tests/bitz-sdd/run_fixtures.py --core-status` |

- `run_fixtures.py` は、03 §3 の引数（`--cli`、`--core`、`--only`、`--hash-seed`）に加えて、`--jobs`（同時に実行する数）と `--core-status` を持つ。
- `--core-status` は CLI を起動せず、各 fixture の最後の作業ツリーで Core の `check --full --format json`（`args` の `--base` があれば同じ `--base`）だけを実行する。
  `EXT-CORE-CHECK-FAILED` を期待する fixture では Core が通過状態でないこと、期待しない fixture では通過状態（`passed` か `passed_with_warnings`）であることを確かめる。
- `HOME` を一時ディレクトリに変えても uv のキャッシュと Python を使い直せるよう、`UV_CACHE_DIR` と `UV_PYTHON_INSTALL_DIR` が未設定なら、`uv cache dir` と `uv python dir` の値を渡す（03 §3 の4）。
- 段のコミットのメッセージは、段の配列の1始まりの番号で `step <番号>` とする（03 §3 の3）。`report --stale` の期待値の `lastCommit` は、この道具で段を行った作業ツリーで
  `git log -1 -- <パス>` が返すコミットの ID であり、作者と記録者と日時とメッセージを固定しているので、どの環境でも同じになる。
- `validate_fixtures.py` は、03 §5 の1〜5に加えて、期待値が 01 §6.1 と §6.2（重大度、状態、並びとまとめ、行番号、終了コード）、02 §11（items の並びと閾値）と食い違わないことも確かめる。
  `result` のスキーマの検証では、比べない `message` に空の文字列を補う（スキーマは `message` を必須とするため。03 §5 の1）。

## covers の扱い

- 診断を確かめる fixture は、確かめるコードを `covers` に持つ。陽性の例は結果にそのコードが現れ、陰性の例は現れない（03 §5 の3と4）。
- 診断コードを確かめない fixture（通過の例 `PASS-*`、`report --stale` の一覧の `REPORT-STALE-*`、引数の誤り `ARGS-*`、`VERSION-001`、`TEXT-*`）は `covers` を `[]` とする（03 §2）。

## 対応表

| fixture | 内容 | covers | 根拠の規範 |
|---|---|---|---|
| `ADR-ACCEPT-NOTE-OPEN-001` | 承認する ADR の x-derived-from の note が open なら ADR-ACCEPT-NOTE-OPEN になる | `ADR-ACCEPT-NOTE-OPEN` | 02 §10.2 |
| `ADR-ACCEPT-NOTE-OPEN-002` | note が concluded、note が値を使えない、基準版ですでに accepted の ADR は ADR-ACCEPT-NOTE-OPEN にならない | `ADR-ACCEPT-NOTE-OPEN` | 02 §10.2（値を使える note、承認する ADR） |
| `ADR-ACCEPT-REJECTED-001` | 承認する ADR の蒸留元に comparison か architecture の note があり、[REJECTED] のタグの行（コードブロックの外）がなければ ADR-ACCEPT-REJECTED になる | `ADR-ACCEPT-REJECTED` | 02 §10.2、§8.2 |
| `ADR-ACCEPT-REJECTED-002` | [REJECTED] のある ADR と、蒸留元が investigation だけの ADR は ADR-ACCEPT-REJECTED にならない | `ADR-ACCEPT-REJECTED` | 02 §10.2 |
| `ADR-ACCEPT-TAGS-001` | 基準版のない accepted の ADR に [DECISION] か [RATIONALE] のタグの行がなければ ADR-ACCEPT-TAGS になる（コードブロックの中は数えない） | `ADR-ACCEPT-TAGS` | 02 §10.2、§6.1、§6.2 |
| `ADR-ACCEPT-TAGS-002` | 基準版で proposed の ADR を accepted にすれば承認する ADR で、基準版で accepted の ADR（別のパスへ移したものを含む）は承認する ADR でない | `ADR-ACCEPT-TAGS` | 02 §10.2（承認する ADR、基準版の同じ id） |
| `ADR-ACCEPT-TAGS-003` | 字下げしたタグの行のある accepted、タグのない proposed と rejected の ADR は ADR-ACCEPT-TAGS にならない | `ADR-ACCEPT-TAGS` | 02 §6.2（tagLinePattern）、§10.2 |
| `ADR-ACCEPT-TAGS-004` | Core の文書と基準版の ADR は先頭の BOM を除いて読むので、BOM のある accepted の ADR も判定し、基準版で BOM のある accepted の ADR は承認する ADR でない | `ADR-ACCEPT-TAGS` | 01 §4.3（BOM を除く）、02 §10.2 |
| `ADR-DERIVED-FROM-INVALID-001` | x-derived-from が文字列、マッピング、字句の誤りを含む配列、note でない ID の配列なら ADR-DERIVED-FROM-INVALID で、正しい要素も使わない（ADR-ACCEPT-NOTE-OPEN を行わない） | `ADR-DERIVED-FROM-INVALID`、`ADR-ACCEPT-NOTE-OPEN` | 02 §10.1、§10.2、note-frontmatter.schema.json の noteIdArray |
| `ADR-DERIVED-FROM-INVALID-002` | 空の配列と、ブロックの形の note の ID の配列は ADR-DERIVED-FROM-INVALID にならない | `ADR-DERIVED-FROM-INVALID` | 02 §10.1（空でもよい） |
| `ADR-SIZE-001` | 121行か5,001字の ADR（入れ子のディレクトリを含む）は ADR-SIZE になる | `ADR-SIZE` | 02 §10.3 |
| `ADR-SIZE-002` | ちょうど120行、ちょうど5,000字、BOM を除いて5,000字の ADR は ADR-SIZE にならない | `ADR-SIZE` | 02 §10.3（超えた場合だけ、BOM を除く） |
| `ADR-SIZE-003` | 設定の adr.chars: 300 を使う | `ADR-SIZE` | 01 §8、02 §10.3 |
| `ARGS-001` | --format の値が json でも text でもなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-002` | 同じオプションの2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-003` | 未知のオプションは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-004` | 値の欠けたオプションは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-005` | report に --stale がなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-006` | report に --base があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-007` | lint に report のオプション --note-days があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-008` | --note-days 0 は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-009` | --note-days が10桁なら引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-010` | 未知のコマンド（第1段の範囲の外の links）は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-011` | --workspace の値がなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-012` | --note-days の先頭の0は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-013` | lint に report のオプション --stale があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-014` | コマンドを指定しない bitz-sdd は引数の誤りで、標準出力に何も書かず、終了コード4になる | — | 01 §3（コマンドのない bitz-sdd、引数の誤りはワークスペースの決定より先）、§6.2 |
| `ARGS-015` | ワークスペースのない場所でも、引数の誤り（--format の値）を先に判定し、EXT-WORKSPACE-MISSING にならないで、標準出力に何も書かず、終了コード4になる | — | 01 §3（コマンドのない bitz-sdd、引数の誤りはワークスペースの決定より先）、§6.2 |
| `ARGS-016` | ない --workspace のパスと引数の誤りが重なっても、引数の誤りを先に判定するで、標準出力に何も書かず、終了コード4になる | — | 01 §3（コマンドのない bitz-sdd、引数の誤りはワークスペースの決定より先）、§6.2 |
| `ARGS-017` | ワークスペースのない場所の report に --stale がなくても、引数の誤りを先に判定するで、標準出力に何も書かず、終了コード4になる | — | 01 §3（コマンドのない bitz-sdd、引数の誤りはワークスペースの決定より先）、§6.2 |
| `DOC-ORPHAN-001` | 関係もリンクも出入りしない値を使える note は DOC-ORPHAN で、画像、自分の添付、自分自身、スキームのリンク、切れたリンク、値を使えない note からの follows は数えない | `DOC-ORPHAN`、`LINK-BROKEN`、`NOTE-SCHEMA` | 02 §9.2、§9.1 |
| `DOC-ORPHAN-002` | DOC-ORPHAN は info なので、それだけなら状態は passed、終了コードは0になる | `DOC-ORPHAN` | 02 §9.2、01 §6.1、§6.2 |
| `DOC-ORPHAN-003` | 参照先のない関係、ADR の蒸留先、ADR の本文のリンク、note どうしのリンク、値を使えない note からのリンク、related、analyzes は出入りとして数える | `DOC-ORPHAN`、`EXT-RELATED-MISSING`、`NOTE-SCHEMA` | 02 §9.2 の表 |
| `DOC-ORPHAN-004` | x-derived-from が noteIdArray に合わない ADR は蒸留先でないので、その ADR からの入りは数えず DOC-ORPHAN になる | `DOC-ORPHAN`、`ADR-DERIVED-FROM-INVALID` | 02 §9.2（自分の蒸留先である ADR）、§1、§10.1 |
| `EXT-BASE-UNAVAILABLE-001` | 解決できない --base は EXT-BASE-UNAVAILABLE と EXT-CORE-CHECK-FAILED を返し、基準版を使う規則（遷移、ADR の承認の前の確認）を行わない | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED`、`NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §9（--base を解決できない場合）、§4.2 の2、03 §6 |
| `EXT-BASE-UNAVAILABLE-002` | Git のリポジトリの外で --base を指定すると、EXT-BASE-UNAVAILABLE と EXT-CORE-CHECK-FAILED になる | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED` | 01 §9、03 §6 |
| `EXT-BASE-UNAVAILABLE-003` | コミットのないリポジトリで --base HEAD を指定すると、EXT-BASE-UNAVAILABLE と EXT-CORE-CHECK-FAILED になる | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED` | 01 §9、03 §6 |
| `EXT-BASE-UNAVAILABLE-004` | --base HEAD~1 を指定すると、HEAD ではなくそのコミットを基準版として遷移を検査する | `EXT-BASE-UNAVAILABLE`、`NOTE-TRANSITION` | 01 §9（--base の基準版）、02 §8.1 |
| `EXT-BASE-UNAVAILABLE-005` | Git の外で --base を指定しなければ、基準版を空とし、診断を出さない（archived の note は作成、accepted の ADR は承認する ADR） | `EXT-BASE-UNAVAILABLE`、`NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §9（--base を指定しない場合）、02 §8.1、§10.2 |
| `EXT-BASE-UNAVAILABLE-006` | コミットのないリポジトリで --base を指定しなければ、基準版を空とし、診断を出さない | `EXT-BASE-UNAVAILABLE`、`NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §9（--base を指定しない場合）、02 §8.1、§10.2 |
| `EXT-CORE-CHECK-FAILED-001` | Core の check が failed なら EXT-CORE-CHECK-FAILED を返し、Core の文書を読む規則（と一部の規則の Core の部分）は行わず、ほかの規則は行う | `EXT-CORE-CHECK-FAILED`、`DOC-ORPHAN`、`NOTE-REF-MISSING`、`EXT-RELATED-MISSING`、`NOTE-CONCLUDED`、`NOTE-ARCHIVED`、`NOTE-ARCHIVE-READY`、`ADR-ACCEPT-TAGS`、`ADR-DERIVED-FROM-INVALID`、`TASK-SIZE`、`LINK-BROKEN` | 01 §4.2 の2、§7 の表の「Core の文書を読む」、02 §8 の表、§8.2、§8.3、§10 |
| `EXT-CORE-CHECK-FAILED-002` | Core の check が passed_with_warnings（未知のフィールドの警告）なら通過状態とし、Core の文書を読む規則を行う | `EXT-CORE-CHECK-FAILED`、`NOTE-REF-MISSING`、`DOC-ORPHAN` | 01 §4.2 の2（passed か passed_with_warnings）、02 §8.3、§9.2 |
| `EXT-CORE-UNAVAILABLE-001` | Core を起動できなければ、設定と note の誤りがあっても EXT-CORE-UNAVAILABLE の1件だけで error になる | `EXT-CORE-UNAVAILABLE` | 01 §4.1、§4.2 の1と最後の段落 |
| `EXT-CORE-UNAVAILABLE-002` | Core を起動できなければ、解決できない --base を指定しても基準版を読まず、EXT-CORE-UNAVAILABLE の1件だけになる | `EXT-CORE-UNAVAILABLE` | 01 §4.2 の最後の段落（基準版を読まない） |
| `EXT-DOC-TOO-LARGE-001` | 1 MiB を超える note は EXT-DOC-TOO-LARGE で、ほかの規則を行わないが、ファイル名で存在を数え、添付の UNUSED を行わない | `EXT-DOC-TOO-LARGE`、`NOTE-REF-MISSING`、`NOTE-ATTACH-UNUSED`、`NOTE-ATTACH-ORPHAN` | 01 §5（1 MiB）、02 §3 の1と最初の段落、§7、§8.3 |
| `EXT-DOC-TOO-LARGE-002` | ちょうど 1 MiB の note は大きさの上限に当たらず、次の段（フロントマターがない）で EXT-YAML-INVALID になる | `EXT-DOC-TOO-LARGE`、`EXT-YAML-INVALID` | 02 §3 の1と3（超えた場合だけ） |
| `EXT-DOC-TOO-LARGE-003` | フロントマターが 32 KiB を超える note（各行の LF を含めて 32,770 バイト）は EXT-DOC-TOO-LARGE になる | `EXT-DOC-TOO-LARGE` | 02 §3 の4（境目から離れた値。境目は EXT-DOC-TOO-LARGE-007） |
| `EXT-DOC-TOO-LARGE-004` | フロントマターが 32 KiB を超えない note（各行の LF を含めて 32,766 バイト）は上限に当たらない（NOTE-SIZE は設定で外す） | `EXT-DOC-TOO-LARGE`、`NOTE-SIZE` | 02 §3 の4（境目から離れた値。境目は EXT-DOC-TOO-LARGE-008）、01 §8 |
| `EXT-DOC-TOO-LARGE-005` | 64 KiB を超える設定は EXT-DOC-TOO-LARGE で、すべての値に既定を使う | `EXT-DOC-TOO-LARGE`、`NOTE-SIZE` | 01 §8（64 KiB、既定の値を使う） |
| `EXT-DOC-TOO-LARGE-006` | ちょうど 64 KiB の設定は大きさの上限に当たらず、トップレベルがマッピングでないので EXT-YAML-INVALID になる | `EXT-DOC-TOO-LARGE`、`EXT-YAML-INVALID` | 01 §8（超えた場合だけ）、§5（トップレベル） |
| `EXT-DOC-TOO-LARGE-007` | フロントマター（区切りの2行の間の各行を末尾の LF を含めて数える）がちょうど 32,769 バイトの note は EXT-DOC-TOO-LARGE になる | `EXT-DOC-TOO-LARGE` | 02 §3 の4（数え方） |
| `EXT-DOC-TOO-LARGE-008` | フロントマターがちょうど 32,768 バイトの note は上限に当たらない（NOTE-SIZE は設定で外す） | `EXT-DOC-TOO-LARGE`、`NOTE-SIZE` | 02 §3 の4（超えた場合だけ、数え方）、01 §8 |
| `EXT-GIT-UNAVAILABLE-001` | report --stale を Git のリポジトリの外で実行すると EXT-GIT-UNAVAILABLE の error で、noteDays は既定の60になる | `EXT-GIT-UNAVAILABLE` | 02 §11 の2と3、結果のフィールドの表 |
| `EXT-GIT-UNAVAILABLE-002` | コミットのないリポジトリの report --stale は EXT-GIT-UNAVAILABLE で、--note-days の値と設定の診断を返す | `EXT-GIT-UNAVAILABLE`、`EXT-SCHEMA` | 02 §11 の2と3、結果のフィールドの表、01 §8 |
| `EXT-ID-DUPLICATE-001` | 同じ ID の note ファイルはすべて EXT-ID-DUPLICATE で、ほかの規則はそれぞれのファイルに行う（読めないファイルも数える） | `EXT-ID-DUPLICATE`、`NOTE-SECTIONS`、`EXT-YAML-INVALID` | 02 §2、01 §6.1（並び） |
| `EXT-ID-DUPLICATE-002` | NOTE-001 と NOTE-0001 は数字の並び全体が異なる別の ID で、重複にならない | `EXT-ID-DUPLICATE` | 02 §2（ID は数字の並び全体）、§1 |
| `EXT-MULTI-UNSUPPORTED-001` | ワークスペースの設定に multiWorkspace があれば、設定や note の誤りがあっても EXT-MULTI-UNSUPPORTED の1件だけで error になる | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4、§4.2 の最後 |
| `EXT-MULTI-UNSUPPORTED-002` | リポジトリのルートの設定だけが multiWorkspace を持てば、パスが null の EXT-MULTI-UNSUPPORTED になる | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4、§7 の表のパスの列 |
| `EXT-MULTI-UNSUPPORTED-003` | ワークスペースとリポジトリのルートの設定の両方が multiWorkspace を持てば、ワークスペースの設定のパスで1件返す | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4 |
| `EXT-MULTI-UNSUPPORTED-004` | .spec/bitz.yaml の先頭の BOM を除いて読むので、BOM の直後の multiWorkspace のキーを見つける | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4（BOM を1つ除いて読む） |
| `EXT-MULTI-UNSUPPORTED-005` | report --stale でも複合ワークスペースは EXT-MULTI-UNSUPPORTED の error で、noteDays は null になる | `EXT-MULTI-UNSUPPORTED` | 02 §11 の1、01 §2 の4 |
| `EXT-RELATED-MISSING-001` | related の参照先の note か Core の文書がなければ、note ごとに1件の EXT-RELATED-MISSING（warning）になる | `EXT-RELATED-MISSING` | 02 §8.3、01 §6.1（まとめ）、§6.2 |
| `EXT-RELATED-MISSING-002` | related の参照先が、読めない note ファイル、ADR、TASK、REQ、TECH として存在すれば、EXT-RELATED-MISSING にならない | `EXT-RELATED-MISSING`、`EXT-YAML-INVALID` | 02 §2（ファイル名で存在を数える）、§3、§8.3、01 §4.3 |
| `EXT-SCHEMA-001` | 未知のキーがある設定は EXT-SCHEMA で、すべての値に既定を使う（lines: 5 を使わない） | `EXT-SCHEMA`、`NOTE-SIZE` | 01 §8、config.schema.json |
| `EXT-SCHEMA-002` | schemaVersion が 1.1 の設定は EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-003` | 値が 0 の設定は EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-004` | 値が10桁の設定は EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-005` | schemaVersion のない設定は EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-006` | sizeGuidelines の中の未知のキーは EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-007` | 引用符のない 1.0 と 999999999 は文字列として読むのでスキーマに合い、lines: 30 を使い、chars は値ごとの既定を使う | `EXT-SCHEMA`、`NOTE-SIZE` | 01 §5（スカラーは文字列）、§8（値ごとの既定）、config.schema.json |
| `EXT-WORKSPACE-MISSING-001` | .spec/bitz.yaml がなければ EXT-WORKSPACE-MISSING の1件だけで error、終了コード3になる | `EXT-WORKSPACE-MISSING` | 01 §2 の3、§4.2 の最後、§6.1、§6.2 |
| `EXT-WORKSPACE-MISSING-002` | --workspace のパスがなければ、引数の誤りではなく EXT-WORKSPACE-MISSING になる | `EXT-WORKSPACE-MISSING` | 01 §2 の3、§3（--workspace のパスがないことは引数の誤りでない） |
| `EXT-WORKSPACE-MISSING-003` | report --stale でワークスペースがなければ、reference と noteDays が null の error、終了コード3になる | `EXT-WORKSPACE-MISSING` | 02 §11 の1、結果のフィールドの表 |
| `EXT-YAML-INVALID-001` | フロントマターがない、閉じない、空、トップレベルがマッピングでない note は EXT-YAML-INVALID で、ほかの規則を行わない | `EXT-YAML-INVALID` | 01 §5（フロントマターの範囲、トップレベル）、02 §3 の3 |
| `EXT-YAML-INVALID-002` | 構文の誤り、タグ、アンカーとエイリアス、重複したキー、マージキー、スカラーでないキーは EXT-YAML-INVALID で、ほかの規則を行わない | `EXT-YAML-INVALID`、`NOTE-FACT-EVIDENCE`、`LINK-BROKEN` | 01 §5（禁じる構文）、02 §3 の3 |
| `EXT-YAML-INVALID-003` | UTF-8 でない note、先頭に BOM のある note と設定は EXT-YAML-INVALID になる（設定は既定の値を使う） | `EXT-YAML-INVALID` | 01 §5（UTF-8、BOM）、§8、02 §3 の2 |
| `EXT-YAML-INVALID-004` | YAML として読めない設定は EXT-YAML-INVALID で、すべての値に既定を使う（601行の note は NOTE-SIZE） | `EXT-YAML-INVALID`、`NOTE-SIZE` | 01 §8（読めなければ EXT-YAML-INVALID、既定の値を使う）、02 §10.3 |
| `EXT-YAML-INVALID-005` | CRLF の note、null・2027・true などのスカラー（すべて文字列）、x- の入れ子、コメントは読める（陰性の例） | `EXT-YAML-INVALID`、`NOTE-SCHEMA`、`NOTE-QUESTION` | 01 §5（改行の正規化、スカラーはすべて文字列）、02 §4 |
| `EXT-YAML-INVALID-006` | 区切りはちょうど --- の行だけで、フロントマターの中の --- の行は2つ目のドキュメント、閉じの行が --- だけならフロントマターが閉じず、どちらも EXT-YAML-INVALID になる（本文の --- の行は影響しない） | `EXT-YAML-INVALID` | 01 §5（区切りの行、複数のドキュメント）、02 §3 の3 |
| `LINK-BROKEN-001` | 参照先のない相対リンクと画像は、行ごとに1件の LINK-BROKEN（行番号つき）になる（インラインのコードの外の [、%FF、途中のシンボリックリンク、閉じないバッククォート） | `LINK-BROKEN` | 02 §9.1、§6.1、01 §6.1（まとめ） |
| `LINK-BROKEN-002` | インラインのコードの中、スキーム・/・# で始まる参照先、空になる参照先、ワークスペースの外、符号化、ディレクトリ、末端のシンボリックリンク、入れ子の外側、フェンスの中は LINK-BROKEN にならない | `LINK-BROKEN` | 02 §9.1（手順1〜5、入れ子）、§6.1 |
| `LINK-BROKEN-003` | フェンスは同じ文字の同じ数以上で、後に空白とタブだけの行で閉じ、4つの空白の字下げはフェンスでない | `LINK-BROKEN` | 02 §6.1（fenceClosePattern）、§9.1 |
| `LINK-BROKEN-004` | 値を使えない（NOTE-SCHEMA の）note でも、読めた note なので LINK-BROKEN を判定する | `LINK-BROKEN`、`NOTE-SCHEMA` | 02 §9.1（読めた note）、§1、01 §6.1（並び） |
| `NOTE-ABANDONED-001` | status: abandoned で abandoned_reason がなければ NOTE-ABANDONED で、値を使える note として NOTE-SECTIONS も判定する | `NOTE-ABANDONED`、`NOTE-SECTIONS` | 02 §4、§4.1、§1 |
| `NOTE-ABANDONED-002` | abandoned_reason のある abandoned、abandoned_reason のある open は NOTE-ABANDONED にならない | `NOTE-ABANDONED` | 02 §4、note-frontmatter.schema.json の allOf |
| `NOTE-ARCHIVE-READY-001` | concluded で、蒸留先がすべて終わりの状態か、蒸留先がなく no_decision_reason があれば NOTE-ARCHIVE-READY（info）で、状態は passed のまま | `NOTE-ARCHIVE-READY` | 02 §8.2、01 §6.1（info は状態を変えない） |
| `NOTE-ARCHIVE-READY-002` | 蒸留先に proposed の ADR がある concluded、NOTE-CONCLUDED を返す concluded、open は NOTE-ARCHIVE-READY にならない | `NOTE-ARCHIVE-READY`、`NOTE-CONCLUDED` | 02 §8.2 |
| `NOTE-ARCHIVED-001` | archived の蒸留先に、accepted・rejected・superseded でない ADR があれば NOTE-ARCHIVED になる | `NOTE-ARCHIVED` | 02 §8.2、schemas の adrTerminalStatuses |
| `NOTE-ARCHIVED-002` | 蒸留先がすべて accepted・rejected・superseded の archived と、蒸留先がなく no_decision_reason のある archived は NOTE-ARCHIVED にならない | `NOTE-ARCHIVED` | 02 §8.2 |
| `NOTE-ATTACH-LIMIT-001` | 1 MiB を超える添付のファイルは、そのファイルのパスで NOTE-ATTACH-LIMIT になる | `NOTE-ATTACH-LIMIT` | 02 §7 |
| `NOTE-ATTACH-LIMIT-002` | ちょうど 1 MiB のファイル5つと1バイトのファイル（合計 5,242,881 バイト）は、添付のディレクトリのパスで NOTE-ATTACH-LIMIT になる | `NOTE-ATTACH-LIMIT` | 02 §7（合計 5 MiB、ファイルは超えた場合だけ） |
| `NOTE-ATTACH-LIMIT-003` | ちょうど 1 MiB のファイル5つ（合計ちょうど 5 MiB）は NOTE-ATTACH-LIMIT にならない | `NOTE-ATTACH-LIMIT` | 02 §7（超えた場合だけ） |
| `NOTE-ATTACH-ORPHAN-001` | 同じ ID の note ファイルのない添付のディレクトリは NOTE-ATTACH-ORPHAN で、中の UNUSED は行わず、TYPE は行う | `NOTE-ATTACH-ORPHAN`、`NOTE-ATTACH-UNUSED`、`NOTE-ATTACH-TYPE` | 02 §7 |
| `NOTE-ATTACH-ORPHAN-002` | slug のある note ファイル、読めない note ファイルがあれば添付のディレクトリは ORPHAN でなく、読めた note がなければ UNUSED も行わない | `NOTE-ATTACH-ORPHAN`、`NOTE-ATTACH-UNUSED`、`EXT-YAML-INVALID` | 02 §7、§2（ID はファイル名） |
| `NOTE-ATTACH-TYPE-001` | 許さない拡張子、大文字の拡張子、拡張子のないファイル、シンボリックリンクは NOTE-ATTACH-TYPE になる | `NOTE-ATTACH-TYPE` | 02 §7 |
| `NOTE-ATTACH-TYPE-002` | 8種の拡張子の添付と、入れ子のディレクトリの中の添付は NOTE-ATTACH-TYPE にならない | `NOTE-ATTACH-TYPE` | 02 §7、note-frontmatter.schema.json の attachments |
| `NOTE-ATTACH-UNUSED-001` | 本文に名前（.spec/notes/ からの相対パス）が現れない添付のファイルは、入れ子の中もフロントマターにだけある場合も NOTE-ATTACH-UNUSED になる | `NOTE-ATTACH-UNUSED` | 02 §7、§1（本文） |
| `NOTE-ATTACH-UNUSED-002` | コードブロックの中、./ を前に付けた部分文字列、同じ ID の別の note、値を使えない note の本文に現れる添付は NOTE-ATTACH-UNUSED にならない | `NOTE-ATTACH-UNUSED`、`EXT-ID-DUPLICATE`、`NOTE-SCHEMA` | 02 §7（読めた note の本文、コードブロックの中も探す） |
| `NOTE-CONCLUDED-001` | concluded と archived で、結論の節がない・空・H3・別の名前、または蒸留先も no_decision_reason もなければ NOTE-CONCLUDED になる（形の誤った x-derived-from は蒸留先にならない） | `NOTE-CONCLUDED`、`NOTE-SECTIONS`、`ADR-DERIVED-FROM-INVALID` | 02 §5.3（結論は NOTE-CONCLUDED）、§8.2、§10.1、§1（空行、蒸留先） |
| `NOTE-CONCLUDED-002` | 結論があり no_decision_reason か蒸留先のある concluded は NOTE-CONCLUDED にならない（結論の空行の後の1行でよい） | `NOTE-CONCLUDED`、`NOTE-ARCHIVE-READY` | 02 §8.2、§5.3 |
| `NOTE-FACT-EVIDENCE-001` | 根拠の種類と参照のない [FACT] の行は、行ごとに NOTE-FACT-EVIDENCE（行番号つき）になり、値を使えない note でも判定する | `NOTE-FACT-EVIDENCE`、`NOTE-SCHEMA` | 02 §6.2、§1（行番号）、§8 の表、01 §6.1 |
| `NOTE-FACT-EVIDENCE-002` | 実測・コード・出典の参照を持つ [FACT]（全角のコロン、括弧、リンク、字下げ）、[FACT] でないタグ、コードブロックの中は NOTE-FACT-EVIDENCE にならない | `NOTE-FACT-EVIDENCE` | 02 §6.1、§6.2、note-frontmatter.schema.json の factEvidence |
| `NOTE-FILE-UNKNOWN-001` | .spec/notes/ の直下の、note でも添付のディレクトリでもないエントリ（シンボリックリンクを含む）は NOTE-FILE-UNKNOWN で、note として数えない | `NOTE-FILE-UNKNOWN`、`NOTE-REF-MISSING` | 02 §2、§8.3 |
| `NOTE-FILE-UNKNOWN-002` | 日本語の slug、4桁の ID、slug の中の . は note ファイルの名前に合い、NOTE-001 は添付のディレクトリである | `NOTE-FILE-UNKNOWN` | 02 §2（noteFilePattern、attachmentDirPattern） |
| `NOTE-FOLLOWS-CYCLE-001` | follows の循環（自分自身への辺を含む）に入る note すべてに NOTE-FOLLOWS-CYCLE を返し、循環へ入るだけの note には返さない | `NOTE-FOLLOWS-CYCLE` | 02 §8.3 |
| `NOTE-FOLLOWS-CYCLE-002` | 循環のない follows の鎖と、値を使えない note の follows を通る循環は NOTE-FOLLOWS-CYCLE にならない | `NOTE-FOLLOWS-CYCLE` | 02 §8.3（値を使える note の follows を辺とする） |
| `NOTE-QUESTION-001` | question が201字、空白だけ、全角の空白だけ、改行を含む、空文字列なら NOTE-QUESTION で、値を使える note として NOTE-SECTIONS も判定する | `NOTE-QUESTION`、`NOTE-SECTIONS` | 02 §4、§4.1、§1（値を使える note）、01 §10（Python の re） |
| `NOTE-QUESTION-002` | question がちょうど200字、前後に空白のある文は NOTE-QUESTION にならない | `NOTE-QUESTION` | 02 §4（1〜200コードポイント） |
| `NOTE-REF-MISSING-001` | analyzes の Core の文書、follows の note、ADR の x-derived-from の note がなければ NOTE-REF-MISSING になる | `NOTE-REF-MISSING` | 02 §8.3、§10.1 |
| `NOTE-REF-MISSING-002` | 参照先が ADR・TASK・REQ・TECH、読めない note ファイル、大きすぎる note ファイルとして存在すれば NOTE-REF-MISSING にならない | `NOTE-REF-MISSING`、`EXT-YAML-INVALID`、`EXT-DOC-TOO-LARGE` | 02 §2、§3（止まった note も参照先として数える）、§8.3、§10.1 |
| `NOTE-SCHEMA-001` | フロントマターのスキーマの違反（必須の欠け、未知のキー、語彙、関係の型、question の欠け、abandoned_reason の空など）は NOTE-SCHEMA で、値を使う規則を行わない | `NOTE-SCHEMA`、`NOTE-QUESTION`、`NOTE-ABANDONED`、`NOTE-SECTIONS` | 02 §4、§4.1（x-diagnostic のないサブスキーマは NOTE-SCHEMA）、§1（値を使える note）、§8 の表 |
| `NOTE-SCHEMA-002` | H1 の不一致・欠け・2つ以上、id とファイル名の不一致は NOTE-SCHEMA で、値を使える note のまま NOTE-SECTIONS も判定する | `NOTE-SCHEMA`、`NOTE-SECTIONS` | 02 §5.1、§1（§5.1 は値を使えるかに影響しない）、§5.3 |
| `NOTE-SCHEMA-003` | H1 の前の空行（空白とタブだけの行を含む）、コードブロックの中の # の行、120字の title、任意のフィールド、x- の入れ子は NOTE-SCHEMA にならない | `NOTE-SCHEMA` | 02 §4、§5.1、§1（空行、コードブロックの外）、§6.1 |
| `NOTE-SECTIONS-001` | 必須の節の欠け、名前の不一致、水準の誤り、[OPTION] が1行だけ（コードブロックの中と別の節は数えない）、コードブロックの中の見出しは NOTE-SECTIONS になる | `NOTE-SECTIONS` | 02 §5.2、§5.3、§6.1、§6.2 |
| `NOTE-SECTIONS-002` | 条件を満たす同じ名前の節が1つあればよく、閉じの # の並び、3つの空白の字下げ、H3 の節、順序の違い、OPTION のない architecture の選択肢と評価は通る | `NOTE-SECTIONS` | 02 §5.2、§5.3（節の順序と入れ子は検査しない） |
| `NOTE-SIZE-001` | 20,001字か601行（最後の行が LF で終わらない場合を含む）の note は NOTE-SIZE で、値を使えない note も判定する | `NOTE-SIZE`、`NOTE-SCHEMA` | 02 §10.3（数え方）、§8 の表 |
| `NOTE-SIZE-002` | ちょうど20,000字、ちょうど600行（最後の行が LF で終わらない場合を含む）、LF に直して20,000字の CRLF の note は NOTE-SIZE にならない | `NOTE-SIZE` | 02 §10.3（超えた場合だけ、LF に正規化） |
| `NOTE-SIZE-003` | 設定の note.lines: 40 を使い、chars は値ごとの既定（20,000）を使う | `NOTE-SIZE` | 01 §8（値ごとの既定）、02 §10.3 |
| `NOTE-TRANSITION-001` | 基準版（HEAD）から許さない遷移（concluded→open、archived→concluded、abandoned→open、open→archived、名前を変えた concluded→open）は NOTE-TRANSITION になる | `NOTE-TRANSITION` | 02 §8.1（表、slug が異なってもよい）、01 §9、§8.2 |
| `NOTE-TRANSITION-002` | 許す遷移、基準版に2つある ID、基準版で読めない note、基準版で語彙にない status、基準版にない note、値を使えない今の note は NOTE-TRANSITION にならない | `NOTE-TRANSITION` | 02 §8.1、§8 の表（値を使う） |
| `NOTE-TRANSITION-003` | 日本語のファイル名の note と ADR も基準版から読む（git ls-tree -z） | `NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §9（-z）、02 §8.1、§10.2 |
| `NOTE-TRANSITION-004` | ワークスペースがリポジトリのルートの下にあっても、基準版の note と ADR を読み、パスはワークスペースのルートからの相対で返す | `NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §2（結果のパス）、§9（パスをリポジトリのルートからの相対に直す）、02 §8.1 |
| `NOTE-TRANSITION-005` | --base を指定しなければ HEAD が基準版なので、HEAD のコミットで open に戻した note は NOTE-TRANSITION にならない | `NOTE-TRANSITION` | 01 §9（既定は HEAD）、03 §6 |
| `PASS-001` | 妥当な note が2つあり、基準版のコミットの後に変更がなければ、診断なしで passed になる | — | 01 §6.1、§6.2、02 §5.3、§9.2 |
| `PASS-002` | 全種類の note、添付、根拠のある [FACT]、蒸留先の ADR、TASK、妥当な設定がそろった作業ツリーは、診断なしで passed になる | — | 01 §6.1、§8、02 §4〜§10 |
| `PASS-003` | Git のリポジトリの外でも、妥当な note は診断なしで passed になる | — | 01 §9（Git の外の基準版は空） |
| `REPORT-STALE-001` | HEAD のコミットの日時から60日以上変更のない、値を使える open の note を、日数・ID・パスの順に返し、59日のもの、ほかの状態、値を使えない note、未コミットの note を除く | — | 02 §11 の3〜8、結果のフィールドの表 |
| `REPORT-STALE-002` | --note-days 30 は設定の noteDays: 90 より優先し、日数の降順（60日の NOTE-002、30日の NOTE-001）に並べる | — | 02 §11 の2、6、7 |
| `REPORT-STALE-003` | 設定の stale.noteDays: 61 を閾値とし、61日の note を含め、60日の note を除く | — | 02 §11 の2、6、01 §8 |
| `REPORT-STALE-004` | 設定がスキーマに合わなければ EXT-SCHEMA を diagnostics に入れ、状態は passed のまま既定の60日を使う | `EXT-SCHEMA` | 02 §11 の2、8 |
| `REPORT-STALE-005` | 最後の変更の日時が HEAD のコミットの日時より後の note は、日数が負になり一覧に入らない | — | 02 §11 の6 |
| `REPORT-STALE-006` | --note-days の上限の9桁（999999999）は引数の誤りでない | — | 01 §3（--note-days の字句）、02 §11 |
| `SORT-001` | 診断は path（コードポイントの順）、line（null を先、数の昇順）、code の順に並び、同じ path・line・code は1件にまとめる | `EXT-SCHEMA`、`NOTE-REF-MISSING`、`DOC-ORPHAN`、`NOTE-SCHEMA`、`NOTE-SECTIONS`、`NOTE-FACT-EVIDENCE`、`LINK-BROKEN`、`NOTE-ATTACH-UNUSED`、`NOTE-FILE-UNKNOWN` | 01 §6.1、02 §1（行番号） |
| `SORT-002` | path が null の診断（EXT-BASE-UNAVAILABLE、EXT-CORE-CHECK-FAILED）はほかの診断より先に、code の順で並ぶ | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED`、`EXT-SCHEMA`、`NOTE-SECTIONS` | 01 §6.1、§9 |
| `TASK-SIZE-001` | 81行か3,001字の TASK（入れ子のディレクトリを含む）は TASK-SIZE になる | `TASK-SIZE` | 02 §10.3 |
| `TASK-SIZE-002` | ちょうど80行、ちょうど3,000字の TASK は TASK-SIZE にならない | `TASK-SIZE` | 02 §10.3（超えた場合だけ） |
| `TASK-SIZE-003` | 設定の task.lines: 12 を使い、13行の TASK は TASK-SIZE、12行の TASK はならない | `TASK-SIZE` | 01 §8、02 §10.3 |
| `TEXT-001` | --format を省けば text の形で、failed なら終了コード1になる | — | 01 §3（既定は text）、§6.2 |
| `TEXT-002` | report --stale も --format を省けば text の形で、終了コード0になる | — | 01 §3、02 §11 の8 |
| `VERSION-001` | --version は版を標準出力へ書き、終了コード0になる | — | 01 §3（--version） |
| `WORKSPACE-001` | --workspace の相対パスのワークスペースを検査し、パスはそのワークスペースのルートからの相対で返す | `NOTE-SECTIONS` | 01 §2 の1と2、結果のパス |
| `WORKSPACE-002` | ワークスペースの下のディレクトリから起動しても、親の方向へ .spec/bitz.yaml を探し、パスはワークスペースのルートからの相対で返す | `NOTE-SECTIONS` | 01 §2 の1と2 |

規範の節は、`01` が `01_共通契約.md`、`02` が `02_note.md`、`03` が `03_fixtureの形式.md` を指す。
