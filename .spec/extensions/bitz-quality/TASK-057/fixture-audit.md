# fixture の監査の結果（TASK-057）

- 日付: 2026-12-24。対象のコミット: `68ad29253a2e8e6fd0899c577e44b8011739a75c`（作業ツリーの変更なし）
- 実行した者: 司令塔（fixture の作成者の報告とは別に、自分で実行した）
- 環境: Linux（WSL2）、Git 2.43.0、導入済みの `bitz` 1.1.0

| 検査 | コマンド | 結果 |
|---|---|---|
| fixture の監査 | `uv run fixtures/bitz-sdd/validate_fixtures.py` | 終了コード0。fixture 1086件、問題0件 |
| 道具の単体試験 | `uv run fixtures/run_fixture_tests.py --target bitz-sdd` | 終了コード0。49件、OK |
| 加えた fixture の Core の状態 | `uv run fixtures/bitz-sdd/run_fixtures.py --core-status --only <55件>` | 終了コード0。意図どおり44件、対象外11件（Core の check の前に止まるもの、引数の誤り、text）、食い違い0件 |

加えた fixture は55件、版の番号だけを 0.15.0 から 0.16.0 に改めた `expected.json` は814件（変えた行がこの1行だけであることを、差分の集計で確かめた）である。

確かめていないこと: `scope` の実装がないので、CLI を通した実行はしていない（TASK-058 の `conformance`）。次は、道具で fixture を作れないか、Core が先に失敗するので、TASK-058 の単体試験で確かめる。

- 待っている TASK のうち、`requires` の相手が今の版にないもの
- 基準版だけにある、`.spec/tasks` の配下のモード `160000` の項目（`.spec` 自身は SCOPE-TASK-UNREADABLE-008 が確かめる）。今の版の `.spec` 自身がシンボリックリンクか別のリポジトリの場合
- 1 MiB を超える TASK の文書
- 基準版の管理マニフェストがディレクトリの場合と、基準版の `.spec` 自身がシンボリックリンクの場合
- 待っている TASK の判定に、基準版の状態を使わないこと
- 基準版の内容を取り出せない場合、読めないディレクトリ、UTF-8 でないパス、`GIT_LITERAL_PATHSPECS`、利用者の Git の設定
