"""複合ワークスペースの横断する参照の向き（ADR-073、`SPEC-MULTI-DIRECTION-001`）を固定するレビュー済みの入力と期待値（Coreの公開操作は実行しない）。

Core 1.0の複合ワークスペースは、ルートワークスペースとメンバーの2層である。ワークスペースをまたぐ参照は、メンバーの文書の強い関係と`tests[].covers`から
ルートワークスペースの文書と規範文へ、ルートワークスペースのTASKの`requires`からメンバーのTASKへの向きだけを許す（複合ワークスペース仕様 §4.2）。
同じワークスペースへの参照（自身のIDで修飾した参照を含む）と`related`は、向きの規則の対象にしない。

| fixture | corpus | 操作と実行ディレクトリ | 固定すること |
|---|---|---|---|
| `MULTI-076-01` | `member-member` | `check --all-workspaces`、`.` | メンバーから別のメンバーへの`refines`、`requires`、`addresses`、`supersedes`を各1件の`SPEC-MULTI-DIRECTION-001`にする |
| `MULTI-076-02` | `member-member` | `check TECH-011`、`apps/web` | 明示対象の`check`も返す。向きに反するエッジは`skip-edge`で、その先を完全検査の対象に入れない |
| `MULTI-076-03` | `member-member` | `context TECH-012 --purpose interpret`、`apps/web` | `context`は起点ワークスペースの文書の`requires`の違反を返し、失敗する |
| `MULTI-076-04` | `root-member` | `check --all-workspaces`、`.` | ルートからメンバーへの`refines`、TASKの`requires`（REQを指す）、`addresses`、`supersedes`を返し、TASKの`requires`がTASKを指す参照は許す |
| `MULTI-076-05` | `root-member` | `context TASK-003 --purpose interpret`、`.` | ルートのTASKの`requires`がメンバーのREQを指す違反 |
| `MULTI-076-06` | `root-member` | `context TASK-004 --purpose interpret --detail compact`、`.` | 対照: ルートのTASKの`requires`がメンバーのTASKを指す参照は許し、閉包と`crossWorkspaceEdges`に入る |
| `MULTI-076-07` | `allowed` | `check --all-workspaces`、`.` | 対照: メンバーからルートへの各関係、自身のIDで修飾した参照、どの向きの`related`も許す |
| `MULTI-076-08` | `allowed` | `context TECH-010 --purpose interpret --detail compact`、`apps/web` | 対照: メンバーからルートへの`refines`と`requires`は閉包と`crossWorkspaceEdges`に入る |
| `MULTI-076-09` | `priority` | `check --all-workspaces`、`.` | 主診断の順位。別のメンバーの不在の文書への`refines`は`SPEC-RELATION-MISSING-001`だけ、型が不正で向きにも反するエッジは`CTX-RELATION-TYPE-001`だけ |
| `MULTI-076-10` | `priority` | `context TECH-022 --purpose interpret`、`apps/web` | `context`でも型の不正が向きより先 |
| `MULTI-076-11` | `covers-refines` | `check --all-workspaces`、`.` | `covers`の要素: 別のメンバーの存在する規範文は直接の`refines`の有無によらず向きの診断、不在の規範文と文書IDは`SPEC-TEST-COVERAGE-001`、ルートからメンバーの規範文も向きの診断 |
| `MULTI-076-12` | `covers-refines` | `verify web::TECH-041`、`.` | `verify`の`covers`の向きの違反（直接の`refines`なし）。検証対象は`failed`、`bindingRefs: []`、テストを起動しない |
| `MULTI-076-13` | `covers-refines` | `verify web::TECH-042`、`.` | 起点の`refines`が向きに反するとコンテキストが失敗し、`covers`の検査（`verify` §4の4.）に進まない |
| `MULTI-076-14` | `covers-refines` | `verify web::TECH-043`、`.` | 不在の規範文は`SPEC-TEST-COVERAGE-001`（向きより先） |
| `MULTI-076-15` | `covers-refines` | `verify platform::TECH-006`、`.` | ルートの文書がメンバーの規範文を`covers`する違反 |
| `MULTI-076-16` | `covers` | `verify --all-workspaces`、`.` | 全体の`verify`でも検証対象ごとに返し、独立した検証対象は実行する |
| `MULTI-076-17` | `scope` | `check --full`、`apps/web` | `check`は閉包に入った他のワークスペースの文書を完全検査するので、その文書の`refines`と`requires`の違反を返す |
| `MULTI-076-18` | `scope` | `context REQ-050 --purpose interpret`、`apps/web` | `context`は閉包に入った他のワークスペースの文書の`refines`の違反を検査しない（ほかの診断だけを返す） |
| `MULTI-076-19` | `scope` | `context REQ-060 --purpose interpret`、`apps/web` | `context`は閉包に入った他のワークスペースの文書の`requires`の違反を検査する |
| `MULTI-076-20` | `scope` | `verify web::REQ-050`、`.` | `verify`も同じ範囲（`refines`は検査しない） |
| `MULTI-076-21` | `scope` | `verify web::REQ-060`、`.` | `verify`も同じ範囲（`requires`は検査する） |
| `MULTI-076-22` | `skip-type` | `context REQ-070 --purpose interpret`、`apps/web` | 向きに反するエッジの先を辿らない。その先の型の不正を返さない |
| `MULTI-076-23` | `skip-type` | `verify web::REQ-070`、`.` | `verify`も同じ |
| `MULTI-076-24` | `skip-cycle` | `context REQ-030 --purpose interpret`、`.` | 向きに反するエッジを介した循環を`CTX-CYCLE-001`にしない |
| `MULTI-076-25` | `skip-cycle` | `context REQ-130 --purpose interpret`、`services/api` | 閉包に入った他のワークスペースの文書の`requires`の違反でも、そのエッジを介した循環を返さない |
| `MULTI-076-26` | `skip-cycle` | `check --all-workspaces`、`.` | `check`も、向きに反するエッジを循環の検査に含めない |
| `MULTI-076-27` | `downward` | `context REQ-001 --purpose interpret`、`apps/web` | 下方向の具体化: 起点ワークスペースの文書が閉包の文書を向きに反して`refines`すれば返し、その文書を具体化文書にしない。他のワークスペースの文書の`refines`は検査せずに辿る |
| `MULTI-076-28` | `downward` | `verify REQ-001`、`apps/web` | `verify`も同じ（作業ワークスペースの文書の下方向の`refines`を検査する） |
| `MULTI-076-29` | `task-scope` | `verify TASK-001`、`apps/web` | 起点のTASKの`requires`で着く文書は、起点ワークスペースの文書でも`requires`だけの向きを検査し、`addresses`は辿る。その先の`draft`は`CTX-STATE-001` |
| `MULTI-076-30` | `task-scope` | `context TASK-001 --purpose verify`、`apps/web` | `context`の目的`verify`も同じ |
| `MULTI-076-31` | `duplicate` | `context REQ-001 --purpose interpret`、`apps/web` | 向きに反するエッジの先の重複した文書IDを、閉包を作るときに辿るIDに含めない |
| `MULTI-076-32` | `duplicate` | `check REQ-001`、`apps/web` | `check`の閉包で辿る他のワークスペースの重複も同じ |
| `MULTI-076-33` | `member-member` | `check --full`、`apps/web` | `check`の強い関係の閉包も、向きに反するエッジの先を辿らない |
| `MULTI-076-34` | `supersede-scope` | `verify TASK-001`、`apps/web` | 起点のTASKの`requires`で着く起点ワークスペースの文書の`supersedes`は検査せず、閉包の文書の有効な後継として扱う（`CTX-STATE-SUPERSEDED-001`） |
| `MULTI-076-35` | `supersede-outside` | `context REQ-001 --purpose interpret`、`apps/web` | 閉包の外の起点ワークスペースの文書が閉包の文書を向きに反して`supersedes`すれば返し、後継として扱わない |
| `MULTI-076-36` | `supersede-outside` | `verify REQ-001`、`apps/web` | `verify`も同じ |
| `MULTI-076-37` | `supersede-cycle` | `context REQ-001 --purpose interpret`、`apps/web` | そのエッジを`supersedes`の循環の検査にも含めない |
| `MULTI-076-38` | `downward-draft` | `context REQ-001 --purpose interpret`、`apps/web` | 目的`interpret`の`draft`の取り込み（`advisory`）でも下方向の`refines`の向きを検査し、閉包に含めない |
| `MULTI-076-39` | `upward-only` | `context REQ-001 --purpose interpret --detail compact`、`apps/web` | 上方向の参照だけで閉包に入った文書への起点ワークスペースの文書の`refines`は検査しない（成功し、向きを検査しないエッジを`crossWorkspaceEdges`に収録する） |
| `MULTI-076-40` | `upward-only` | `verify REQ-001`、`apps/web` | `verify`も同じ |
| `MULTI-076-41` | `upward-only` | `check --all-workspaces`、`.` | 対照: 全体の`check`は、その`refines`と閉包の他のワークスペースの文書の`refines`の向きの違反を返す |
| `MULTI-076-42` | `supersede-scope-cycle` | `verify TASK-001`、`apps/web` | `MULTI-076-34`に逆向きの`supersedes`を足した循環。検査しない`supersedes`は循環の検査に含め、閉包の文書の宣言に`CTX-CYCLE-001`、互いの置換に`CTX-STATE-SUPERSEDED-001`を返す |
| `MULTI-076-43` | `supersede-outside-draft` | `verify REQ-001`、`apps/web` | 向きに反する`supersedes`の検査は宣言そのものに対して行い、宣言した文書の状態を問わない（状態`draft`） |
| `MULTI-076-44` | `supersede-outside-rejected` | `context REQ-001 --purpose interpret`、`apps/web` | 同じく、状態`rejected`の文書の宣言でも返す |

基本のリポジトリは、ルート`platform`（`.`）、メンバー`web`（`apps/web`）と`api`（`services/api`）で、すべてコミットする。

期待値の根拠は規範文と利用者が承認した文言だけである（Coreの出力は根拠にしない）。

- 複合ワークスペース仕様 §4.2: 向きの規則、主診断の順位（エッジは不在→型→向き、`covers`は不在（文書IDを含む）→向き→直接の`refines`）、検査する範囲
  （エッジは型の組を検査するエッジと同じ、`covers`は`covers`の妥当性を検査する要素と同じ。`context`と`verify`は、閉包に入った他のワークスペースの文書については
  閉包を構成する`requires`のエッジだけを検査する）、`skip-edge`（閉包、循環の検査、`crossWorkspaceEdges`、ハッシュ値の材料に含めない。向きを検査しないエッジは従来どおり辿る）。
  2026-12-05の追記（ユーザーの決定）: 下方向の具体化で起点ワークスペース（`check`と`verify`では作業ワークスペース）の文書の`refines`も検査する、
  `verify`の起点のTASKの`requires`で着く文書は`requires`だけを検査する（起点ワークスペースの文書でも広げない）、`check`の強い関係の閉包も辿らない、
  重複を返す範囲の「閉包を作るときに辿るID」に向きに反するエッジの参照先を含めない、`unresolvedStrongRelations`は向きの違反のエッジを数える。
  同日の追記（`b1583aa1`）: 下方向の具体化の検査は下方向に辿る閉包の文書への`refines`だけ（上方向の参照だけで閉包に入った文書への`refines`は対象外。`draft`の取り込みも同じ）、
  起点ワークスペースの文書が閉包の文書を向きに反して`supersedes`する参照は閉包の外の文書でも検査し、後継として扱わず、循環の検査にも含めない。
- 関係・トレースモデル §6.3と`verify`の起点のTASKの`requires`の範囲の適用可能性の検査（`CTX-STATE-001`。ADR-034）。文書IDの重複の範囲（§5.1）。
- 関係・トレースモデル §5.1の7.、§6.3、§9。文書・フロントマター・状態仕様のテスト対応の(c)。診断レジストリ §7の`MULTI-DIRECTION`、`MULTI-DIRECTION-COVERS`、
  `MULTI-DIRECTION-COVERS-VERIFY`。`verify` §4の4.（コンテキストとカバレッジが通過状態の検証対象だけについて、使うテスト対応を検査する）。
- 結果・診断・終了コード §4: エッジと`covers`要素を単位とする診断は`evidence`に参照先を宣言どおりの文字列で持つ。§7: 並びは発生元のワークスペースID、`path`、
  `line`、`column`、`code`の辞書順で、すべて同じものは宣言に現れた順。
- 出力文言は[Coreの出力文言のレビュー記録](Coreの出力文言のレビュー記録.md)の「2026-11-29: 横断する参照の向き（ADR-073）の文言」の対応表である。

参照計算`reference_*`は、入力の木構造から、操作ごとの検査の範囲、`skip-edge`を反映した閉包、診断、対象規範文、テスト割当てを導き、リテラルの期待値と一致することを要求する。
ハッシュ値は、独立に書いた2系統の参照計算（このモジュールの文書の表から組み立てるリテラルA、入力の木構造から導出するB）のバイト列の一致を要求する。
"""
import copy
import json
from pathlib import Path
import subprocess
import tempfile

from jsonschema import Draft202012Validator, ValidationError

from . import (closure_reference, digest_crosscheck, digest_reference, multi_closure_alias_fixtures as alias, multi_crosscheck,
               multi_reference, multi_verify_fixtures as verify_fixtures)
from .digest_crosscheck import KIND_BY_DIRECTORY, KIND_RANK, read_statements, split_document
from .harness import setup
from .initial_fixtures import compare_state, observe
from .schemas import schema_path

HERE = Path(__file__).resolve().parent
COMMIT = "0" * 40
ROOT = "platform"
MEMBERS = [("web", "apps/web"), ("api", "services/api")]
WORKSPACE_PATHS = {"platform": ".", "web": "apps/web", "api": "services/api"}
ORDER = ["platform", "api", "web"]
COMMANDS = {"platform": "platform", "web": "frontend", "api": "backend"}
STRONG = ("requires", "refines", "addresses", "supersedes")
RELATIONS = (*STRONG, "related")
KIND_OF = {"REQ": "requirement", "TECH": "technical", "ADR": "decision", "TASK": "task"}
KIND_LABEL = {"requirement": "REQ", "technical": "TECH", "decision": "ADR", "task": "TASK"}
DIRECTORY = {"requirement": "requirements", "technical": "technical", "decision": "decisions", "task": "tasks"}
TEST_BYTES = b"def test_ok():\n    assert True\n"
MISSING_SUMMARY = "強い関係の参照先が存在しません"
COVERAGE_SUMMARY = "フィールドcoversの参照先が存在しないか、対応できません"
DIRECTION_ACTION = "ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください"
TEXT = "秘密情報を出力しない"


def kind_of(local):
    return KIND_OF[local.partition("-")[0]]


# --- corpus ---------------------------------------------------------------------------------
#
# {(ワークスペース, ローカルID): dict(title, status, statements=[(ラベル, 文)], requires/refines/addresses/supersedes/related=[宣言どおりの参照],
#  tests=[(パス, [covers（宣言どおり）], コマンド名)])}。状態の既定は、TASKが`open`、ADRが`accepted`、それ以外が`approved`。
# 規範文は、REQでは`Acceptance Criteria`、TECHでは`Constraints`に置く。

def _req(title, **extra):
    return dict(title=title, statements=[("AC-01", TEXT)], **extra)


CORPORA = {
    # メンバー`web`の文書が、別のメンバー`api`の文書と規範文を4種の強い関係で指す（どれも参照先は存在し、型の組も適合する）。
    "member-member": {
        ("platform", "REQ-001"): _req("共通の基準"),
        ("api", "REQ-201"): _req("API側の基準"),
        ("web", "TECH-011"): dict(title="別のメンバーを具体化する方針", refines=["api::REQ-201"]),
        ("web", "TECH-012"): dict(title="別のメンバーを前提にする方針", requires=["api::REQ-201"]),
        ("web", "TASK-013"): dict(title="別のメンバーの規範文を実装する作業", addresses=["api::REQ-201:AC-01"]),
        ("web", "REQ-014"): _req("別のメンバーを置き換える基準", supersedes=["api::REQ-201"]),
    },
    # ルート`platform`の文書が、メンバー`web`の文書と規範文を指す。TASK-004の`requires`がTASKを指す参照だけは許可される。
    "root-member": {
        ("platform", "REQ-002"): _req("メンバーを具体化する基準", refines=["web::REQ-101"]),
        ("platform", "TASK-003"): dict(title="メンバーの要求を前提にする作業", requires=["web::REQ-101"]),
        ("platform", "TASK-004"): dict(title="メンバーの作業の後に行う作業", requires=["web::TASK-102"]),
        ("platform", "TASK-006"): dict(title="メンバーの規範文を実装する作業", addresses=["web::REQ-101:AC-01"]),
        ("platform", "REQ-007"): _req("メンバーを置き換える基準", supersedes=["web::REQ-101"]),
        ("web", "REQ-101"): _req("Web側の基準"),
        ("web", "TASK-102"): dict(title="Web側の先行する作業"),
    },
    # 許可される参照の対照。メンバーからルートへの4種の強い関係とTASKの`requires`、自身のIDで修飾した参照、どの向きの`related`。
    "allowed": {
        ("platform", "REQ-001"): _req("共通の基準", related=["web::REQ-014"]),
        ("platform", "TECH-002"): dict(title="共通の前提の方針"),
        ("platform", "TASK-003"): dict(title="共通の先行する作業"),
        ("platform", "REQ-005"): _req("置き換えられる共通の基準"),
        ("web", "TECH-010"): dict(title="共通の基準を具体化する方針", requires=["platform::TECH-002"], refines=["platform::REQ-001:AC-01"]),
        ("web", "TASK-011"): dict(title="共通の基準を実装する作業", requires=["platform::TASK-003"], addresses=["platform::REQ-001:AC-01"]),
        ("web", "REQ-012"): _req("共通の基準を置き換える基準", supersedes=["platform::REQ-005"]),
        ("web", "TECH-013"): dict(title="自ワークスペースを修飾して前提にする方針", requires=["web::TECH-010"]),
        ("web", "REQ-014"): _req("別のメンバーに関連する基準", related=["api::REQ-201"]),
        ("api", "REQ-201"): _req("API側の基準"),
    },
    # 主診断の順位。不在の文書へのrefines（MISSING）、承認されていないADRへのrequires（型）、REQからTECHへのrefines（型）。どれも別のメンバーを指す。
    "priority": {
        ("web", "TECH-021"): dict(title="不在の文書を具体化する方針", refines=["api::REQ-999"]),
        ("web", "TECH-022"): dict(title="未承認の判断を前提にする方針", requires=["api::ADR-201"]),
        ("web", "REQ-023"): _req("技術仕様を具体化する基準", refines=["api::TECH-202"]),
        ("api", "ADR-201"): dict(title="未承認の判断", status="proposed"),
        ("api", "TECH-202"): dict(title="API側の方針"),
    },
    # `covers`の要素。テスト対応は、自身の規範文と、別のワークスペースの参照を1つのエントリで`covers`する（検証対象が使うテスト対応にするため）。
    "covers": {
        ("platform", "TECH-006"): dict(title="メンバーの規範文を確かめる方針", statements=[("C-01", "結果を記録する")],
                                       tests=[("tests/t06.py", ["TECH-006:C-01", "web::REQ-101:AC-01"], "platform")]),
        ("web", "REQ-101"): dict(title="Web側の基準", statements=[("AC-01", TEXT)], tests=[("tests/t101.py", ["REQ-101:AC-01"], "frontend")]),
        ("web", "TECH-041"): dict(title="別のメンバーの規範文を確かめる方針", statements=[("C-01", "入力を検証する")],
                                  tests=[("tests/t41.py", ["TECH-041:C-01", "api::REQ-201:AC-01"], "frontend")]),
        ("web", "TECH-043"): dict(title="不在の規範文を確かめる方針", statements=[("C-01", "入力を検証する")],
                                  tests=[("tests/t43.py", ["TECH-043:C-01", "api::REQ-201:AC-99"], "frontend")]),
        ("web", "TECH-044"): dict(title="別のメンバーの文書を確かめる方針", statements=[("C-01", "入力を検証する")],
                                  tests=[("tests/t44.py", ["TECH-044:C-01", "api::REQ-201"], "frontend")]),
        ("api", "REQ-201"): dict(title="API側の基準", statements=[("AC-01", TEXT)], tests=[("tests/t201.py", ["REQ-201:AC-01"], "backend")]),
    },
    # 起点の閉包に他のワークスペースの文書が入る。REQ-050はルートのTECH-051を、REQ-060はルートのTECH-061を`requires`する。
    # TECH-051は起点ワークスペースのREQ-053を`refines`し、TECH-061は起点ワークスペースのTECH-063を`requires`する（どちらもルートからメンバーへの向き）。
    # REQ-050は存在しないTECH-999も`requires`する（`context`と`verify`が別の診断だけを返すことを見る）。
    "scope": {
        ("web", "REQ-050"): dict(title="ルートの方針に依存する基準", statements=[("AC-01", TEXT)], requires=["platform::TECH-051", "TECH-999"],
                                 tests=[("tests/t50.py", ["REQ-050:AC-01"], "frontend")]),
        ("web", "REQ-053"): _req("ルートの方針に具体化される基準"),
        ("web", "REQ-060"): dict(title="ルートの別の方針に依存する基準", statements=[("AC-01", TEXT)], requires=["platform::TECH-061"],
                                 tests=[("tests/t60.py", ["REQ-060:AC-01"], "frontend")]),
        ("web", "TECH-063"): dict(title="ルートの方針が前提にする方針"),
        ("platform", "TECH-051"): dict(title="メンバーの基準を具体化する共通の方針", refines=["web::REQ-053"]),
        ("platform", "TECH-061"): dict(title="メンバーの方針を前提にする共通の方針", requires=["web::TECH-063"]),
    },
    # 向きに反するエッジの先に、型の不正（状態proposedのADRへのrequires）がある。
    "skip-type": {
        ("web", "REQ-070"): dict(title="別のメンバーに依存する基準", statements=[("AC-01", TEXT)], requires=["api::TECH-271"],
                                 tests=[("tests/t70.py", ["REQ-070:AC-01"], "frontend")]),
        ("api", "TECH-271"): dict(title="未承認の判断を前提にするAPI側の方針", requires=["ADR-272"]),
        ("api", "ADR-272"): dict(title="未承認の判断", status="proposed"),
    },
    # 向きに反するエッジ（ルートのREQ-030→メンバーのREQ-130）と、許可されるエッジ（REQ-130→REQ-030）から成る循環。
    "skip-cycle": {
        ("platform", "REQ-030"): _req("メンバーに依存する共通の基準", requires=["api::REQ-130"]),
        ("api", "REQ-130"): _req("共通の基準に依存するAPI側の基準", requires=["platform::REQ-030"]),
    },
    # 下方向の具体化。`api`のTECH-002が`web::REQ-001`を`refines`し（他のワークスペースの文書の`refines`）、`web`のTECH-003がその`api::TECH-002`を`refines`する
    # （起点ワークスペースの文書の、別のメンバーへの`refines`）。どちらも参照先は存在し、型の組も適合する。
    "downward": {
        ("web", "REQ-001"): dict(title="Web側の基準", statements=[("AC-01", TEXT)], tests=[("tests/t001.py", ["REQ-001:AC-01"], "frontend")]),
        ("api", "TECH-002"): dict(title="別のメンバーの基準を具体化するAPI側の方針", refines=["web::REQ-001"]),
        ("web", "TECH-003"): dict(title="別のメンバーの方針を具体化する方針", refines=["api::TECH-002"]),
    },
    # `verify`の起点のTASKの`requires`の範囲。TASK-001の`requires`で着く状態`done`のTASK-002（起点ワークスペースの文書）が、別のメンバーの状態`draft`の
    # REQ-900の規範文を`addresses`する（向きに反するが、型の組は適合する）。
    "task-scope": {
        ("web", "REQ-001"): dict(title="Web側の基準", statements=[("AC-01", TEXT)], tests=[("tests/t001.py", ["REQ-001:AC-01"], "frontend")]),
        ("web", "TASK-001"): dict(title="Web側の基準を実装する作業", addresses=["REQ-001:AC-01"], requires=["TASK-002"]),
        ("web", "TASK-002"): dict(title="別のメンバーの規範文を実装した先行する作業", status="done", addresses=["api::REQ-900:AC-01"]),
        ("api", "REQ-900"): _req("起草中のAPI側の基準", status="draft"),
    },
    # 重複の範囲。`web`のREQ-001が別のメンバーの`api::REQ-500`を`refines`し（向きに反する）、`api::REQ-500`が`TECH-600`を`requires`する。
    # `api`の`TECH-600`は2つのファイルにある（`DUPLICATE_FILES`）。
    "duplicate": {
        ("web", "REQ-001"): _req("別のメンバーを具体化する基準", refines=["api::REQ-500"]),
        ("api", "REQ-500"): _req("API側の基準", requires=["TECH-600"]),
        ("api", "TECH-600"): dict(title="API側の重複した方針"),
    },
}
# 置換の後継を逆向きに引く参照と、上方向だけで閉包に入る文書。`web::REQ-001`が`platform::TECH-100`を`requires`し（許可）、`platform::TECH-100`が`api::REQ-003`を
# `refines`する（ルートからメンバーへの違反だが、閉包に入った他のワークスペースの文書の`refines`なので`context`と`verify`は検査せずに辿る）。`api::REQ-003`は上方向だけで閉包に入る。
_UPWARD = {
    ("web", "REQ-001"): dict(title="ルートの方針に依存する基準", statements=[("AC-01", TEXT)], requires=["platform::TECH-100"],
                             tests=[("tests/t001.py", ["REQ-001:AC-01"], "frontend")]),
    ("platform", "TECH-100"): dict(title="メンバーの基準を具体化する共通の方針", refines=["api::REQ-003"]),
    ("api", "REQ-003"): _req("API側の基準"),
}
CORPORA.update({
    # 起点のTASKの`requires`で着く`web::REQ-002`（起点ワークスペースの文書）が、閉包の`api::REQ-003`を`supersedes`する（向きに反し、型の組は適合する）。
    "supersede-scope": {**_UPWARD,
                        ("web", "TASK-001"): dict(title="Web側の基準を実装する作業", addresses=["REQ-001:AC-01"], requires=["TASK-002"]),
                        ("web", "TASK-002"): dict(title="置き換える基準を実装した先行する作業", status="done", addresses=["REQ-002:AC-01"]),
                        ("web", "REQ-002"): _req("別のメンバーの基準を置き換える基準", supersedes=["api::REQ-003"])},
    # 閉包の外の`web::REQ-009`が、閉包の`api::REQ-003`を`supersedes`する（向きに反し、型の組は適合する）。
    "supersede-outside": {**_UPWARD, ("web", "REQ-009"): _req("別のメンバーの基準を置き換える基準", supersedes=["api::REQ-003"])},
    # 上方向の参照だけで閉包に入った`api::REQ-003`を、`web::TECH-005`が`refines`する（向きに反し、型の組は適合する）。
    "upward-only": {**_UPWARD, ("web", "TECH-005"): dict(title="別のメンバーの基準を具体化する方針", refines=["api::REQ-003"])},
    # 下方向の具体化文書`api::TECH-002`を、状態`draft`の`web::TECH-004`が`refines`する（目的`interpret`の`advisory`の取り込み）。
    "downward-draft": {
        ("web", "REQ-001"): _req("Web側の基準"),
        ("api", "TECH-002"): dict(title="別のメンバーの基準を具体化するAPI側の方針", refines=["web::REQ-001"]),
        ("web", "TECH-004"): dict(title="別のメンバーの方針を具体化する起草中の方針", status="draft", refines=["api::TECH-002"]),
    },
})
# `supersede-scope-cycle`は`supersede-scope`に、`api::REQ-003`が`web::REQ-002`を`supersedes`する逆向きのエッジを足す（どちらのエッジも検査しないので`supersedes`の循環になる）。
CORPORA["supersede-scope-cycle"] = {**CORPORA["supersede-scope"], ("api", "REQ-003"): _req("API側の基準", supersedes=["web::REQ-002"])}
# `supersede-outside-draft`と`supersede-outside-rejected`は、`supersede-outside`の`web::REQ-009`の状態を`draft`、`rejected`にする（許可された向きでも置換の後継にならない状態）。
CORPORA["supersede-outside-draft"] = {**_UPWARD, ("web", "REQ-009"): _req("別のメンバーの基準を置き換える起草中の基準", status="draft", supersedes=["api::REQ-003"])}
CORPORA["supersede-outside-rejected"] = {**_UPWARD, ("web", "REQ-009"): _req("別のメンバーの基準を置き換える不採用の基準", status="rejected", supersedes=["api::REQ-003"])}
# `supersede-cycle`は`supersede-outside`に、`api::REQ-003`が`web::REQ-009`を`supersedes`する逆向きのエッジを足す（向きに反するエッジを含めれば`supersedes`の循環になる）。
CORPORA["supersede-cycle"] = {**CORPORA["supersede-outside"], ("api", "REQ-003"): _req("API側の基準", supersedes=["web::REQ-009"])}
# 同じ文書を別のファイル名でもう1つ置く(ワークスペース, ローカルID) → ファイル名の語幹。
DUPLICATE_FILES = {"duplicate": {("api", "TECH-600"): "TECH-600-copy"}}
# `covers-refines`は`covers`に、別のメンバーの規範文を直接`refines`し、同じ規範文を`covers`するTECH-042を足す。
CORPORA["covers-refines"] = {**CORPORA["covers"], ("web", "TECH-042"): dict(
    title="別のメンバーを具体化して確かめる方針", statements=[("C-01", "入力を検証する")], refines=["api::REQ-201:AC-01"],
    tests=[("tests/t42.py", ["TECH-042:C-01", "api::REQ-201:AC-01"], "frontend")])}
# コマンドの定義を持つワークスペース（テスト対応を持つ文書のワークスペース）。
WITH_COMMANDS = {"covers": {"platform", "web", "api"}, "covers-refines": {"platform", "web", "api"}, "scope": {"web"}, "skip-type": {"web"},
                 "downward": {"web"}, "task-scope": {"web"}, "supersede-scope": {"web"}, "supersede-outside": {"web"}, "supersede-cycle": {"web"}, "supersede-scope-cycle": {"web"}, "supersede-outside-draft": {"web"}, "supersede-outside-rejected": {"web"},
                 "upward-only": {"web"}}


def status_of(local, spec):
    return spec.get("status") or {"task": "open", "decision": "accepted"}.get(kind_of(local), "approved")


def render(local, spec):
    """文書の(ファイルの全文, 正規化した本文)。"""
    kind = kind_of(local)
    head = f"---\nid: {local}\ntitle: {spec['title']}\nstatus: {status_of(local, spec)}\n"
    declared = [(key, spec[key]) for key in RELATIONS if spec.get(key)]
    if declared:
        head += "relations:\n" + "".join(f"  {key}: [{', '.join(values)}]\n" for key, values in declared)
    if spec.get("tests"):
        head += "tests:\n" + "".join(f"  - path: {path}\n    covers: [{', '.join(covers)}]\n    command: {command}\n"
                                     for path, covers, command in spec["tests"])
    lines = "".join(f"- [{local}:{label}] [ACTOR:TargetSystem] [ALWAYS] [MUST] [CONSTRAINT] {text}。\n"
                    for label, text in spec.get("statements", []))
    body = f"# {local} {spec['title']}\n\n"
    if kind == "requirement":
        body += f"## Intent\n\n{spec['title']}を定める。\n\n## Acceptance Criteria\n\n{lines}\n## Verification\n\nそれぞれのtestで確認する。\n"
    elif kind == "technical":
        body += f"## Context\n\n{spec['title']}を定める。\n"
        if lines:
            body += f"\n## Constraints\n\n{lines}"
    elif kind == "decision":
        body += "## Context\n\n判断の背景。\n\n## Decision\n\n方式を提案する。\n\n## Consequences\n\n承認までは強い関係の参照先にしない。\n"
    else:
        body += f"## Objective\n\n{spec['title']}を行う。\n"
    return head + "---\n\n" + body, body


def corpus_files(corpus):
    commands = WITH_COMMANDS.get(corpus, set())
    verify = 'verify:\n  commands:\n    {name}:\n      argv: ["/bin/true", "{{tests}}"]\n      cwd: .\n'
    files = {multi_reference.ROOT_CONFIG_PATH: multi_reference.root_config(MEMBERS)
             + (verify.format(name=COMMANDS["platform"]) if "platform" in commands else "")}
    for workspace, path in MEMBERS:
        files[f"{path}/.spec/bitz.yaml"] = (multi_reference.member_config(workspace, COMMANDS[workspace]) if workspace in commands
                                            else multi_reference.plain_config(workspace))
    for (workspace, local), spec in CORPORA[corpus].items():
        base = "" if workspace == ROOT else WORKSPACE_PATHS[workspace] + "/"
        files[f"{base}.spec/{DIRECTORY[kind_of(local)]}/{local}.md"] = render(local, spec)[0]
        copy_stem = DUPLICATE_FILES.get(corpus, {}).get((workspace, local))
        if copy_stem is not None:
            files[f"{base}.spec/{DIRECTORY[kind_of(local)]}/{copy_stem}.md"] = render(local, spec)[0]
        for path, _, _ in spec.get("tests", []):
            files[f"{base}{path}"] = TEST_BYTES.decode()
    return {name: text.encode() for name, text in files.items()}


# --- fixture ---------------------------------------------------------------------------------

def _case(corpus, cwd, argv, outcome, description, **extra):
    return dict(corpus=corpus, cwd=cwd, argv=argv, outcome=outcome, description=description, **extra)


CASES = {
    "MULTI-076-01": _case("member-member", ".", ["check", "--all-workspaces"], "failed",
                          "メンバーの文書が別のメンバーの文書と規範文をrefines、requires、addresses、supersedesで指すとき、checkはエッジごとにSPEC-MULTI-DIRECTION-001を返す"),
    "MULTI-076-02": _case("member-member", "apps/web", ["check", "TECH-011"], "failed",
                          "明示対象のcheckも別のメンバーへのrefinesをSPEC-MULTI-DIRECTION-001にし、そのエッジの先を完全検査の対象に入れない"),
    "MULTI-076-03": _case("member-member", "apps/web", ["context", "TECH-012", "--purpose", "interpret"], "failed",
                          "contextは起点の別のメンバーへのrequiresをSPEC-MULTI-DIRECTION-001にして失敗する", root="web::TECH-012"),
    "MULTI-076-04": _case("root-member", ".", ["check", "--all-workspaces"], "failed",
                          "ルートワークスペースの文書がメンバーを指すとき、checkはTASKのrequiresがTASKを指す参照を除いてSPEC-MULTI-DIRECTION-001を返す"),
    "MULTI-076-05": _case("root-member", ".", ["context", "TASK-003", "--purpose", "interpret"], "failed",
                          "ルートワークスペースのTASKのrequiresがメンバーのREQを指すとき、contextはSPEC-MULTI-DIRECTION-001で失敗する", root="platform::TASK-003"),
    "MULTI-076-06": _case("root-member", ".", ["context", "TASK-004", "--purpose", "interpret", "--detail", "compact"], "passed",
                          "対照: ルートワークスペースのTASKのrequiresがメンバーのTASKを指す参照は許し、閉包とcrossWorkspaceEdgesに含める", root="platform::TASK-004"),
    "MULTI-076-07": _case("allowed", ".", ["check", "--all-workspaces"], "passed",
                          "対照: メンバーからルートワークスペースへの強い関係、自身のIDで修飾した参照、どの向きのrelatedも、checkは許可する"),
    "MULTI-076-08": _case("allowed", "apps/web", ["context", "TECH-010", "--purpose", "interpret", "--detail", "compact"], "passed",
                          "対照: メンバーからルートワークスペースへのrefinesとrequiresは、contextの閉包とcrossWorkspaceEdgesに入る", root="web::TECH-010"),
    "MULTI-076-09": _case("priority", ".", ["check", "--all-workspaces"], "failed",
                          "別のメンバーを指すエッジは、参照先の不在、型の組の不適合、向きの順に主診断を1件だけ返す"),
    "MULTI-076-10": _case("priority", "apps/web", ["context", "TECH-022", "--purpose", "interpret"], "failed",
                          "contextでも、型の組が不適合で向きにも反するエッジはCTX-RELATION-TYPE-001だけを返す", root="web::TECH-022"),
    "MULTI-076-11": _case("covers-refines", ".", ["check", "--all-workspaces"], "failed",
                          "checkは、別のワークスペースの存在する規範文を向きに反してcoversする要素を直接のrefinesの有無によらずSPEC-MULTI-DIRECTION-001にし、不在の規範文と文書IDはSPEC-TEST-COVERAGE-001にする"),
    "MULTI-076-12": _case("covers-refines", ".", ["verify", "web::TECH-041"], "failed",
                          "verifyは、検証対象が使うテスト対応が別のメンバーの規範文をcoversするときSPEC-MULTI-DIRECTION-001で検証対象をfailedにし、テストを起動しない",
                          root="web::TECH-041"),
    "MULTI-076-13": _case("covers-refines", ".", ["verify", "web::TECH-042"], "failed",
                          "verifyは、起点の別のメンバーへのrefinesでコンテキストが失敗した検証対象のテスト対応を検査しない", root="web::TECH-042"),
    "MULTI-076-14": _case("covers-refines", ".", ["verify", "web::TECH-043"], "failed",
                          "verifyは、別のメンバーの不在の規範文をcoversする要素を向きより先にSPEC-TEST-COVERAGE-001にする", root="web::TECH-043"),
    "MULTI-076-15": _case("covers-refines", ".", ["verify", "platform::TECH-006"], "failed",
                          "verifyは、ルートワークスペースの文書のテスト対応がメンバーの規範文をcoversするときSPEC-MULTI-DIRECTION-001を返す", root="platform::TECH-006"),
    "MULTI-076-16": _case("covers", ".", ["verify", "--all-workspaces"], "failed",
                          "全体のverifyは、covers の向きの違反とcoversの不正を検証対象ごとに返し、独立した検証対象のテスト割当てを実行する"),
    "MULTI-076-17": _case("scope", "apps/web", ["check", "--full"], "failed",
                          "checkは、閉包に入った他のワークスペースの文書を完全検査し、そのrefinesとrequiresの向きの違反を返す"),
    "MULTI-076-18": _case("scope", "apps/web", ["context", "REQ-050", "--purpose", "interpret"], "failed",
                          "contextは、閉包に入った他のワークスペースの文書のrefinesの向きを検査せず、ほかの診断だけを返す", root="web::REQ-050"),
    "MULTI-076-19": _case("scope", "apps/web", ["context", "REQ-060", "--purpose", "interpret"], "failed",
                          "contextは、閉包に入った他のワークスペースの文書の、閉包を構成するrequiresの向きを検査する", root="web::REQ-060"),
    "MULTI-076-20": _case("scope", ".", ["verify", "web::REQ-050"], "failed",
                          "verifyは、閉包に入った他のワークスペースの文書のrefinesの向きを検査せず、ほかの診断だけを返す", root="web::REQ-050"),
    "MULTI-076-21": _case("scope", ".", ["verify", "web::REQ-060"], "failed",
                          "verifyは、閉包に入った他のワークスペースの文書の、閉包を構成するrequiresの向きを検査する", root="web::REQ-060"),
    "MULTI-076-22": _case("skip-type", "apps/web", ["context", "REQ-070", "--purpose", "interpret"], "failed",
                          "contextは向きに反するエッジの先を辿らず、その先の型の不正を返さない", root="web::REQ-070"),
    "MULTI-076-23": _case("skip-type", ".", ["verify", "web::REQ-070"], "failed",
                          "verifyは向きに反するエッジの先を辿らず、その先の型の不正を返さない", root="web::REQ-070"),
    "MULTI-076-24": _case("skip-cycle", ".", ["context", "REQ-030", "--purpose", "interpret"], "failed",
                          "contextは向きに反するエッジを介した循環をCTX-CYCLE-001にしない", root="platform::REQ-030"),
    "MULTI-076-25": _case("skip-cycle", "services/api", ["context", "REQ-130", "--purpose", "interpret"], "failed",
                          "contextは、閉包に入った他のワークスペースの文書のrequiresの向きの違反を返し、そのエッジを介した循環をCTX-CYCLE-001にしない",
                          root="api::REQ-130"),
    "MULTI-076-26": _case("skip-cycle", ".", ["check", "--all-workspaces"], "failed",
                          "checkも、向きに反するエッジを循環の検査に含めない"),
    "MULTI-076-27": _case("downward", "apps/web", ["context", "REQ-001", "--purpose", "interpret"], "failed",
                          "contextは、起点ワークスペースの文書が閉包の文書を向きに反してrefinesする下方向の具体化をSPEC-MULTI-DIRECTION-001にし、"
                          "その文書を閉包に含めない", root="web::REQ-001"),
    "MULTI-076-28": _case("downward", "apps/web", ["verify", "REQ-001"], "failed",
                          "verifyも、作業ワークスペースの文書が閉包の文書を向きに反してrefinesする下方向の具体化をSPEC-MULTI-DIRECTION-001にする",
                          root="web::REQ-001"),
    "MULTI-076-29": _case("task-scope", "apps/web", ["verify", "TASK-001"], "blocked",
                          "verifyの起点のTASKのrequiresで着く文書は、起点ワークスペースの文書でもrequiresだけの向きを検査し、addressesの先のdraftの文書をCTX-STATE-001にする",
                          root="web::TASK-001"),
    "MULTI-076-30": _case("task-scope", "apps/web", ["context", "TASK-001", "--purpose", "verify"], "blocked",
                          "目的verifyのcontextも、起点のTASKのrequiresで着く文書のaddressesの向きを検査せず、その先のdraftの文書をCTX-STATE-001にする",
                          root="web::TASK-001"),
    "MULTI-076-31": _case("duplicate", "apps/web", ["context", "REQ-001", "--purpose", "interpret"], "failed",
                          "contextは、向きに反するエッジの先にある重複した文書IDを、閉包を作るときに辿るIDに含めない", root="web::REQ-001"),
    "MULTI-076-32": _case("duplicate", "apps/web", ["check", "REQ-001"], "failed",
                          "checkは、向きに反するエッジの先にある他のワークスペースの重複した文書IDを、閉包で辿る重複として返さない"),
    "MULTI-076-33": _case("member-member", "apps/web", ["check", "--full"], "failed",
                          "checkの強い関係の閉包は、向きに反するエッジの先の他のワークスペースの文書を完全検査の対象に入れない"),
    "MULTI-076-34": _case("supersede-scope", "apps/web", ["verify", "TASK-001"], "blocked",
                          "verifyの起点のTASKのrequiresで着く起点ワークスペースの文書のsupersedesは向きを検査せず、閉包の文書の後継としてCTX-STATE-SUPERSEDED-001にする",
                          root="web::TASK-001"),
    "MULTI-076-35": _case("supersede-outside", "apps/web", ["context", "REQ-001", "--purpose", "interpret"], "failed",
                          "contextは、閉包の外の起点ワークスペースの文書が閉包の文書を向きに反してsupersedesする参照をSPEC-MULTI-DIRECTION-001にし、後継として扱わない",
                          root="web::REQ-001"),
    "MULTI-076-36": _case("supersede-outside", "apps/web", ["verify", "REQ-001"], "failed",
                          "verifyも、閉包の外の作業ワークスペースの文書が閉包の文書を向きに反してsupersedesする参照をSPEC-MULTI-DIRECTION-001にし、後継として扱わない",
                          root="web::REQ-001"),
    "MULTI-076-37": _case("supersede-cycle", "apps/web", ["context", "REQ-001", "--purpose", "interpret"], "failed",
                          "contextは、向きに反するsupersedesを循環の検査に含めず、それを介したsupersedesの循環を返さない", root="web::REQ-001"),
    "MULTI-076-38": _case("downward-draft", "apps/web", ["context", "REQ-001", "--purpose", "interpret"], "failed",
                          "目的interpretのcontextは、起点ワークスペースのdraftの文書が下方向に辿る閉包の文書を向きに反してrefinesする参照をSPEC-MULTI-DIRECTION-001にし、"
                          "advisoryとして取り込まない", root="web::REQ-001"),
    "MULTI-076-39": _case("upward-only", "apps/web", ["context", "REQ-001", "--purpose", "interpret", "--detail", "compact"], "passed",
                          "contextは、上方向の参照だけで閉包に入った文書を起点ワークスペースの文書が向きに反してrefinesする参照を検査しない", root="web::REQ-001"),
    "MULTI-076-40": _case("upward-only", "apps/web", ["verify", "REQ-001"], "passed",
                          "verifyは、上方向の参照だけで閉包に入った文書を作業ワークスペースの文書が向きに反してrefinesする参照を検査しない", root="web::REQ-001"),
    "MULTI-076-41": _case("upward-only", ".", ["check", "--all-workspaces"], "failed",
                          "対照: 全体のcheckは、上方向の参照だけで閉包に入る文書へのrefinesと、閉包の他のワークスペースの文書のrefinesの向きの違反を返す"),
    "MULTI-076-42": _case("supersede-scope-cycle", "apps/web", ["verify", "TASK-001"], "failed",
                          "verifyは、起点のTASKのrequiresで着く文書と閉包の文書が互いにsupersedesする循環を、閉包の文書の宣言のCTX-CYCLE-001と、"
                          "双方のCTX-STATE-SUPERSEDED-001にする", root="web::TASK-001"),
    "MULTI-076-43": _case("supersede-outside-draft", "apps/web", ["verify", "REQ-001"], "failed",
                          "verifyは、閉包の外の作業ワークスペースの状態draftの文書が閉包の文書を向きに反してsupersedesする宣言も、状態を問わずSPEC-MULTI-DIRECTION-001にする",
                          root="web::REQ-001"),
    "MULTI-076-44": _case("supersede-outside-rejected", "apps/web", ["context", "REQ-001", "--purpose", "interpret"], "failed",
                          "contextは、閉包の外の起点ワークスペースの状態rejectedの文書が閉包の文書を向きに反してsupersedesする宣言も、状態を問わずSPEC-MULTI-DIRECTION-001にする",
                          root="web::REQ-001"),
}
RESULT_FILES = {"check": "expected/check.json", "context": "expected/context.json", "verify": "expected/verify.json"}
EXIT = {"passed": 0, "failed": 1, "blocked": 2}


def operation(identifier):
    return CASES[identifier]["argv"][0]


def reviewed_inputs(identifier):
    return corpus_files(CASES[identifier]["corpus"])


def reviewed_manifest(identifier):
    case = CASES[identifier]
    argv = list(case["argv"]) + (["--base", "HEAD"] if operation(identifier) == "check" else []) + ["--format", "json"]
    return {
        "fixtureId": identifier, "description": case["description"],
        "setup": {"git": True, "baseCommit": {"message": "base", "paths": ["."]}, "operations": []},
        "invocation": {"runner": "bitz", "cwd": case["cwd"], "argv": argv, "env": {}},
        "expect": {"status": case["outcome"], "exitCode": EXIT[case["outcome"]], "stdout": "json",
                   "resultFile": RESULT_FILES[operation(identifier)], "reportFileCount": 0},
    }


# --- 診断（レビュー済みのリテラル） -----------------------------------------------------------------

def path_of(local):
    return f".spec/{DIRECTORY[kind_of(local)]}/{local}.md"


def direction(workspace, local, relation, evidence):
    """関係のエッジの`SPEC-MULTI-DIRECTION-001`。文言は出力文言のレビュー記録の承認済みの対応表（参照元がメンバーかルートかで文型を分ける）。"""
    target = evidence.partition("::")[0]
    if workspace == ROOT:
        summary = f"ルートワークスペースからメンバー{target}への関係型{relation}は許可されません"
    else:
        summary = f"メンバーから別のメンバー{target}への関係型{relation}は許可されません"
    return {"code": "SPEC-MULTI-DIRECTION-001", "severity": "error", "resultStatus": "failed", "summary": summary,
            "source": {"kind": "file", "workspaceId": workspace, "path": path_of(local), "key": f"relations.{relation}"},
            "evidence": evidence, "suggestedAction": DIRECTION_ACTION}


def direction_covers(workspace, local, index, evidence):
    target = evidence.partition("::")[0]
    if workspace == ROOT:
        summary = f"ルートワークスペースからメンバー{target}の規範文をフィールドcoversに指定できません"
    else:
        summary = f"メンバーから別のメンバー{target}の規範文をフィールドcoversに指定できません"
    return {"code": "SPEC-MULTI-DIRECTION-001", "severity": "error", "resultStatus": "failed", "summary": summary,
            "source": {"kind": "file", "workspaceId": workspace, "path": path_of(local), "key": f"tests[{index}].covers"},
            "evidence": evidence, "suggestedAction": DIRECTION_ACTION}


def missing(workspace, local, relation, evidence):
    return {"code": "SPEC-RELATION-MISSING-001", "severity": "error", "resultStatus": "failed", "summary": MISSING_SUMMARY,
            "source": {"kind": "file", "workspaceId": workspace, "path": path_of(local), "key": f"relations.{relation}"},
            "evidence": evidence}


def type_error(workspace, local, relation, evidence, summary):
    return {"code": "CTX-RELATION-TYPE-001", "severity": "error", "resultStatus": "failed", "summary": summary,
            "source": {"kind": "file", "workspaceId": workspace, "path": path_of(local), "key": f"relations.{relation}"},
            "evidence": evidence}


def inapplicable(workspace, local, status, purpose):
    """診断レジストリの`CTX-STATE-INAPPLICABLE`（`CTX-STATE-001`、`blocked`）。発生元は適用できない文書のファイル（`key`なし）、`summary`はADR-062 Decision 2の
    文型を修飾IDで書く（`MULTI-047-01`と同じ）。"""
    return {"code": "CTX-STATE-001", "severity": "error", "resultStatus": "blocked",
            "summary": f"{workspace}::{local}は状態{status}のため目的{purpose}に適用できません",
            "source": {"kind": "file", "workspaceId": workspace, "path": path_of(local)}}


def superseded(workspace, local, successor, root=False):
    """診断レジストリの`CTX-STATE-SUPERSEDED`（`CTX-STATE-SUPERSEDED-001`、`blocked`。`CTX-STATE-INAPPLICABLE`と同じ形）。文言は承認済みの`起点{id}は{後継}に置換されています`と
    `依存先{id}は{後継}に置換されています`（複合ワークスペースでは修飾ID。`MULTI-038-20`、`SINGLE-052-02`）。発生元は置換された文書のファイル。"""
    label = "起点" if root else "依存先"
    return {"code": "CTX-STATE-SUPERSEDED-001", "severity": "error", "resultStatus": "blocked",
            "summary": f"{label}{workspace}::{local}は{successor}に置換されています",
            "source": {"kind": "file", "workspaceId": workspace, "path": path_of(local)}}


def coverage(workspace, local, index, evidence):
    return {"code": "SPEC-TEST-COVERAGE-001", "severity": "error", "resultStatus": "failed", "summary": COVERAGE_SUMMARY,
            "source": {"kind": "file", "workspaceId": workspace, "path": path_of(local), "key": f"tests[{index}].covers"},
            "evidence": evidence}


# 全体の`check`のワークスペースごとの(完全検査した文書数, 規範文数, 診断)。並びは発生元の`path`の辞書順、同じ`path`は宣言の順。
CHECK_ALL = {
    "MULTI-076-01": {"platform": (1, 1, []), "api": (1, 1, []), "web": (4, 1, [
        direction("web", "REQ-014", "supersedes", "api::REQ-201"),
        direction("web", "TASK-013", "addresses", "api::REQ-201:AC-01"),
        direction("web", "TECH-011", "refines", "api::REQ-201"),
        direction("web", "TECH-012", "requires", "api::REQ-201")])},
    "MULTI-076-04": {"platform": (5, 2, [
        direction("platform", "REQ-002", "refines", "web::REQ-101"),
        direction("platform", "REQ-007", "supersedes", "web::REQ-101"),
        direction("platform", "TASK-003", "requires", "web::REQ-101"),
        direction("platform", "TASK-006", "addresses", "web::REQ-101:AC-01")]), "api": (0, 0, []), "web": (2, 1, [])},
    "MULTI-076-07": {"platform": (4, 2, []), "api": (1, 1, []), "web": (5, 2, [])},
    "MULTI-076-09": {"platform": (0, 0, []), "api": (2, 0, []), "web": (3, 1, [
        type_error("web", "REQ-023", "refines", "api::TECH-202", "REQからTECHへの関係型refinesは許可されません"),
        missing("web", "TECH-021", "refines", "api::REQ-999"),
        type_error("web", "TECH-022", "requires", "api::ADR-201", "TECHから状態proposedのADRへの関係型requiresは許可されません")])},
    "MULTI-076-11": {"platform": (1, 1, [direction_covers("platform", "TECH-006", 0, "web::REQ-101:AC-01")]), "api": (1, 1, []), "web": (5, 5, [
        direction_covers("web", "TECH-041", 0, "api::REQ-201:AC-01"),
        direction("web", "TECH-042", "refines", "api::REQ-201:AC-01"),
        direction_covers("web", "TECH-042", 0, "api::REQ-201:AC-01"),
        coverage("web", "TECH-043", 0, "api::REQ-201:AC-99"),
        coverage("web", "TECH-044", 0, "api::REQ-201")])},
    "MULTI-076-26": {"platform": (1, 1, [direction("platform", "REQ-030", "requires", "api::REQ-130")]), "api": (1, 1, []), "web": (0, 0, [])},
    "MULTI-076-41": {"platform": (1, 0, [direction("platform", "TECH-100", "refines", "api::REQ-003")]), "api": (1, 1, []),
                     "web": (2, 1, [direction("web", "TECH-005", "refines", "api::REQ-003")])},
}
# 単独の`check`の(作業ワークスペース, 完全検査した文書, 規範文数, 診断)。
CHECK_ONE = {
    "MULTI-076-02": ("web", ["web::TECH-011"], 0, [direction("web", "TECH-011", "refines", "api::REQ-201")]),
    "MULTI-076-17": ("web", ["platform::TECH-051", "platform::TECH-061", "web::REQ-050", "web::REQ-053", "web::REQ-060", "web::TECH-063"], 3, [
        direction("platform", "TECH-051", "refines", "web::REQ-053"),
        direction("platform", "TECH-061", "requires", "web::TECH-063"),
        missing("web", "REQ-050", "requires", "TECH-999")]),
    "MULTI-076-32": ("web", ["web::REQ-001"], 1, [direction("web", "REQ-001", "refines", "api::REQ-500")]),
    "MULTI-076-33": ("web", ["web::REQ-014", "web::TASK-013", "web::TECH-011", "web::TECH-012"], 1, [
        direction("web", "REQ-014", "supersedes", "api::REQ-201"),
        direction("web", "TASK-013", "addresses", "api::REQ-201:AC-01"),
        direction("web", "TECH-011", "refines", "api::REQ-201"),
        direction("web", "TECH-012", "requires", "api::REQ-201")]),
}
# 失敗または遮断する`context`と`verify`（単独）の検証対象の診断。結果の状態は`CASES`の`outcome`。
FAILED = {
    "MULTI-076-03": [direction("web", "TECH-012", "requires", "api::REQ-201")],
    "MULTI-076-05": [direction("platform", "TASK-003", "requires", "web::REQ-101")],
    "MULTI-076-10": [type_error("web", "TECH-022", "requires", "api::ADR-201", "TECHから状態proposedのADRへの関係型requiresは許可されません")],
    "MULTI-076-12": [direction_covers("web", "TECH-041", 0, "api::REQ-201:AC-01")],
    "MULTI-076-13": [direction("web", "TECH-042", "refines", "api::REQ-201:AC-01")],
    "MULTI-076-14": [coverage("web", "TECH-043", 0, "api::REQ-201:AC-99")],
    "MULTI-076-15": [direction_covers("platform", "TECH-006", 0, "web::REQ-101:AC-01")],
    "MULTI-076-18": [missing("web", "REQ-050", "requires", "TECH-999")],
    "MULTI-076-19": [direction("platform", "TECH-061", "requires", "web::TECH-063")],
    "MULTI-076-20": [missing("web", "REQ-050", "requires", "TECH-999")],
    "MULTI-076-21": [direction("platform", "TECH-061", "requires", "web::TECH-063")],
    "MULTI-076-22": [direction("web", "REQ-070", "requires", "api::TECH-271")],
    "MULTI-076-23": [direction("web", "REQ-070", "requires", "api::TECH-271")],
    "MULTI-076-24": [direction("platform", "REQ-030", "requires", "api::REQ-130")],
    "MULTI-076-25": [direction("platform", "REQ-030", "requires", "api::REQ-130")],
    "MULTI-076-27": [direction("web", "TECH-003", "refines", "api::TECH-002")],
    "MULTI-076-28": [direction("web", "TECH-003", "refines", "api::TECH-002")],
    "MULTI-076-29": [inapplicable("api", "REQ-900", "draft", "verify")],
    "MULTI-076-30": [inapplicable("api", "REQ-900", "draft", "verify")],
    "MULTI-076-31": [direction("web", "REQ-001", "refines", "api::REQ-500")],
    "MULTI-076-34": [superseded("api", "REQ-003", "web::REQ-002")],
    "MULTI-076-35": [direction("web", "REQ-009", "supersedes", "api::REQ-003")],
    "MULTI-076-36": [direction("web", "REQ-009", "supersedes", "api::REQ-003")],
    "MULTI-076-37": [direction("web", "REQ-009", "supersedes", "api::REQ-003")],
    "MULTI-076-38": [direction("web", "TECH-004", "refines", "api::TECH-002")],
    "MULTI-076-43": [direction("web", "REQ-009", "supersedes", "api::REQ-003")],
    "MULTI-076-44": [direction("web", "REQ-009", "supersedes", "api::REQ-003")],
    "MULTI-076-42": [{"code": "CTX-CYCLE-001", "severity": "error", "resultStatus": "failed", "summary": "関係型supersedesに禁止された循環があります",
                      "source": {"kind": "file", "workspaceId": "api", "path": ".spec/requirements/REQ-003.md", "key": "relations.supersedes"}},
                     superseded("api", "REQ-003", "web::REQ-002"), superseded("web", "REQ-002", "api::REQ-003")],
}
# コンテキストが完成し、テスト対応の検査で失敗する`verify`の検証対象（`contextDigest`と規範文を保つ）。
COVERS_FAILED = {"MULTI-076-12", "MULTI-076-14", "MULTI-076-15"}
# 成功する`context`の文書（距離、種別、修飾IDの順）: (ID, 役割, reachedBy)と、横断のエッジ。
PASSED_CONTEXT = {
    "MULTI-076-06": ([("platform::TASK-004", "root", ["root"]), ("web::TASK-102", "work", ["requires:platform::TASK-004"])],
                     [("platform::TASK-004", "requires", "web::TASK-102")]),
    "MULTI-076-08": ([("web::TECH-010", "root", ["root"]), ("platform::REQ-001", "refinement", ["refines:web::TECH-010"]),
                      ("platform::TECH-002", "constraint", ["requires:web::TECH-010"])],
                     [("web::TECH-010", "refines", "platform::REQ-001:AC-01"), ("web::TECH-010", "requires", "platform::TECH-002")]),
    # 向きを検査しない`platform::TECH-100`の`refines`は、従来どおり辿って収録する（§4.2、§6）。
    "MULTI-076-39": ([("web::REQ-001", "root", ["root"]), ("platform::TECH-100", "constraint", ["requires:web::REQ-001"]),
                      ("api::REQ-003", "refinement", ["refines:platform::TECH-100"])],
                     [("platform::TECH-100", "refines", "api::REQ-003"), ("web::REQ-001", "requires", "platform::TECH-100")]),
}
# 成功する単独の`verify`: 閉包の文書、横断のエッジ、対象規範文、テスト割当て（ID → (テストのパス, covers)）。
PASSED_VERIFY = {
    "MULTI-076-40": dict(closure=["web::REQ-001", "platform::TECH-100", "api::REQ-003"],
                         edges=[("platform::TECH-100", "refines", "api::REQ-003"), ("web::REQ-001", "requires", "platform::TECH-100")],
                         statements=["web::REQ-001:AC-01"], commands={"web::frontend": (["tests/t001.py"], ["web::REQ-001:AC-01"])}),
}
# 全体の`verify`（`MULTI-076-16`）の検証対象: 状態、規範文、bindingRefs、診断。ハッシュ値は、コンテキストが完成する検証対象が持つ。
VERIFY_ALL = {
    "platform::TECH-006": ("failed", ["platform::TECH-006:C-01"], [], [direction_covers("platform", "TECH-006", 0, "web::REQ-101:AC-01")]),
    "api::REQ-201": ("passed", ["api::REQ-201:AC-01"], ["api::backend"], []),
    "web::REQ-101": ("passed", ["web::REQ-101:AC-01"], ["web::frontend"], []),
    "web::TECH-041": ("failed", ["web::TECH-041:C-01"], [], [direction_covers("web", "TECH-041", 0, "api::REQ-201:AC-01")]),
    "web::TECH-043": ("failed", ["web::TECH-043:C-01"], [], [coverage("web", "TECH-043", 0, "api::REQ-201:AC-99")]),
    "web::TECH-044": ("failed", ["web::TECH-044:C-01"], [], [coverage("web", "TECH-044", 0, "api::REQ-201")]),
}
VERIFY_ALL_COMMANDS = {"api::backend": (["tests/t201.py"], ["api::REQ-201:AC-01"]), "web::frontend": (["tests/t101.py"], ["web::REQ-101:AC-01"])}


# --- ハッシュ値の参照計算A（文書の表から組み立てるリテラル） ---------------------------------------------

def _qualified(workspace, reference):
    return reference if "::" in reference else f"{workspace}::{reference}"


def _material(corpus, name, existing):
    """文書1件の材料。関係と`covers`は修飾IDにそろえ、`strongRelations`は参照先が存在する強い関係だけを持つ（正規化仕様 §3）。"""
    workspace, _, local = name.partition("::")
    spec = CORPORA[corpus][(workspace, local)]
    status = status_of(local, spec)
    relations = {key: sorted(_qualified(workspace, value) for value in spec.get(key, [])) for key in RELATIONS}
    strong = sorted({(key, target) for key in STRONG for target in relations[key] if multi_crosscheck.owner(target) in existing})
    tests = sorted(({"path": path, "covers": sorted(_qualified(workspace, value) for value in covers), "command": command}
                    for path, covers, command in spec.get("tests", [])),
                   key=lambda item: (item["path"], item["command"] is not None, item["command"] or "", item["covers"]))
    return {
        "id": name, "workspaceId": workspace, "kind": kind_of(local), "status": status, "applicability": "applicable",
        "frontmatter": {"id": name, "title": spec["title"], "status": status, "relations": relations, "implements": [],
                        "tests": tests, "verify": None, "changes": []},
        "bodyText": render(local, spec)[1],
        "statements": sorted((verify_fixtures.statement_material(f"{name}:{label}", text) for label, text in spec.get("statements", [])),
                             key=lambda item: item["id"]),
        "strongRelations": [{"relation": key, "target": target} for key, target in strong],
    }


def literal_material(identifier, target, closure, edges, purpose):
    """目的`purpose`のハッシュ値の材料（参照計算A）。`closure`は閉包の文書、`edges`は横断のエッジ（`(source, relation, target)`）。"""
    corpus = CASES[identifier]["corpus"]
    existing = {f"{workspace}::{local}" for workspace, local in CORPORA[corpus]}
    request = target.partition("::")[0]
    reached = sorted({name.partition("::")[0] for name in closure})
    commands, timeouts = [], []
    if purpose == "verify":
        for workspace in reached:
            used = sorted({command for name in closure if name.partition("::")[0] == workspace
                           for _, _, command in CORPORA[corpus][tuple(name.split("::"))].get("tests", [])})
            if used:
                timeouts.append({"workspaceId": workspace, "timeoutSeconds": 300})
                commands += [{"workspaceId": workspace, "name": name, "argv": ["/bin/true", "{tests}"], "cwd": "."} for name in used]
    return {
        "digestVersion": "1.0", "specSchemaVersion": "1.0", "earsAiVersion": "1.0", "resolverVersion": "1.0",
        "purpose": purpose, "requestWorkspaceId": request, "roots": [target],
        "workspaces": [{"id": name, "path": WORKSPACE_PATHS[name]} for name in [request, *sorted(set(reached) - {request})]],
        "documents": sorted((_material(corpus, name, existing) for name in closure), key=lambda item: item["id"]),
        "crossWorkspaceEdges": [{"relation": relation, "source": source, "target": reference} for source, relation, reference in sorted(edges)],
        "settings": {"workspaces": [{"id": name, "schemaVersion": "1.0", "earsAi": "1.0", "language": "ja"} for name in reached],
                     "context": {"maxDocuments": 20, "maxBytes": 131072}, "verifyTimeouts": timeouts, "commands": commands},
    }


def context_material(identifier):
    documents, edges = PASSED_CONTEXT[identifier]
    return literal_material(identifier, CASES[identifier]["root"], [name for name, _, _ in documents], edges, "interpret")


def verify_material(identifier, target):
    """コンテキストが完成する`verify`の検証対象のハッシュ値の材料。`PASSED_VERIFY`のほかは、閉包が関係を持たない起点1件だけである。"""
    if identifier in PASSED_VERIFY:
        return literal_material(identifier, target, PASSED_VERIFY[identifier]["closure"], PASSED_VERIFY[identifier]["edges"], "verify")
    return literal_material(identifier, target, [target], [], "verify")


def literal_digest(material):
    return digest_reference.digest(digest_reference.canonical_bytes(material))


# --- 期待結果 ---------------------------------------------------------------------------------

def revision(check=False):
    return {"base": COMMIT, "commit": COMMIT, "dirty": False} if check else {"commit": COMMIT, "dirty": False}


def workspace_entry(workspace):
    return {"id": workspace, "path": WORKSPACE_PATHS[workspace]}


def empty_coverage():
    return {**{name: {key: [] for key in ("total", "addressed", "tested", "unaddressed", "untested")} for name in ("must", "should", "may")},
            "adjacent": []}


def check_all_result(identifier):
    workspaces = []
    for workspace in ORDER:
        documents, statements, diagnostics = CHECK_ALL[identifier][workspace]
        workspaces.append({"id": workspace, "path": WORKSPACE_PATHS[workspace], "status": "failed" if diagnostics else "passed",
                           "checkedDocumentCount": documents, "checkedStatementCount": statements, "durationMs": 0,
                           "diagnostics": copy.deepcopy(diagnostics)})
    return {"schemaVersion": "1.0", "operation": "check", "scope": "all-workspaces", "status": CASES[identifier]["outcome"],
            "multiWorkspace": {"id": ROOT, "path": "."}, "workspaces": workspaces, "revision": revision(True), "durationMs": 0,
            "diagnostics": []}


def check_one_result(identifier):
    workspace, documents, statements, diagnostics = CHECK_ONE[identifier]
    scope = "full" if "--full" in CASES[identifier]["argv"] else "selected"
    return {"schemaVersion": "1.0", "operation": "check", "scope": scope, "status": CASES[identifier]["outcome"],
            "workspace": workspace_entry(workspace), "revision": revision(True), "checkedDocumentCount": len(documents),
            "checkedStatementCount": statements, "durationMs": 0, "diagnostics": copy.deepcopy(diagnostics)}


def purpose_of(identifier):
    argv = CASES[identifier]["argv"]
    return argv[argv.index("--purpose") + 1]


def unresolved_count(diagnostics):
    """`resolution.unresolvedStrongRelations`。参照切れ、型の不適合、向きの違反のエッジは、閉包へ解決できない強い関係として数える
    （向きに反すると判定したエッジを型の組の不適合と同じく数えることは、複合ワークスペース仕様 §4.2の2026-12-05の追記が定める）。状態の診断は数えない。"""
    return sum(1 for item in diagnostics if item["code"] in {"SPEC-RELATION-MISSING-001", "CTX-RELATION-TYPE-001", "SPEC-MULTI-DIRECTION-001"})


def failed_context_result(identifier):
    case = CASES[identifier]
    request = case["root"].partition("::")[0]
    diagnostics = FAILED[identifier]
    return {
        "schemaVersion": "1.0", "operation": "context", "status": case["outcome"], "purpose": purpose_of(identifier),
        "workspace": workspace_entry(request), "roots": [case["root"]], "contextDigest": None, "revision": revision(),
        "resolution": {"complete": False, "documentCount": 0, "unresolvedStrongRelations": unresolved_count(diagnostics),
                       "workspaces": [workspace_entry(request)], "crossWorkspaceEdges": []},
        "projection": {"detail": "standard", "expanded": []}, "documents": [], "constraintLedger": {"statements": []},
        "coverage": empty_coverage(), "durationMs": 0, "diagnostics": copy.deepcopy(diagnostics),
    }


def passed_context_result(identifier):
    case = CASES[identifier]
    documents, edges = PASSED_CONTEXT[identifier]
    request = case["root"].partition("::")[0]
    shown = []
    for name, role, reached in documents:
        workspace, _, local = name.partition("::")
        entry = alias.bundle_document(name, workspace, kind_of(local), role, path_of(local), reached, "reference")
        entry["status"] = status_of(local, CORPORA[case["corpus"]][(workspace, local)])
        shown.append(entry)
    reached_workspaces = sorted({name.partition("::")[0] for name, _, _ in documents} - {request})
    return {
        "schemaVersion": "1.0", "operation": "context", "status": "passed", "purpose": purpose_of(identifier),
        "workspace": workspace_entry(request), "roots": [case["root"]], "contextDigest": literal_digest(context_material(identifier)),
        "revision": revision(),
        "resolution": {"complete": True, "documentCount": len(documents), "unresolvedStrongRelations": 0,
                       "workspaces": [workspace_entry(request)] + [workspace_entry(name) for name in reached_workspaces],
                       "crossWorkspaceEdges": [{"relation": relation, "source": source, "target": target} for source, relation, target in edges]},
        "projection": {"detail": "compact", "expanded": []}, "documents": shown, "constraintLedger": {"statements": []},
        "coverage": empty_coverage(), "durationMs": 0, "diagnostics": [],
    }


def verify_one_result(identifier):
    case = CASES[identifier]
    target = case["root"]
    if identifier in PASSED_VERIFY:
        wanted = PASSED_VERIFY[identifier]
        commands = [verify_fixtures.command_result(*binding.split("::"), "/bin/true", tests, covers)
                    for binding, (tests, covers) in sorted(wanted["commands"].items())]
        return {
            "schemaVersion": "1.0", "operation": "verify", "status": "passed", "scope": "selected",
            "workspace": workspace_entry(target.partition("::")[0]),
            "targetResults": [verify_fixtures.target(target, "passed", literal_digest(verify_material(identifier, target)), wanted["statements"],
                                                     sorted(wanted["commands"]))],
            "revision": revision(), "commands": commands, "durationMs": 0, "diagnostics": [],
        }
    if identifier in COVERS_FAILED:
        workspace, _, local = target.partition("::")
        spec = CORPORA[case["corpus"]][(workspace, local)]
        context_digest = literal_digest(verify_material(identifier, target))
        statements = [f"{target}:{label}" for label, _ in spec.get("statements", [])]
    else:
        context_digest, statements = None, []
    return {
        "schemaVersion": "1.0", "operation": "verify", "status": case["outcome"], "scope": "selected",
        "workspace": workspace_entry(target.partition("::")[0]),
        "targetResults": [{"target": target, "status": case["outcome"], "contextDigest": context_digest, "statements": statements,
                           "bindingRefs": [], "diagnostics": copy.deepcopy(FAILED[identifier])}],
        "revision": revision(), "commands": [], "durationMs": 0, "diagnostics": [],
    }


def verify_all_result(identifier):
    workspaces = []
    for workspace in ORDER:
        targets = []
        for target in sorted(name for name in VERIFY_ALL if name.partition("::")[0] == workspace):
            status, statements, bindings, diagnostics = VERIFY_ALL[target]
            context_digest = literal_digest(verify_material(identifier, target))
            targets.append(verify_fixtures.target(target, status, context_digest, statements, bindings, diagnostics))
        commands = [verify_fixtures.command_result(owner, name, "/bin/true", tests, covers)
                    for (owner, name), (tests, covers) in ((tuple(binding.split("::")), value) for binding, value in VERIFY_ALL_COMMANDS.items())
                    if owner == workspace]
        statuses = [entry["status"] for entry in targets]
        workspaces.append(verify_fixtures.workspace_result(workspace, WORKSPACE_PATHS[workspace],
                                                           "failed" if "failed" in statuses else "passed", targets=targets, commands=commands))
    return {"schemaVersion": "1.0", "operation": "verify", "scope": "all-workspaces", "status": "failed",
            "multiWorkspace": {"id": ROOT, "path": "."}, "workspaces": workspaces, "revision": revision(), "durationMs": 0, "diagnostics": []}


def reviewed_result(identifier):
    op = operation(identifier)
    if op == "check":
        return check_all_result(identifier) if "--all-workspaces" in CASES[identifier]["argv"] else check_one_result(identifier)
    if op == "context":
        return passed_context_result(identifier) if identifier in PASSED_CONTEXT else failed_context_result(identifier)
    return verify_all_result(identifier) if "--all-workspaces" in CASES[identifier]["argv"] else verify_one_result(identifier)


# --- 参照計算（入力の木構造から導く） -----------------------------------------------------------------

def statement_ids(documents, name):
    document = documents[name]
    return [f"{document['workspaceId']}::{item['id']}" for item in read_statements(document["body"])]


def edges(documents, name, keys=RELATIONS):
    """文書の宣言した関係: [(関係型, 宣言どおりの参照, 修飾した参照, 参照先の文書)]（宣言の順）。"""
    document = documents[name]
    found = []
    for key in keys:
        for text in document["frontmatter"].get("relations", {}).get(key, []):
            qualified = multi_crosscheck.qualify(document["workspaceId"], text)
            found.append((key, text, qualified, multi_crosscheck.owner(qualified)))
    return found


def exists(documents, qualified):
    owner = multi_crosscheck.owner(qualified)
    if owner not in documents:
        return False
    return qualified == owner or qualified in statement_ids(documents, owner)


def type_violation(documents, source, relation, qualified):
    """関係・トレースモデル §4の型の表。違反なら`summary`、適合なら`None`。"""
    kind = documents[source]["kind"]
    owner = multi_crosscheck.owner(qualified)
    target = documents[owner]
    statement = qualified != owner
    label = f"{KIND_LABEL[kind]}から{KIND_LABEL[target['kind']]}への関係型{relation}は許可されません"
    if relation == "requires":
        if target["kind"] == "decision":
            status = target["frontmatter"]["status"]
            return None if status == "accepted" else f"{KIND_LABEL[kind]}から状態{status}のADRへの関係型requiresは許可されません"
        allowed = {"requirement", "technical"} | ({"task"} if kind == "task" else set())
        return None if target["kind"] in allowed and not statement else label
    if relation == "refines":
        allowed = {"requirement": {"requirement"}, "technical": {"requirement", "technical"}}.get(kind, set())
        return None if target["kind"] in allowed else label
    if relation == "supersedes":
        return None if target["kind"] == kind and not statement else label
    if relation == "addresses":
        if kind != "task" or target["kind"] not in {"requirement", "technical"}:
            return label
        return None if statement or not statement_ids(documents, owner) else label
    return None


def direction_violation(documents, source, relation, qualified):
    """複合ワークスペース仕様 §4.2の向きに反するか。同じワークスペースと`related`は対象にしない。"""
    workspace = documents[source]["workspaceId"]
    target_workspace = qualified.partition("::")[0]
    if relation == "related" or target_workspace == workspace:
        return False
    if workspace != ROOT:
        return target_workspace != ROOT
    owner = multi_crosscheck.owner(qualified)
    return not (documents[source]["kind"] == "task" and relation == "requires" and documents[owner]["kind"] == "task")


def edge_diagnostic(documents, source, relation, text, qualified):
    """エッジの主診断（関係・トレースモデル §5.1の5.〜7.）。不在→型→向き。診断がなければ`None`。"""
    document = documents[source]
    local = document["frontmatter"]["id"]
    if not exists(documents, qualified):
        if relation == "related":
            raise ValueError("この群は`related`の参照切れを扱いません")
        return missing(document["workspaceId"], local, relation, text)
    if relation == "related":
        return None
    summary = type_violation(documents, source, relation, qualified)
    if summary is not None:
        return type_error(document["workspaceId"], local, relation, text, summary)
    if direction_violation(documents, source, relation, qualified):
        return direction(document["workspaceId"], local, relation, text)
    return None


def covers_diagnostics(documents, name, indexes=None):
    """テスト対応の`covers`の要素の主診断（文書・フロントマター・状態仕様のテスト対応、複合ワークスペース仕様 §4.2）。不在（文書IDを含む）→向き→直接の`refines`。"""
    document = documents[name]
    workspace, local = document["workspaceId"], document["frontmatter"]["id"]
    own = set(statement_ids(documents, name))
    refined = set()
    for _, _, qualified, owner in edges(documents, name, ("refines",)):
        if owner in documents:
            refined |= set(statement_ids(documents, owner)) if qualified == owner else {qualified}
    found = []
    for index, entry in enumerate(document["frontmatter"].get("tests", [])):
        if indexes is not None and index not in indexes:
            continue
        for text in entry["covers"]:
            qualified = multi_crosscheck.qualify(workspace, text)
            if qualified.partition("::")[0] == workspace:
                allowed = own | ({name} if not own else set()) | refined
                if qualified not in allowed:
                    found.append(coverage(workspace, local, index, text))
                continue
            owner = multi_crosscheck.owner(qualified)
            if qualified == owner or not exists(documents, qualified):
                found.append(coverage(workspace, local, index, text))
            elif workspace == ROOT or qualified.partition("::")[0] != ROOT:
                found.append(direction_covers(workspace, local, index, text))
            elif qualified not in refined:
                found.append(coverage(workspace, local, index, text))
    return found


def sort_key(item):
    return (item["source"]["workspaceId"], item["source"]["path"], item["code"])


def ordered(diagnostics):
    """結果・診断・終了コード §7の並び（安定ソートなので、すべて同じものは宣言の順のまま）。"""
    return sorted(diagnostics, key=sort_key)


def document_diagnostics(documents, name, relations=RELATIONS):
    found = [edge_diagnostic(documents, name, key, text, qualified) for key, text, qualified, _ in edges(documents, name, relations)]
    return [item for item in found if item is not None]


def view(documents, removed):
    """`closure_reference.compute`の入力。`removed`（`skip-edge`の(宣言した文書, 関係型, 宣言どおりの参照)）を除く。"""
    result = alias.closure_view(documents)
    for name, entry in result.items():
        workspace = documents[name]["workspaceId"]
        for key in entry["rel"]:
            entry["rel"][key] = [item for item in entry["rel"][key]
                                 if (name, key, item[2]) not in {(source, relation, multi_crosscheck.qualify(workspace, text))
                                                                  for source, relation, text in removed}]
    return result


def failing(diagnostic):
    return diagnostic is not None and diagnostic["code"] in {"CTX-RELATION-TYPE-001", "SPEC-MULTI-DIRECTION-001"}


def closure_with_skips(documents, root, purpose, checked):
    """`skip-edge`を反映した閉包。`checked(文書, 関係型)`は、その操作で閉包の文書の型と向きを検査するエッジか（複合ワークスペース仕様 §4.2の範囲）。
    下方向の具体化の`refines`も、具体化文書の候補が閉包に入った段階で検査し、反すれば除く（§4.2の2026-12-05の追記）。
    検査して型または向きに反したエッジを除いて閉包を作り直し、変わらなくなるまで繰り返す（エッジを除くと閉包は小さくなるだけなので収束する）。"""
    removed = set()
    while True:
        result = closure_reference.compute(view(documents, removed), root, purpose, missing="skip", strict=False)
        closure = set(result["distance"])
        found = {(name, key, text) for name in closure for key, text, qualified, _ in edges(documents, name, STRONG)
                 if checked(name, key) and failing(edge_diagnostic(documents, name, key, text, qualified))}
        # `verify`の起点のTASKの`requires`で着き、コンテキストへ含めない文書は、どのワークスペースの文書でも`requires`だけを検査する（§4.2の2026-12-05の追記）。
        found |= {(name, key, text) for name in result["outside"] for key, text, qualified, _ in edges(documents, name, ("requires",))
                  if failing(edge_diagnostic(documents, name, key, text, qualified))}
        if found <= removed:
            return result, removed
        removed |= found


def cycle_diagnostics(documents, names, removed):
    """禁止された循環に参加するエッジ（`requires`と`refines`）の宣言元ごとの`CTX-CYCLE-001`。`removed`のエッジは循環の検査に含めない。"""
    def targets(name):
        return [(key, owner) for key, text, qualified, owner in edges(documents, name, ("requires", "refines"))
                if (name, key, text) not in removed and exists(documents, qualified)]

    def reachable(start):
        seen, frontier = set(), [start]
        while frontier:
            current = frontier.pop()
            for _, owner in targets(current):
                if owner not in seen:
                    seen.add(owner)
                    frontier.append(owner)
        return seen

    found = []
    for name in names:
        for key, owner in targets(name):
            if owner == name or name in reachable(owner):
                document = documents[name]
                found.append({"code": "CTX-CYCLE-001", "severity": "error", "resultStatus": "failed",
                              "summary": f"関係型{key}に禁止された循環があります",
                              "source": {"kind": "file", "workspaceId": document["workspaceId"], "path": document["path"], "key": f"relations.{key}"}})
    return found


def supersedes_cycle(documents, names, removed):
    """`names`の文書から`supersedes`を辿って自身へ戻る循環があるか。`removed`のエッジは含めない。"""
    def targets(name):
        return [owner for key, text, qualified, owner in edges(documents, name, ("supersedes",))
                if (name, key, text) not in removed and owner in documents]

    for start in names:
        seen, frontier = set(), list(targets(start))
        while frontier:
            current = frontier.pop()
            if current == start:
                return True
            if current not in seen:
                seen.add(current)
                frontier.extend(targets(current))
    return False


def all_removed(documents):
    """全体の`check`: すべての文書のエッジを検査するので、型と向きに反するエッジをすべて除く。"""
    return {(name, key, text) for name in documents for key, text, qualified, _ in edges(documents, name, STRONG)
            if failing(edge_diagnostic(documents, name, key, text, qualified))}


def reference_check_all(documents, workspaces, duplicated=frozenset()):
    if duplicated:
        raise ValueError("この群の全体のcheckは、文書IDの重複を扱いません")
    removed = all_removed(documents)
    result = {}
    for workspace in ORDER:
        names = sorted(name for name in documents if documents[name]["workspaceId"] == workspace)
        found = []
        for name in names:
            found += document_diagnostics(documents, name) + covers_diagnostics(documents, name)
        found += cycle_diagnostics(documents, names, removed)
        result[workspace] = (len(names), sum(len(statement_ids(documents, name)) for name in names), ordered(found))
    return result


def reference_check_one(identifier, documents, workspaces, duplicated=frozenset()):
    """単独の`check`。明示対象は`TargetExpansion(root, interpret)`の`contextDocuments`、`--full`は作業ワークスペースの全文書と強い関係の閉包。
    どちらも直接の逆参照を加え、完全検査の対象のすべてのエッジと`covers`を検査する（`check` §3・§6）。"""
    case = CASES[identifier]
    working = case["cwd"] and {path: name for name, path in WORKSPACE_PATHS.items()}[case["cwd"]]
    own = {name for name in documents if documents[name]["workspaceId"] == working}
    if "--full" in case["argv"]:
        reached, frontier = set(own), sorted(own)
        while frontier:
            current = frontier.pop(0)
            for key, text, qualified, owner in edges(documents, current, STRONG):
                if exists(documents, qualified) and not failing(edge_diagnostic(documents, current, key, text, qualified)) and owner not in reached:
                    reached.add(owner)
                    frontier.append(owner)
    else:
        root = f"{working}::{case['argv'][1]}"
        result, _ = closure_with_skips(documents, root, "interpret", lambda name, key: True)
        reached = set(result["distance"])
    anchors = {name for name in reached if name in own}
    for name in documents:
        if name in reached:
            continue
        if any(owner in (anchors if documents[name]["workspaceId"] != working else reached)
               for _, _, qualified, owner in edges(documents, name) if exists(documents, qualified)):
            reached.add(name)
    found = []
    for name in sorted(reached):
        found += document_diagnostics(documents, name) + covers_diagnostics(documents, name)
    found += cycle_diagnostics(documents, sorted(reached), all_removed({name: documents[name] for name in documents}))
    # 文書IDの重複: 作業ワークスペースのすべての重複と、閉包で辿る他のワークスペースの重複（向きに反すると判定したエッジの参照先は含めない。§4.2の2026-12-05の追記）。
    traversed = set(reached) | {owner for name in reached for key, text, qualified, owner in edges(documents, name, STRONG)
                                if not failing(edge_diagnostic(documents, name, key, text, qualified))}
    if any(name.partition("::")[0] == working for name in duplicated) or traversed & duplicated:
        raise ValueError("この群のcheckは、重複を返す形を固定しません")
    return working, sorted(reached), sum(len(statement_ids(documents, name)) for name in reached), ordered(found)


def reference_context(documents, root, purpose, duplicated=frozenset()):
    """`context`と`verify`のコンテキスト。閉包の起点ワークスペースの文書は全エッジ、閉包の他のワークスペースの文書は閉包を構成する`requires`だけを検査する
    （関係・トレースモデル §6.3、複合ワークスペース仕様 §4.2）。下方向の具体化の候補になる起点ワークスペースの文書の`refines`も検査する。
    `verify`の起点のTASKの`requires`で着き、コンテキストへ含めない文書（`outside`）は、どのワークスペースの文書でも`requires`だけを検査し（§4.2の2026-12-05の追記）、
    TASKとADRを除いて適用可能性を検査する（`CTX-STATE-001`。§6.3、ADR-034）。戻り値は(診断, 閉包の計算結果, 除いたエッジ)。"""
    request = root.partition("::")[0]
    start = multi_crosscheck.owner(root)

    def checked(name, key):
        return documents[name]["workspaceId"] == request or key == "requires"

    result, removed = closure_with_skips(documents, start, purpose, checked)
    closure, outside = sorted(result["distance"]), sorted(result["outside"])
    found = []
    for name in closure:
        relations = RELATIONS if documents[name]["workspaceId"] == request else ("requires",)
        for item in document_diagnostics(documents, name, relations):
            # 他のワークスペースの文書の参照先の不在は検査しない（関係・トレースモデル §6.3）。
            if item["code"] == "SPEC-RELATION-MISSING-001" and documents[name]["workspaceId"] != request:
                continue
            found.append(item)
    # 下方向の具体化: 閉包に入らなかった起点ワークスペースの文書が、Sの文書またはその規範文を`refines`するエッジで、検査して除いたもの。
    for source, key, text in sorted(removed):
        document = documents[source]
        qualified = multi_crosscheck.qualify(document["workspaceId"], text)
        if (key == "refines" and source not in result["distance"] and source not in result["outside"] and document["workspaceId"] == request
                and multi_crosscheck.owner(qualified) in result["selected"]):
            found.append(edge_diagnostic(documents, source, key, text, qualified))
    for name in outside:
        for key, text, qualified, _ in edges(documents, name, ("requires",)):
            item = edge_diagnostic(documents, name, key, text, qualified)
            if item is not None and item["code"] == "SPEC-RELATION-MISSING-001":
                raise ValueError("この群は、起点のTASKの`requires`の範囲の参照切れを扱いません")
            if item is not None:
                found.append(item)
    if documents[start]["kind"] == "task" and purpose in ("implement", "verify"):
        # 目的`implement`と`verify`は、先行するTASKがすべて`done`でなければ遮断する（関係・トレースモデル §6.2、§6.3）。この群はその形を固定しない。
        for _, _, _, owner in edges(documents, start, ("requires",)):
            if owner in documents and documents[owner]["kind"] == "task" and documents[owner]["frontmatter"]["status"] != "done":
                raise ValueError("この群は、先行するTASKの未完了を扱いません")
    for name in [*closure, *outside]:
        document = documents[name]
        status = document["frontmatter"]["status"]
        if status in closure_reference.APPLICABLE or name in result["advisory"]:
            continue
        if name not in result["outside"] or document["kind"] in ("task", "decision"):
            raise ValueError("この群は、閉包の適用できない文書を扱いません")
        found.append(inapplicable(document["workspaceId"], document["frontmatter"]["id"], status, purpose))
    # 置換の後継（閉包の文書を`supersedes`する文書を逆向きに探す）。起点ワークスペースの文書の向きに反する`supersedes`は、閉包の外の文書でも検査して後継にしない
    # （§4.2の2026-12-05の追記）。起点のTASKの`requires`で着く文書は`requires`だけを検査するので、その`supersedes`は検査せずに後継として扱う。
    for name in [*closure, *outside]:
        document = documents[name]
        if document["kind"] in ("task", "decision"):
            continue
        successors = []
        for other in sorted(documents):
            for key, text, qualified, _ in edges(documents, other, ("supersedes",)):
                if qualified != name:
                    continue
                if (documents[other]["workspaceId"] == request and other not in result["outside"]
                        and direction_violation(documents, other, key, qualified)):
                    if other not in result["distance"]:
                        found.append(edge_diagnostic(documents, other, key, text, qualified))
                    removed = removed | {(other, key, text)}
                    continue
                if documents[other]["kind"] == document["kind"] and documents[other]["frontmatter"]["status"] in closure_reference.APPLICABLE:
                    successors.append(other)
        if len(successors) > 1 or (successors and name == start):
            raise ValueError("この群は、有効な後継が複数ある形と置換済みの起点を扱いません")
        if successors:
            found.append(superseded(document["workspaceId"], document["frontmatter"]["id"], successors[0]))
    # `supersedes`の連鎖の循環（関係・トレースモデル §4）。コンテキストへ含める閉包の文書の宣言だけを検査する（起点のTASKの`requires`で着く文書は`requires`の型制約のほかを検査しない。§6.3）。
    # 文言は承認済みの`関係型{relation}に禁止された循環があります`、発生元は宣言した文書の`relations.supersedes`（`CTX-CYCLE-001`の`requires`と`refines`と同じ形）。
    for name in closure:
        if supersedes_cycle(documents, [name], removed):
            document = documents[name]
            found.append({"code": "CTX-CYCLE-001", "severity": "error", "resultStatus": "failed", "summary": "関係型supersedesに禁止された循環があります",
                          "source": {"kind": "file", "workspaceId": document["workspaceId"], "path": document["path"], "key": "relations.supersedes"}})
    found += cycle_diagnostics(documents, closure, removed)
    # 文書IDの重複を返す範囲は、閉包を作るときに辿るID（向きに反すると判定したエッジの参照先は含めない。§4.2の2026-12-05の追記、関係・トレースモデル §5.1）。
    traversed = set(closure) | set(outside) | {owner for name in [*closure, *outside] for key, text, _, owner in edges(documents, name, closure_reference.UPWARD)
                                               if (name, key, text) not in removed}
    if traversed & duplicated:
        raise ValueError("この群は、閉包を作るときに辿る重複を返す形を固定しません")
    return ordered(found), result, removed


def stop_status(diagnostics):
    """コンテキストを完成できない検証対象の状態: `failed`の診断があれば`failed`、なければ`blocked`。"""
    return "failed" if any(item["resultStatus"] == "failed" for item in diagnostics) else "blocked"


def reference_verify(documents, workspaces, root, duplicated=frozenset()):
    """`verify`の検証対象1件。コンテキストが失敗または遮断すれば診断だけを返す。通過したら対象規範文、使うテスト対応の検査（`verify` §4の4.）、テスト割当てを導く。"""
    found, result, _ = reference_context(documents, root, "verify", duplicated)
    if found:
        return stop_status(found), [], [], found, {}
    targets = [item for name in sorted(result["selected"], key=lambda name: (result["distance"][name], name))
               for item in statement_ids(documents, name)]
    closure = sorted(result["distance"])
    used, bindings, diagnostics = {}, {}, []
    for name in closure:
        for index, entry in enumerate(documents[name]["frontmatter"].get("tests", [])):
            covers = {multi_crosscheck.qualify(documents[name]["workspaceId"], text) for text in entry["covers"]}
            if (targets and covers & set(targets)) or (not targets and name == multi_crosscheck.owner(root)):
                used.setdefault(name, set()).add(index)
                key = f"{documents[name]['workspaceId']}::{entry['command']}"
                slot = bindings.setdefault(key, (set(), set()))
                slot[0].add(entry["path"])
                slot[1].update(covers & set(targets))
    covered = {item for name in closure for entry in documents[name]["frontmatter"].get("tests", [])
               for item in (multi_crosscheck.qualify(documents[name]["workspaceId"], text) for text in entry["covers"])}
    if any(item not in covered for item in targets):
        raise ValueError("この群の検証対象は、すべての`MUST`にテスト対応を持つ必要があります")
    for name, indexes in sorted(used.items()):
        diagnostics += covers_diagnostics(documents, name, indexes)
    if diagnostics:
        return "failed", targets, [], ordered(diagnostics), {}
    return "passed", targets, sorted(bindings), [], {key: (sorted(value[0]), sorted(value[1])) for key, value in bindings.items()}


def verify_targets(documents):
    """引数なしの`verify`の対象（`verify` §7）: `approved`のREQ、規範文を持つ`approved`のTECH、規範文を持たず`tests`を宣言する`approved`のTECH。"""
    return sorted(name for name, document in documents.items() if document["frontmatter"]["status"] == "approved"
                  and (document["kind"] == "requirement"
                       or (document["kind"] == "technical" and (statement_ids(documents, name) or document["frontmatter"].get("tests")))))


def load(repository):
    """(ワークスペース, 索引に入る文書, 重複した文書ID)。同じ文書IDのファイルが2つ以上あれば、どれも索引に入れない（関係・トレースモデル §5.1）。"""
    _, _, workspaces, documents = alias.load_tree(repository)
    counts = {}
    for workspace, entry in workspaces.items():
        base = repository if entry["path"] == "." else repository / entry["path"]
        for directory in KIND_BY_DIRECTORY:
            for path in sorted((base / ".spec" / directory).glob("*.md")):
                key = f"{workspace}::{split_document(path.read_text(encoding='utf-8'))[0]['id']}"
                counts[key] = counts.get(key, 0) + 1
    duplicated = {key for key, count in counts.items() if count > 1}
    return workspaces, {name: document for name, document in documents.items() if name not in duplicated}, duplicated


def check_against_reference(identifier, repository, result):
    case = CASES[identifier]
    workspaces, documents, duplicated = load(repository)
    op = operation(identifier)
    if op == "check" and "--all-workspaces" in case["argv"]:
        reference = reference_check_all(documents, workspaces, duplicated)
        if reference != {workspace: (documents_, statements, diagnostics) for workspace, (documents_, statements, diagnostics) in CHECK_ALL[identifier].items()}:
            raise ValueError("全体のcheckの件数または診断が入力からの参照計算と異なります")
        return
    if op == "check":
        working, reached, statements, diagnostics = reference_check_one(identifier, documents, workspaces, duplicated)
        if (working, reached, statements, diagnostics) != CHECK_ONE[identifier]:
            raise ValueError("単独のcheckの対象、件数、診断が入力からの参照計算と異なります")
        return
    if op == "context":
        found, closure, removed = reference_context(documents, case["root"], purpose_of(identifier), duplicated)
        if identifier in PASSED_CONTEXT:
            if found:
                raise ValueError("成功するcontextは診断を持ちません")
            expected = alias.reference_context(
                {name: document for name, document in documents.items()}, workspaces, case["root"].partition("::")[0], case["root"], "interpret")
            listed, edges_ = PASSED_CONTEXT[identifier]
            if [(item["id"], item["role"], item["reachedBy"]) for item in expected["documents"]] != listed:
                raise ValueError("文書、役割、reachedByが入力からの参照計算と異なります")
            if [(item["source"], item["relation"], item["target"]) for item in expected["edges"]] != edges_:
                raise ValueError("横断のエッジが入力からの参照計算と異なります")
            derived = multi_crosscheck.canonical_bytes(alias.derived_material(repository, case["root"], "interpret"))
            if derived != digest_reference.canonical_bytes(context_material(identifier)):
                raise ValueError("参照計算AとBの正規JSONが一致しません")
            if removed:
                raise ValueError("成功するcontextの閉包に、除いたエッジがあってはいけません")
            return
        if found != FAILED[identifier]:
            raise ValueError("contextの診断が入力からの参照計算と異なります")
        return
    targets = verify_targets(documents) if "--all-workspaces" in case["argv"] else [case["root"]]
    for target in targets:
        status, statements, bindings, diagnostics, plan = reference_verify(documents, workspaces, target, duplicated)
        if "--all-workspaces" in case["argv"]:
            wanted = VERIFY_ALL[target]
            if (status, statements, bindings, diagnostics) != wanted:
                raise ValueError(f"{target}の検証の結果が入力からの参照計算と異なります")
        elif identifier in PASSED_VERIFY:
            wanted = PASSED_VERIFY[identifier]
            if (status, statements, bindings, diagnostics, plan) != ("passed", wanted["statements"], sorted(wanted["commands"]), [], wanted["commands"]):
                raise ValueError("成功するverifyの対象規範文またはテスト割当てが入力からの参照計算と異なります")
            closure = reference_context(documents, target, "verify", duplicated)[1]
            listed = sorted(closure["distance"], key=lambda name: (closure["distance"][name], KIND_RANK[documents[name]["kind"]], name))
            if listed != wanted["closure"]:
                raise ValueError("成功するverifyの閉包が入力からの参照計算と異なります")
        elif (status, diagnostics) != (case["outcome"], FAILED[identifier]) or statements != result["targetResults"][0]["statements"]:
            raise ValueError("verifyの診断または対象規範文が入力からの参照計算と異なります")
        if status == "passed" or (identifier in COVERS_FAILED) or ("--all-workspaces" in case["argv"]):
            derived = multi_crosscheck.canonical_bytes(multi_crosscheck.build(repository, target))
            if derived != digest_reference.canonical_bytes(verify_material(identifier, target)):
                raise ValueError(f"{target}のハッシュ値の参照計算AとBが一致しません")
        if "--all-workspaces" in case["argv"]:
            for key, value in plan.items():
                if VERIFY_ALL_COMMANDS.get(key) != value:
                    raise ValueError("テスト割当てが入力からの参照計算と異なります")
    if "--all-workspaces" in case["argv"]:
        passed = {binding for target in targets for binding in reference_verify(documents, workspaces, target)[2]}
        if passed != set(VERIFY_ALL_COMMANDS):
            raise ValueError("実行するテスト割当てが入力からの参照計算と異なります")
        if verify_targets(documents) != sorted(VERIFY_ALL):
            raise ValueError("全体のverifyの検証対象が入力からの参照計算と異なります")


def check_conditions(identifier, repository):
    """原因の構成を入力の木構造から確かめる。向きに反するエッジとcovers要素は、参照先が存在し（covers以外は）型の組が適合するものだけで、
    それ以外の原因はfixtureが名乗るものだけであることを要求する。"""
    case = CASES[identifier]
    workspaces, documents, duplicated = load(repository)
    if sorted(workspaces) != sorted(WORKSPACE_PATHS):
        raise ValueError("ワークスペースの構成が入力と異なります")
    corpus = case["corpus"]
    if duplicated != {f"{workspace}::{local}" for workspace, local in DUPLICATE_FILES.get(corpus, {})}:
        raise ValueError("重複した文書IDがレビュー済みの入力と異なります")
    violations = {(name, key, text) for name in documents for key, text, qualified, _ in edges(documents, name, STRONG)
                  if exists(documents, qualified) and type_violation(documents, name, key, qualified) is None
                  and direction_violation(documents, name, key, qualified)}
    expected = {
        "member-member": {("web::TECH-011", "refines", "api::REQ-201"), ("web::TECH-012", "requires", "api::REQ-201"),
                          ("web::TASK-013", "addresses", "api::REQ-201:AC-01"), ("web::REQ-014", "supersedes", "api::REQ-201")},
        "root-member": {("platform::REQ-002", "refines", "web::REQ-101"), ("platform::TASK-003", "requires", "web::REQ-101"),
                        ("platform::TASK-006", "addresses", "web::REQ-101:AC-01"), ("platform::REQ-007", "supersedes", "web::REQ-101")},
        "allowed": set(), "priority": set(), "covers": set(),
        "covers-refines": {("web::TECH-042", "refines", "api::REQ-201:AC-01")},
        "scope": {("platform::TECH-051", "refines", "web::REQ-053"), ("platform::TECH-061", "requires", "web::TECH-063")},
        "skip-type": {("web::REQ-070", "requires", "api::TECH-271")},
        "skip-cycle": {("platform::REQ-030", "requires", "api::REQ-130")},
        "downward": {("api::TECH-002", "refines", "web::REQ-001"), ("web::TECH-003", "refines", "api::TECH-002")},
        "task-scope": {("web::TASK-002", "addresses", "api::REQ-900:AC-01")},
        "duplicate": {("web::REQ-001", "refines", "api::REQ-500")},
        "supersede-scope": {("platform::TECH-100", "refines", "api::REQ-003"), ("web::REQ-002", "supersedes", "api::REQ-003")},
        "supersede-scope-cycle": {("platform::TECH-100", "refines", "api::REQ-003"), ("web::REQ-002", "supersedes", "api::REQ-003"),
                                  ("api::REQ-003", "supersedes", "web::REQ-002")},
        "supersede-outside": {("platform::TECH-100", "refines", "api::REQ-003"), ("web::REQ-009", "supersedes", "api::REQ-003")},
        "supersede-outside-draft": {("platform::TECH-100", "refines", "api::REQ-003"), ("web::REQ-009", "supersedes", "api::REQ-003")},
        "supersede-outside-rejected": {("platform::TECH-100", "refines", "api::REQ-003"), ("web::REQ-009", "supersedes", "api::REQ-003")},
        "supersede-cycle": {("platform::TECH-100", "refines", "api::REQ-003"), ("web::REQ-009", "supersedes", "api::REQ-003"),
                            ("api::REQ-003", "supersedes", "web::REQ-009")},
        "upward-only": {("platform::TECH-100", "refines", "api::REQ-003"), ("web::TECH-005", "refines", "api::REQ-003")},
        "downward-draft": {("api::TECH-002", "refines", "web::REQ-001"), ("web::TECH-004", "refines", "api::TECH-002")},
    }[corpus]
    if violations != expected:
        raise ValueError("向きに反するエッジがレビュー済みの入力と異なります")
    cross = {(name, key) for name in documents for key, text, qualified, _ in edges(documents, name)
             if qualified.partition("::")[0] != documents[name]["workspaceId"]}
    if corpus == "allowed":
        # 許可の対照は、メンバーからルートへの4種の強い関係とTASKの`requires`、別のメンバーとメンバーへの`related`を持つ。
        kinds = {key for name, key in cross if documents[name]["workspaceId"] != ROOT and key != "related"}
        if kinds != set(STRONG) or ("platform::REQ-001", "related") not in cross or ("web::REQ-014", "related") not in cross:
            raise ValueError("許可の対照は、メンバーからルートへの4種の強い関係と、どの向きの`related`も持つ必要があります")
        if not any(text == "web::TECH-010" for _, text, _, _ in edges(documents, "web::TECH-013")):
            raise ValueError("許可の対照は、自身のIDで修飾した参照を持つ必要があります")
    if corpus == "root-member":
        allowed = [(key, owner) for key, text, qualified, owner in edges(documents, "platform::TASK-004")]
        if allowed != [("requires", "web::TASK-102")] or documents["web::TASK-102"]["kind"] != "task":
            raise ValueError("対照のTASK-004は、メンバーのTASKだけを`requires`する必要があります")
    if corpus == "priority":
        # 3件とも別のメンバーを指し、不在または型の不適合で、向きより先の主診断を持つ。
        for name in ("web::TECH-021", "web::TECH-022", "web::REQ-023"):
            (key, text, qualified, owner), = edges(documents, name, STRONG)
            if qualified.partition("::")[0] != "api":
                raise ValueError("順位のfixtureの参照は、別のメンバーを指す必要があります")
            if exists(documents, qualified) and type_violation(documents, name, key, qualified) is None:
                raise ValueError("順位のfixtureの参照は、不在か型の不適合のどちらか一方である必要があります")
    if corpus in {"covers", "covers-refines"}:
        refined = {name for name in documents if edges(documents, name, ("refines",))}
        if corpus == "covers-refines" and refined != {"web::TECH-042"}:
            raise ValueError("直接の`refines`を持つのは`web::TECH-042`だけである必要があります")
        if corpus == "covers" and refined:
            raise ValueError("全体のverifyのcorpusは`refines`を持ちません")
    if corpus == "skip-type":
        if documents["api::ADR-272"]["frontmatter"]["status"] != "proposed":
            raise ValueError("向きに反するエッジの先は、状態proposedのADRを`requires`する必要があります")
        if type_violation(documents, "api::TECH-271", "requires", "api::ADR-272") is None:
            raise ValueError("向きに反するエッジの先は、型の組が不適合である必要があります")
    if corpus == "skip-cycle":
        # 向きに反するエッジを含めれば循環になり、除けば循環にならない。
        if not cycle_diagnostics(documents, sorted(documents), set()) or cycle_diagnostics(documents, sorted(documents), all_removed(documents)):
            raise ValueError("循環は向きに反するエッジを介してだけ成り立つ必要があります")
    if corpus == "downward":
        # 向きを検査しなければ、`web::TECH-003`は`api::TECH-002`だけを経由して下方向の具体化文書になる。
        plain = closure_reference.compute(view(documents, set()), "web::REQ-001", "interpret", missing="skip", strict=False)
        if plain["selected"] != {"web::REQ-001", "api::TECH-002", "web::TECH-003"}:
            raise ValueError("下方向の具体化は、他のワークスペースの文書を経由して起点ワークスペースの文書へ戻る必要があります")
    if corpus == "task-scope":
        plain = closure_reference.compute(view(documents, set()), "web::TASK-001", "verify", missing="skip", strict=False)
        statuses = {name: documents[name]["frontmatter"]["status"] for name in documents}
        if (set(plain["distance"]) != {"web::TASK-001", "web::REQ-001"} or plain["outside"] != {"web::TASK-002", "api::REQ-900"}
                or (statuses["web::TASK-002"], statuses["api::REQ-900"]) != ("done", "draft")):
            raise ValueError("起点のTASKの`requires`の範囲は、完了した先行TASKと、その`addresses`の先の`draft`の文書である必要があります")
    if corpus == "duplicate":
        # 向きを検査しなければ、閉包の`api::REQ-500`から重複した`api::TECH-600`を辿る。重複したファイルは関係を宣言しない。
        plain = closure_reference.compute(view(documents, set()), "web::REQ-001", "interpret", missing="skip", strict=False)
        if "api::REQ-500" not in plain["distance"] or [owner for _, _, _, owner in edges(documents, "api::REQ-500")] != ["api::TECH-600"]:
            raise ValueError("重複した文書IDは、向きに反するエッジの先でだけ辿られる必要があります")
        for path in (repository / "services/api/.spec/technical").glob("TECH-600*.md"):
            if split_document(path.read_text(encoding="utf-8"))[0].get("relations"):
                raise ValueError("重複したファイルは関係を宣言しません")
    if corpus in {"supersede-scope", "supersede-scope-cycle", "supersede-outside", "supersede-cycle", "supersede-outside-draft", "supersede-outside-rejected", "upward-only"}:
        # `api::REQ-003`は上方向の参照（`platform::TECH-100`の`refines`）だけで閉包に入り、下方向には辿らない。
        plain = closure_reference.compute(view(documents, set()), "web::REQ-001", "interpret", missing="skip", strict=False)
        if "api::REQ-003" not in plain["distance"] or "api::REQ-003" in plain["selected"] or set(plain["distance"]) != {
                "web::REQ-001", "platform::TECH-100", "api::REQ-003"}:
            raise ValueError("閉包は起点、platform::TECH-100、上方向だけで着くapi::REQ-003である必要があります")
    if corpus == "supersede-scope-cycle" and not supersedes_cycle(documents, ["api::REQ-003"], set()):
        raise ValueError("api::REQ-003とweb::REQ-002は互いにsupersedesする必要があります")
    if corpus in {"supersede-scope", "supersede-scope-cycle"}:
        plain = closure_reference.compute(view(documents, set()), "web::TASK-001", "verify", missing="skip", strict=False)
        if plain["outside"] != {"web::TASK-002", "web::REQ-002"} or documents["web::TASK-002"]["frontmatter"]["status"] != "done":
            raise ValueError("後継の`web::REQ-002`は、起点のTASKの`requires`の範囲（完了した先行TASKの`addresses`の先）だけにある必要があります")
    if corpus in {"supersede-outside", "supersede-cycle"}:
        # 後継の候補`web::REQ-009`は閉包の外にあり、適用可能な同じ種別の文書（向きを検査しなければ有効な後継）である。
        if documents["web::REQ-009"]["frontmatter"]["status"] != "approved":
            raise ValueError("閉包の外の後継の候補は状態approvedである必要があります")
        # 循環の形は、向きに反するエッジを含めれば`supersedes`の循環になり、除けばならない。
        cycle = supersedes_cycle(documents, ["api::REQ-003"], set())
        if cycle != (corpus == "supersede-cycle") or supersedes_cycle(documents, ["api::REQ-003"], {("web::REQ-009", "supersedes", "api::REQ-003")}):
            raise ValueError("supersedesの循環は、向きに反するエッジを介してだけ成り立つ必要があります")
    if corpus in {"supersede-outside-draft", "supersede-outside-rejected"}:
        # 宣言した文書の状態は、許可された向きでも置換の後継にならない状態であり（状態仕様 §7）、閉包の外にある（§4.2の2026-12-05の追記）。
        expected_status = "draft" if corpus == "supersede-outside-draft" else "rejected"
        if documents["web::REQ-009"]["frontmatter"]["status"] != expected_status or documents["web::REQ-009"]["frontmatter"]["status"] in closure_reference.APPLICABLE:
            raise ValueError("web::REQ-009は、後継にならない状態の文書である必要があります")
        if "web::REQ-009" in closure_reference.compute(view(documents, set()), "web::REQ-001", "interpret", missing="skip", strict=False)["distance"]:
            raise ValueError("web::REQ-009は閉包の外にある必要があります")
    if corpus == "downward-draft":
        plain = closure_reference.compute(view(documents, set()), "web::REQ-001", "interpret", missing="skip", strict=False)
        if plain["advisory"] != {"web::TECH-004"} or "api::TECH-002" not in plain["selected"]:
            raise ValueError("向きを検査しなければ、draftのweb::TECH-004は下方向の具体化文書api::TECH-002を経由してadvisoryになる必要があります")
    if corpus == "upward-only" and "web::TECH-005" in closure_reference.compute(view(documents, set()), "web::REQ-001", "interpret",
                                                                                 missing="skip", strict=False)["distance"]:
        raise ValueError("web::TECH-005は閉包に入らない必要があります")
    for name, document in documents.items():
        for entry in document["frontmatter"].get("tests", []):
            root = repository / WORKSPACE_PATHS[document["workspaceId"]]
            if not (root / entry["path"]).is_file():
                raise ValueError("テストのパスは存在する入力である必要があります")
            if entry["command"] not in workspaces[document["workspaceId"]]["config"].get("verify", {}).get("commands", {}):
                raise ValueError("テスト対応のコマンドは所有ワークスペースの設定に定義されている必要があります")


# --- 生成と監査 ---------------------------------------------------------------------------------

def _dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def generate(root=HERE):
    """レビュー済みの入力と期待値からfixtureを書き出す。副作用の期待値は、隔離した準備手順の観測で作る（Coreは実行しない）。"""
    for identifier in CASES:
        fixture = root / "multi" / identifier
        for name, content in reviewed_inputs(identifier).items():
            path = fixture / "repo" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        manifest = reviewed_manifest(identifier)
        (fixture / "manifest.json").write_text(_dump(manifest))
        (fixture / "expected").mkdir(parents=True, exist_ok=True)
        (fixture / RESULT_FILES[operation(identifier)]).write_text(_dump(reviewed_result(identifier)))
        with tempfile.TemporaryDirectory(prefix="bitz-multi-direction-") as temporary:
            sandbox = Path(temporary)
            repository = setup(fixture, manifest, sandbox / "repo")
            external = {name: sandbox / name for name in ("home", "cache", "temporary")}
            for path in external.values():
                path.mkdir()
            state = observe(repository, external)
        (fixture / "side-effects.json").write_text(_dump({"schemaVersion": "1.0", "policy": "read-only", "before": state, "after": state}))


def validate(root=HERE, identifiers=None):
    errors, prepared = [], []
    validators = {name: Draft202012Validator(json.loads(schema_path(root, name).read_text()))
                  for name in ("manifest", "result", "side-effects")}
    frontmatter = json.loads(schema_path(root, "frontmatter").read_text())
    for identifier in CASES:
        if identifiers is not None and identifier not in identifiers:
            continue
        fixture = root / "multi" / identifier
        try:
            manifest = json.loads((fixture / "manifest.json").read_text())
            result = json.loads((fixture / RESULT_FILES[operation(identifier)]).read_text())
            effects = json.loads((fixture / "side-effects.json").read_text())
            for key, value in (("manifest", manifest), ("result", result), ("side-effects", effects)):
                validators[key].validate(value)
            if manifest != reviewed_manifest(identifier):
                raise ValueError("起動条件がレビュー済みの期待値と異なります")
            if result != reviewed_result(identifier):
                raise ValueError("完全結果がレビュー済みの期待値と異なります")
            inputs = reviewed_inputs(identifier)
            files = {p.relative_to(fixture / "repo").as_posix(): p
                     for p in (fixture / "repo").rglob("*") if p.is_file() or p.is_symlink()}
            if set(files) != set(inputs) or any(p.is_symlink() or p.read_bytes() != inputs[key] for key, p in files.items()):
                raise ValueError("入力がレビュー済みのcorpusと異なります")
            if (fixture / "changes").exists() or (fixture / "cli-output.json").exists():
                raise ValueError("このfixtureは`changes/`と`cli-output.json`を持ちません")
            if effects["policy"] != "read-only" or effects["before"] != effects["after"]:
                raise ValueError("読取り専用の期待値が書込みを許しています")
            previous = None
            with tempfile.TemporaryDirectory(prefix="bitz-multi-direction-") as temporary:
                for run in range(2):
                    sandbox = Path(temporary) / str(run)
                    sandbox.mkdir()
                    repository = setup(fixture, manifest, sandbox / "repo")
                    external = {key: sandbox / key for key in ("home", "cache", "temporary")}
                    for path in external.values():
                        path.mkdir()
                    actual = observe(repository, external)
                    if compare_state(effects["before"], actual) or (previous is not None and previous != actual):
                        raise ValueError("隔離した準備手順が固定したスナップショットと異なります")
                    previous = actual
                    check_conditions(identifier, repository)
                    check_against_reference(identifier, repository, result)
                    for path in sorted(repository.rglob("*.md")):
                        if path.parent.parent.name == ".spec" and path.parent.name in KIND_BY_DIRECTORY:
                            value, _ = split_document(path.read_text(encoding="utf-8"))
                            Draft202012Validator({"$ref": "#/$defs/" + alias.FIXTURE_KINDS[KIND_BY_DIRECTORY[path.parent.name]],
                                                  "$defs": frontmatter["$defs"]}).validate(value)
            prepared.append(identifier)
        except (OSError, ValueError, KeyError, TypeError, IndexError, ValidationError, subprocess.SubprocessError) as error:
            errors.append(f"{identifier}: {str(error).split(chr(10))[0]}")
    return {"prepared": prepared, "setups_per_fixture": 2, "core_execution": "Not run", "references": 2,
            "status": "Passed" if not errors else "Failed", "errors": errors}
