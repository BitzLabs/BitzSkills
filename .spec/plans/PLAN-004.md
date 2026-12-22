---
id: PLAN-004
title: "試験の層と構造の検査をこのリポジトリに入れる（提案44 Step 2）"
status: active
phases:
  - id: P1
    title: "計測と方針"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - manual: 計測の結果をもとに、純粋核と外殻の分け方、tests/unit/ の置き場、閾値の扱いを利用者が決めた
      - spec: {id: REQ-007, status: approved}
      - manual: 方針と要求を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "2be311d19b5eef082459770a3cae1685bace6dad"
      at: "2026-12-20"
      by: "hide"
      manual:
        - condition: "計測の結果をもとに、純粋核と外殻の分け方、tests/unit/ の置き場、閾値の扱いを利用者が決めた"
          result: "D9〜D16 で、tests/unit/ への移動、変えた関数だけに複雑度の警告を当てること、純粋核を設定に列挙すること、遅い2件の試験を軽くすること、分岐の単位の道具を作ること、REQ-008 を P3 で承認すること、5秒は1回の実行ごとに数えること、CI でも UnitRunner を使うことを、利用者が決めた"
        - condition: "方針と要求を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "reviewer の3回の独立の検分のうち、3回目（2be311d1 の祖先 6092946a が対象）が PASS で、重大な指摘は0件。中と軽微の指摘は直したか、REQ-008 を承認する前に決めることとして挙げた"
      notes:
        - "通過の条件の変更（条件の履歴 3 件）: 承認を手で確かめる条件を spec の条件に替え、D14 で REQ-008 の承認を P3 に移した。どちらも利用者が決めた変更である"
  - id: P2
    title: "unit の層"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: bitz verify --dry-run、unit-core を指定した bitz verify --command（終了コード5）、unit-sdd を指定した bitz verify --command（登録された試験がないので blocked、終了コード2）、引数を付けない bitz verify（終了コード0）を、このリポジトリで実行して結果を記録した
      - manual: CI と Gate C の認定の道具が集める単体試験のファイル（ファイル名で対応付ける）と試験の件数（Gate C の testsRun を含む）が、移す前と後で減っていないことを確かめた
    passed:
      commit: "f69a2782f5a8deec006d64b3320e4febb59a16b8"
      at: "2026-12-21"
      by: "hide"
      manual:
        - condition: "bitz verify --dry-run、unit-core を指定した bitz verify --command（終了コード5）、unit-sdd を指定した bitz verify --command（登録された試験がないので blocked、終了コード2）、引数を付けない bitz verify（終了コード0）を、このリポジトリで実行して結果を記録した"
          result: "7592346a で実行し、TASK-024 の経過に記録した。--dry-run は planned（終了コード5）、--command unit-core は selected_passed（終了コード5）、--command unit-sdd は SPEC-VERIFY-UNASSIGNED-001 で blocked（終了コード2）、引数なしは passed（終了コード0）"
        - condition: "CI と Gate C の認定の道具が集める単体試験のファイル（ファイル名で対応付ける）と試験の件数（Gate C の testsRun を含む）が、移す前と後で減っていないことを確かめた"
          result: "Gate C の手順が集める104ファイルは移す前（cb3ff16f^）とファイル名の集合が一致し、1回の実行の件数は1807件から1812件で減っていない。CI の bitz-sdd の14ファイルは集合が一致し、372件から372件。司令塔と2回の独立品質レビューで確かめた"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/bitz.yaml、.spec/requirements/REQ-001-earsai-parser.md、ほか 12 件）: ci.yml、bitz.yaml、REQ-001、REQ-007、tests の下の UnitRunner と unit の層の変更は TASK-022〜024 の変更で、独立品質レビューで確かめた。REQ-009、REQ-010、tests/bitz-sdd/test_doc_build.py、test_glossary.py は origin/main の取り込み（PLAN-005/006）による"
        - "通過の条件の変更（条件の履歴 6 件）: P2 の manual の文は計画を作って検分する間に改めた。最後の変更（3553538c）は利用者の判断で unit-sdd の結果に合わせた"
        - "TASK の変更（TASK-016: 段階から外れた）: origin/main との ID の衝突のため、このブランチの TASK-016 を TASK-022 に付け替えた。今の TASK-016 は origin/main の PLAN-005 の TASK"
        - "TASK の変更（TASK-017: 段階から外れた）: origin/main との ID の衝突のため、このブランチの TASK-017 を TASK-023 に付け替えた。今の TASK-017 は origin/main の PLAN-005 の TASK"
        - "TASK の変更（TASK-018: 段階から外れた）: origin/main との ID の衝突のため、このブランチの TASK-018 を TASK-024 に付け替えた。今の TASK-018 は origin/main の PLAN-005 の TASK"
  - id: P3
    title: "arch と分岐カバレッジ"
    exit:
      - spec: {id: REQ-008, status: approved}
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: 純粋核として列挙するモジュールを、利用者が決めた
      - manual: bitz の既存の2つの循環を取り除いた変更で、arch の循環が0件になり、AGENTS.md の検証コマンドの「Core の単体試験」「Core の unit の層の単体試験」「Core の適合試験」（Step 5 まで）が通り、「Gate B 認定」（--step 5）をローカルで実行して、root で再現できない WRITE-021 のほかに失敗がなく、root 以外で書込みの適合試験の全件が通ったことを記録した
      - manual: arch とコードの分岐カバレッジの検査を、このリポジトリで実行して結果を記録した
    passed:
      commit: "034dce62c0ee2b9c56fe75dab4fa92aea0570e38"
      at: "2026-12-22"
      by: "hide"
      manual:
        - condition: "純粋核として列挙するモジュールを、利用者が決めた"
          result: "2026-12-21 に、I/O を直接扱わず依存が純粋核の中で閉じる集合を利用者が選び、直接ファイルを調べる `bitz.execfile` を外すことも利用者が決めた。`bitz` の19件と `bitz_sdd` の3件を `tests/tools/arch-config.json` に列挙し、循環の例外は置いていない"
        - condition: "bitz の既存の2つの循環を取り除いた変更で、arch の循環が0件になり、AGENTS.md の検証コマンドの「Core の単体試験」「Core の unit の層の単体試験」「Core の適合試験」（Step 5 まで）が通り、「Gate B 認定」（--step 5）をローカルで実行して、root で再現できない WRITE-021 のほかに失敗がなく、root 以外で書込みの適合試験の全件が通ったことを記録した"
          result: "`e7159b56` で ArchCheck の循環は0件。Core の単体試験1472件、unit の層340件、Step 5 までの適合試験1042件が通った。Gate B 認定（--step 5）のローカルの実行は、root で再現できない WRITE-021 のほかに失敗がなく、uid 65534 で書込みの適合試験21件が通った。統合の後の main の CI（`23ab0bc3`）でも、Gate B の集約と、WRITE-021 を含む書込みの適合試験21件が Passed"
        - condition: "arch とコードの分岐カバレッジの検査を、このリポジトリで実行して結果を記録した"
          result: "基準版 `f1ede5c8` で実行し、TASK-031 の経過に記録した。ArchCheck は違反0件、警告17件（すべて main から取り込んだ `bitz_sdd` の関数）、終了コード0。分岐カバレッジは、純粋核の変えた行に分岐がなく割合は出ない（終了コード0）。参考に `063ad673` を基準版にすると 72/120（60.00%）"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/bitz.yaml、.spec/requirements/REQ-001-earsai-parser.md、ほか 13 件）: `REQ-008`、`.spec/bitz.yaml`、`tests/tools` の試験4件、`ci.yml` への ruff と coverage の追加は TASK-028〜030 の変更で、独立品質レビューで確かめた。`REQ-011`、`REQ-012`、`tests/bitz-sdd` と `tests/skills` の試験、`ci.yml` のジョブの分割は origin/main の取り込みによる。`REQ-001` は、段階の始まりと今とで差がない"
        - "通過の条件の変更（条件の履歴 15 件）: P3 の条件は、REQ-008 の承認の条件を加え、循環を例外にせず取り除く決定（ADR-106）に合わせて改めた。最後の変更（`a2a67b3f`）は、Gate B のローカルの認定を root 以外での確認で代える利用者の決定に、文を合わせたもの"
  - id: P4
    title: "記録"
    exit:
      - tasks: done
      - lint: clean
      - manual: 計測と導入の結果を提案44 と提案40 に書いた
    passed:
      commit: "3e60bd0becf64bd9b2eaf21fef52942106ebf153"
      at: "2026-12-22"
      by: "hide"
      manual:
        - condition: "計測と導入の結果を提案44 と提案40 に書いた"
          result: "提案44 の §8.3 に計測、§8.4 に導入の結果、計画から変えた点、受け入れた限界、残件4件を書き、§9.1 に D17〜D19 を足した。提案40 の §3.4 に発見15〜19 を書いた。提案48 にもスキルの利用の観察を書いた。独立の検分は PASS（軽微あり）で、指摘はすべて直した"
---

# PLAN-004 試験の層と構造の検査をこのリポジトリに入れる（提案44 Step 2）

## 目的

[提案44](../../docs/04.提案資料/44_共通テスト運営と構造化設計制度の設計.md) §8.2 の Step 2 を、このリポジトリで行う。`bitz-core` と `bitz-sdd` の試験に、
unit の層（プロセスの起動とソケットの接続の遮断、時間の警告）と、`arch`（依存の向き、循環、複雑度、引数の数）とコードの分岐カバレッジの検査を入れ、
Core 1.1.0 の `verify --dry-run` と `verify --command` を実際に使う。

## 決めたこと（2026-12-20、利用者）

詳細は提案44 §9.1 の D9〜D16 にある。

| 項目 | 決定 |
|---|---|
| 試験の置き場 | 既存の純粋な試験を `tests/unit/bitz-core/` と `tests/unit/bitz-sdd/` へ移す（D9。提案44 の D6 の「既存の試験を大きく移さない」を、純粋な試験の範囲で改める） |
| PLAN の範囲 | 計測と方針（P1）、unit の層（P2）、arch と分岐カバレッジ（P3）、記録（P4）。`arch` の CI への組み込みと Step 3（ADR とスキルの規範）は後の PLAN に回す |
| REQ の登録の書き換え | 移した試験を登録している承認済みの REQ（計測の時点では REQ-001 だけ）の `tests` のパスと `verify` のコマンドを変えることは、受入条件を変えないので意味の変更としない（D9）。書き換える前に、対象と差分を利用者に示す |
| 複雑度と引数の数 | 変えた関数だけに当て、超えたら警告にする（D10） |
| 純粋核と循環 | 純粋核は設定に列挙する。既存の2つの循環は例外として列挙して報告だけにし、それ以外の循環は違反にする（D11）。列挙は P3 で利用者が決める。既存の2つの循環の扱いは、2026-12-21 に ADR-106 で改めた（下の「既存の循環」の行） |
| 遅い2件の試験 | 入力を軽くして unit に移す。確かめている内容は保つ（D12） |
| コードの分岐カバレッジ | 分岐の単位で測る道具を作る（D13） |
| REQ-008 の承認 | P3 の初めに判断する（D14） |
| 速度の目安の「全体」 | UnitRunner を1回実行するごとの合計（D15） |
| CI での遮断 | CI の単体試験の手順でも UnitRunner で実行する（D16） |
| 遮断を回り込む経路（2026-12-21） | 差し替えていない下の層の関数（`posix.system` など）、試験自身が差し替えを戻すこと、`os._exit` は REQ-007 の範囲の外として受け入れ、REQ-007 を変えない。`os._exit` で失敗が隠れることに備え、TASK-024 で CI の手順に UnitRunner の出力の最後の行が `OK` で始まることの確認を加える。macOS では実行しない。提案44 には P4 で書く |
| P2 の manual の verify のコマンド（2026-12-21） | unit-sdd を使う試験の登録がないので、`bitz verify --command unit-sdd` は `SPEC-VERIFY-UNASSIGNED-001` で blocked（終了コード2）になる。`tests/unit/bitz-sdd/test_yaml_strict.py` は bitz-sdd の spec/01 §5 の試験で、`.spec` の REQ の受入条件に対応しない。P2 の manual の文をこの結果に合わせて改める。unit-sdd の試験を登録するための REQ は P2 で起こさない |
| 既存の循環（2026-12-21） | 既存の2つの循環は、置き場所の悪い依存を関数の中の遅延の import で避けたものなので、例外として列挙せず、P3 で `bitz` の振る舞いを変えずに取り除く。D11 の例外の部分を ADR-106 で改める（2026-12-21 に利用者が承認し、accepted）。循環の例外を列挙する仕組み（REQ-008 の AC-04 と AC-05）は残し、設定には何も列挙しない。P3 の manual の1件目から「循環の例外」を除いた |
| REQ-008 の論点（2026-12-21） | 循環は2つ以上のモジュールからなる強連結成分を1件と数え、例外はモジュールの集合が一致する場合だけ当てる（N2）。import の辺は名指しした先だけに張り、親のパッケージの `__init__` への暗黙の辺は張らない（N2。最上位の両パッケージの `__init__.py` に import はない。サブパッケージ `bitz.earsai` の `__init__.py` は import を持ち、暗黙の辺を張ると `bitz.earsai`・`bitz.earsai.lexer`・`bitz.earsai.parser` が3つ目の循環になる。REQ-008 の承認のときに利用者が確かめる）。データにない純粋核のモジュールは終了コード2とし、AC-12（今の AC-13）は「指定したデータ」とする（L5）。基準版は既定を持たず、毎回指定する（L6）。ruff は 0.17.8 に固定する（L8）。追跡していない新しいファイルは全行、名前の変更は改名の検出で対応付けて差分の行だけを変えた行とする（L9）。AC-01 は同じパッケージに限り、外部のライブラリは禁じない（L7） |
| REQ-008 の検分の指摘（2026-12-21） | 独立の検分（c7b644fe が対象）の指摘を受けて、司令塔が次の定義を REQ-008 の草案に加えた。REQ-008 の承認のときに利用者が確かめる。絶対の形の import も相対の形と同じ規則で辺に直し、パッケージの `__init__.py` はパッケージの名前で表して純粋核に列挙できる（`from bitz_sdd import __version__` のため）。検査の対象のファイルは、パッケージの下の追跡している `*.py` と、除外されない追跡していない `*.py` とする。改名の検出は類似度50%で行い、利用者の `diff.*` の設定によらない。追跡していないファイルは改名の対応付けに使わない。削除だけの箇所は直前と直後の行を変えた行とする。`TYPE_CHECKING` の除外は単純な形の条件だけに当てる。ruff は注記 `# noqa` に従わない。coverage は 7.18.0 に固定する。閾値は0以上100以下の百分率とする。再検分（2d9d6841 が対象）の指摘で、変えた行の分岐を coverage の解析が数える組と論理行で定め、ruff を起動できない場合、分岐や版の合わないデータ、構文解析の失敗、パッケージのディレクトリがない場合を終了コード2の句に加えた。差分はパッケージのディレクトリに絞り、`.gitattributes` の差分の属性によらず、パッケージの外から移したファイルは全行とし、作業ツリーにないファイルは対象から外した。終了コード2の句が重なるときは理由を少なくとも1つ書けばよいとし、PLR0913 の説明を `dummy-variable-rgx` に改めた。3回目の検分（793391a9 が対象）の指摘で、論理行を複合文の節ごとのヘッダーの行と定め、ruff の異常終了を終了コードで定めた。古いデータの検出と、消したモジュールを名指す辺の扱いは P3 の TASK の設計で決める。設定の不正と古くなった循環の例外の受入条件を加え、受入条件の番号を AC-01〜20 に振り直した |
| 純粋核のモジュール（2026-12-21） | 利用者が、ファイル、環境、時刻、標準出力を直接扱わず、依存が純粋核の中で閉じるモジュールの集合に決めた（P3 の manual の1件目）。`bitz` の20件: `bitz`、`bitz.cliargs`、`bitz.contextrender`、`bitz.digest`、`bitz.earsai`、`bitz.earsai.ir`、`bitz.earsai.lexer`、`bitz.earsai.parser`、`bitz.earsai.scanner`、`bitz.errors`、`bitz.execfile`、`bitz.frontmatter`、`bitz.lex`、`bitz.limits`、`bitz.messages`、`bitz.redact`、`bitz.resultmodel`、`bitz.textrender`、`bitz.textutil`、`bitz.yamlsafe`。`bitz_sdd` の3件: `bitz_sdd`、`bitz_sdd.graph`、`bitz_sdd.yamlstrict`。候補は、司令塔が `ast` で関数の名前（`open`、`read_bytes`、`stat`、`now` など）と属性（`environ`、`stdout` など）から I/O の呼び出しを判定し、依存が閉じるまで除いて求めた目安である。このほかの候補として、REQ-008 の AC-02 の4つのモジュールを import しないだけで閉じる集合（`bitz` 26件、`bitz_sdd` 21件。ファイルを読み書きするモジュールを含む）と、構文解析の核だけの集合を示した。設定に書く TASK で、各モジュールの I/O の有無をコードで確かめ直し、合わないものがあれば変えずに利用者に上げる。`bitz_sdd` の規則のモジュールの多くはファイルを直接読むので純粋核に入らないことを、P4 で提案44 に書く |
| 純粋核から `bitz.execfile` を外す（2026-12-21） | TASK-028 でコードを確かめ直したところ、`bitz.execfile` の関数 `resolve_executable` が、ファイルの存在と実行権を `os.path.isfile` と `os.access` で直接調べていた。利用者が純粋核から外すことに決めた。純粋核は `bitz` の19件と `bitz_sdd` の3件になる。ほかの純粋核のモジュールは `bitz.execfile` を import していない |
| Gate B のローカルの認定（2026-12-21） | TASK-029 の e7159b56 で、clean tree で Gate B 認定（`--step 5`）を実行すると、書込みの適合試験の WRITE-021 だけが2組とも「親の作成禁止を再現できない環境」で失敗した（終了コード1）。この環境は uid 0（root）で実行するので、書込みを禁じたディレクトリを作れない。TASK-029 の前の ebb16693 でも同じである。適合試験の2組の報告は一致し、index と verify の補助は passed。uid 65534 に権限を下げて書込みの適合試験だけを実行すると 21件 Passed。利用者が、これで P3 の manual と ADR-106 の Decision 3 の「Gate B をローカルで通す」に代え、main へ統合した後の CI で Gate B の認定を確かめることに決めた |
| `elif TYPE_CHECKING:` の本体（2026-12-21） | TASK-028 の独立品質レビューの指摘 F3。REQ-008 は単純な形の `if TYPE_CHECKING:` の本体を import から除くと定め、`if X: … elif TYPE_CHECKING:` の本体は書いていない。実装は、実行時に動かない本体なのでこれも除いていた。利用者が、除いたままにすることに決めた。REQ-008 の文は変えない |
| Gate B の条件の文（2026-12-22） | TASK-029 の独立品質レビュー（2b0249b8 が対象、ready_with_conditions）が、TASK-029 の完了条件、P3 の manual、ADR-106 の Decision 3 の文と、上の行の代わりの確認との食い違いを指摘した。利用者が、TASK-029 の完了条件と P3 の条件の文を代わりの確認に合わせて改めることに決めた。ADR-106 の本文は変えない。ADR-106 の Decision 3 の「ローカルで実行して通る」を文字どおりには満たしていないことは、この行に残す。main への統合の後の CI では、「Coreの適合試験」（Gate B の集約。書込みの適合試験を含まない）と「Coreの単体試験と拡張機能の適合試験」（WRITE-021 を含む）の両方が通ることを確かめる |
| 想定外の例外の終了コード（2026-12-22） | ArchCheck と BranchCoverageCheck は、想定外の例外が起きると Python の既定の終了コード1になり、違反や閾値割れと区別できない（TASK-028 のレビューの F4、TASK-030 のレビューの F1）。成功と取り違えることはない。利用者が、今は直さず、P4 で提案44 に残件として書くことに決めた |
| 独立品質レビューのモデル（2026-12-22） | 定義（`.claude/agents/reviewer.md`）の fable が利用の上限に達したので、利用者の決定で、TASK-029 と TASK-030 のレビューを opus で行った。TASK-031 のレビューも fable の上限で止まったので、利用者が、P3 を通過するまでの検分は opus で行うことに決めた。このブランチでは定義を変えていない。その後、main の 9c53ca76 が定義を opus に戻したので、取り込みの後は定義どおりのモデルになった |
| P3 の通過の時期（2026-12-22） | TASK-029 の独立品質レビューが、main への統合の後の CI の確認を、P3 を通過する前に行うことを条件にした。利用者が、P3 の変更を先に PR で main へ統合し、統合の後の CI で「Coreの適合試験」と「Coreの単体試験と拡張機能の適合試験」が通ることを確かめてから、P3 の通過を記録することに決めた |

## 進め方

- 提案資料、REQ、AGENTS.md、`agents/` の役割定義の文言は、司令塔が書く
- 試験の移動、`parents[2]` の直し、遅い2件の試験の軽量化、UnitRunner と ArchCheck と BranchCoverageCheck の実装とその単体試験は、`implementer` へ委譲する。
  委譲の指示には、Skill ツールとスキルを使わないことを書く。Core の fixture と `plugins/*/src/` には触れない。
  ただし、`bitz` の既存の2つの循環を取り除く変更（ADR-106）に限り、`plugins/bitz-core/src/bitz/` の変更を `implementer` へ委譲する。fixture は変えない
- 循環を取り除く TASK は、P3 の TASK として TASK、JOURNAL、verify と品質の記録で管理する。Core の実装は AGENTS.md の「スキルの利用」の「使う範囲」の外なので、
  この TASK ではスキルの手順に従わない（`sdd-implement` による前後の確認も使わない）。記録は、司令塔と `reviewer` がスキルを使わずに作る。
  受入れでは、ADR-106 の Decision 3 のとおり、arch の循環が0件であること、Core の単体試験（unit の層を含む）と Step 5 までの適合試験が通ること、Gate B の認定（`--step 5`）をローカルで通すこと（root で再現できない WRITE-021 は、root 以外での確認で代える。「決めたこと」の「Gate B のローカルの認定」）を確かめる
- P2 の TASK の `changes` には、次を含める: `tests/unit/`、UnitRunner の置き場、移す前の試験ファイル、REQ-001、REQ-007、`.spec/bitz.yaml`、`.github/workflows/ci.yml`、
  `tests/bitz-core/certify_gate_c.py`、`tests/bitz-core/run_test_files.py`、AGENTS.md（検証コマンドと構成の図）、`agents/fixture-author.md`（`tests/unit/bitz-core/` も変更しない対象にする）、
  implementer の定義（`.claude/agents/implementer.md`、`.codex/agents/implementer.toml`、`.agents/plugins/bitz-subagents/agents/implementer.md`）、`plugins/bitz-core/README.md`、
  `plugins/bitz-sdd/README.md`、`tests/bitz-sdd/sddtestlib.py`、`tests/bitz-core/test_gate_c.py`（AC-13 の試験の置き場の候補）、`.claude/settings.json`（UnitRunner のコマンドの許可。
  AGENTS.md の検証コマンドと対応させる。変える前に差分を利用者に示す）、verify と品質の記録の置き場
- UnitRunner 自身の試験は、UnitRunner を子のプロセスとして起動すると遮断に当たるので、`tests/unit/` に置かない。置き場は P2 の設計で決める
- 遅い2件の試験を軽くしたときは、軽くした試験が、出力を全部保持する実装や再帰で落ちる実装で失敗することを確かめ、検分で示す（D12）
- P3 の TASK は、TASK-028（ArchCheck）、TASK-029（循環の除去）、TASK-030（BranchCoverageCheck）、TASK-031（このリポジトリでの実行）の順に進める。
  TASK-028 と TASK-030 は、REQ-008、AGENTS.md、`tests/tools/changed_lines.py` を共有するので、両方の変更が終わってから、両方の品質の証拠を集める。
  TASK-028 は P2 の TASK-024 の `changes`（`.github/workflows/ci.yml`、`tests/tools/test_repo_wiring.py`、AGENTS.md）を変えるので、P2 の verify と品質の記録は、P3 の変更が終わってから P3 を通過する前に採り直す
- 提案資料を、verify と quality の条件を持つ段階（P2、P3）の TASK の `changes` に入れない（提案40 §3.4 の発見13）。結果は、それらの条件を持たない P4 の TASK で書く。
  P2 と P3 の経過は、JOURNAL とこの PLAN の本文に書く
- この PLAN の作業で、PLAN-003 の P3 の観察（sdd-track に照会だけを頼む、0.12.0 の改良と提案40 の発見1・4 の運用、AGENTS.md との食い違い、範囲の外でのスキルの選択）を行い、TASK-013 の JOURNAL に書く。
  PLAN-003 は origin/main で done になり（PR #532、2026-12-21）、TASK-013 も done になったので、以後の観察は TASK-013 には書かず、この PLAN の TASK の JOURNAL に書き、P4 で提案48 に書く

## 経過の記録

- 2026-12-20: P1 の方針と要求の草案を reviewer が独立に検分し、FAIL（重大3件、中11件）。重大の S1（Gate C の範囲）と S3（循環の扱い）と中の指摘を直し、
  S2（REQ-008 の承認の時点）、中 M10（5秒の範囲）、中 M11（CI での遮断）は利用者が決めた（D14〜D16）。中 M8 の指摘で、REQ の登録の書き換えの対象を REQ-001 に改めた
- 2026-12-20: 別の reviewer が是正を再検分し、FAIL（重大1件、中1件、軽微11件）。前回の重大3件は解消。重大の N1（正常の句と異常の句が同じ場合に違う終了コードを求める）は、
  REQ-007 の AC-08 と REQ-008 の AC-05、AC-06、AC-13〜15 に異常の句に当たらない条件を加えて直した。中 N2 と軽微の一部は、REQ-008 を承認する前に決めることとして下に挙げた
- 2026-12-20: 3人目の reviewer が是正を検分し、PASS（重大0件）。中の M-a（skip と expectedFailure の数え方と AC-03）、M-b（分岐がないときの AC-13 と AC-15）と、
  軽微の AC-14 の読み方、ファイルを指定しない実行（REQ-007 に AC-15 を加えた）、名前の解決の関数の漏れ、基準版を決める時点の書き方、提案44 の冒頭の状態を直した。
  「P3 の初めに決める」順序は機械では確かめられないので、REQ-008 を承認するまで P3 の TASK に着手しない運用で守る

## REQ-008 を承認する前に決めること

P3 の初めに、利用者が決める（再検分の指摘による）。2026-12-21 にすべて決めた。決めた内容は、決めたことの表の「REQ-008 の論点（2026-12-21）」と「既存の循環（2026-12-21）」の行にある。その後の検分の指摘で司令塔が加えた定義は「REQ-008 の検分の指摘（2026-12-21）」の行にあり、REQ-008 の承認のときに利用者が確かめる。受入条件の番号は、その時に AC-01〜20 に振り直した（この節と経過の記録の番号は、振り直す前のもの）。

- 循環の単位（2つ以上のモジュールからなる強連結成分か、単純な閉路か）と、例外を当てる規則（モジュールの集合が一致する場合だけか）（N2）
- import をモジュールの間の辺へ直す規則（`from . import x` と `from .m import f` の行き先、親のパッケージの `__init__` への辺、サブパッケージの書き方）。
  計測は `TYPE_CHECKING` の中の import を除いていないので、既存の2つの循環を REQ の定義で数え直す（N2）
- 変えた行がある純粋核のモジュールが分岐カバレッジのデータにない場合を、エラー（終了コード2）とするか0%とするか（L5）。AC-12 の「unit の層の試験を……実行したデータ」を「指定したデータ」に改めるか
- 基準版の既定の値。用語集の「基準版」は既定を `HEAD` とするが、`HEAD` ではコミット済みの変更が変えた行に入らず、D10 の意図が働かない（L6）
- ruff の版の固定（複雑度の値は版で変わりうる）（L8）
- Git がまだ追跡していない新しいファイルと、名前の変更を、変えた行でどう扱うか（L9）
- AC-01 の「列挙していないモジュール」を同じパッケージに限る解釈（L7）

## 確かめていないこと

- 移した後に、CI と Gate C の認定の道具が、移す前と同じ件数の単体試験を集めること（P2 で確かめる）
- `.spec/bitz.yaml` の `arch` などのコマンドの形（P3 の設計で決める。基準版は既定を持たないと 2026-12-21 に決めた）
