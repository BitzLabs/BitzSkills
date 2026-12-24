# 4回目の依頼文

- 種類: 実装（fixture）と、規範の差分の再レビュー。回: 4。担当: 前の回の続き。品質の帯: Q2
- 作業場所: `.worktrees/task-057-scope`、ブランチ `feat/task-057-scope`、PR なし
- 前の回の対象: `0d215ffe7353c151db4c084ce5798ce507c178be`。基準: `6cffd7fbd02216292c7851c9aa1bd2049cd9e78c`
- 品質計画: `plan.json`。fixture の作成者の実行 ID: `a4a5bd61c8375684c`（fixture-author）
- 証拠: 取得済み requirements の context、fixture-audit（`fixture-audit.md`）。不足 conformance、verify-record、pr-ci-log（実装の後）。`review.json` は作らない
- 変えたもの: `fixtures/bitz-sdd/`（加えた fixture 51件、版の番号の814件、道具と、その試験）、`14_scope.md`（§3.1、§5.1、§7）、`01_共通契約.md`（§7 の1行）
- 評価してほしい解釈: `14_scope.md` で決めた4点（一覧までのシンボリックリンクは誤り、値を使えない版では管理マニフェストを調べない、別のリポジトリの中は調べない、`.spec/tasks` がファイルなら読めないとする）と、サブモジュールの出力先を既知の制限としたこと
- 分かっている限界: 規範 §7 と、`fixture-audit.md` の「確かめていないこと」
- 特に疑ってほしい所: 期待値の誤り。規範のどの文も確かめていない fixture と、壊しても気付かれない規則。`validate_fixtures.py` の `check_scope_result` が、正しい期待値を落とすか、誤りを通さないか。Git の版か OS で結果が変わる fixture
- 選んだ見方: 自分で再現する、壊して確かめる
- 前の回の処置: `rounds.md` の「3回目の処置」のとおり
- 実行する検査: `validate_fixtures.py`、`run_fixture_tests.py --target bitz-sdd`、`bitz check TASK-057`、`bitz-sdd lint`。外の読み取り: なし
