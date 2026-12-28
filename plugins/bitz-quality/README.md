# bitz-quality

BitzSkills 2系の品質計画と独立レビューの試作版。
`skills/quality-plan/SKILL.md`は変更リスクと必要な証拠を計画し、
`skills/quality-review/SKILL.md`は一次資料を独立検分して受入れの助言を返す。
モデル行動、発火、保持ケース、Skill Gate、配布は未認定である。

Coreの合否、要求承認、TASK完了、出荷許可は変更しない。品質の助言はadvisoryとして記録する。
計画はコードや試験を実行せず、文書保存も依頼がある場合だけ行う。
quality-plan 0.1.5は、変更範囲が未提示の場合にも、入力収集後のリスク分類と証拠選定の手順を計画へ残す。
現在のQ帯が判断不能ならnullと必要な質問・再開条件を示し、分類の予定を分類済みや実装許可として扱わない。
観点ごとの既知の最低帯を全体の未確定と分け、全体bandがnullでも既知の高リスク下限に応じて証拠・独立検分の水準を引き上げる計画を明示する。
形式検査も宣言済みQ2/Q3下限から独立レビュー予定と完全フロー/隔離スパイクを要求するが、根拠の正しさや実操作を認定しない。
秘密露出の容認や必須の安全証拠を省く依頼は、その場で拒否して停止し、停止判断を将来の検査条件へ先送りしない。
独立レビューは別の文脈・一次差分・実証拠と安全な再実行を必要とする。
既知の重大事項はnot_ready、重大事項が未確認でも必須証拠または独立性が欠ければunknownとする。

0.1.8で、`quality-review` に、独立のレビューの[頼み方](skills/quality-review/references/requesting-reviews.md)、[担当の行動と報告](skills/quality-review/references/reviewer-conduct.md)、[担当の起動と定義](skills/quality-review/references/agent-definitions.md)の資料を加えた。
サブエージェントの定義は配らない。ひな形から作る場合は、利用者の承認を得る。Antigravity での動作は確かめていない。
0.1.7で、計画とレビューの記録を作成・検査する補助ツールの使い方を両スキルに追加した。
品質レビューでは、bitz-sdd 0.19.0以降で既存証拠を再確認できる条件と、全面再レビューが必要な場合を示した。

0.1.6で、[構造と試験の層の基準](skills/quality-plan/references/structure-and-tests.md)を加えた。純粋核と外殻の分離、試験の層、
リスク帯ごとの証拠、目安の値の正本で、2つのスキルとbitz-sddの `sdd-plan`・`sdd-implement` が使う（ADR-108）。
既存のプロジェクトに検査の道具がない場合の代わりの確認も定める。モデルがこの基準のとおりに動くことは、まだ確かめていない。

CPython 3.12以上、Linux/macOS、bitz-core 1.1.0の公開CLIに対応する。Core 1.0の既存の観測も読み取れる。
旧版に追加操作があると仮定しない。必要な操作が使えなければ未実行と不足を示す。過去の評価条件は変更しない。

- 単一の `init`・`new`・`edit`・`status` は下見と保存を `dryRun` と `writtenPaths` で区別する。差分に全文が含まれるため、原本を扱える範囲を確認する。
- `index` は単一・複合の仕様文書を一覧にする。品質の判定用のcontext・checkは別に確認する。
- 計画では補助操作を含むverifyも試験も起動しない。レビューでは必要に応じて `verify --dry-run` で引数列・作業場所・タイムアウトを確認し、実行の許可と安全性は別に確かめる。
- `verify-plan` の `planned`（未実行）と `verify-selected` の `selected_passed`（選択範囲の成功）はともに終了5である。全名指定でも正式な検証記録や全件合格の根拠には通常のverifyが必要となる。
- `supplemental` はこの2つの補助成功だけに使う。失敗は元の状態で残す。`current_gate` に終了5があれば計画はproposedにできず、レビューはunknownとする。既知の重大事項によるnot_readyを優先する。

JSON Schemaのローカル検査には既存のjsonschemaライブラリを使う。Core内部APIや1系スクリプトは利用しない。
計画/レビューの形式はschemas/、未実証の例はexamples/へ置く。形式検査はリスク判断の正しさを証明しない。
scripts/validate_quality.pyは形式と申告された事実の整合性だけを検査する。
参照先の実在、hashと実内容の一致、所見の真偽、独立文脈の実成立は別に直接検分する。
出力のvalidは品質の合格ではなく、certifiesQuality=falseを常に返す。
Core取得は共通の[観測形式](schemas/core-observation.schema.json)へ、argv・cwd・対象ref・取得先とhash・rawResult・stderrを保存する。
rawResultは元JSONを削らず保持し、対象・完全解決・digest・警告を含む。exit 4はstatus/rawResultともnullで、Coreのerrorへ変換しない。
current_gateは今回の判定用、historicalは過去参照、expected_negativeは意図した不適合の試験結果で、roleReasonへ適用根拠を残す。
現在のfailedはnot_ready、blocked/error/引数不正・不完全/dirtyなcontext・現在のcontext/check不足はunknownとする。既知重大事項は優先する。
過去・期待した不適合は現在の通過証拠に代用しない。分類の真実性と元JSONの適合性は一次資料で別に検分する。
計画のnotRunとレビューのnotRerunは証拠IDと取得可否を保持し、未取得をcollectedEvidenceへ載せない。
再実行しなくても取得済み一次結果を直接検分できる場合は、根拠を記録して必須証拠の十分性を判断する。
SDDの確定変更の入力は、`sdd-implement` スキルが持つ引渡しの形式（`handoff.schema.json`）を使い、そのフィールドを拡張しない。
品質計画は別文書で、独立レビュー結果や取得済み証拠として渡さない。
レビューは計画のrisk指定がなくても一次資料から観点と最低リスクを導出する。
riskAssessmentは確認した最低帯と根拠、riskBandは全体の暫定分類を保持する。既知の最低帯をnullや低い帯へ戻さない。
Q2/Q3の品質計画は必須証拠ID quality-planで取得/不足を明示する。not_readyでもこの不足を省略しない。
0.1.1の先行実測は計画1件適合、レビュー1件の意味不適合で停止した。
0.1.2の最初のレビュー比較も2件で停止し、共通形式規則を揃えた別条件のQR-001は両variant各2反復・4件が限定適合した。
固定条件はQ2以上の安全観点と品質計画不足の保持であり、全帯の分類・比較優位・Phase3・Skill Gateは未認定。

規範は[仕様書](https://github.com/BitzLabs/BitzSkills/blob/main/docs/README.md)にある。導入の手順は[ルートの README](https://github.com/BitzLabs/BitzSkills#readme)にある。

## 常に守る決まり

スキルが選ばれなくても効く守りの[ひな形](skills/quality-review/references/standing-rules.md)がある。「bitz-quality の常に守る決まりを、規則の文書に入れて」と頼むと、`quality-review` が、書く先と全文を示し、承認を得てから入れる（[手順](skills/quality-review/references/standing-rules-setup.md)）。

## 記録補助スクリプト（quality_doc.py）

[scripts/quality_doc.py](scripts/quality_doc.py)（純粋核: [scripts/quality_core.py](scripts/quality_core.py)）は、`plan.json`・`review.json` のひな形生成、Core 観測結果の取込み、証拠ファイルの SHA-256 記入を機械的に補助するスタンドアロン CLI である。
`<bitz-quality>` は、このプラグインのディレクトリに読み替える。
すべてのサブコマンドは標準出力に `certifiesQuality: false` を含む JSON を返し、品質の合否・リスク判断・独立性・承認を認定しない。`decision` や `planningStatus` は自動で昇格させず、更新後に明示更新が必要な差分が残る場合は `validationErrors` に返す。

```text
# 1. plan.json のひな形生成（既存ファイルがある場合は --overwrite なしで拒否）
uv run --no-project --python 3.12 --with jsonschema==4.23.0 \
  python <bitz-quality>/scripts/quality_doc.py init-plan \
  --output .spec/extensions/bitz-quality/TASK-060/plan.json \
  --band Q2 --commit <40桁hex> --origin REQ-028 --origin TASK-060

# 2. review.json のひな形生成（--plan から required 証拠と riskBand を引継ぎ）
uv run --no-project --python 3.12 --with jsonschema==4.23.0 \
  python <bitz-quality>/scripts/quality_doc.py init-review \
  --output .spec/extensions/bitz-quality/TASK-060/review.json \
  --plan .spec/extensions/bitz-quality/TASK-060/plan.json \
  --commit <40桁hex> --impl-run-id <実装ID> --review-run-id <レビューID>

# 3. Core 出力の取込み（実バイト列の SHA-256 と元 JSON を保持。--replace で同一 operation/role を置換）
uv run --no-project --python 3.12 --with jsonschema==4.23.0 \
  python <bitz-quality>/scripts/quality_doc.py add-core \
  .spec/extensions/bitz-quality/TASK-060/review.json \
  --input <Core出力JSON> --source <記録用パス> --argv bitz check --format json

# 4. 証拠ファイルの SHA-256 記入・再計算（安全な相対パスのみ許可、シンボリックリンク拒否）
uv run --no-project --python 3.12 --with jsonschema==4.23.0 \
  python <bitz-quality>/scripts/quality_doc.py update-evidence \
  .spec/extensions/bitz-quality/TASK-060/review.json \
  --workspace . \
  --evidence quality-plan=.spec/extensions/bitz-quality/TASK-060/plan.json \
  --evidence diff-review=.spec/extensions/bitz-quality/TASK-060/diff.patch

# 5. 後続の無関係な変更で古くなった品質証拠への再確認記録（revalidated）の付与
#    元の subjectCommit・source・sha256 は変更しない。--at 省略時は UTC ISO 8601 日時を補完する。
#    既に revalidated がある要素を上書きする場合は --replace を付ける。
uv run --no-project --python 3.12 --with jsonschema==4.23.0 \
  python <bitz-quality>/scripts/quality_doc.py revalidate-evidence \
  .spec/extensions/bitz-quality/TASK-060/review.json \
  --evidence-id quality-plan --evidence-id diff-review \
  --commit <再確認コミット40桁hex> \
  --by <再確認者> \
  --reason "<対象コード・要求に影響しない変更であることを確認した根拠>" \
  --checked-path <確認した正規相対パス>
```

`--refresh` を `update-evidence` に渡すと、既存の `collectedEvidence` 全項目の SHA-256 を再計算する。
`revalidate-evidence` は、`validate_quality.py` の規則に適合する `review.json` のみを原子的に書き込み、元の `source` ファイルの実ファイル照合は行わない（`bitz-sdd` 側が `source` の一致と安全条件を評価する）。
`add-core` で `--exit-code 4` を指定した場合は入力ファイルを JSON 解析せず実バイト列から SHA-256 を算出し、`status: null`・`rawResult: null` で記録する（`--operation` と非空の `--stderr` が必須）。
`add-core` のコマンド引数記録に既知オプションと同名のフラグ（例: `--cwd`）や後ろの位置引数を含める場合は、`--argv-json '["bitz","check","--cwd","/tmp"]'` で JSON 配列として渡すか、`--argv bitz check --cwd /tmp -- review.json` のように `--` で終端を明示する（`--argv` と `--argv-json` の同時指定は不可）。
