# Coreの出力文言のレビュー記録

Coreの出力文言（診断の`summary`と`suggestedAction`、引数不正のときの標準エラー出力の`<reason>`）を
[表記規則](../../docs/表記規則.md) §3.5に合わせて変えたときの、適合fixtureの期待値の変更の記録である。
変える手順は表記規則 §8の8と[ADR-062](../../docs/02.設計書/10_決定記録/ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md)、
[適合fixture仕様](../../docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md) §1.1に従う。

## 2026-10-12: 出力文の見直し PR-2（英語の一般語の書換え）

### 追加の理由

- 出力文の計画の PR-2。Coreの出力文言には、英語の一般語（strong relation、Frontmatter、file、command、testなど）と、
  表記規則 §3.5に反する書き方（識別子のバッククォート、型名、差し込む値の前に置く語の欠落）が残っていた。
- 表記規則 §3.5がCoreの出力文言の書き方を定め、ADR-062が、§3.5に反する文言を固定している適合fixtureの期待値を
  §3.5に合わせて訂正することをADR-051の期待値の訂正として扱うと決めた。
- 診断の`summary`は規範文が文字列を1つに定めないが、適合fixtureは完全一致で比べる（適合fixture仕様 §1.1）。

### 管理者の承認

- 2026-10-12、人間の管理者（ユーザー）が、下の対応表を**このまま承認した**（ADR-062 Decision 2）。
- 追加の決定: 行#147（`VERIFY-TARGETS-EMPTY`の単一ワークスペースの文言）は、複合ワークスペース全体の文言「検証対象がありません」にそろえる。
  「実行可能ファイル」を使う（診断レジストリ`VERIFY-EXECUTABLE-UNAVAILABLE`の書き方）。
- **変更後の文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて管理者が承認した値である。**
  期待値の根拠はこの承認済みの対応表であり、Coreの出力ではない（ADR-051、ADR-062）。

### 承認済みの対応表

「変更前」はコミット`a5d4229e`のCoreの出力文言、「変更後」は承認した値である。`{…}`は実行時に差し込む値を示す。
「固定しているfixture」は変更前の文言を期待値で固定していたfixtureの件数と代表のIDである。
行#の番号は承認時の対応表の番号である。

| # | 種類 | 診断コード（stderrは操作） | 場所（ファイル:行） | 変更前 | 変更後 | 根拠（§3.5 の項、§4 の行、用語集の語） | 固定しているfixture（件数と代表のID） |
|---:|---|---|---|---|---|---|---|
| 1 | summary | CTX-COVERAGE-TASK-001<br>（CTX-COVERAGE-TASK-MUST／-SHOULD） | messages.py:270（context.py:837） | `implement対象の{modality} {stmt_id}を実装するTASKがありません` | `目的implementの対象規範文{modality} {stmt_id}を実装するTASKがありません` | §3.5の2・3: implementは識別子（前に「目的」）、MUSTは括弧なし。対象規範文（用語集 §6.2） | 4件（SINGLE-054、SINGLE-135、SINGLE-140ほか）；生成器・監査2 |
| 2 | summary | CTX-CYCLE-001<br>（RELATION-CYCLE） | messages.py:179（relations.py:293、multirelate.py:296） | `{relation}に禁止循環があります` | `関係型{relation}に禁止された循環があります` | §3.5の1・2: 禁止された循環（用語集 §6.1）、関係型の前に「関係型」 | 2件（SINGLE-022-01、SINGLE-022-02）；生成器・監査1 |
| 3 | summary | CTX-LIMIT-001<br>（CTX-CLOSURE-LIMIT） | messages.py:265（context.py:748） | `完全Context閉包が文書数上限を超過しました` | `コンテキストの完全な閉包が文書数上限を超過しました` | 指示書の注記: 「完全Context閉包」は用語集で使わない語。用語集 §6.2の閉包、診断レジストリ「コンテキストの完全な閉包」 | 1件（SINGLE-048-01）；生成器・監査1 |
| 4 | summary | CTX-LIMIT-001<br>（CTX-CLOSURE-LIMIT） | messages.py:266（context.py:748） | `完全Context閉包がbyte上限を超過しました` | `コンテキストの完全な閉包がバイト数上限を超過しました` | 同上。byte=バイト（§4.1）、「バイト数の上限」は診断レジストリの書き方 | 1件（SINGLE-048-02）；生成器・監査1 |
| 5 | summary | CTX-PROJECTION-001<br>（CTX-PROJECTION-OUTSIDE） | messages.py:278（context.py:1050） | `expand対象{expand_id}は完全解決集合にありません` | `展開指定の対象{expand_id}は完全解決した集合にありません` | §3.5の1: expand=展開指定（用語集 §7）。「完全解決した集合」は用語集の展開指定・診断レジストリの書き方 | 1件（SINGLE-047）；生成器・監査1 |
| 6 | summary | CTX-PROJECTION-LIMIT-001<br>（CTX-PROJECTION-LIMIT） | messages.py:282（context.py:1076） | `detail {detail}の提示量が1 MiBのhard limitを超過します` | `詳細度{detail}の提示量が1 MiBの絶対上限を超過します` | §3.5の1: detail=詳細度（用語集 §7）、hard limit=絶対上限（§4.2） | 1件（SINGLE-049）；生成器・監査1 |
| 7 | summary | CTX-RELATION-TYPE-001<br>（RELATION-TYPE） | messages.py:175（relations.py:216、multirelate.py:267。targetexpand.py:729の呼出しにも及ぶ） | `{source_kind}から{target_kind}への{relation}は許可されません` | `{source_kind}から{target_kind}への関係型{relation}は許可されません` | §3.5の2・6: relationの値（requiresなど）は識別子。前に「関係型」（用語集 §6.1） | 6件（MULTI-027-01、MULTI-027-02、SINGLE-021ほか）；生成器・監査4；うちADRへのrequires（PR-3の対象）: MULTI-027-01、MULTI-027-02、SINGLE-147、SINGLE-148、SINGLE-149 |
| 8 | summary | CTX-STALE-001<br>（CTX-DIGEST-STALE） | messages.py:285（context.py:1095） | `期待Digestが現在のContext Digestと一致しません` | `期待したハッシュ値が現在のコンテキストのハッシュ値と一致しません` | §3.5の1: Context Digest=コンテキストのハッシュ値（略: ハッシュ値。用語集 §7） | 1件（SINGLE-046）；生成器・監査1 |
| 9 | summary | EAI-CORE-SEM-001<br>（EAI-SEM-OPERAND-MISSING（-DRAFT）） | messages.py:153 | `operandが不足しています` | `オペランドが不足しています` | §4.1: operand=オペランド | 0件 |
| 10 | summary | EAI-CORE-SYNTAX-001<br>（EAI-SYNTAX-TAG-ORDER（-DRAFT）） | messages.py:149 | `tagの順序が不正です` | `タグの順序が不正です` | §4.1: tag=タグ | 4件（SINGLE-007、SINGLE-008、SINGLE-101-02ほか）；生成器・監査2 |
| 11 | summary | EAI-CORE-SYNTAX-002<br>（EAI-SYNTAX-TAG-REQUIRED（-DRAFT）） | messages.py:150 | `必須tagが不足しています` | `必須のタグが不足しています` | §4.1: tag=タグ（「必須の節」と同じ形） | 0件 |
| 12 | summary | EAI-CORE-SYNTAX-004<br>（EAI-SYNTAX-TAG-UNCLOSED（-DRAFT）） | messages.py:142 | `tagが閉じられていません` | `タグが閉じられていません` | §4.1: tag=タグ | 3件（SINGLE-012-01、SINGLE-102、SINGLE-103-02）；生成器・監査2 |
| 13 | summary | EAI-CORE-SYNTAX-004<br>（EAI-SYNTAX-TAG-UNCLOSED（-DRAFT）） | messages.py:143 | `未知のescapeです` | `未知のエスケープです` | §4.1: escape=エスケープ | 1件（SINGLE-097-02）；生成器・監査1 |
| 14 | summary | EAI-CORE-SYNTAX-004<br>（EAI-SYNTAX-TAG-UNCLOSED（-DRAFT）） | messages.py:144 | `extension値のquoteが閉じられていません` | `拡張タグの値の引用符が閉じられていません` | 指示書の注記: quote=引用符、extension=拡張タグ（EARS-AIの文脈。用語集 §5） | 1件（SINGLE-098-02）；生成器・監査1 |
| 15 | summary | EAI-CORE-SYNTAX-004<br>（EAI-SYNTAX-TAG-UNCLOSED（-DRAFT）） | messages.py:145 | `tagが不正です` | `タグが不正です` | §4.1: tag=タグ | 0件 |
| 16 | summary | EAI-CORE-SYNTAX-005<br>（EAI-SYNTAX-CODE-UNCLOSED（-DRAFT）） | messages.py:141 | `code spanが閉じられていません` | `コードスパンが閉じられていません` | §4.2: code span=コードスパン | 3件（SINGLE-012-02、SINGLE-096-02、SINGLE-103-01）；生成器・監査2 |
| 17 | summary | EAI-EXT-UNKNOWN-001<br>（EAI-EXTENSION-UNKNOWN） | messages.py:155 | `未知namespaceのextensionを保持します` | `未知の名前空間の拡張タグを保持します` | §4.2: namespace=名前空間。extension=拡張タグ（用語集 §5。EARS-AIの文脈） | 3件（SINGLE-013、SINGLE-098-01、SINGLE-123）；生成器・監査3 |
| 18 | summary | SPEC-CONFIG-SCHEMA-001 | config.py:448 | `設定YAMLはmapで記述してください` | `設定YAMLはマッピングで記述してください` | §3.5の4: map=マッピング | 0件 |
| 19 | summary | SPEC-CONFIG-SCHEMA-001 | multiws.py:223（到達しにくい防御の分岐） | `member設定が不正です` | `メンバーの設定が不正です` | §4.1: member=メンバー | 0件 |
| 20 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | config.py:122、174 | `{key}はmapまたはargv配列で指定してください` | `設定キー{key}はマッピングまたは引数列で指定してください` | §3.5の4: map=マッピング。argv配列=引数列（§4.2: argv=引数列）。§3.5の2・6: 設定キーの前に「設定キー」を置く | 0件 |
| 21 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | config.py:122、200、214、256、261 | `{key}はstringで指定してください` | `設定キー{key}は文字列で指定してください` | §3.5の4: string=文字列。§3.5の2・6: 設定キーの前に「設定キー」を置く | 3件（SINGLE-004-01、SINGLE-092、SINGLE-150）；生成器・監査4、単体試験1 |
| 22 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | config.py:122、266、281、290、303、311 | `{key}はmapで指定してください` | `設定キー{key}はマッピングで指定してください` | §3.5の4: map=マッピング。§3.5の2・6: 設定キーの前に「設定キー」を置く | 0件 |
| 23 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | config.py:122、271 | `{key}は1〜100のintegerで指定してください` | `設定キー{key}は1〜100の整数で指定してください` | §3.5の4: integer=整数。§3.5の2・6: 設定キーの前に「設定キー」を置く | 0件 |
| 24 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | config.py:122、275 | `{key}は4096〜1048576のintegerで指定してください` | `設定キー{key}は4096〜1048576の整数で指定してください` | §3.5の4: integer=整数。§3.5の2・6: 設定キーの前に「設定キー」を置く | 1件（SINGLE-151）；生成器・監査1 |
| 25 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | config.py:122、286 | `{key}は1〜3600のintegerで指定してください` | `設定キー{key}は1〜3600の整数で指定してください` | §3.5の4: integer=整数。§3.5の2・6: 設定キーの前に「設定キー」を置く | 0件 |
| 26 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | config.py:122、306 | `{key}はbooleanで指定してください` | `設定キー{key}は真偽値で指定してください` | §3.5の4: boolean=真偽値（§4.2）。§3.5の2・6: 設定キーの前に「設定キー」を置く | 0件 |
| 27 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | config.py:122、294、315 | `{key}は[a-z][a-z0-9-]{0,31}で指定してください` | `設定キー{key}は[a-z][a-z0-9-]{0,31}で指定してください` | §3.5の6: {key}の前に「設定キー」を置く（形式の正規表現は変えない） | 0件 |
| 28 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | messages.py:290（config.py:179） | `argv templateは256要素以下で指定してください` | `引数列テンプレートは256要素以下で指定してください` | 指示書の注記: argv templateは定義語「引数列テンプレート」（用語集 §8） | 1件（SINGLE-126-04）；生成器・監査1 |
| 29 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | messages.py:291（config.py:185） | `argvの要素はstringで指定してください` | `argvの要素は文字列で指定してください` | §3.5の4: string=文字列。単独のargvは識別子（ユーザーの決定） | 1件（SINGLE-126-01）；生成器・監査1 |
| 30 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-FIELD-TYPE） | messages.py:292（config.py:189） | `argv[0]は空stringにできません` | `argv[0]は空文字列にできません` | §3.5の4: string=文字列（§4.2） | 1件（SINGLE-126-02）；生成器・監査1 |
| 31 | summary | SPEC-CONFIG-SCHEMA-001<br>（CONFIG-SCHEMA-MAJOR） | config.py:473 | `未対応のSchema majorです` | `未対応のスキーマのメジャーバージョンです` | §4.1: Schema=スキーマ、major version=メジャーバージョン | 1件（SINGLE-003）；単体試験1 |
| 32 | summary | SPEC-CONFIG-SCHEMA-001／SPEC-FM-SCHEMA-001<br>（CONFIG-YAML-FORBIDDEN／FM-YAML-FORBIDDEN） | yamlsafe.py:78、111、124、134。{label}は設定YAML（yamlsafe.py:189。変更なし）またはFrontmatter→フロントマター（messages.py:40の定数を変える） | `{label}のanchorは禁止です` | `{label}のアンカーは禁止です` | §4.1: anchor=アンカー | 2件（SINGLE-087-02、SINGLE-091）；生成器・監査2 |
| 33 | summary | SPEC-CONFIG-SCHEMA-001／SPEC-FM-SCHEMA-001<br>（CONFIG-YAML-FORBIDDEN／FM-YAML-FORBIDDEN） | yamlsafe.py:80、113、126。{label}は設定YAML（yamlsafe.py:189。変更なし）またはFrontmatter→フロントマター（messages.py:40の定数を変える） | `{label}のcustom tagは禁止です` | `{label}のカスタムタグは禁止です` | §4.1: custom tag=カスタムタグ | 1件（SINGLE-087-01）；生成器・監査1 |
| 34 | summary | SPEC-CONFIG-SCHEMA-001／SPEC-FM-SCHEMA-001<br>（CONFIG-YAML-FORBIDDEN／FM-YAML-FORBIDDEN） | yamlsafe.py:106。{label}は設定YAML（yamlsafe.py:189。変更なし）またはFrontmatter→フロントマター（messages.py:40の定数を変える） | `{label}のaliasは禁止です` | `{label}のエイリアスは禁止です` | §4.1: alias=エイリアス | 1件（SINGLE-087-03）；生成器・監査1 |
| 35 | summary | SPEC-CONFIG-SCHEMA-001／SPEC-FM-SCHEMA-001<br>（CONFIG-YAML-FORBIDDEN／FM-YAML-FORBIDDEN） | yamlsafe.py:132。{label}は設定YAML（yamlsafe.py:189。変更なし）またはFrontmatter→フロントマター（messages.py:40の定数を変える） | `{label}の複雑keyは禁止です` | `{label}の複雑なキーは禁止です` | §4.1: key=キー。「複雑なキー」は診断レジストリの書き方 | 0件 |
| 36 | summary | SPEC-CONFIG-SCHEMA-001／SPEC-FM-SCHEMA-001<br>（CONFIG-YAML-FORBIDDEN／FM-YAML-FORBIDDEN） | yamlsafe.py:138。{label}は設定YAML（yamlsafe.py:189。変更なし）またはFrontmatter→フロントマター（messages.py:40の定数を変える） | `{label}のmapping keyは文字列だけを許可します` | `{label}のマッピングのキーは文字列だけを許可します` | §4.1: mapping=マッピング、key=キー | 0件 |
| 37 | summary | SPEC-CONFIG-SCHEMA-001／SPEC-FM-SCHEMA-001<br>（CONFIG-YAML-FORBIDDEN／FM-YAML-FORBIDDEN） | yamlsafe.py:141。{label}は設定YAML（yamlsafe.py:189。変更なし）またはFrontmatter→フロントマター（messages.py:40の定数を変える） | `{label}のmerge keyは禁止です` | `{label}のマージキーは禁止です` | §4.1: merge key=マージキー | 1件（SINGLE-087-04）；生成器・監査1 |
| 38 | summary | SPEC-CONFIG-SCHEMA-001／SPEC-FM-SCHEMA-001<br>（CONFIG-YAML-FORBIDDEN／FM-YAML-FORBIDDEN） | yamlsafe.py:146。{label}は設定YAML（yamlsafe.py:189。変更なし）またはFrontmatter→フロントマター（messages.py:40の定数を変える） | `{label}の重複mapping keyは禁止です` | `{label}の重複したマッピングのキーは禁止です` | §4.1: mapping=マッピング、key=キー。「重複したマッピングのキー」は診断レジストリの書き方 | 1件（SINGLE-087-05）；生成器・監査1 |
| 39 | summary | SPEC-CONFIG-SCHEMA-001／SPEC-FM-SCHEMA-001<br>（CONFIG-YAML-FORBIDDEN／FM-YAML-FORBIDDEN） | yamlsafe.py:173。{label}は設定YAML（yamlsafe.py:189。変更なし）またはFrontmatter→フロントマター（messages.py:40の定数を変える） | `{label}の複数documentは禁止です` | `{label}の複数のYAML文書は禁止です` | 「複数のYAML文書」は診断レジストリの書き方（document=YAML文書） | 0件 |
| 40 | summary | SPEC-CONFIG-UNKNOWN-001<br>（CONFIG-KEY-PROFILES） | config.py:240 | `profilesはCore 1.0では使用しません` | `設定キーprofilesはCore 1.0では使用しません` | §3.5の2・6: 設定キーは識別子。前に「設定キー」を置く | 1件（SINGLE-005-02） |
| 41 | summary | SPEC-CONFIG-UNKNOWN-001<br>（CONFIG-KEY-UNKNOWN） | config.py:250 | `未知の設定keyです` | `未知の設定キーです` | §4.1: key=キー | 2件（SINGLE-005-01、SINGLE-153）；生成器・監査1 |
| 42 | summary | SPEC-DOCTOR-COMMAND-001<br>（DOCTOR-COMMAND-CWD） | doctor.py:371 | `command cwdを解決できません` | `コマンドの作業ディレクトリを解決できません` | §4.1・§4.2: command=コマンド、cwd=作業ディレクトリ | 1件（SINGLE-006-02） |
| 43 | summary | SPEC-DOCTOR-COMMAND-001<br>（DOCTOR-COMMAND-FILE） | doctor.py:388 | `command実行fileを解決できません` | `コマンドの実行可能ファイルを解決できません` | §4.1: command=コマンド、file=ファイル。指示書の注記（実行可能ファイル） | 2件（MULTI-026-02、SINGLE-006-01）；生成器・監査1 |
| 44 | summary | SPEC-DOCTOR-CORE-001<br>（DOCTOR-RUNTIME-VERSION） | doctor.py:182、293 | `実行環境のCPython versionが下限未満です` | `実行環境のCPythonのバージョンが下限未満です` | §4.1: version=バージョン。CPythonは§3.3 | 0件 |
| 45 | summary | SPEC-EARS-VERSION-001／SPEC-DOCTOR-EARS-001<br>（EARS-SCHEMA-MAJOR／DOCTOR-EARS-VERSION） | config.py:505 | `未対応のEARS-AI majorです` | `未対応のEARS-AIのメジャーバージョンです` | §4.1: major version=メジャーバージョン。EARS-AIは§3.3 | 1件（SINGLE-095）；生成器・監査1 |
| 46 | summary | SPEC-FILE-NAME-001<br>（DOC-FILE-NAME-ID） | messages.py:111（document.py:407） | `file名IDとFrontmatter IDが一致しません` | `ファイル名のIDとフロントマターのIDが一致しません` | §3.5の1: file=ファイル、Frontmatter=フロントマター。「ファイル名のIDとフロントマターのID」は診断レジストリの書き方 | 2件（MULTI-011、SINGLE-014）；生成器・監査2 |
| 47 | summary | SPEC-FM-REQUIRED-001<br>（FM-FIELD-REQUIRED） | messages.py:55（frontmatter.py:143） | `Frontmatterの必須field {key}がありません` | `フロントマターの必須フィールド{key}がありません` | §3.5の1・2: Frontmatter=フロントマター、field=フィールド（前に置く語） | 1件（SINGLE-117-01）；生成器・監査1 |
| 48 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:205、217、227、293、332（id、title、status、tests[i].path、verify） | `Frontmatter {key}はstringが必要です` | `フロントマターのフィールド{key}は文字列が必要です` | §3.5の1・2・4: Frontmatter=フロントマター、フィールドの前に「フィールド」、string=文字列 | 1件（SINGLE-088）；生成器・監査1、単体試験1 |
| 49 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:172（implements、changes） | `Frontmatter {key}はstringの配列が必要です` | `フロントマターのフィールド{key}は文字列の配列が必要です` | §3.5の1・2・4: string=文字列 | 1件（SINGLE-120-04）；生成器・監査1、単体試験1 |
| 50 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:239（relations） | `Frontmatter {key}はmapが必要です` | `フロントマターのフィールド{key}はマッピングが必要です` | §3.5の4: map=マッピング | 0件 |
| 51 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:247、299（relations.<関係型>、tests[i].covers） | `Frontmatter {key}はID文字列の配列が必要です` | `フロントマターのフィールド{key}はID文字列の配列が必要です` | §3.5の1・2: Frontmatter=フロントマター、フィールドの前に「フィールド」（型の部分は適合済み） | 0件 |
| 52 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:270（tests） | `Frontmatter {key}はobjectの配列が必要です` | `フロントマターのフィールド{key}はオブジェクトの配列が必要です` | §3.5の4: object=オブジェクト | 0件 |
| 53 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:279（tests[i]） | `Frontmatter {key}はobjectが必要です` | `フロントマターのフィールド{key}はオブジェクトが必要です` | §3.5の4: object=オブジェクト | 0件 |
| 54 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:288（tests[i]） | `Frontmatter {key}はpath・coversを持つobjectが必要です` | `フロントマターのフィールド{key}はフィールドpathとcoversを持つオブジェクトが必要です` | §3.5の2・4: pathとcoversは識別子（前に「フィールド」）、object=オブジェクト | 0件 |
| 55 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:318、336（tests[i].command、verify） | `Frontmatter {key}はcommand名が必要です` | `フロントマターのフィールド{key}はコマンド名が必要です` | §4.1: command=コマンド | 0件；単体試験1 |
| 56 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:352（refs） | `Frontmatter {key}はscalarの配列が必要です` | `フロントマターのフィールド{key}はスカラーの配列が必要です` | §4.1: scalar=スカラー | 0件 |
| 57 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | frontmatter.py:188 | `Frontmatterはmapで記述してください` | `フロントマターはマッピングで記述してください` | §3.5の1・4: Frontmatter=フロントマター、map=マッピング | 0件 |
| 58 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:59（frontmatter.py:203ほか） | `Frontmatter {key}にnullは指定できません` | `フロントマターのフィールド{key}にnullは指定できません` | §3.5の1・2: nullは識別子（英字）。{key}の前に「フィールド」 | 1件（SINGLE-117-02）；生成器・監査1 |
| 59 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:63（frontmatter.py:207ほか） | `Frontmatter {key}は空文字列にできません` | `フロントマターのフィールド{key}は空文字列にできません` | §3.5の1・2・6 | 0件 |
| 60 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:66（frontmatter.py:219） | `Frontmatter titleは改行を含まない1〜120文字で指定してください` | `フロントマターのフィールドtitleは改行を含まない1〜120文字で指定してください` | §3.5の1・2: titleは識別子（前に「フィールド」） | 4件（SINGLE-116-02、SINGLE-116-03、SINGLE-116-04ほか）；生成器・監査1 |
| 61 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:70（frontmatter.py:209） | `Frontmatter idの形式が不正です` | `フロントマターのフィールドidの形式が不正です` | §3.5の1・2 | 0件 |
| 62 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:74（frontmatter.py:231） | `Frontmatter statusの値が不正です` | `フロントマターのフィールドstatusの値が不正です` | §3.5の1・2 | 0件 |
| 63 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:86（frontmatter.py:364） | `Frontmatter {key}はscalar・scalar配列・文字列keyのmapだけを使用できます` | `フロントマターのフィールド{key}はスカラー・スカラーの配列・文字列のキーを持つマッピングだけを使用できます` | §3.5の1・2・4: scalar=スカラー、key=キー、map=マッピング | 0件 |
| 64 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:90（frontmatter.py:243） | `relationsに未知のkey {key}があります` | `フィールドrelationsに未知のキー{key}があります` | §3.5の2・6: relationsは識別子（前に「フィールド」）、key=キー | 1件（SINGLE-119-01）；生成器・監査1 |
| 65 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:94（frontmatter.py:254） | `relations.{key}に重複した値があります` | `フィールドrelations.{key}に重複した値があります` | §3.5の2 | 1件（SINGLE-118-01）；生成器・監査1 |
| 66 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:98（frontmatter.py:178、311、356） | `{key}に重複した値があります` | `フィールド{key}に重複した値があります` | §3.5の2・6: {key}の前に「フィールド」 | 0件；生成器・監査1 |
| 67 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:101（frontmatter.py:324） | `testsに重複した要素があります` | `フィールドtestsに重複した要素があります` | §3.5の2 | 1件（SINGLE-118-02）；生成器・監査1 |
| 68 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:102（frontmatter.py:307） | `tests[].coversは1件以上指定してください` | `フィールドtests[].coversは1件以上指定してください` | §3.5の2 | 1件（SINGLE-117-03）；生成器・監査1 |
| 69 | summary | SPEC-FM-SCHEMA-001<br>（FM-FIELD-TYPE） | messages.py:106（frontmatter.py:284） | `testsの要素に未知のkey {key}があります` | `フィールドtestsの要素に未知のキー{key}があります` | §3.5の2・6、§4.1: key=キー | 1件（SINGLE-119-02）；生成器・監査1 |
| 70 | summary | SPEC-FM-SCHEMA-001<br>（FM-YAML-SYNTAX） | messages.py:41、45（document.py:358、377） | `Frontmatter YAMLの構文が不正です` | `フロントマターのYAMLの構文が不正です` | §3.5の1: Frontmatter=フロントマター。YAMLは§3.3 | 1件（SINGLE-086）；生成器・監査1 |
| 71 | summary | SPEC-FM-UNAVAILABLE-001<br>（FM-FIELD-UNAVAILABLE） | messages.py:78（frontmatter.py:153） | `{kind_label}では{key}を使用できません` | `{kind_label}ではフィールド{key}を使用できません` | §3.5の2・6: {key}の前に「フィールド」。{kind_label}はREQ／TECH／ADR／TASK（§3.3） | 2件（SINGLE-084、SINGLE-120-03）；生成器・監査2、単体試験1 |
| 72 | summary | SPEC-FM-UNKNOWN-001<br>（FM-FIELD-UNKNOWN） | messages.py:82（frontmatter.py:163） | `未知のFrontmatter fieldを無視します` | `未知のフロントマターのフィールドを無視します` | §3.5の1: Frontmatter=フロントマター、field=フィールド | 2件（SINGLE-085、SINGLE-119-03）；生成器・監査2 |
| 73 | summary | SPEC-GIT-DEGRADED-001<br>（CHECK-GIT-DEGRADED） | messages.py:231（check.py:769） | `Git不在のため全体checkへ縮退します。承認済みREQ保護、状態遷移、管理済みSPEC削除の差分検査は実施できません` | `Git不在のため全体検査へ縮退します。承認済み要求の保護、状態遷移、管理済みの仕様文書の削除の差分検査は実施できません` | §3.5の1: 全体検査・承認済み要求の保護・状態遷移（用語集 §8、§4）、SPEC=仕様文書 | 1件（SINGLE-037）；生成器・監査1 |
| 74 | summary | SPEC-INPUT-BOM-001<br>（INPUT-BOM-CONFIG） | config.py:359 | `設定file先頭のBOMを除いて解析を続行します` | `設定ファイル先頭のBOMを除いて解析を続行します` | §4.1: file=ファイル | 1件（SINGLE-081）；生成器・監査1 |
| 75 | summary | SPEC-INPUT-BOM-001<br>（INPUT-BOM-SPEC） | messages.py:30（document.py:346） | `SPEC file先頭のBOMを除いて解析を続行します` | `仕様文書のファイル先頭のBOMを除いて解析を続行します` | §3.5の1: SPEC=仕様文書、file=ファイル。BOMは§3.3 | 1件（SINGLE-082）；生成器・監査1 |
| 76 | summary | SPEC-INPUT-LIMIT-001<br>（INPUT-LIMIT-ARRAY-COUNT） | messages.py:27（frontmatter.py:175、251、272、304、354） | `1文書の関係・path配列の項目数が1,000上限を超過しました` | `1文書の関係・パスの配列の項目数が1,000上限を超過しました` | §4.1: path=パス。「パスの配列」は診断レジストリの書き方 | 1件（SINGLE-080-03）；生成器・監査1 |
| 77 | summary | SPEC-INPUT-LIMIT-001<br>（INPUT-LIMIT-CONFIG） | config.py:339 | `設定fileが64 KiB上限を超過しました` | `設定ファイルが64 KiB上限を超過しました` | §4.1: file=ファイル | 3件（SINGLE-078、MULTI-049-01〜02）；生成器・監査2 |
| 78 | summary | SPEC-INPUT-LIMIT-001<br>（INPUT-LIMIT-FRONTMATTER） | messages.py:18（document.py:364） | `Frontmatterが32 KiB上限を超過しました` | `フロントマターが32 KiB上限を超過しました` | §3.5の1: Frontmatter=フロントマター（用語集 §4） | 1件（SINGLE-079-02）；生成器・監査1 |
| 79 | summary | SPEC-INPUT-LIMIT-001<br>（INPUT-LIMIT-SPEC） | messages.py:17（document.py:341） | `SPEC Markdownが1 MiB上限を超過しました` | `仕様文書のMarkdownが1 MiB上限を超過しました` | §3.5の1: SPEC=仕様文書。Markdown・MiBは§3.3 | 1件（SINGLE-079-01）；生成器・監査1 |
| 80 | summary | SPEC-INPUT-LIMIT-001<br>（INPUT-LIMIT-SPEC-COUNT） | messages.py:23（document.py:534） | `SPEC fileが{limit}件上限を超過しました` | `仕様文書のファイルが{limit}件上限を超過しました` | §3.5の1: SPEC=仕様文書、file=ファイル。{limit}は3桁区切りの数（10,000） | 0件；単体試験1 |
| 81 | summary | SPEC-INPUT-READ-001<br>（INPUT-IO-CONFIG） | config.py:532 | `設定fileを読み取れません` | `設定ファイルを読み取れません` | §4.1: file=ファイル | 0件 |
| 82 | summary | SPEC-INPUT-READ-001<br>（INPUT-IO-SPEC） | messages.py:16（document.py:326） | `SPEC fileを読み取れません` | `仕様文書のファイルを読み取れません` | §3.5の1: SPEC=仕様文書、file=ファイル | 0件 |
| 83 | summary | SPEC-INPUT-READ-001<br>（INPUT-UTF8-CONFIG） | config.py:400 | `設定fileをUTF-8として復号できません` | `設定ファイルをUTF-8として復号できません` | §4.1: file=ファイル | 0件 |
| 84 | summary | SPEC-INPUT-READ-001<br>（INPUT-UTF8-SPEC） | messages.py:15（document.py:351） | `SPEC fileをUTF-8として復号できません` | `仕様文書のファイルをUTF-8として復号できません` | §3.5の1: SPEC=仕様文書（用語集 §4）、file=ファイル（§4.1） | 1件（SINGLE-019）；生成器・監査1 |
| 85 | summary | SPEC-MULTI-CONFIG-001<br>（MULTI-CONFIG） | messages.py:338（multiws.py:154） | `multiWorkspaceはmapで指定してください` | `設定キーmultiWorkspaceはマッピングで指定してください` | §3.5の2・4: 設定キーの前に「設定キー」、map=マッピング | 0件 |
| 86 | summary | SPEC-MULTI-CONFIG-001<br>（MULTI-CONFIG） | messages.py:339（multiws.py:173） | `multiWorkspace.membersは1件以上指定してください` | `設定キーmultiWorkspace.membersは1件以上指定してください` | §3.5の2 | 0件 |
| 87 | summary | SPEC-MULTI-CONFIG-001<br>（MULTI-CONFIG） | messages.py:340（multiws.py:168） | `multiWorkspace.membersは配列で指定してください` | `設定キーmultiWorkspace.membersは配列で指定してください` | §3.5の2 | 0件 |
| 88 | summary | SPEC-MULTI-CONFIG-001<br>（MULTI-CONFIG） | messages.py:341（multiws.py:185） | `multiWorkspace.membersの要素はmapで指定してください` | `設定キーmultiWorkspace.membersの要素はマッピングで指定してください` | §3.5の2・4 | 0件 |
| 89 | summary | SPEC-MULTI-CONFIG-001<br>（MULTI-CONFIG） | messages.py:342（multiws.py:161） | `multiWorkspace.maxMembersは1〜100のintegerで指定してください` | `設定キーmultiWorkspace.maxMembersは1〜100の整数で指定してください` | §3.5の2・4: integer=整数 | 0件 |
| 90 | summary | SPEC-MULTI-DEPENDENCY-001<br>（MULTI-DEPENDENCY） | messages.py:369（verify.py:505） | `依存するworkspaceの非成功によりContextを構成できません` | `依存するワークスペースの非成功によりコンテキストを構成できません` | §4.1: workspace=ワークスペース。Context=コンテキスト（用語集 §7） | 1件（MULTI-012）；生成器・監査1 |
| 91 | summary | SPEC-MULTI-DEPENDENCY-001<br>（MULTI-DEPENDENCY-DOCTOR） | doctor.py:220 | `{name}検査に必要な設定の出力を取得できません` | `検査項目{name}に必要な設定の出力を取得できません` | §3.5の6: {name}（schema・ears・command・impact）の前に「検査項目」（用語集 §8） | 0件 |
| 92 | summary | SPEC-MULTI-GIT-001<br>（MULTI-GIT） | messages.py:359（multiws.py:755） | `Git repositoryの境界を確定できません` | `Gitのリポジトリの境界を確定できません` | §4.1: repository=リポジトリ | 1件（MULTI-019）；生成器・監査1 |
| 93 | summary | SPEC-MULTI-ID-001<br>（MULTI-ID） | messages.py:348（multiws.py:263） | `workspace idの形式が不正です` | `ワークスペースIDの形式が不正です` | §4.1: workspace=ワークスペース。IDは§3.3 | 0件 |
| 94 | summary | SPEC-MULTI-ID-001<br>（MULTI-ID） | messages.py:349（multiws.py:268、382） | `workspace idが複合workspace内で重複しています` | `ワークスペースIDが複合ワークスペース内で重複しています` | §4.1: workspace=ワークスペース（複合ワークスペースは用語集 §3） | 0件 |
| 95 | summary | SPEC-MULTI-LIMIT-001<br>（MULTI-LIMIT） | messages.py:372-384（multiws.py:552、verify.py:1179、1195）。dimension=memberCount | `member数が上限{limit}を超過しました` | `メンバー数が上限{limit}を超過しました` | §4.1: member=メンバー | 0件 |
| 96 | summary | SPEC-MULTI-LIMIT-001<br>（MULTI-LIMIT） | messages.py:372-384（multiws.py:552、verify.py:1179、1195）。dimension=specFileCount | `SPEC file数が上限{limit}を超過しました` | `仕様文書のファイル数が上限{limit}を超過しました` | §3.5の1: SPEC=仕様文書、file=ファイル | 0件 |
| 97 | summary | SPEC-MULTI-LIMIT-001<br>（MULTI-LIMIT） | messages.py:372-384（multiws.py:552、verify.py:1179、1195）。dimension=inputBytes | `入力byte数が上限{limit}を超過しました` | `入力バイト数が上限{limit}を超過しました` | §4.1: byte=バイト | 0件 |
| 98 | summary | SPEC-MULTI-LIMIT-001<br>（MULTI-LIMIT） | messages.py:372-384（multiws.py:552、verify.py:1179、1195）。dimension=relationEdgeCount | `relation edge数が上限{limit}を超過しました` | `関係のエッジ数が上限{limit}を超過しました` | §4.1: edge=エッジ。relation=関係（用語集 §6.1） | 0件 |
| 99 | summary | SPEC-MULTI-LIMIT-001<br>（MULTI-LIMIT） | messages.py:372-384（multiws.py:552、verify.py:1179、1195）。dimension=traceEntryCount | `trace項目数が上限{limit}を超過しました` | `トレースのエントリ数が上限{limit}を超過しました` | §4.1: entry=エントリ。trace=トレース（用語集 §6.3） | 0件 |
| 100 | summary | SPEC-MULTI-LIMIT-001<br>（MULTI-LIMIT） | messages.py:372-384（multiws.py:552、verify.py:1179、1195）。dimension=commandDefinitionCount | `command定義数が上限{limit}を超過しました` | `コマンド定義数が上限{limit}を超過しました` | §4.1: command=コマンド | 0件 |
| 101 | summary | SPEC-MULTI-LIMIT-001<br>（MULTI-LIMIT） | messages.py:372-384（multiws.py:552、verify.py:1179、1195）。dimension=verifyBindingCount | `verify binding数が上限{limit}を超過しました` | `テスト割当て数が上限{limit}を超過しました` | §3.5の1: binding=テスト割当て（用語集 §8） | 0件 |
| 102 | summary | SPEC-MULTI-MEMBER-001<br>（MULTI-MEMBER） | messages.py:344（multiws.py:206） | `memberの.spec/bitz.yamlがありません` | `メンバーの.spec/bitz.yamlがありません` | §4.1: member=メンバー | 0件 |
| 103 | summary | SPEC-MULTI-MEMBER-001<br>（MULTI-MEMBER） | messages.py:345（multiws.py:229） | `memberの設定workspace.idがcatalogのidと一致しません` | `メンバーの設定キーworkspace.idがカタログのIDと一致しません` | §4.1: member=メンバー、catalog=カタログ。§3.5の2: 設定キーの前に「設定キー」。「カタログのID」は診断レジストリの書き方 | 0件 |
| 104 | summary | SPEC-MULTI-MEMBER-001<br>（MULTI-MEMBER） | messages.py:346（multiws.py:234） | `memberはmultiWorkspaceを宣言できません` | `メンバーは設定キーmultiWorkspaceを宣言できません` | §4.1: member=メンバー。§3.5の2 | 0件 |
| 105 | summary | SPEC-MULTI-OWNERSHIP-001<br>（MULTI-OWNERSHIP） | messages.py:394（multirelate.py:399、423） | `{path}の解決先が{workspace_id}の所有範囲外です` | `パス{path}がワークスペース{workspace_id}の所有領域の外です`（2026-11-15に「解決先」を除いた。末尾の節） | §3.5の6: 値の前に「パス」「ワークスペース」。用語集 §12: メンバーが所有するパスの範囲=所有領域 | 1件（MULTI-008）；生成器・監査1 |
| 106 | summary | SPEC-MULTI-OWNERSHIP-001<br>（MULTI-OWNERSHIP） | messages.py:398（check.py:142） | `{path}の基準版のsymlinkが{workspace_id}の所有範囲外を指します` | `パス{path}の基準版のシンボリックリンクがワークスペース{workspace_id}の所有領域の外を指します` | §4.1: symlink=シンボリックリンク。§3.5の6、用語集 §12（所有領域） | 2026-11-15 廃止（ADR-071。Coreはシンボリックリンクを辿らず、差分のパスに所有の診断を出さない）。MULTI-010の期待は`passed`／0（診断なし）に訂正した |
| 107 | summary | SPEC-MULTI-OWNERSHIP-001<br>（MULTI-OWNERSHIP） | messages.py:402（check.py:148） | `{path}の現在版のsymlinkが{workspace_id}の所有範囲外を指します` | `パス{path}の現在版のシンボリックリンクがワークスペース{workspace_id}の所有領域の外を指します` | 同上 | 2026-11-15 廃止（ADR-071。106と同じ）。0件 |
| 108 | summary | SPEC-MULTI-PATH-001<br>（MULTI-PATH） | messages.py:351（multiws.py:276） | `member pathの形式が不正です` | `メンバーのパスの形式が不正です` | §4.1: member=メンバー、path=パス | 0件 |
| 109 | summary | SPEC-MULTI-PATH-001<br>（MULTI-PATH） | messages.py:352（multiws.py:390） | `member pathが重複しています` | `メンバーのパスが重複しています` | 同上 | 0件 |
| 110 | summary | SPEC-MULTI-PATH-001<br>（MULTI-PATH） | messages.py:353（multiws.py:398） | `member pathが別のmemberの配下にあります` | `メンバーのパスが別のメンバーの配下にあります` | 同上 | 1件（MULTI-007-01）；生成器・監査1 |
| 111 | summary | SPEC-MULTI-PATH-001<br>（MULTI-PATH） | messages.py:354（multiws.py:319） | `member pathの経路にsymlinkが含まれています` | `メンバーのパスの経路にシンボリックリンクが含まれています` | §4.1: symlink=シンボリックリンク | 0件 |
| 112 | summary | SPEC-MULTI-PATH-001<br>（MULTI-PATH） | messages.py:355（multiws.py:305） | `member pathがGit submoduleです` | `メンバーのパスがGitのサブモジュールです` | §4.1: submodule=サブモジュール | 1件（MULTI-007-02）；生成器・監査1 |
| 113 | summary | SPEC-MULTI-PATH-001<br>（MULTI-PATH） | messages.py:356（multiws.py:311） | `member pathが別のworktreeです` | `メンバーのパスが別のワークツリーです` | §4.1: worktree=ワークツリー | 1件（MULTI-007-03）；生成器・監査1 |
| 114 | summary | SPEC-MULTI-PATH-001<br>（MULTI-PATH） | messages.py:357（multiws.py:324） | `member pathが別のGit repositoryです` | `メンバーのパスが別のGitのリポジトリです` | §4.1: repository=リポジトリ | 0件 |
| 115 | summary | SPEC-MULTI-REF-001<br>（MULTI-REF-UNQUALIFIED） | messages.py:390（multirelate.py:233） | `非修飾の参照先が別workspaceにだけ存在します` | `非修飾の参照先が別のワークスペースにだけ存在します` | §4.1: workspace=ワークスペース | 1件（MULTI-003）；生成器・監査1 |
| 116 | summary | SPEC-MULTI-REF-001<br>（MULTI-REF-WORKSPACE） | messages.py:391（multirelate.py:240） | `修飾workspaceがcatalogに存在しません` | `修飾したワークスペースがカタログに存在しません` | §4.1: workspace=ワークスペース、catalog=カタログ。「修飾したワークスペース」は診断レジストリの書き方 | 0件 |
| 117 | summary | SPEC-MULTI-UNREGISTERED-001<br>（MULTI-UNREGISTERED） | messages.py:364（multiws.py:460） | `Gitが認識する設定fileがcatalogに登録されていません` | `Gitが認識する設定ファイルがカタログに登録されていません` | §4.1: file=ファイル、catalog=カタログ | 2件（MULTI-006、MULTI-030-02）；生成器・監査2 |
| 118 | summary | SPEC-MULTI-VERSION-001<br>（MULTI-VERSION） | messages.py:361（multiws.py:215） | `memberのschemaVersionが未対応majorです` | `メンバーの設定キーschemaVersionのメジャーバージョンが未対応です` | §4.1: member=メンバー、major version=メジャーバージョン。§3.5の2 | 0件 |
| 119 | summary | SPEC-MULTI-VERSION-001<br>（MULTI-VERSION） | messages.py:362（multiws.py:217） | `memberのearsAiが未対応majorです` | `メンバーの設定キーearsAiのメジャーバージョンが未対応です` | 同上 | 0件 |
| 120 | summary | SPEC-PATH-INVALID-001<br>（TRACE-PATH-APPROVED） | messages.py:185（relations.py:377、multirelate.py:407） | `実装pathが存在しません` | `実装パスが存在しません` | §4.1: path=パス | 1件（SINGLE-024）；生成器・監査1 |
| 121 | summary | SPEC-PATH-INVALID-001<br>（TRACE-PATH-APPROVED） | messages.py:187（relations.py:394、multirelate.py:430） | `testのpathが存在しません` | `テストのパスが存在しません` | §4.1: test=テスト、path=パス | 0件 |
| 122 | summary | SPEC-PATH-INVALID-001<br>（TRACE-PATH-DRAFT） | messages.py:186（relations.py:377、multirelate.py:407） | `draftの実装pathは未作成です` | `状態draftの実装パスは未作成です` | §3.5の2: draftは識別子（前に「状態」）、path=パス | 1件（SINGLE-025）；生成器・監査1 |
| 123 | summary | SPEC-PATH-INVALID-001<br>（TRACE-PATH-DRAFT） | messages.py:188（relations.py:394、multirelate.py:430） | `draftのtest pathは未作成です` | `状態draftのテストのパスは未作成です` | §3.5の2: draftは識別子（前に「状態」）、test=テスト、path=パス | 0件 |
| 124 | summary | SPEC-RELATION-ADVISORY-MISSING-001<br>（RELATION-TARGET-MISSING-RELATED） | messages.py:183（relations.py:189、multirelate.py:249） | `relatedの参照先が存在しません` | `関係型relatedの参照先が存在しません` | §3.5の2: relatedは識別子（前に「関係型」） | 1件（SINGLE-090）；生成器・監査1 |
| 125 | summary | SPEC-RELATION-LEGACY-001<br>（RELATION-LEGACY-REFS） | messages.py:182（relations.py:230、multirelate.py:274） | `旧refs fieldは使用できません` | `旧フィールドrefsは使用できません` | §3.5の1・2: field=フィールド、refsは識別子 | 1件（SINGLE-023）；生成器・監査1 |
| 126 | summary | SPEC-RELATION-MISSING-001<br>（RELATION-TARGET-MISSING-STRONG） | messages.py:165、168（relations.py:202、multirelate.py:257） | `strong relationの参照先が存在しません` | `強い関係の参照先が存在しません` | §3.5の1: strong relation=強い関係（用語集 §6.1） | 11件（MULTI-004-01、MULTI-004-02、MULTI-029-03ほか）；生成器・監査6 |
| 127 | summary | SPEC-RELATION-MISSING-001<br>（RELATION-TARGET-MISSING-STRONG） | messages.py:170（制御文字を含む参照元のパスのとき） | `参照元{source_path}のstrong relation参照先が存在しません` | `参照元{source_path}の強い関係の参照先が存在しません` | §3.5の1: strong relation=強い関係。助詞「の」を補い、通常の文と同じ文型にする（§3.5の7） | 1件（SINGLE-076）；生成器・監査1 |
| 128 | summary | SPEC-REPORT-WRITE-001<br>（REPORT-WRITE） | messages.py:239（reportio.py:58） | `report保存先へ排他的に作成できません` | `レポートの保存先へ排他的に作成できません` | §4.1: report=レポート | 2件（SINGLE-072、SINGLE-125-06）；生成器・監査1 |
| 129 | summary | SPEC-REQ-STATEMENT-001<br>（DOC-REQ-STATEMENT-EMPTY） | messages.py:120（document.py:488） | `approved REQに妥当な規範文がありません` | `状態approvedのREQに妥当な規範文がありません` | §3.5の2: approvedは識別子（前に「状態」） | 1件（SINGLE-016）；生成器・監査1 |
| 130 | summary | SPEC-SAFETY-APPROVED-001<br>（CHECK-APPROVED-MEANING） | messages.py:220（basecompare.py:219） | `approved REQの意味変更時にstatusが戻されていません` | `状態approvedのREQの意味変更時に文書の状態が戻されていません` | §3.5の2: approvedは識別子（前に「状態」）。status=文書の状態（用語集 §4） | 3件（MULTI-030-01、SINGLE-031、SINGLE-158）；生成器・監査2 |
| 131 | summary | SPEC-STATE-TRANSITION-001<br>（CHECK-DOCUMENT-DELETED） | messages.py:211（basecompare.py:127） | `管理済みSPECが削除されています` | `管理済みの仕様文書が削除されています` | §3.5の1: SPEC=仕様文書。「管理済みの仕様文書」は診断レジストリの書き方 | 5件（MULTI-018-01、MULTI-018-02、MULTI-030-01ほか）；生成器・監査3、単体試験1 |
| 132 | summary | SPEC-STATE-TRANSITION-001<br>（CHECK-STATE-TRANSITION） | messages.py:214（basecompare.py:144） | `{from_status} {kind}を{to_status}へ戻すことはできません` | `状態{from_status}の{kind}を状態{to_status}へ戻すことはできません` | §3.5の2・6: 状態の値（approvedなど）は識別子。前に「状態」 | 1件（SINGLE-027）；生成器・監査1、単体試験1 |
| 133 | summary | SPEC-STYLE-H1-001<br>（DOC-STYLE-H1） | messages.py:124（document.py:295） | `H1がFrontmatterと一致しません` | `H1がフロントマターと一致しません` | §3.5の1: Frontmatter=フロントマター | 1件（SINGLE-017-01）；生成器・監査1 |
| 134 | summary | SPEC-STYLE-PLACEMENT-001<br>（DOC-STYLE-PLACEMENT） | messages.py:136（document.py:479） | `{kind_label}に規範行を配置できません` | `{kind_label}に規範文を配置できません` | §3.5の1: 用語集の「規範文」（「規範行」は使わない語） | 1件（SINGLE-017-03）；生成器・監査1 |
| 135 | summary | SPEC-STYLE-SECTION-001<br>（DOC-STYLE-SECTION） | messages.py:128（document.py:306） | `REQ必須section {name}がありません` | `REQの必須の節{name}がありません` | §4.2: section=節（「必須の節」）。{name}の前に「節」 | 1件（SINGLE-017-02）；生成器・監査1 |
| 136 | summary | SPEC-STYLE-SECTION-001<br>（DOC-STYLE-SECTION） | messages.py:132（document.py:315） | `REQ必須section {name}が空です` | `REQの必須の節{name}が空です` | §4.2: section=節 | 0件 |
| 137 | summary | SPEC-TASK-BOUNDARY-001<br>（CHECK-TASK-BOUNDARY） | messages.py:195（check.py:212） | `{path}は{task_id}の許可変更path外です` | `パス{path}は{task_id}の変更許可パスの外です` | §3.5の1・6: changes=変更許可パス（用語集 §4）、path=パス。値の前に「パス」（§3.5の6の例文と同じ形） | 3件（MULTI-009、SINGLE-034、SINGLE-120-02）；生成器・監査3 |
| 138 | summary | SPEC-TASK-BOUNDARY-002<br>（CHECK-TASK-NO-GIT） | messages.py:199（check.py:181） | `Git不在のため{task_id}の変更境界を検査できません` | `Git不在のため{task_id}のTASK境界を検査できません` | §3.5の1: 「TASK境界」は用語集 §8の語（「変更境界」は用語集にない） | 1件（SINGLE-038）；生成器・監査1 |
| 139 | summary | SPEC-TEST-COVERAGE-001<br>（TRACE-COVERAGE-INVALID） | messages.py:190（relations.py:488、multirelate.py:503） | `coversが存在しない規範文を参照しています` | `フィールドcoversが存在しない規範文を参照しています` | §3.5の2: coversは識別子（前に「フィールド」） | 1件（SINGLE-026）；生成器・監査1 |
| 140 | summary | SPEC-VERIFY-BLOCKED-001<br>（VERIFY-ARGV-EXPANDED-LIMIT） | messages.py:303（verify.py:702、707） | `{tests}展開後のargvがbyte上限1 MiBを超えます` | `{tests}展開後のargvがバイト数上限1 MiBを超えます` | §4.1: byte=バイト。「バイト数の上限」は診断レジストリの書き方。単独のargvは識別子（ユーザーの決定） | 1件（SINGLE-126-08）；生成器・監査1 |
| 141 | summary | SPEC-VERIFY-BLOCKED-001<br>（VERIFY-BINDING-MISSING） | messages.py:313（verify.py:587） | `command名{name}が設定に定義されていません` | `コマンド名{name}が設定に定義されていません` | §4.1: command=コマンド | 1件（SINGLE-061）；生成器・監査1 |
| 142 | summary | SPEC-VERIFY-BLOCKED-001<br>（VERIFY-CONFIG-UNTRACKED） | messages.py:304（verify.py:673） | `設定fileがGit管理下で未追跡です` | `設定ファイルがGit管理下で未追跡です` | §4.1: file=ファイル | 0件 |
| 143 | summary | SPEC-VERIFY-BLOCKED-001<br>（VERIFY-CWD-UNAVAILABLE） | messages.py:329（verify.py:676） | `command cwdが利用できません` | `コマンドの作業ディレクトリが利用できません` | §4.1・§4.2: command=コマンド、cwd=作業ディレクトリ | 0件 |
| 144 | summary | SPEC-VERIFY-BLOCKED-001<br>（VERIFY-EXECUTABLE-UNAVAILABLE） | messages.py:302（verify.py:714） | `command実行fileをPATHから解決できません` | `コマンドの実行可能ファイルを環境変数PATHから解決できません` | §4.1: command=コマンド、file=ファイル。指示書の注記: 「実行file」は診断レジストリ（VERIFY-EXECUTABLE-UNAVAILABLE）の「実行可能ファイル」にそろえる。§3.5の2: PATHは識別子（前に「環境変数」。§4.1に「環境変数は`PATH`」） | 1件（SINGLE-126-09）；生成器・監査1 |
| 145 | summary | SPEC-VERIFY-BLOCKED-001<br>（VERIFY-EXECUTABLE-UNAVAILABLE） | messages.py:321（verify.py:716） | `command実行fileを解決できません` | `コマンドの実行可能ファイルを解決できません` | 同上 | 0件；生成器・監査1 |
| 146 | summary | SPEC-VERIFY-BLOCKED-001<br>（VERIFY-TEST-OUTSIDE-CWD） | messages.py:305（verify.py:688） | `test pathが実効cwd配下にありません` | `テストのパスが実効の作業ディレクトリの配下にありません` | §4.1・§4.2: test=テスト、path=パス、cwd=作業ディレクトリ。「実効の作業ディレクトリ」は診断レジストリの書き方 | 0件 |
| 147 | summary | SPEC-VERIFY-BLOCKED-002<br>（VERIFY-TARGETS-EMPTY） | messages.py:299（verify.py:974） | `verify対象が0件です` | `検証対象がありません` | §3.5の1: verify対象=検証対象（用語集 §8）。同じ条件ID VERIFY-TARGETS-EMPTYの複合ワークスペース全体の文言（messages.py:367）にそろえる（§3.5の7。注意点の1） | 1件（SINGLE-062）；生成器・監査1 |
| 148 | summary | SPEC-VERIFY-COMMAND-001<br>（VERIFY-SIGNAL） | messages.py:301（verify.py:747） | `commandがsignalで終了しました` | `コマンドがシグナルで終了しました` | §4.1: command=コマンド、signal=シグナル | 1件（SINGLE-058）；生成器・監査1 |
| 149 | summary | SPEC-VERIFY-COMMAND-001<br>（VERIFY-SPAWN-ERROR） | messages.py:300（verify.py:744） | `commandの実行形式をOSが拒否しprocessを生成できません` | `コマンドの実行形式をOSが拒否しプロセスを生成できません` | §4.1: command=コマンド、process=プロセス。OSは§3.3 | 1件（SINGLE-057）；生成器・監査1 |
| 150 | summary | SPEC-VERIFY-TIMEOUT-001<br>（VERIFY-TIMEOUT） | messages.py:309（verify.py:750） | `commandが実効timeout {seconds}秒で終了しませんでした` | `コマンドが実効タイムアウト{seconds}秒で終了しませんでした` | §4.1: command=コマンド、timeout=タイムアウト。実効タイムアウト（用語集 §8）。和文と数字の間に空白を入れない（§7の1） | 3件（SINGLE-059、SINGLE-126-12、SINGLE-126-13）；生成器・監査2 |
| 151 | summary | SPEC-WORKSPACE-UNKNOWN-001<br>（WORKSPACE-ENTRY-UNKNOWN） | messages.py:35（document.py:547、558） | `.spec/内の未知fileをSPECとして読みません` | `.spec/内の未知のファイルを仕様文書として読みません` | §3.5の1: file=ファイル、SPEC=仕様文書。「未知file」は助詞の補い | 1件（SINGLE-083）；生成器・監査1 |
| 152 | stderr | (no-operation) | cliargs.py:296 | `operationを指定してください` | `操作を指定してください` | §3.5の1: operation=操作（用語集 §2「公開操作」、§3.4「操作名」） | 0件（理由の文字列は固定されない） |
| 153 | stderr | (no-operation) | cliargs.py:299 | `未知のoperationです: {op}` | `未知の操作です: {op}` | 同上 | 0件（理由の文字列は固定されない） |
| 154 | stderr | check, context | check.py:723、context.py:428 | `複数の起点が異なるworkspaceに属しています` | `複数の起点が異なるワークスペースに属しています` | §4.1: workspace=ワークスペース | 0件（理由の文字列は固定されない） |
| 155 | stderr | check, context | check.py:726、context.py:431 | `起点のworkspaceと--workspaceが一致しません: {target_ws_id}` | `起点のワークスペースと--workspaceが一致しません: {target_ws_id}` | §4.1: workspace=ワークスペース | 0件（理由の文字列は固定されない） |
| 156 | stderr | check, context, doctor, verify | cliargs.py:56 | `未知のoption形式です: {name}` | `未知のオプション形式です: {name}` | §4.1: option=オプション | 0件（理由の文字列は固定されない） |
| 157 | stderr | check, context, doctor, verify | cliargs.py:85 | `未知のoptionです: {name}` | `未知のオプションです: {name}` | §4.1: option=オプション | 0件（理由の文字列は固定されない） |
| 158 | stderr | check, context, doctor, verify | check.py:755、context.py:460、doctor.py:275、verify.py:844 | `指定したworkspaceが見つかりません: {requested_workspace}` | `指定したワークスペースが見つかりません: {requested_workspace}` | §4.1: workspace=ワークスペース | 0件（理由の文字列は固定されない） |
| 159 | stderr | check, doctor, verify | check.py:631、doctor.py:191、verify.py:1057 | `複合workspaceのroot設定を発見できません` | `複合ワークスペースのルートワークスペースの設定を発見できません` | §4.1: workspace=ワークスペース。root=ルートワークスペース（用語集 §3、§12） | 0件（理由の文字列は固定されない） |
| 160 | stderr | check, verify | cliargs.py:216、242 | `targetの構文が不正です: {t}` | `明示対象の構文が不正です: {t}` | §3.5の1: target=明示対象（用語集 §8。check・verifyの位置引数） | 0件（理由の文字列は固定されない） |
| 161 | stderr | context | cliargs.py:277 | `ADR起点にpurpose={purpose}は指定できません: {t}` | `ADR起点に目的{purpose}は指定できません: {t}` | §3.5の1・2: purpose=目的（用語集 §7）、値implementの前に「目的」 | 0件（理由の文字列は固定されない） |
| 162 | stderr | verify | verify.py:818 | `複数の対象が異なるworkspaceに属しています` | `複数の対象が異なるワークスペースに属しています` | §4.1: workspace=ワークスペース | 0件（理由の文字列は固定されない） |
| 163 | stderr | verify | verify.py:821 | `対象のworkspaceと--workspaceが一致しません: {target_ws_id}` | `対象のワークスペースと--workspaceが一致しません: {target_ws_id}` | §4.1: workspace=ワークスペース | 0件（理由の文字列は固定されない） |

### PR-3 に回した文言

この表では変えない。変更前の文言と場所だけを挙げる。これらの文言にも英語の一般語が残っている（`purpose`、`cancelled`、`verify`、`test`）ので、PR-3 で意味の食い違いを直すときに、§3.5 に合わせて書く必要がある。

| # | 診断コード（条件ID） | 場所 | 変更前の文言 | 固定しているfixture |
|---:|---|---|---|---|
| P1 | CTX-TASK-DEPENDENCY-001（CTX-TASK-DEPENDENCY） | messages.py:245（targetexpand.py:498） | `先行{prereq_task_id}が完了していません` | 3件（SINGLE-051、SINGLE-137、SINGLE-144） |
| P2 | CTX-STATE-001（CTX-STATE-INAPPLICABLE） | messages.py:249（targetexpand.py:410、417、437） | `{doc_id}は現在のpurposeに適用できません` | 3件（SINGLE-146、SINGLE-148、SINGLE-159） |
| P3 | CTX-STATE-001（CTX-STATE-INAPPLICABLE） | messages.py:332（targetexpand.py:417） | `起点{doc_id}はcancelledでありverifyに適用できません` | 1件（SINGLE-067） |
| P4 | CTX-COVERAGE-TEST-001（CTX-COVERAGE-TEST-*） | messages.py:273（context.py:847、857、868、878） | `{modality} {stmt_id}がtestされていません` | 3件（SINGLE-134、SINGLE-142、SINGLE-145） |
| P5 | CTX-COVERAGE-TEST-001（CTX-COVERAGE-TEST-*） | messages.py:316（verify.py:537、543） | `対象{modality} {stmt_id}にtest対応がありません` | 2件（SINGLE-060、SINGLE-064） |
| P6 | CTX-RELATION-TYPE-001（RELATION-TYPE。承認されていない ADR への `requires`） | targetexpand.py:729（messages.py:175 の `relation_type_mismatch` を呼ぶ） | `{source_kind}から{target_kind}への{relation}は許可されません`（出力例: `TASKからADRへのrequiresは許可されません`） | 該当fixture: MULTI-027-01、MULTI-027-02、SINGLE-147、SINGLE-148、SINGLE-149 |
| P7 | CTX-TASK-DEPENDENCY-001 の `suggestedAction` | （現在のCoreにない） | なし。先行TASKが `cancelled` の場合の `suggestedAction` と文言は PR-3 で加える | — |
| P8 | `doctor` の診断の `suggestedAction` の追加（C29） | doctor.py（現在は `SPEC-DOCTOR-WORKSPACE-001` の1件だけが `suggestedAction` を持つ。適合済み） | 追加は PR-3 に回した。既存の1件の文言は §3.5 に合うので変えない。**PR-4 で扱った**（下の PR-4 の節） | — |

P1〜P7 は、下の「2026-10-12: 出力文の見直し PR-3（意味の食い違いの修正）」の節で直した。P8 は、その下の「2026-10-12: 出力文の見直し PR-4（doctorの修復手順）」の節で扱った。

補足: P6 は、行 #7 の関数 `relation_type_mismatch` を共通に使うため、#7 の文型の変更（「関係型{relation}」）が ADR の場合の出力にも及ぶ。PR-3 がこの診断の文言を差し替えるまでは、#7 の変更後の文型で出る。PR-3 の対象のfixture（P1〜P5）は 12 件ある。

### 変更したfixture

- 期待値を変えたfixtureは140件（SINGLE 112、MULTI 28）。承認時の対応表の予測133件に、`MULTI-021-01`〜`MULTI-021-03`、`MULTI-021-05`〜`MULTI-021-08`の7件を加えた。
  この7件は、複合ワークスペースのリソースの上限の超過（`SPEC-MULTI-LIMIT-001`）の診断を、結果のハッシュ値（`resultDigest`）で固定している。
  診断の`summary`が次元の名前を含む（行#95〜#101）ので、`resultDigest`を、生成器`multi_limit_fixtures.py`の`blocked_result`から再計算した。
  fixtureの`description`（`LABELS`）は、Coreの出力ではないので変えていない。
- 期待値の更新は、承認済みの対応表の文言に合わせて、生成器のリテラルとfixtureの期待値（`expected/*`、`manifest.json`の`description`）を同じ置換で直した。
  Coreを実行して期待値を作っていない。`generate`を持つ8つの生成器は、書換え後に再生成して、期待値がバイト一致することを確かめた。

### 固定しない範囲

- 標準エラー出力の`<reason>`の文字列。適合fixtureは接頭辞、1行、理由が空でないこと、端末の制御文字がないことだけを確かめる。
- PR-3に回した文言（上の「PR-3に回した文言」）。
- すでに§3.5に合っていた文言（承認時の対応表で「適合」とした53件）。
- fixtureの`description`のうち、Coreの出力ではないもの。
- 診断の`summary`の文字列を規範文で1つに定めること（ADR-062 Decision 4）。診断コード、重大度、結果への効果、発生元、`evidence`は変えていない。

## 2026-10-12: 出力文の見直し PR-3（意味の食い違いの修正）

### 追加の理由

- 出力文の計画の PR-3。PR-2 で言葉を日本語にした後も、同じ条件IDの診断の文型が操作や経路によって割れたり、診断が原因を表さなかったり、
  目的を取り違えたりする文言が残っていた。上の「PR-3 に回した文言」（P1〜P7）がこれにあたる。
- 表記規則 §3.5の7は、同じ条件IDの診断を、それを返す操作によらず同じ文型にすると定める。次の食い違いがこれに反していた。
  - `CTX-COVERAGE-TEST-001`（C10）: `context`は「{modality} {stmt_id}がtestされていません」、`verify`は「対象{modality} {stmt_id}にtest対応がありません」と割れていた。
  - `CTX-STATE-001`: 経路ごとに「{doc_id}は現在のpurposeに適用できません」と「起点{doc_id}はcancelledでありverifyに適用できません」の2つの文型があった。
- 起点が`cancelled`のTASKのとき、`targetexpand.py`は目的によらず「…verifyに適用できません」の文言を使っていた。目的`implement`で起点にした`context`でも「verify」と出る、
  目的の取り違えである（修正前のCoreで実測し、単体試験で押さえた）。
- 承認されていない（状態が`accepted`でない）ADRへの`requires`の文言は、種別の組合せの誤りと同じ文型で、原因（ADRの状態）が文に現れなかった。
- 先行TASKが完了していないときの文言は、先行TASKの状態を示さず、利用者が次に何をすればよいかも示さなかった。`suggestedAction`は現在のCoreに無かった。

### 管理者の承認

- 2026-10-12、人間の管理者（ユーザー）が、下の表のA〜Eを**このまま承認した**（ADR-062 Decision 2）。
- D・Eは、当初「先行するTASK{prereq}」と提案した。`{prereq}`がTASKのIDそのもの（`TASK-002`）なので「先行するTASKTASK-002」になる誤りが見つかり、
  管理者が同日に「先行する{prereq}」へ直すことを承認した。下の表は直した後の文言である。
- **変更後の文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて管理者が承認した値である。**
  期待値の根拠はこの承認済みの表であり、Coreの出力ではない（ADR-051、ADR-062）。

### 承認済みの表

`{…}`は実行時に差し込む値を示す。`{doc_id}`と`{prereq}`は、Coreが従来差し込んでいた値（複合ワークスペースでは修飾ID）をそのまま使う。

| # | 診断（条件ID） | 場所 | 変更前 | 変更後（承認済み） | 固定しているfixture |
|---|---|---|---|---|---|
| A | `CTX-STATE-001`（CTX-STATE-INAPPLICABLE） | messages.py（`state_inapplicable`、`state_task_cancelled`）、targetexpand.py（3か所） | `{doc_id}は現在のpurposeに適用できません`<br>`起点{doc_id}はcancelledでありverifyに適用できません` | `{doc_id}は状態{status}のため目的{purpose}に適用できません`（どの経路も1つの文型。`{status}`は対象の文書の状態、`{purpose}`は操作の目的。`verify`操作からの検査では目的は`verify`） | SINGLE-067、SINGLE-146、SINGLE-148、SINGLE-159（`state_task_cancelled`を廃止し、すべての経路が`state_inapplicable`を使う） |
| B | `CTX-COVERAGE-TEST-001`（CTX-COVERAGE-TEST-SHOULD／MUST／MUST-IMPLEMENT） | messages.py（`coverage_test_untested`、`verify_coverage_untested`） | context: `{modality} {stmt_id}がtestされていません`<br>verify: `対象{modality} {stmt_id}にtest対応がありません` | `対象規範文{modality} {stmt_id}にテスト対応がありません`（`context`と`verify`で同じ） | SINGLE-060、SINGLE-064、SINGLE-134、SINGLE-142、SINGLE-145 |
| C | `CTX-RELATION-TYPE-001`（RELATION-TYPE。承認されていないADRへの`requires`） | relations.py、multirelate.py、targetexpand.py（共通の`type_mismatch_summary`） | `{source_kind}からADRへの関係型requiresは許可されません`（出力は`{source_kind}から{target_kind}への関係型{relation}は許可されません`の形） | `{source_kind}から状態{status}のADRへの関係型requiresは許可されません`（`{status}`はADRの状態）。種別の組合せの誤りの文言（`{source_kind}から{target_kind}への関係型{relation}は許可されません`）は変えない。同じ文型の中で参照先の部分にだけ状態を添える | SINGLE-147、SINGLE-148、SINGLE-149、MULTI-027-01、MULTI-027-02 |
| D | `CTX-TASK-DEPENDENCY-001`（CTX-TASK-DEPENDENCY） | messages.py（`task_dependency_incomplete`）、targetexpand.py | `先行{prereq}が完了していません` | `先行する{prereq}が状態{status}で、状態doneではありません`（`{prereq}`は先行TASKのID、`{status}`はその状態。未完了も`cancelled`も同じ文型） | SINGLE-051（`open`）、SINGLE-137（`open`）、SINGLE-144（`cancelled`） |
| E | `CTX-TASK-DEPENDENCY-001`の`suggestedAction`（新設） | messages.py（`task_dependency_suggested_action`）、targetexpand.py、context.py、verify.py | なし | `先行する{prereq}を完了して状態doneにするか、起点のTASKのフィールドrequiresから外してください` | SINGLE-051、SINGLE-137、SINGLE-144 |

- P1 はD、P2・P3はA、P4・P5はB、P6はC、P7はEにあたる。P8（`doctor`の診断の`suggestedAction`の追加。C29）は、この節の範囲に含めない。
- E の`suggestedAction`は、既存の`suggestedAction`を持つ診断（`SPEC-DOCTOR-WORKSPACE-001`）と同じく、結果のスキーマが許す任意のフィールドとして`context`と`verify`の診断に出る。
  テキスト出力と`context`のMarkdown出力は、`suggestedAction`を持つ診断の直後に`  -> `の継続行を1行出す（結果・診断・終了コード §7、`context`仕様 §9.4）。

### 変更したfixture

- 期待値を変えたfixtureは16件（SINGLE 14、MULTI 2）。承認時の予測と一致した。

| fixture | 変えた期待値 | 理由（表の行） |
|---|---|---|
| SINGLE-051 | `summary`、`suggestedAction`の追加、manifestの`description` | D、E |
| SINGLE-137 | `summary`、`suggestedAction`の追加 | D、E |
| SINGLE-144 | `summary`、`suggestedAction`の追加、manifestの`description` | D、E |
| SINGLE-060 | `summary` | B |
| SINGLE-064 | `summary` | B |
| SINGLE-134 | `summary` | B |
| SINGLE-142 | `summary`（`CTX-COVERAGE-TEST-001`の1件） | B |
| SINGLE-145 | `summary` | B |
| SINGLE-067 | `summary` | A（`cancelled`のTASKを起点にした`verify`） |
| SINGLE-146 | `summary` | A（`draft`のREQ-002） |
| SINGLE-159 | `summary` | A（状態`done`のTASKを目的`implement`の起点にする） |
| SINGLE-147 | `summary`、manifestの`description` | C |
| SINGLE-148 | `summary`（型制約の診断と、REQ-002の`CTX-STATE-001`）、manifestの`description` | C、A |
| SINGLE-149 | `summary` | C |
| MULTI-027-01 | `summary` | C |
| MULTI-027-02 | `summary` | C |

- manifestの`description`は、`context_failure_fixtures.py`が診断の`summary`をそのまま説明に使う件（SINGLE-051、144、147、148）で、`summary`と同じ文字列に変わった。
- 入力、状態、終了コード、診断コード、重大度、結果への効果、発生元、`evidence`、コンテキストのハッシュ値は変えていない。
- 期待値の更新は、承認済みの表の文言を生成器（`context_failure_fixtures.py`、`verify_fixtures.py`、`verify_binding_fixtures.py`、`verify_task_root_fixtures.py`、
  `expansion_fixtures.py`、`multi_relation_type_fixtures.py`）のリテラルへ書き、各生成器の期待値の構築関数から`expected/*`とmanifestを書き直した。
  Coreを実行して期待値を作っていない。監査の回帰試験（`test_conformance_audit.py`）のリテラルも、承認済みの文型に直した。
- 参照計算（`multi_relation_type_fixtures.py`の`type_summary`）は、参照先が承認されていないADRなら状態を添え、そうでなければ種別の組合せの文言を返す。

### 固定しない範囲

- 先行TASKが`open`と`cancelled`以外の状態の場合（TASKの状態は`open`、`done`、`cancelled`の3つだけ）。
- ADRの状態が`proposed`以外（`rejected`、`superseded`）の場合の`summary`は、fixtureでは固定しない（単体試験で押さえる）。
- 診断の`summary`と`suggestedAction`の文字列を規範文で1つに定めること（ADR-062 Decision 4）。

## 2026-10-12: 出力文の見直し PR-4（doctorの修復手順）

### 追加の理由

- 出力文の計画の PR-4。[`doctor`仕様](../../docs/03.詳細設計/03_操作仕様/04_doctor.md) §1は、診断に「貼付け可能な最小の修復手順」を付けると定める。
  実際に`suggestedAction`を持つ`doctor`の診断は`SPEC-DOCTOR-WORKSPACE-001`の1件だけだった（実装の確認事項C29）。
- §8に、`SPEC-DOCTOR-CORE-002`（Core実行体を観測できない）と`SPEC-MULTI-DEPENDENCY-001`（根本の原因は別の検査項目の診断にある）を除く
  §8の表の診断のすべてに`suggestedAction`を付けることを明記した（コミット`ae7bdd0c`。文字列そのものは規範文で定めない。ADR-062）。
  §8の表にない、`doctor`が返す設定の診断（`SPEC-CONFIG-SCHEMA-001`など）と複合ワークスペースの診断（`SPEC-MULTI-PATH-001`、`SPEC-MULTI-GIT-001`など）に
  修復手順を付けるかは、ユーザーの決定で実装の確認事項C32として後で決める。
  これは上の「PR-3 に回した文言」のP8にあたる。
- `check`などが返す`SPEC-EARS-VERSION-001`には付けない。`SPEC-DOCTOR-EARS-001`は`doctor`の診断だけに付ける。
- 修復手順を足すと、`SPEC-DOCTOR-PLUGIN-001`の`summary`が末尾に同じ内容を含んでしまうため、`summary`を短くする。

### 管理者の承認

- 2026-10-12、人間の管理者（ユーザー）が、下の表の`suggestedAction`の文言と、`SPEC-DOCTOR-PLUGIN-001`の`summary`の短縮を**このまま承認した**（ADR-062 Decision 2）。
- **変更後の文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて管理者が承認した値である。**
  期待値の根拠はこの承認済みの表であり、Coreの出力ではない（ADR-051、ADR-062）。

### 承認済みの表

`{…}`は実行時に差し込む値を示す。`SPEC-DOCTOR-WORKSPACE-001`の既存の`suggestedAction`は変えない。

| 診断（条件ID） | `suggestedAction`（新設、承認済み） | 差し込む値 |
|---|---|---|
| `SPEC-DOCTOR-CORE-001`（DOCTOR-RUNTIME-VERSION） | `CPython 3.12以上でCoreを実行してください` | なし |
| `SPEC-DOCTOR-PLUGIN-001`（DOCTOR-PLUGIN-FORMAT） | `--plugin、--plugin-version、--require-core-apiを同時に指定してください` | なし |
| `SPEC-DOCTOR-API-001`（DOCTOR-API-VERSION） | `範囲{required}を満たすCoreへ更新するか、Core APIのバージョン{core_api}に対応するプラグインを使ってください` | `{required}`は指定した範囲の文字列そのまま（`evidence.required`と同じ）、`{core_api}`はCore APIのバージョン（`1.0`） |
| `SPEC-DOCTOR-CAPABILITY-001`（DOCTOR-CAPABILITY） | `対応機能{missing}を公開するCoreへ更新するか、プラグインの要求を見直してください` | `{missing}`は不足した対応機能の名前を`evidence.missing`と同じ辞書順で「、」で連結したもの |
| `SPEC-DOCTOR-EARS-001`（DOCTOR-EARS-VERSION） | `設定キーearsAiをCoreが対応するメジャーバージョン1に合わせてください` | なし |
| `SPEC-DOCTOR-GIT-001`（DOCTOR-GIT-DEGRADED） | `Git 2.30以上をインストールし、ワークスペースをGitのリポジトリで管理してください` | なし |
| `SPEC-DOCTOR-COMMAND-001`（DOCTOR-COMMAND-CWD） | `設定キーverify.commands.{name}.cwdのディレクトリを作成するか、正しいパスを指定してください` | `{name}`はコマンド名（発生元の`key`と同じ名前） |
| `SPEC-DOCTOR-COMMAND-001`（DOCTOR-COMMAND-FILE） | `設定キーverify.commands.{name}.argvの先頭の実行可能ファイルをインストールするか、正しいパスを指定してください` | 同上 |

あわせて承認した変更: `SPEC-DOCTOR-PLUGIN-001`の`summary`を「プラグインの要求が不完全です。--plugin、--plugin-version、--require-core-apiを同時に指定してください」から
**「プラグインの要求が不完全です」**へ短くする（修復手順と重なるため）。

### 変更したfixture

- 期待値を変えたfixtureは9件（SINGLE 7、MULTI 2）。承認前の予測と一致した。`SINGLE-002`（`SPEC-DOCTOR-WORKSPACE-001`）は既存の`suggestedAction`を変えないので対象外である。
  `SPEC-DOCTOR-CORE-001`と`SPEC-DOCTOR-EARS-001`を固定するfixtureは現在ない。単体試験で押さえる。
  （2026-10-12追記: `SPEC-DOCTOR-EARS-001`は、その後の実装の確認事項C31の修正で追加した`MULTI-033`が、`doctor --all-workspaces`の全体事前検査の経路で固定する。）

| fixture | 診断 | 変えた期待値 |
|---|---|---|
| SINGLE-006-01 | `SPEC-DOCTOR-COMMAND-001`（実行ファイル） | `suggestedAction`の追加（`{name}`は`default`） |
| SINGLE-006-02 | `SPEC-DOCTOR-COMMAND-001`（作業ディレクトリ） | `suggestedAction`の追加（`{name}`は`default`） |
| SINGLE-093 | `SPEC-DOCTOR-GIT-001` | `suggestedAction`の追加 |
| SINGLE-127-15 | `SPEC-DOCTOR-GIT-001` | `suggestedAction`の追加 |
| SINGLE-161 | `SPEC-DOCTOR-API-001` | `suggestedAction`の追加（`{required}`は`>=1.1`） |
| SINGLE-162 | `SPEC-DOCTOR-CAPABILITY-001` | `suggestedAction`の追加（`{missing}`は`context.v2`） |
| SINGLE-163 | `SPEC-DOCTOR-PLUGIN-001` | `suggestedAction`の追加、`summary`の短縮 |
| MULTI-026-02 | `SPEC-DOCTOR-COMMAND-001`（実行ファイル） | `suggestedAction`の追加（`{name}`は`backend`）、テキストの期待値に`  -> `の継続行の追加 |
| MULTI-032 | `SPEC-DOCTOR-API-001` | `suggestedAction`の追加（`{required}`は`^2.0`） |

- 入力、状態、終了コード、診断コード、重大度、結果への効果、発生元、`evidence`、検査項目、manifest、副作用の期待値は変えていない。
- 期待値の更新は、承認済みの表の文言を生成器・監査（`doctor_plugin_fixtures.py`、`registry_closure_fixtures.py`、`environment_fixtures.py`、`multi_doctor_fixtures.py`、
  `initial_fixtures.py`）のリテラルへ書き、`expected/*`を書き直した。Coreを実行して期待値を作っていない。
  `doctor_plugin_fixtures.py`の参照計算は、承認済みの文型へ`evidence`の値を差し込んで求め、リテラルとの一致を要求する。
  `generate`を持つ`doctor_plugin_fixtures.py`は再生成して差分が期待値の行だけであること、`PYTHONHASHSEED`を変えても同じことを確かめた。
- 監査の回帰試験（`test_conformance_audit.py`）に、`suggestedAction`の欠落、別の条件の文言との取り違え、旧`summary`の復活、テキストの継続行の欠落を拒否する変異を足した。

### 固定しない範囲

- `SPEC-DOCTOR-CORE-001`（CPythonの下限未満）、`SPEC-DOCTOR-EARS-001`、複数の対応機能の連結（辞書順）の文字列。fixtureがなく、単体試験
  （`tests/bitz-core/test_doctor_suggested_action.py`）で押さえる（`SPEC-DOCTOR-EARS-001`の全体事前検査の経路は、2026-10-12に追加した`MULTI-033`が固定する）。
- `SPEC-DOCTOR-CORE-002`と`SPEC-MULTI-DEPENDENCY-001`に`suggestedAction`を付けないこと（`SPEC-DOCTOR-CORE-002`はCoreが返す経路を持たない。`SPEC-MULTI-DEPENDENCY-001`は根本の原因が別の検査項目の診断にある）。
- 診断の`summary`と`suggestedAction`の文字列を規範文で1つに定めること（ADR-062 Decision 4）。

## 2026-10-18: 単独操作の全体事前検査の文言の追加（ADR-063）

### 追加の理由

- 実装の確認事項C27の修正で、複合ワークスペースの単独の`context`、`check`、`verify`は、Gitが認識する設定を列挙せず、
  選択した最も近い設定だけをカタログと照合するようになった（ADR-063 決定2）。この照合で未登録と判定したときの
  `SPEC-MULTI-UNREGISTERED-001`（`MULTI-UNREGISTERED`）の`summary`が新たに要る。
- 既存の行#117「Gitが認識する設定ファイルがカタログに登録されていません」は、Gitが認識する設定の比較の文言であり、
  選択した設定の照合には当てはまらない。

### 管理者の承認

- 2026-10-18、人間の管理者（ユーザー）が、次の文言を承認した（ADR-062 Decision 2、ADR-063 決定7）。既存の行#117と同じ文型であり、
  既存のfixtureの期待値は変えない。
- **この文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて管理者が承認した値である。**

| 種類 | 診断（条件） | Coreの位置 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-MULTI-UNREGISTERED-001`（`MULTI-UNREGISTERED`、選択した設定の照合） | `messages.py`の`MULTI_UNREGISTERED_SELECTED` | `選択した設定ファイルがカタログに登録されていません` | `MULTI-036-01`、`MULTI-036-02`、`MULTI-036-13`；生成器・監査`multi_single_precheck_fixtures.py` |

- 単独の`doctor`で、Gitが認識する設定の比較と選択した設定の照合が同じパスを見つけた場合は、1つの元の原因から同義の診断を複数生成しない
  （診断レジストリ §2）ため、Gitが認識する設定の比較の文言の1件だけを返す。この組合せは単体試験（`tests/bitz-core/test_multi_single_precheck_stop.py`）で押さえる。

## 2026-10-18: 複合ワークスペースの除外の文言の追加（ADR-064）

### 追加の理由

- ルートワークスペースの設定に`multiWorkspace.exclude`を置けるようにした（ADR-064）。除外のパスの不正と、メンバーのパスが除外した範囲にあることを
  診断にするため、`SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`）と`SPEC-MULTI-PATH-001`（`MULTI-PATH`）の`summary`が新たに要る。
- 既存の`SPEC-MULTI-PATH-001`の文言（「メンバーのパスが別のメンバーの配下にあります」）は、メンバーどうしの入れ子の文言であり、除外には当てはまらない。
  `SPEC-MULTI-CONFIG-001`は、これまでfixtureに現れない。

### 管理者の承認

- 2026-10-18、人間の管理者（ユーザー）が、次の7件の文言を承認した（ADR-062 Decision 2、ADR-064 決定8）。
- **この文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて管理者が承認した値である。**

| 種類 | 診断（条件） | Coreの位置 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`、`exclude`が文字列の配列でない） | `messages.py`の`MULTI_CONFIG_EXCLUDE_TYPE` | `設定キーmultiWorkspace.excludeは文字列の配列で指定してください` | `MULTI-037-14`；生成器・監査`multi_exclude_fixtures.py` |
| summary | `SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`、`exclude`が100件を超える） | `messages.py`の`MULTI_CONFIG_EXCLUDE_COUNT` | `設定キーmultiWorkspace.excludeは100件以下で指定してください` | `MULTI-037-15` |
| summary | `SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`、除外のパスの字句の不正。`..`、末尾の`/`など） | `messages.py`の`MULTI_EXCLUDE_INVALID` | `除外のパスの形式が不正です` | `MULTI-037-09`、`MULTI-037-10` |
| summary | `SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`、除外のパスの重複） | `messages.py`の`MULTI_EXCLUDE_DUPLICATE` | `除外のパスが重複しています` | `MULTI-037-11`、`MULTI-037-18` |
| summary | `SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`、除外のパスが別の除外のパスの配下） | `messages.py`の`MULTI_EXCLUDE_NESTED` | `除外のパスが別の除外のパスの配下にあります` | `MULTI-037-12` |
| summary | `SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`、名前が`.spec`のセグメントを含む除外） | `messages.py`の`MULTI_EXCLUDE_SPEC` | `除外のパスに.specが含まれています` | `MULTI-037-13` |
| summary | `SPEC-MULTI-PATH-001`（`MULTI-PATH`、メンバーのパスが除外のパスと同じ、またはその配下） | `messages.py`の`MULTI_PATH_EXCLUDED` | `メンバーのパスが除外した範囲にあります` | `MULTI-037-16`、`MULTI-037-17` |

- `suggestedAction`は付けない。複合ワークスペースの診断は`doctor`仕様 §8の表の診断ではないので、`doctor`でも`suggestedAction`を付けない（`doctor`仕様 §8）。
- 既存のfixtureの期待値は変えない。
- 同日、`multiWorkspace`が設定不適合なら除外を信用しない規則を固定する`MULTI-037-24`〜`27`は、2026-10-12の対応表の承認済みの文言（行#86「設定キーmultiWorkspace.membersは1件以上指定してください」、
  行#87「…membersは配列で指定してください」、行#89「設定キーmultiWorkspace.maxMembersは1〜100の整数で指定してください」）を期待値に使う。新しい文言の承認ではない。

## 2026-10-25: 複合ワークスペースのルートのworkspace.idの省略の文言の追加（C42）

### 追加の理由

- 実装の確認事項C42の修正で、複合ワークスペースのルートの設定が`workspace.id`を省略した場合を、既定値`root`をルートのIDとして通さず、
  全体事前検査で`SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`、ルートの条件）の1件だけで止めるようにした。複合ワークスペース仕様 §2は、ルートワークスペースと
  全メンバーで`workspace.id`を必須とし、結果・診断・終了コード §2は複合ワークスペースでは既定値`root`を有効なIDとみなさないと定める（§4.1の写像は`multiWorkspace`のない基準版との比較だけ）。
- 既存の`SPEC-MULTI-CONFIG-001`の文言（行#85〜#89、2026-10-18の除外の7件）は、`multiWorkspace`の型・件数・除外のパスの文言であり、ルートの`workspace.id`の省略には当てはまらない。

### 管理者の承認

- 2026-10-25、人間の管理者（ユーザー）が、次の1件の文言を承認した（ADR-062 Decision 2）。
- **この文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて管理者が承認した値である。**

| 種類 | 診断（条件） | Coreの位置 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`、ルートの設定が`workspace.id`を省略） | `messages.py`の`MULTI_CONFIG_ROOT_ID_REQUIRED` | `ルートワークスペースの設定キーworkspace.idがありません` | `MULTI-043-01`〜`09`、`MULTI-043-17`、`MULTI-043-18`；生成器・監査`multi_workspace_id_fixtures.py` |

- `source`は`{"kind": "file", "workspaceId": null, "path": ".spec/bitz.yaml", "key": "workspace.id"}`である。ルートのIDを構成できないので`workspaceId`は`null`（結果・診断・終了コード §5）。
- `suggestedAction`は付けない。複合ワークスペースの診断は`doctor`仕様 §8の表の診断ではないので、`doctor`でも`suggestedAction`を付けない（`doctor`仕様 §8）。
- メンバーの`workspace.id`の省略は、既存の承認済みの文言（行#103「メンバーの設定キーworkspace.idがカタログのIDと一致しません」、`SPEC-MULTI-MEMBER-001`）を再利用する。
  新しい文言の承認ではない。`MULTI-043-10`、`MULTI-043-11`がこの文言を期待値に使う。
- 既存のfixtureの期待値は変えない（既存のfixtureのルートは、すべて`workspace.id`を明示している）。
- 同日に足した`MULTI-043-13`〜`16`（ルートが`workspace.id`を省略したまま版の非対応で止まる）は、既存の承認済みの文言（`summary`は行#31・#45の版の非対応の`SPEC-CONFIG-SCHEMA-001`・`SPEC-EARS-VERSION-001`・`SPEC-DOCTOR-EARS-001`、`suggestedAction`は2026-10-12のPR-4の`SPEC-DOCTOR-EARS-001`。`MULTI-033`・`MULTI-040-02`が固定済み）を期待値に使う。新しい文言の承認ではない。

### 固定しない範囲

- ルートの`workspace`が空のマッピング（`workspace: {}`）や`id`が文字列でない場合の文言。この群は`workspace`キーそのものを持たない形だけを固定する。

## 2026-10-26（2026-10-27 適用）: SPEC-TEST-COVERAGE-001 の文言の拡張（C67）

### 変更の理由

- 実装の確認事項C67。`SPEC-TEST-COVERAGE-001`（`TRACE-COVERAGE-INVALID`）の`summary`は、Coreでは参照先が存在しない場合だけでなく、実在するが`covers`に指定できない参照
  （`refines`で直接参照していない規範文など。複合ワークスペース仕様 §4、文書・フロントマター・状態仕様 §5）にも使っている。
  旧い文言「フィールドcoversが存在しない規範文を参照しています」は、後者には意味が合わない。
- 診断レジストリの`TRACE-COVERAGE-INVALID`の条件の説明に「対応できない参照」を加えた（同じ作業の規範文書の変更）。
- 補強の規範は、表記規則 §3.5の7（同じ条件IDの診断は、同じ文型にする）である。

### 管理者の承認

- 2026-10-26、人間の管理者（ユーザー）が、次の文言を承認した（ADR-062 Decision 2）。適用は2026-10-27である。
- **この文字列は、規範文から一意に導いた値ではなく、管理者が承認した値である。一字も変えない。**

| 種類 | 診断（条件） | Coreの位置 | 旧い文言 | 新しい文言 | 固定しているfixture |
|---|---|---|---|---|---|
| summary | `SPEC-TEST-COVERAGE-001`（`TRACE-COVERAGE-INVALID`） | `messages.py`の`TEST_COVERAGE_INVALID` | `フィールドcoversが存在しない規範文を参照しています` | `フィールドcoversの参照先が存在しないか、対応できません` | `SINGLE-026`、`MULTI-046-03`（2件）；生成器・監査`trace_fixtures.py`、`multi_self_qualified_covers_fixtures.py` |

- 変えたfixtureは`SINGLE-026`（`expected/check.json`と`manifest.json`の`description`）と`MULTI-046-03`（`expected/check.json`の`diagnostics`2件）の2件である。
  入力、状態、終了コード、`source`、`evidence`は変えていない。
- 2026-10-12の承認済みの対応表の行#139の「訂正後」の文言（`フィールドcoversが存在しない規範文を参照しています`）は、そのときの履歴として残し、変えない。
  現在の文言は、この節が正である。
- 期待値の訂正の記録は[適合fixture検証記録](適合fixture検証記録.md)に置く。

### 固定しない範囲

- 「参照先が存在しない」場合と「対応できない」場合の`summary`を、別の文言に分けることは固定しない。この2つは同じ条件IDなので、同じ文型の1つの文言で扱う。

## 2026-10-26（2026-10-27 適用）: 複合ワークスペースの診断の文言の作業ワークスペースのIDの修飾（C47・C65）

### 変更の理由

- 実装の確認事項C47・C65。複合ワークスペースの次の`summary`と`suggestedAction`は、作業ワークスペースの文書IDと規範文IDを修飾せず、他のメンバーのIDだけを修飾していた。
  同じ出力の中で修飾の有無が混在し、すでに修飾している`CTX-STATE-SUPERSEDED-*`（`MULTI-038-20`）や、`verify`の`CTX-COVERAGE-TEST-001`とも食い違った。
  - `CTX-STATE-001`（目的に適用できない状態）の`summary`
  - `CTX-TASK-DEPENDENCY-001`（先行するTASKが未完了）の`summary`と`suggestedAction`
  - `context`の`CTX-COVERAGE-TASK-001`と`CTX-COVERAGE-TEST-001`の`summary`
- 複合ワークスペース仕様 §4・§6は、複合ワークスペース内で実行したCore操作の文書`id`、規範文ID、`roots`を複合ワークスペースの正規形式（修飾ID）で返すと定める。
  表記規則 §3.5の6・7は、差し込む値をそのまま差し込み、同じ条件IDの診断は操作によらず同じ文型にすると定める。
  ただし、`summary`の中のIDの形を規範文は1つに定めない。

### 管理者の決定

- 2026-10-26、人間の管理者（ユーザー）が、次の形を決定した（ADR-062 Decision 2）。適用は2026-10-27である。
- **この形は、規範文から一意に導いた値ではなく、管理者が決定した値である。**
  すでに修飾している`CTX-STATE-SUPERSEDED-*`と`verify`の`CTX-COVERAGE-TEST-001`にそろえ、作業ワークスペースのIDも`<ワークスペース>::`で修飾する。
- **文型（文言のひな形、`messages.py`）は変えない。** 差し込む値の形だけが変わる。単一ワークスペースの出力は変わらない（IDを修飾しない）。

| 診断 | 複合ワークスペースの文言（作業ワークスペースが`platform`のとき） | 旧い書き方（修正前のCore） | 固定しているfixture |
|---|---|---|---|
| `CTX-STATE-001`の`summary` | `platform::REQ-001は状態draftのため目的implementに適用できません` | `REQ-001は状態draftのため目的implementに適用できません` | `MULTI-047-01`、`MULTI-047-04` |
| `CTX-TASK-DEPENDENCY-001`の`summary` | `先行するplatform::TASK-001が状態openで、状態doneではありません` | `先行するTASK-001が状態openで、状態doneではありません` | `MULTI-047-02`、`MULTI-047-05` |
| `CTX-TASK-DEPENDENCY-001`の`suggestedAction` | `先行するplatform::TASK-001を完了して状態doneにするか、起点のTASKのフィールドrequiresから外してください` | `先行するTASK-001を完了して…`（同じ文型） | `MULTI-047-02`、`MULTI-047-05` |
| `CTX-COVERAGE-TASK-001`の`summary` | `目的implementの対象規範文MUST platform::REQ-050:AC-01を実装するTASKがありません` | `…MUST REQ-050:AC-01を…` | `MULTI-047-03` |
| `CTX-COVERAGE-TEST-001`の`summary`（`context`） | `対象規範文MUST platform::REQ-050:AC-01にテスト対応がありません` | `…MUST REQ-050:AC-01に…` | `MULTI-047-03` |

- 固定するfixtureは`MULTI-047-01`〜`05`の5件で、生成器・監査は`multi_qualified_summary_fixtures.py`である（[レビュー記録](reviews/multi/複合ワークスペースの診断のsummaryの修飾のレビュー記録.md)）。
  作業ワークスペースがルート以外のとき（`MULTI-047-05`）は、そのメンバーのID（`api::TASK-100`）で修飾する。
- 既存のfixtureの期待値は変えない。既存の複合ワークスペースのfixtureで、この4つの診断を期待値に持つものはなかった（複合ワークスペースの`context`の警告・状態の診断は、
  `MULTI-038-20`の`CTX-STATE-SUPERSEDED-001`だけが固定していた）。単一ワークスペースの`SINGLE-051`、`SINGLE-144`、`SINGLE-159`、`SINGLE-142`などは、修飾しない形のまま通る。

### 固定しない範囲

- `verify`の`CTX-STATE-001`と`CTX-TASK-DEPENDENCY-001`（検証対象の`diagnostics`）の複合ワークスペースでの修飾。この群は`context`だけを固定する。`verify`の修飾は単体試験で固定している
  （`tests/bitz-core/test_multi_summary_qualified_ids.py`）。
- 状態の診断で止まった結果の`resolution.workspaces`と`crossWorkspaceEdges`。規範が定めていないので、強い関係の失敗（`MULTI-038-08`、`MULTI-027-01`）と同じ、起点ワークスペースだけ・横断するエッジなしを置いた。

## 2026-10-27: 値が空のmultiWorkspaceの宣言の文言の再利用（C58・C63）

### 追加の理由

- 実装の確認事項C58・C63の修正で、値が空の`multiWorkspace:`の宣言を、ルートではメンバー0件の設定不適合（`SPEC-MULTI-CONFIG-001`）、メンバーでは宣言の拒否
  （`SPEC-MULTI-MEMBER-001`）として止めるようにした。ユーザーの決定（2026-10-26）は、値が空の宣言を`members: []`と同じ既存の文言で止めることである。

### 新しい文言はない

- ルートの値が空の宣言の`summary`は、行#86「設定キーmultiWorkspace.membersは1件以上指定してください」（2026-10-12の承認）を再利用する。`source`は
  `{"kind": "file", "workspaceId": "platform", "path": ".spec/bitz.yaml", "key": "multiWorkspace.members"}`で、`members: []`の`MULTI-037-26`と同じ形である。
- メンバーの値が空の宣言の`summary`は、行#104「メンバーは設定キーmultiWorkspaceを宣言できません」（同じ承認）を再利用する。`source`は`SPEC-MULTI-MEMBER-001`の既存の
  fixture（`MULTI-036-03`、`MULTI-043-10`）と同じく、カタログの宣言（ルートの`.spec/bitz.yaml`の`multiWorkspace.members`）である。
- 固定するfixtureは`MULTI-048-01`〜`05`で、生成器・監査は`multi_null_declaration_fixtures.py`である
  （[レビュー記録](reviews/multi/複合ワークスペースの値が空の宣言のレビュー記録.md)）。新しい文言の承認ではない。
- 基準版の値が空の宣言を固定する`MULTI-048-06`〜`09`も、既存の承認済みの文言（`MULTI-018-01`の「管理済みの仕様文書が削除されています」、`MULTI-030-02`の「Gitが認識する設定ファイルがカタログに登録されていません」）を使う。新しい文言の承認ではない。
- 既存のfixtureの期待値は変えない。

## 2026-10-28: 設定の上限の超過の文言の再利用（C59）

### 追加の理由

- 実装の確認事項C59の修正で、設定が64 KiBの上限を超えて止まる結果の`workspace.id`、`multiWorkspace.id`、診断の`source.workspaceId`を、既定値`root`ではなく`null`にした
  （ユーザーの決定、2026-10-26）。

### 新しい文言はない

- `SPEC-INPUT-LIMIT-001`（`INPUT-LIMIT-CONFIG`）の`summary`は、行#77「設定ファイルが64 KiB上限を超過しました」を再利用する。変えたのは`source.workspaceId`と同一性だけで、文言は変えていない。
- `SINGLE-078`の期待値を訂正し、複合ワークスペースの`MULTI-049-01`〜`02`を足した
  （[単一のレビュー記録](reviews/single/上限と未知のエントリのレビュー記録.md)、[複合のレビュー記録](reviews/multi/複合ワークスペースの設定を読めない場合の同一性のレビュー記録.md)）。新しい文言の承認ではない。

## 2026-11-02: コマンドの作業ディレクトリの字句の違反の文言の追加（C82・C86）

### 追加の理由

- 実装の確認事項C82・C86の修正で、`verify.commands.<名前>.cwd`の字句の違反（絶対パス、空のセグメント、`.`、`..`、NUL、globの文字`*?[]`）を、設定の検査で
  `SPEC-CONFIG-SCHEMA-001`（`CONFIG-FIELD-TYPE`）として止めるようにした。ワークスペース・設定仕様 §6は、これらを禁止していたが、どの診断にするかを書いていなかった。
- 既存の`SPEC-CONFIG-SCHEMA-001`の文言は、型の違反（「設定キー…は…で指定してください」）と引数列の違反であり、パスの形式の違反には当てはまらない。

### 管理者の承認

- 2026-11-02、人間の管理者（ユーザー）が、次の1件の文言を承認した（ADR-062 Decision 2）。
- **この文字列は、規範文から一意に導いた値ではなく、既存の「メンバーのパスの形式が不正です」「除外のパスの形式が不正です」と同じ文型で管理者が承認した値である。**

| 種類 | 診断（条件） | Coreの位置 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-CONFIG-SCHEMA-001`（`CONFIG-FIELD-TYPE`、コマンドの`cwd`の字句の違反） | `messages.py`の`CONFIG_CWD_INVALID` | `作業ディレクトリのパスの形式が不正です` | `SINGLE-167-01`〜`06`、`MULTI-051-05` |

- `source`は`{"kind": "file", "workspaceId": null, "path": ".spec/bitz.yaml", "key": "verify.commands.<名前>.cwd"}`である。設定の検査で止まるので、同一性を構成できず
  `workspaceId`は`null`（結果・診断・終了コード §5）。
- `suggestedAction`は付けない。`SPEC-CONFIG-SCHEMA-001`は`doctor`仕様 §8の表の診断ではない。
- 実パスの所有の違反は、既存の承認済みの文言を再利用する。新しい文言の承認ではない。
  - 単一ワークスペース（`VERIFY-CWD-OUTSIDE`）: `SPEC-VERIFY-BLOCKED-001`の「コマンドの作業ディレクトリが利用できません」（`SINGLE-167-07`）
  - 複合ワークスペース（`MULTI-OWNERSHIP-CWD`）: `SPEC-MULTI-OWNERSHIP-001`の「パス<cwd>がワークスペース<ID>の所有領域の外です」（`MULTI-051-01`。2026-11-15に「解決先」を除いた）
- 既存のfixtureの期待値は変えない（既存のfixtureの`cwd`は、すべて正しい形である）。

## 2026-11-03: 複合ワークスペースのcheckの影響の候補と文書IDの重複の文言の作業ワークスペースのIDの修飾（C69）

### 変更の理由

- 実装の確認事項C69。複合ワークスペースの`check`で、次の`summary`が作業ワークスペースの文書IDを修飾していなかった。2026-10-26（C47・C65）に修飾をそろえた診断と食い違っていた。
  - `SPEC-IMPACT-OUTDATED-001`（影響の候補）の`summary`の、依存元の文書IDと変更された文書ID
  - `SPEC-ID-DUPLICATE-001`（文書IDの重複）の`summary`の文書ID
- 複合ワークスペース仕様 §4は、複合ワークスペース内で実行したCore操作の文書IDを修飾IDで返すと定める。

### 管理者の決定

- 2026-11-02、人間の管理者（ユーザー）が、C47と同じ形（作業ワークスペースのIDも`<ワークスペース>::`で修飾する）を決定した（ADR-062 Decision 2）。適用は2026-11-03である。
- **文型（文言のひな形、`messages.py`）は変えない。** 差し込む値の形だけが変わる。単一ワークスペースの出力は変わらない（IDを修飾しない）。

| 診断 | 複合ワークスペースの文言（作業ワークスペースが`web`のとき） | 旧い書き方（修正前のCore） | 固定しているfixture |
|---|---|---|---|
| `SPEC-IMPACT-OUTDATED-001`の`summary` | `web::TECH-010が強く依存するweb::REQ-001が変更されています。再確認してください` | `TECH-010が強く依存するREQ-001が変更されています。再確認してください` | `MULTI-056-01`〜`03` |
| `SPEC-ID-DUPLICATE-001`の`summary` | `文書ID web::REQ-003が重複しています` | `文書ID REQ-003が重複しています` | `MULTI-056-04`、`MULTI-056-05` |

- 全体操作（`check --all-workspaces`）と、複合ワークスペース内の単独の操作の両方で修飾する。生成器・監査は`multi_check_qualified_summary_fixtures.py`である
  （[レビュー記録](reviews/multi/複合ワークスペースのcheckの診断のsummaryの修飾のレビュー記録.md)）。
- 既存のfixtureの期待値は変えない。単一ワークスペースの`SINGLE-015`と`SINGLE-033`は、修飾しない形のまま通る。

## 2026-11-03: 設定のYAMLの構文の不正の文言の承認（C72）

### 追加の理由

- 実装の確認事項C72の修正で、全体事前検査が返すメンバーの設定の診断の`path`を、複合ワークスペースのルートからの相対パスにした。これを固定する`MULTI-057-02`は、
  メンバーの設定のYAMLの構文の不正（`SPEC-CONFIG-SCHEMA-001`、`CONFIG-YAML-SYNTAX`）の`summary`を期待値に持つ。
- この文言はCoreがすでに出していたが（`config.py`）、承認済みの対応表にも既存のfixtureの期待値にもなかった。fixtureで初めて固定するので、ADR-062により承認が要る。

### 管理者の承認

- 2026-11-03、人間の管理者（ユーザー）が、次の文言を承認した（ADR-062 Decision 2）。
- **この文字列は、規範文から一意に導いた値ではなく、管理者が承認した値である。** 対象名「設定YAML」は行#32〜#39の承認（変更なし）と同じで、
  フロントマターの構文の不正の承認済みの文言（行#70）と同じひな形「{対象名}の構文が不正です」である。

| 種類 | 診断（条件） | Coreの位置 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-CONFIG-SCHEMA-001`（`CONFIG-YAML-SYNTAX`） | `config.py`の設定のYAMLの構文の不正 | `設定YAMLの構文が不正です` | `MULTI-057-02`、`SINGLE-170-01`、`SINGLE-170-08`（2026-11-03に追加）；生成器・監査`multi_member_config_source_fixtures.py`、`workspace_selection_fixtures.py` |

- Coreの出力は変えない。既存のfixtureの期待値も変えない。

## 2026-11-04: argvの要素の上限と、フロントマターのパスの形式の不正の文言の分離（C84・C85）

### 追加の理由

- 実装の確認事項C84・C85。次の2つの診断は、条件IDが同じ別の原因を、同じ文言で返していた。原因の内訳が出力から分からなかった。
  表記規則 §3.5の7（同じ条件IDの中で原因の内訳が異なる診断は、内訳ごとに文型を分けてよい）に基づき、文言を分ける。
  - **C84**: `verify`で`{tests}`を展開した後、argvの1要素がバイト数上限（32 KiB）を超えたとき（`SPEC-VERIFY-BLOCKED-001`、`VERIFY-ARGV-EXPANDED-LIMIT`）。
    総和の上限（1 MiB）と同じ文言「{tests}展開後のargvがバイト数上限1 MiBを超えます」（行#140）を返していたので、要素の上限の超過なのに「1 MiB」と表示した。
  - **C85**: フロントマターのパス（`implements`、`changes`、`tests[].path`）が字句の規則（globの文字`*?[]`、絶対パス、`.`、`..`、NUL、空文字列）で拒否されたとき
    （`SPEC-FM-SCHEMA-001`、`FM-FIELD-TYPE`）。型の不正と同じ文言（`implements`と`changes`は「…は文字列の配列が必要です」、`tests[i].path`は「…は文字列が必要です」。行#48・#49）を返していたので、
    文字列の配列を書いたのに「文字列の配列が必要」と表示した。
- 型の不正（配列でない、文字列でない要素）の文言と、総和の上限の文言は変えない。行#48・#49・#140の対応表は編集しない。この節が、それぞれの内訳の文言を追加する。

### 管理者の承認

- 2026-11-04、人間の管理者（ユーザー）が、次の2件の文言を承認した（ADR-062 Decision 2。選択肢から推奨案を選択）。
- **この文字列は、規範文から一意に導いた値ではなく、管理者が承認した値である。** 文型は、既存の「メンバーのパスの形式が不正です」（行#108）、「作業ディレクトリのパスの形式が不正です」（2026-11-02の節）と、
  行#140の「{tests}展開後のargvがバイト数上限…を超えます」に合わせた。

| 種類 | 診断（条件） | Coreの位置 | 文言 | 固定しているfixtureまたは単体試験 |
|---|---|---|---|---|
| summary | `SPEC-VERIFY-BLOCKED-001`（`VERIFY-ARGV-EXPANDED-LIMIT`、`{tests}`展開後のargvの1要素が32 KiBを超える） | `messages.py`の`VERIFY_ARGV_EXPANDED_ELEMENT_LIMIT`（`verify.py`の要素の検査） | `{tests}展開後のargvの要素がバイト数上限32 KiBを超えます` | 単体試験`tests/bitz-core/test_output_wording_limits_paths.py`の`ExpandedArgvLimitTests`（適合fixtureなし） |
| summary | `SPEC-FM-SCHEMA-001`（`FM-FIELD-TYPE`、フロントマターのパスの字句の違反） | `messages.py`の`fm_path_form_error`（`frontmatter.py`の`_check_path_array`と`tests[].path`の検査） | `フロントマターのフィールド{key}のパスの形式が不正です`（`{key}`は`implements`、`changes`、`tests[i].path`） | `SINGLE-171-01`〜`06`；生成器・監査`frontmatter_glob_fixtures.py`、単体試験`FrontmatterPathFormTests`（同上） |

- C84の要素の経路は、実ファイルでは再現できないので、適合fixtureで固定できない。適合fixtureは変わらず、単体試験が固定する。
  総和の経路は、既存の`SINGLE-126-08`が固定する（文言は行#140のまま変えない）。
- `source`、`code`、`severity`、`resultStatus`は変えない。`suggestedAction`は付けない。
- C85の`{key}`の値は、型の不正の行#48・#49のキーのうちパスのキー（`implements`、`changes`、`tests[i].path`）である。型の不正の経路（`SINGLE-088`・`SINGLE-120-04`）は変わらない。

### 期待値の訂正の対象

- ADR-051の期待値の訂正（規範と承認済みの文言から導いた値への訂正）である。Coreの出力に合わせて曲げたのではなく、承認済みの文言を生成器の定数に置き、生成し直した。
- 訂正したのは`SINGLE-171-01`〜`06`の`expected/check.json`の`diagnostics[0].summary`だけである。

| fixture | キー | 旧い期待値（C43の追加の時点） | 新しい期待値 |
|---|---|---|---|
| `SINGLE-171-01`、`SINGLE-171-04` | `implements` | `フロントマターのフィールドimplementsは文字列の配列が必要です` | `フロントマターのフィールドimplementsのパスの形式が不正です` |
| `SINGLE-171-02`、`SINGLE-171-05` | `changes` | `フロントマターのフィールドchangesは文字列の配列が必要です` | `フロントマターのフィールドchangesのパスの形式が不正です` |
| `SINGLE-171-03`、`SINGLE-171-06` | `tests[0].path` | `フロントマターのフィールドtests[0].pathは文字列が必要です` | `フロントマターのフィールドtests[0].pathのパスの形式が不正です` |

- ほかの期待値は変えない。入力、`manifest.json`、`side-effects.json`、件数、`code`、`source`は同じである。
- 全件を確かめた結果、旧い文言を期待値に持つ適合fixtureは、上の6件だけだった。型の不正を押さえる`SINGLE-088`（`title: 42`）・`SINGLE-120-04`（`changes: 42`）は、型の不正なので変わらない。
  総和の上限を押さえる`SINGLE-126-08`も変わらない。`SINGLE-126-05`の「argvの各要素はUTF-8で32 KiB以下で指定してください」は、`{tests}`の展開前の別の診断（設定の検査）である。
- 監査の回帰試験（`test_frontmatter_glob_audit_rejects_changed_expectations`）は、6件の期待を旧い文言へ取り違える改変を拒否する。
  修正前のCore（`origin/main`の`plugins/bitz-core`）に対して、`SINGLE-171-01`〜`06`は`summary`の差で失敗する。`07`・`08`は診断がないので通る。
- 既存のレビュー記録（[フロントマターのパスのglobの文字](reviews/single/フロントマターのパスのglobの文字のレビュー記録.md)）の診断の文言の節を、新しい文言に合わせた。

## 2026-11-15: NFCの衝突の文言の追加（ADR-071。C109の解決に伴う）

### 追加の理由

- [ADR-071](../../docs/02.設計書/10_決定記録/ADR-071_パスと所有の境界をGitに倣い強い関係の閉包を辺の向きごとの到達可能性で定める.md) Decision 1.2が、パスの比較を、NFCへ正規化した各セグメントのコードポイントの完全一致に改めた
  （[安全な入出力・互換性 §6](../../docs/03.詳細設計/00_共通契約/02_安全な入出力・互換性.md#6-正規パス)）。Linuxでは、NFCの名前とNFDの名前の項目が同じディレクトリに共存できるので、
  1つのセグメントがNFCで2件以上の項目に一致する場合（NFCの衝突）が生じる。この場合、パスを存在しないものとして扱うと、別の項目を黙って選ぶことと区別できないため、
  存在の有無を述べない専用の文言で拒否する（§6.2の3.）。診断のコードは既存のものを使う。
- 次の3つの文言は、Coreがまだ出していない新しい文言である。適合fixtureで初めて固定するので、ADR-062により承認が要る。

### ユーザーの承認

- ADR-062 Decision 2に従い、ユーザーが承認した値である。確定版は安全な入出力・互換性 §6.2に書いてある。
- **この文字列は、規範文から一意に導いた値ではなく、承認された値である。** 文型は、既存の「{対象}が存在しません」「メンバーのパスが重複しています」と同じ、
  条件を述べる平叙文にし、「NFC」は安全な入出力・互換性 §1と用語集の用語である。存在の有無を述べないので、状態`draft`にも同じ文言を使う
  （「状態draftの実装パスは未作成です」に当たる別の文言は置かない）。

| 種類 | 診断（条件） | 対象 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-PATH-INVALID-001`（`TRACE-PATH-APPROVED`、`TRACE-PATH-DRAFT`、NFCの衝突） | `implements` | `NFCで同じ名前になる項目が複数あり、実装パスが一つに決まりません` | `SINGLE-179-01`、`03`、`04`、`MULTI-067-09` |
| summary | `SPEC-PATH-INVALID-001`（`TRACE-PATH-APPROVED`、`VERIFY-TEST-PATH-INVALID`、NFCの衝突） | `tests[].path` | `NFCで同じ名前になる項目が複数あり、テストのパスが一つに決まりません` | `SINGLE-179-02`、`12` |
| summary | `SPEC-MULTI-PATH-001`（`MULTI-PATH`、NFCの衝突） | メンバーのパス | `NFCで同じ名前になる項目が複数あり、メンバーのパスが一つに決まりません` | `MULTI-067-01` |

- 重大度は、`implements`と`tests[].path`が不在と同じく文書の状態で分ける（状態`approved`は`error`／`failed`、状態`draft`は`warning`／`passed_with_warnings`。`SINGLE-179-04`）。
  `cwd`のNFCの衝突は`VERIFY-CWD-UNAVAILABLE`の既存の文言「コマンドの作業ディレクトリが利用できません」を使う（`SINGLE-179-11`。新しい文言ではない）。
- 生成器・監査は`strict_path_fixtures.py`である（[レビュー記録](reviews/single/パスの厳密な比較のレビュー記録.md)）。
- 既存の文言は変えない。再利用する既存の文言は、末端または途中のシンボリックリンクのパスの「実装パスが存在しません」「テストのパスが存在しません」、`cwd`が利用できない場合の
  「コマンドの作業ディレクトリが利用できません」、メンバーの「メンバーのパスが重複しています」「メンバーのパスが別のメンバーの配下にあります」
  「メンバーのパスの経路にシンボリックリンクが含まれています」である。
- 所有境界の違反（`SPEC-MULTI-OWNERSHIP-001`）の文言は、字句のパスが別の所有領域にある場合に限る（`MULTI-061-02`、`MULTI-051-01`）。
  この文言は、同日の後の決定で変えた（次の節）。

### 期待値の訂正の対象

- 文言の変更ではなく、診断の種類・状態の訂正（ADR-051。ADR-071の書き直した規範文が根拠）である。訂正した19件は次のとおりである。文言は、すべて既存の承認済みの文言である。

| fixture | 旧い期待 | 新しい期待 |
|---|---|---|
| `SINGLE-174-03`、`04`、`MULTI-061-03`、`07` | `passed`／0（対照） | `failed`／1。`SPEC-PATH-INVALID-001`（途中のシンボリックリンク） |
| `MULTI-061-01`、`04`、`05`、`06`、`062-01`、`MULTI-008` | `SPEC-MULTI-OWNERSHIP-001` | `SPEC-PATH-INVALID-001` |
| `SINGLE-174-07`、`SINGLE-167-09` | `passed`／0 | `blocked`／2（`VERIFY-CWD-UNAVAILABLE`）、`failed`／1（テストのパスの途中のシンボリックリンク）。`SINGLE-174-07`は前者 |
| `SINGLE-174-08`、`09` | `blocked`／2（`VERIFY-TEST-OUTSIDE-CWD`） | `failed`／1。`SPEC-PATH-INVALID-001`（違反したエントリごと） |
| `SINGLE-174-10` | `passed`／0 | `failed`／1。`SPEC-PATH-INVALID-001` |
| `MULTI-051-02`、`03`、`04` | `failed`／1。`SPEC-MULTI-OWNERSHIP-001` | `blocked`／2。`VERIFY-CWD-UNAVAILABLE` |
| `MULTI-010` | `failed`／1 | `passed`／0 |

- `SINGLE-167-07`は、診断のJSONが同じで、条件名だけが`VERIFY-CWD-OUTSIDE`から`VERIFY-CWD-UNAVAILABLE`へ変わる。

### 所有境界の違反の文言から「解決先」を除く

- 診断`SPEC-MULTI-OWNERSHIP-001`（`MULTI-OWNERSHIP`、`MULTI-OWNERSHIP-CWD`）の`summary`は、「パス{path}の解決先がワークスペース{workspace_id}の所有領域の外です」だった。
  ADR-071により、Coreはシンボリックリンクを辿らず、所有を字句のパスで判定する。「解決先」は実パスへの解決を想起させ、規範と合わない。
- ユーザーが、次の文言に変えることを承認した（2026-11-15。ADR-062 Decision 2。表記規則 §8の8）。**規範文から一意に導いた値ではなく、承認された値である。**

| 種類 | 診断（条件） | 変更前 | 変更後（承認した値） | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-MULTI-OWNERSHIP-001`（`MULTI-OWNERSHIP`、`MULTI-OWNERSHIP-CWD`） | `パス{path}の解決先がワークスペース{workspace_id}の所有領域の外です` | `パス{path}がワークスペース{workspace_id}の所有領域の外です` | `MULTI-061-02`、`MULTI-062-03`、`MULTI-051-01`、新しい`MULTI-067-10`〜`13` |

- 期待値の文言の更新は、ADR-062の文言の変更として扱う。更新した期待値は、`MULTI-051-01`、`MULTI-061-02`、`MULTI-062-03`の3件（JSON）である。
  生成器と監査の回帰試験、Coreの単体試験の文字列も同じ文言に合わせた。
- 複合ワークスペースの`implements`と`tests[].path`は、所有の判定を存在の検査より先に行うので（複合ワークスペース仕様 §5.1）、別のワークスペースの所有領域にあるパスは、存在しなくても
  同じ文言になる（`MULTI-067-10`〜`12`）。TASKの`changes`は所有境界の診断を持たないので、この文言は使わない。

## 2026-11-17: 上限の設定（ADR-076）の文言

### 追加の理由

- [ADR-076](../../docs/02.設計書/10_決定記録/ADR-076_上限の値を設定で小さくできるようにし、実寸の上限の検証を手動にする.md)で、
  上限の値を`bitz.yaml`の`limits`で小さくできるようにした。設定の不正と、小さい値を設定したときの上限の超過に、新しい`summary`が要る。
- 絶対上限を使うときの文言は変えない。既存の適合fixtureの期待値は変わらない。
- 文言の規則は[安全な入出力・互換性 §4.1](../../docs/03.詳細設計/00_共通契約/02_安全な入出力・互換性.md#41-上限の設定)による。

### 管理者の承認

- 2026-11-17、人間の管理者（ユーザー）が、下の対応表を**このまま承認した**（ADR-062 Decision 2）。
- **文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて管理者が承認した値である。**
  期待値の根拠はこの承認済みの対応表であり、Coreの出力ではない（ADR-051、ADR-062）。

### 承認済みの対応表

`{…}`は実行時に差し込む値を示す。`{key}`は`limits.specBytes`のような設定キー、`{max}`はそのキーの絶対上限（区切りのない整数）、
`{n}`は実際に使った上限の値（3桁区切りの整数）である。

| 種別 | コード（規則） | 場面 | 文言 |
|---|---|---|---|
| summary | `SPEC-CONFIG-SCHEMA-001`（`CONFIG-FIELD-TYPE`） | `limits`がマッピングでない | `設定キーlimitsはマッピングで指定してください`（既存の行#22の形） |
| summary | `SPEC-CONFIG-SCHEMA-001`（`CONFIG-FIELD-TYPE`） | `limits`の値が整数でない（真偽値、文字列を含む）、1未満、絶対上限を超える | `設定キー{key}は1〜{max}の整数で指定してください`（例: `設定キーlimits.specBytesは1〜1048576の整数で指定してください`） |
| summary | `SPEC-MULTI-MEMBER-001`（`MULTI-MEMBER`） | メンバーの設定が`limits`を持つ | `メンバーの設定は設定キーlimitsを指定できません` |
| summary | `SPEC-MULTI-CONFIG-001`（`MULTI-CONFIG`） | `multiWorkspace.exclude`の件数が`limits.excludeCount`を超える | `設定キーmultiWorkspace.excludeは{n}件以下で指定してください`（絶対上限のときは既存の`100件以下`と同じ） |
| summary | `SPEC-VERIFY-BLOCKED-001`（`VERIFY-ARGV-EXPANDED-LIMIT`） | 展開した後の引数列の要素数が上限を超える | `{tests}展開後のargvの要素数が上限{n}を超えます`（絶対上限のときは`上限10,000`） |
| summary | `SPEC-VERIFY-BLOCKED-001`（`VERIFY-ARGV-EXPANDED-LIMIT`） | 展開した後の引数列の全体のバイト数が、小さく設定した上限を超える | `{tests}展開後のargvがバイト数上限{n}バイトを超えます`（絶対上限のときは既存の`上限1 MiB`のまま） |
| summary | `SPEC-VERIFY-BLOCKED-001`（`VERIFY-ARGV-EXPANDED-LIMIT`） | 展開した後の引数列の1要素のバイト数が、小さく設定した上限を超える | `{tests}展開後のargvの要素がバイト数上限{n}バイトを超えます`（絶対上限のときは既存の`上限32 KiB`のまま） |
| summary | `SPEC-INPUT-LIMIT-001`（`INPUT-LIMIT-SPEC`） | 仕様文書のMarkdownが、小さく設定した上限を超える | `仕様文書のMarkdownが{n}バイト上限を超過しました`（絶対上限のときは既存の`1 MiB上限`のまま） |
| summary | `SPEC-INPUT-LIMIT-001`（`INPUT-LIMIT-FRONTMATTER`） | フロントマターが、小さく設定した上限を超える | `フロントマターが{n}バイト上限を超過しました`（絶対上限のときは既存の`32 KiB上限`のまま） |
| summary | `SPEC-INPUT-LIMIT-001`（`INPUT-LIMIT-STATEMENT-COUNT`、`INPUT-LIMIT-ARRAY-COUNT`、`INPUT-LIMIT-SPEC-COUNT`）、`SPEC-MULTI-LIMIT-001`（`MULTI-LIMIT`） | 件数または次元が、小さく設定した上限を超える | 既存の文言の形のまま、上限の値を`{n}`にする（例: `1文書の規範文数が5上限を超過しました`、`入力バイト数が上限4,096を超過しました`） |

### 合わせて承認した細目

- 単一ワークスペースで仕様文書のファイル数が上限を超えたときの診断の発生元は、ワークスペース相対のパス`.spec`とする。
- 設定がスキーマに適合しないときの`doctor`は、`limits`を返さない。
- `check --base`で基準版の文書だけがファイル単位の上限を超える場合は、今回は新しい規則を定めず、適合fixtureを作らない。
- `doctor`の`limits`のキーの順は、仕様では表の順とする。harnessはオブジェクトのキーの順を比べないので、適合fixtureでは固定しない。
- メンバーの設定が`limits`を持つ場合のコードは、承認の時点では`SPEC-MULTI-CONFIG-001`としていた。独立レビューの指摘（`multiWorkspace`を宣言したメンバーと分類がそろわない）を受け、
  同日に`SPEC-MULTI-MEMBER-001`へ改めた。発生元は`multiWorkspace`を宣言したメンバーの場合（`MULTI-048-04`）と同じとする。承認済みの文言は変えていない。

## 2026-11-18: 入れ子のワークスペースを境界から除いた警告（ADR-074）の文言

### 管理者の承認

- 2026-11-18、人間の管理者（ユーザー）が、下の対応表を**このまま承認した**（ADR-062 Decision 2）。
- **文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて管理者が承認した値である。**

### 承認済みの対応表

| 種別 | コード（規則） | 場面 | 文言 |
|---|---|---|---|
| summary | `SPEC-TASK-BOUNDARY-003`（`CHECK-TASK-NESTED-EXCLUDED`） | 入れ子のワークスペースの配下の変更を、明示したTASKの境界の比較から除いた | `入れ子のワークスペース{path}の配下の変更を、TASK {task}の境界の比較から除きました`（例: `入れ子のワークスペースsandbox/exp1の配下の変更を、TASK TASK-001の境界の比較から除きました`） |

`{path}`は入れ子のワークスペースのルートのワークスペース相対のパス、`{task}`は明示したTASKの文書IDである。`TASK`と`{task}`の間には空白を1つ置く。

## 2026-11-21: 承認済みの契約の保護（ADR-072、ADR-078）の文言

### 追加の理由

- [ADR-072](../../docs/02.設計書/10_決定記録/ADR-072_承認済みの契約の保護をTECHへ広げ、途中のコミットの状態で再承認を判定する.md)で、保護の対象をTECHへ広げ、
  途中のコミットを完全には読めない場合を診断の文言で伝えることにした（決定6、決定7）。TECHの文言と、途中のコミットを完全には読めない場合の文言が要る。
- REQの通常の文言は、行#130の承認済みの値のまま変えない。REQの既存の適合fixture（`SINGLE-031`、`SINGLE-158`、`SINGLE-177-15`、`MULTI-030-01`）の期待値は変わらない。

### 管理者の承認

- 2026-11-21、利用者が、[ADR-078](../../docs/02.設計書/10_決定記録/ADR-078_承認済みの契約の保護で認める途中の版を変更したコミットに限り、履歴の読取りに上限を設ける.md)の決定5として、
  下の対応表の文言を承認した（ADR-062 Decision 2。ADR-078の`Alternatives`の4は、種別を差し込まない固定の文言を採らなかった）。
- **文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて利用者が承認した値である。**
  期待値の根拠はこの承認済みの対応表であり、Coreの出力ではない（ADR-051、ADR-062）。文言は[文書・フロントマター・状態仕様 §8.2](../../docs/03.詳細設計/02_仕様文書モデル/02_文書・フロントマター・状態仕様.md#82-診断の形)にも書いた。

### 承認済みの対応表

`{種別}`は、意味が変わった文書の種別（`REQ`または`TECH`）である。

| 種別 | コード（規則） | 場面 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-SAFETY-APPROVED-001`（`CHECK-APPROVED-MEANING`） | 通常（REQ） | `状態approvedのREQの意味変更時に文書の状態が戻されていません`（行#130と同じ） | `SINGLE-031`ほか、`SINGLE-186-07`〜`10`、`SINGLE-187-03`ほか |
| summary | `SPEC-SAFETY-APPROVED-001`（`CHECK-APPROVED-MEANING`） | 通常（TECH） | `状態approvedのTECHの意味変更時に文書の状態が戻されていません` | `SINGLE-186-01`〜`04`、`11`、`SINGLE-188-11`（テキスト出力）、`MULTI-071-02` |
| summary | `SPEC-SAFETY-APPROVED-001`（`CHECK-APPROVED-MEANING-HISTORY`） | 途中のコミットを完全には読めない（REQ） | `状態approvedのREQの意味変更時に文書の状態が戻されていません（途中のコミットを完全には読めません）` | `SINGLE-188-01`、`02`、`09`、`12`（テキスト出力） |
| summary | `SPEC-SAFETY-APPROVED-001`（`CHECK-APPROVED-MEANING-HISTORY`） | 途中のコミットを完全には読めない（TECH） | `状態approvedのTECHの意味変更時に文書の状態が戻されていません（途中のコミットを完全には読めません）` | `SINGLE-188-06` |

- 括弧は全角（`（`、`）`）である。`suggestedAction`は持たない（既存の`SINGLE-031`と同じ）。

## 2026-11-22: 読めない基準版（ADR-082）の文言

### 管理者の承認

- 2026-11-22、利用者が[ADR-082](../../docs/02.設計書/10_決定記録/ADR-082_基準版と途中のコミットの読取りで遅延取得をせず、読めない基準版と保護の設定の版を定める.md)を承認したときに、
  決定2の診断コードと`summary`の文言も承認した（ADR-082の`Notes`、ADR-062 Decision 2）。
- **文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて利用者が承認した値である。**期待値の根拠はこの承認済みの対応表であり、Coreの出力ではない（ADR-051、ADR-062）。

### 承認済みの対応表

| 種別 | コード（規則） | 場面 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-GIT-BASE-001`（`CHECK-BASE-UNREADABLE`） | 単一ワークスペースで、基準版の仕様文書の一覧または内容をGitから読めない | `基準版の仕様文書の内容をGitから読めません` | なし（欠けたオブジェクトは準備の処理で作れない。Coreの単体試験で確かめる） |

- `suggestedAction`は承認していない。適合fixtureがないので、文言はCoreの単体試験で固定する。

## 2026-11-22: 変更集合を求められない場合（ADR-083）の文言

### 管理者の承認

- 2026-11-22、利用者が[ADR-083](../../docs/02.設計書/10_決定記録/ADR-083_変更集合をGitの名前の変更の検出なしに求め、Gitの読取りの失敗をblockedにする.md)を承認したときに、
  決定3の診断コードと`summary`の文言も承認した（ADR-083の`Notes`、ADR-062 Decision 2）。
- **文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて利用者が承認した値である。**期待値の根拠はこの承認済みの対応表であり、Coreの出力ではない（ADR-051、ADR-062）。

### 承認済みの対応表

| 種別 | コード（規則） | 場面 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-GIT-CHANGES-001`（`CHECK-GIT-CHANGES-UNREADABLE`） | 単一ワークスペースで、変更集合または入れ子の判定に使う設定のパスの一覧をGitから求められない | `変更されたパスをGitから求められません` | なし（Gitの読取りの失敗は準備の処理で作れない。Coreの単体試験で確かめる） |

- `suggestedAction`は承認していない。

## 2026-11-28: Gitの読取りの既知の問題（ADR-084）の文言

### 管理者の承認

- 2026-11-23、利用者が[ADR-084](../../docs/02.設計書/10_決定記録/ADR-084_Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する.md)を承認したときに、
  Decisionの1、2、4の3つの診断の`summary`の文言も承認した（ADR-084の`Notes`、ADR-062 Decision 2）。
- **文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて利用者が承認した値である。**期待値の根拠はこの承認済みの対応表であり、Coreの出力ではない（ADR-051、ADR-062）。

### 承認済みの対応表

`{path}`は、復号できないバイトを`\xNN`（小文字の16進数2桁）で表したパスである。

| 種別 | コード（規則） | 場面 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| summary | `SPEC-PATH-INVALID-001`（`CHECK-PATH-NOT-UTF8`） | `check`と全体事前検査で読むGitのパスの一覧に、UTF-8として復号できないパスがある | `パス{path}の名前をUTF-8として読めません` | なし（準備の入力の拡張の判断を待つ） |
| summary | `SPEC-MULTI-CONFIG-001`（`MULTI-REVISION-ROOT-CONFIG-INVALID`） | 比べるリビジョンのルートワークスペースの設定が、通常のファイルでないか、YAMLのマッピングとして読めない | `比べるリビジョンのルートワークスペースの設定が不正です` | なし（診断の`source`の判断を待つ） |
| summary | `SPEC-DOCTOR-GIT-001`（`DOCTOR-GIT-READ`） | 単一ワークスペースで、リポジトリのルート、`HEAD`、作業ツリーの状態をGitから読めない | `Gitからリポジトリの状態を読めません` | なし（Gitの読取りの失敗は準備の処理で作れない。Coreの単体試験で確かめる） |

- `suggestedAction`は承認していない。

## 2026-11-28: Gitの読取りの失敗の修復の手順（ADR-087）の文言

### 管理者の承認

- 2026-11-28、利用者が[ADR-087](../../docs/02.設計書/10_決定記録/ADR-087_入れ子の判定の設定の一覧のUTF-8でないパスを除き、Gitの読取りの失敗のdoctorの形を定める.md)を承認したときに、
  決定2の`suggestedAction`の文言も承認した（ADR-087の`Notes`、ADR-062 Decision 2）。[`doctor`仕様](../../docs/03.詳細設計/03_操作仕様/04_doctor.md) §8の表の
  `SPEC-DOCTOR-GIT-001`の条件は「Git不在、またはGitの読取りの失敗」となり、`DOCTOR-GIT-READ`にも`suggestedAction`を付ける。
- **文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて利用者が承認した値である。**期待値の根拠はこの承認済みの対応表であり、Coreの出力ではない（ADR-051、ADR-062）。

### 承認済みの対応表

| 種別 | コード（規則） | 場面 | 文言 | 固定しているfixture |
|---|---|---|---|---|
| suggestedAction | `SPEC-DOCTOR-GIT-001`（`DOCTOR-GIT-READ`） | 単一ワークスペースで、リポジトリのルート、`HEAD`、作業ツリーの状態をGitから読めない | `git statusを実行し、Gitが示す原因（所有者の確認、壊れた参照など）を解消してください` | なし（Gitの読取りの失敗は準備の処理で作れない。Coreの単体試験で確かめる） |

- ADR-087の`Notes`の案の`git status`を囲むバッククォートは、ADRのMarkdownの書き方であり、出力の文字列に含めない。表記規則 §3.5の2は、Coreの出力文言では
  識別子（§3.1。コマンドを含む）をバッククォートで囲まないと定める。既存の適合fixtureの`summary`と`suggestedAction`にもバッククォートを含むものはない。
  2026-11-29に司令塔がこの読みに決め、文言の列をほかの行と同じく、出力の文字列全体のコードスパンで書いた。
- `summary`は、2026-11-28のADR-084の節の行のまま変えない。Git不在の`DOCTOR-GIT-DEGRADED`の`suggestedAction`（2026-10-12のPR-4の節）も変えない。
- 既存の適合fixtureの期待値は変わらない。`DOCTOR-GIT-READ`を固定するfixtureがないためである。

## 2026-11-29: 横断する参照の向き（ADR-073）の文言

### 管理者の承認

- 2026-11-29、利用者が[ADR-073](../../docs/02.設計書/10_決定記録/ADR-073_複合ワークスペースの横断する参照をメンバーからルートへの向きに限る.md)の仕様への反映のときに、
  新しい診断`SPEC-MULTI-DIRECTION-001`の`summary`と`suggestedAction`の文言を、司令塔の案のまま承認した（ADR-062 Decision 2）。
- **文字列は、規範文から一意に導いた値ではなく、表記規則 §3.5に合わせて利用者が承認した値である。**期待値の根拠はこの承認済みの対応表であり、Coreの出力ではない（ADR-051、ADR-062）。

### 承認済みの対応表

`{workspace}`は参照先のワークスペースID、`{relation}`は関係型である。表記規則 §3.5の7により、同じ条件IDの中で原因の内訳（参照元がメンバーかルートワークスペースか）ごとに文型を分ける。
`summary`の文型は、`CTX-RELATION-TYPE-001`の`{source_kind}から{target_kind}への関係型{relation}は許可されません`にそろえた。

| 種別 | コード（規則） | 場面 | 文言 |
|---|---|---|---|
| summary | `SPEC-MULTI-DIRECTION-001`（`MULTI-DIRECTION`） | メンバーの文書の強い関係が別のメンバーの文書または規範文を指す | `メンバーから別のメンバー{workspace}への関係型{relation}は許可されません` |
| summary | `SPEC-MULTI-DIRECTION-001`（`MULTI-DIRECTION`） | ルートワークスペースの文書の強い関係がメンバーの文書または規範文を指す（TASKの`requires`がTASKを指す場合を除く） | `ルートワークスペースからメンバー{workspace}への関係型{relation}は許可されません` |
| summary | `SPEC-MULTI-DIRECTION-001`（`MULTI-DIRECTION-COVERS`、`MULTI-DIRECTION-COVERS-VERIFY`） | メンバーの文書の`covers`が別のメンバーの規範文を指す | `メンバーから別のメンバー{workspace}の規範文をフィールドcoversに指定できません` |
| summary | `SPEC-MULTI-DIRECTION-001`（`MULTI-DIRECTION-COVERS`、`MULTI-DIRECTION-COVERS-VERIFY`） | ルートワークスペースの文書の`covers`がメンバーの規範文を指す | `ルートワークスペースからメンバー{workspace}の規範文をフィールドcoversに指定できません` |
| suggestedAction | `SPEC-MULTI-DIRECTION-001`（上の3つの規則に共通） | 上の4つの場面に共通 | `ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください` |

- この文言を固定する適合fixtureは、ADR-073で加える新しいfixtureである。既存の文言は変えない。
