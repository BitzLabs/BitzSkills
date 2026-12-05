"""複合ワークスペースの横断する参照の向き（ADR-073、`SPEC-MULTI-DIRECTION-001`）の単体試験。

根拠は`docs/03.詳細設計/02_仕様文書モデル/05_複合ワークスペース仕様.md` §4.2・§5・§6、`04_関係・トレースモデル.md` §5.1の7.・§9、
`00_共通契約/05_診断レジストリ.md` §7の`MULTI-DIRECTION`・`MULTI-DIRECTION-COVERS`・`MULTI-DIRECTION-COVERS-VERIFY`である。
出力文言は`fixtures/conformance/Coreの出力文言のレビュー記録.md`の「2026-11-29: 横断する参照の向き（ADR-073）の文言」。

1. 向きの判定: メンバーからルートワークスペースへだけ許可し、ルートワークスペースのTASKの`requires`がメンバーのTASKを指す場合を除いて
   ルートワークスペースからメンバーへの参照を拒否する。同じワークスペース（自身のIDで修飾した参照を含む）と`related`は対象にしない。
2. 主診断の順位: エッジは不在→型→向き、`covers`は不在（文書IDを含む）→向き（直接の`refines`の有無によらない）→直接の`refines`の要件。
3. `skip-edge`: 向きに反するエッジは閉包、循環の検査に含めない（その先の型の不正や循環を返さない）。
4. 検査する範囲: `check`はすべてのエッジ、`context`と`verify`は起点ワークスペースの文書のすべてのエッジと他のワークスペースの文書の`requires`。
   向きを検査しないエッジは従来どおり辿り、閉包と`resolution.crossWorkspaceEdges`に含める。
5. 単一ワークスペースの経路には影響しない。出力は`PYTHONHASHSEED`によらない。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bitz import check as check_mod
from bitz import context as context_mod
from bitz import multirelate
from bitz import verify as verify_mod
from bitz.cliargs import parse_argv
from bitz.document import DocEntry

CONFIG = 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\n'
VERIFY = 'verify:\n  commands:\n    t:\n      argv: ["/bin/true", "{tests}"]\n      cwd: .\n'
_GIT_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}

SUGGESTED = (
    "ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください"
)
ROOT = "platform"


# --- 1. 判定の関数 ------------------------------------------------------------------------------


class DirectionRuleTests(unittest.TestCase):
    """複合ワークスペース仕様 §4.2の向きの表。"""

    def test_member_to_root_is_allowed_for_every_strong_relation(self):
        for relation in ("requires", "refines", "addresses", "supersedes"):
            with self.subTest(relation=relation):
                self.assertFalse(multirelate.direction_violates("web", "TECH", relation, ROOT, "REQ", ROOT))

    def test_member_to_another_member_is_a_violation_for_every_strong_relation(self):
        for relation in ("requires", "refines", "addresses", "supersedes"):
            with self.subTest(relation=relation):
                self.assertTrue(multirelate.direction_violates("web", "TECH", relation, "api", "REQ", ROOT))
        # TASKどうしでも、メンバーから別のメンバーへの`requires`は違反。
        self.assertTrue(multirelate.direction_violates("web", "TASK", "requires", "api", "TASK", ROOT))

    def test_root_to_member_is_a_violation_except_a_task_requiring_a_task(self):
        self.assertFalse(multirelate.direction_violates(ROOT, "TASK", "requires", "web", "TASK", ROOT))
        for source_kind, relation, target_kind in (
            ("TASK", "requires", "REQ"), ("TASK", "requires", "TECH"), ("TASK", "requires", "ADR"),
            ("TASK", "addresses", "REQ"), ("REQ", "requires", "REQ"), ("TECH", "refines", "TECH"),
            ("ADR", "requires", "ADR"), ("REQ", "supersedes", "REQ"),
        ):
            with self.subTest(source_kind=source_kind, relation=relation, target_kind=target_kind):
                self.assertTrue(multirelate.direction_violates(ROOT, source_kind, relation, "web", target_kind, ROOT))

    def test_same_workspace_and_related_are_not_subject(self):
        self.assertFalse(multirelate.direction_violates("web", "TECH", "requires", "web", "REQ", ROOT))
        self.assertFalse(multirelate.direction_violates(ROOT, "REQ", "requires", ROOT, "REQ", ROOT))
        self.assertFalse(multirelate.direction_violates("web", "TECH", "related", "api", "REQ", ROOT))
        self.assertFalse(multirelate.direction_violates(ROOT, "REQ", "related", "web", "REQ", ROOT))

    def test_covers_is_allowed_only_from_a_member_to_the_root(self):
        self.assertFalse(multirelate.covers_direction_violates("web", ROOT, ROOT))
        self.assertTrue(multirelate.covers_direction_violates("web", "api", ROOT))
        self.assertTrue(multirelate.covers_direction_violates(ROOT, "web", ROOT))
        self.assertFalse(multirelate.covers_direction_violates("web", "web", ROOT))
        self.assertFalse(multirelate.covers_direction_violates(ROOT, ROOT, ROOT))

    def test_direction_checked_scope(self):
        check_scope = multirelate.direction_checked_for(None)
        self.assertTrue(all(check_scope(ws, rel) for ws in (ROOT, "web") for rel in ("requires", "refines", "addresses")))
        context_scope = multirelate.direction_checked_for("web")
        self.assertTrue(context_scope("web", "refines"))
        self.assertTrue(context_scope("web", "supersedes"))
        self.assertTrue(context_scope("api", "requires"))
        self.assertFalse(context_scope("api", "refines"))
        self.assertFalse(context_scope(ROOT, "addresses"))


# --- 2. 診断の順位（索引を直接組み立てる） ---------------------------------------------------------


def _entry(doc_id, kind, status="approved", *, relations=None, tests=None, statements=None, path=None):
    fm: dict = {"id": doc_id, "status": status}
    if relations:
        fm["relations"] = relations
    if tests:
        fm["tests"] = tests
    folder = {"REQ": "requirements", "TECH": "technical", "ADR": "decisions", "TASK": "tasks"}[kind]
    return DocEntry(
        path=path or f".spec/{folder}/{doc_id}.md", kind=kind, doc_id=doc_id, status=status, frontmatter=fm,
        statements=list(statements or []), statement_count=len(statements or []),
    )


def _stmt(doc_id: str, suffix: str = "AC-01") -> dict:
    return {"id": f"{doc_id}:{suffix}", "documentId": doc_id}


class _Indexed(unittest.TestCase):
    """ルート`platform`、メンバー`web`・`api`の索引。"""

    def setUp(self):
        self.root_req = _entry("REQ-001", "REQ", statements=[_stmt("REQ-001")])
        self.root_tech = _entry("TECH-002", "TECH")
        self.root_task = _entry("TASK-003", "TASK", "open")
        self.api_req = _entry("REQ-201", "REQ", statements=[_stmt("REQ-201")])
        self.api_tech = _entry("TECH-202", "TECH")
        self.api_task = _entry("TASK-203", "TASK", "open")
        self.api_adr = _entry("ADR-204", "ADR", "proposed")
        self.web_task = _entry("TASK-103", "TASK", "open")
        self.local = {
            ROOT: {"REQ-001": self.root_req, "TECH-002": self.root_tech, "TASK-003": self.root_task},
            "web": {"TASK-103": self.web_task},
            "api": {"REQ-201": self.api_req, "TECH-202": self.api_tech, "TASK-203": self.api_task, "ADR-204": self.api_adr},
        }
        self.stmts = {
            ROOT: {"REQ-001:AC-01": _stmt("REQ-001")},
            "web": {},
            "api": {"REQ-201:AC-01": _stmt("REQ-201")},
        }
        self.known = {ROOT, "web", "api"}

    def field(self, entry, ws_id):
        return multirelate.field_diagnostics(entry, ws_id, self.local, self.stmts, self.known, root_ws_id=ROOT)

    def coverage(self, entry, ws_id):
        return multirelate.coverage_diagnostics([entry], ws_id, self.local, self.stmts, self.known, root_ws_id=ROOT)

    @staticmethod
    def rows(diags):
        return [(d.code, d.source.get("key"), d.evidence) for d in diags]


class EdgePriorityTests(_Indexed):
    def test_direction_diagnostic_shape_for_a_member(self):
        entry = _entry("TECH-101", "TECH", relations={"refines": ["api::REQ-201:AC-01"]})
        (d,) = self.field(entry, "web")
        self.assertEqual(
            d.to_dict(),
            {
                "code": "SPEC-MULTI-DIRECTION-001", "severity": "error", "resultStatus": "failed",
                "summary": "メンバーから別のメンバーapiへの関係型refinesは許可されません",
                "source": {"kind": "file", "workspaceId": "web", "path": ".spec/technical/TECH-101.md", "key": "relations.refines"},
                "evidence": "api::REQ-201:AC-01", "suggestedAction": SUGGESTED,
            },
        )

    def test_direction_diagnostic_summary_for_the_root(self):
        entry = _entry("REQ-005", "REQ", relations={"requires": ["api::REQ-201"]})
        (d,) = self.field(entry, ROOT)
        self.assertEqual(d.summary, "ルートワークスペースからメンバーapiへの関係型requiresは許可されません")
        self.assertEqual(d.suggestedAction, SUGGESTED)

    def test_missing_target_comes_before_the_direction(self):
        entry = _entry("TECH-101", "TECH", relations={"refines": ["api::REQ-999"], "requires": ["api::TECH-998"]})
        self.assertEqual(
            self.rows(self.field(entry, "web")),
            [
                ("SPEC-RELATION-MISSING-001", "relations.requires", "api::TECH-998"),
                ("SPEC-RELATION-MISSING-001", "relations.refines", "api::REQ-999"),
            ],
        )

    def test_type_mismatch_comes_before_the_direction(self):
        # REQからTECHへの`refines`（型の組の不適合）と、状態`proposed`のADRへの`requires`（状態を含む型制約）。
        entry = _entry("REQ-105", "REQ", relations={"refines": ["api::TECH-202"], "requires": ["api::ADR-204"]})
        self.assertEqual(
            [r[0] for r in self.rows(self.field(entry, "web"))], ["CTX-RELATION-TYPE-001", "CTX-RELATION-TYPE-001"]
        )

    def test_root_task_requiring_a_member_task_is_allowed_but_not_a_member_req(self):
        entry = _entry("TASK-004", "TASK", "open", relations={"requires": ["api::TASK-203", "api::REQ-201"]})
        self.assertEqual(self.rows(self.field(entry, ROOT)), [("SPEC-MULTI-DIRECTION-001", "relations.requires", "api::REQ-201")])

    def test_self_qualified_reference_and_related_are_not_checked(self):
        entry = _entry("TASK-104", "TASK", "open", relations={
            "requires": ["web::TASK-103"], "addresses": ["platform::REQ-001:AC-01"], "related": ["api::REQ-201"],
        })
        self.assertEqual(self.field(entry, "web"), [])
        root_entry = _entry("REQ-006", "REQ", relations={"requires": ["platform::REQ-001"], "related": ["api::REQ-201"]})
        self.assertEqual(self.field(root_entry, ROOT), [])


class CoversPriorityTests(_Indexed):
    def test_order_missing_then_direction_then_refines(self):
        entry = _entry(
            "TECH-101", "TECH", relations={"refines": ["platform::REQ-001"]},
            tests=[{"path": "t.py", "covers": [
                "api::REQ-201:AC-99",      # 不在の規範文
                "api::REQ-201",            # 文書ID（covers に指定できない）
                "api::REQ-201:AC-01",      # 存在する別のメンバーの規範文（直接の refines がない）
                "platform::REQ-001:AC-01",  # 向きを満たし、直接 refines する
            ]}],
        )
        rows = self.rows(self.coverage(entry, "web"))
        self.assertEqual(
            rows,
            [
                ("SPEC-TEST-COVERAGE-001", "tests[0].covers", "api::REQ-201:AC-99"),
                ("SPEC-TEST-COVERAGE-001", "tests[0].covers", "api::REQ-201"),
                ("SPEC-MULTI-DIRECTION-001", "tests[0].covers", "api::REQ-201:AC-01"),
            ],
        )
        (direction,) = [d for d in self.coverage(entry, "web") if d.code == "SPEC-MULTI-DIRECTION-001"]
        self.assertEqual(direction.summary, "メンバーから別のメンバーapiの規範文をフィールドcoversに指定できません")
        self.assertEqual(direction.suggestedAction, SUGGESTED)

    def test_direction_does_not_depend_on_a_direct_refines(self):
        # 直接`refines`していても（その`refines`自体も向きに反する）、`covers`の要素は向きの違反になる。
        entry = _entry(
            "TECH-101", "TECH", relations={"refines": ["api::REQ-201:AC-01"]},
            tests=[{"path": "t.py", "covers": ["api::REQ-201:AC-01"]}],
        )
        self.assertEqual(self.rows(self.coverage(entry, "web")), [("SPEC-MULTI-DIRECTION-001", "tests[0].covers", "api::REQ-201:AC-01")])

    def test_root_statement_without_refines_is_still_the_coverage_rule(self):
        entry = _entry("TECH-101", "TECH", tests=[{"path": "t.py", "covers": ["platform::REQ-001:AC-01"]}])
        self.assertEqual(
            self.rows(self.coverage(entry, "web")), [("SPEC-TEST-COVERAGE-001", "tests[0].covers", "platform::REQ-001:AC-01")]
        )

    def test_root_covering_a_member_statement(self):
        entry = _entry("TECH-007", "TECH", tests=[{"path": "t.py", "covers": ["api::REQ-201:AC-01"]}])
        (d,) = self.coverage(entry, ROOT)
        self.assertEqual((d.code, d.summary), (
            "SPEC-MULTI-DIRECTION-001", "ルートワークスペースからメンバーapiの規範文をフィールドcoversに指定できません",
        ))


class FilteredIndexTests(_Indexed):
    """`skip-edge`: 閉包を作る索引から、向きを検査して違反と判定したエッジだけを除く。"""

    def _merged(self, active: str) -> dict:
        index: dict = {}
        for ws_id, entries in self.local.items():
            for local_id, entry in entries.items():
                if ws_id == active:
                    index[local_id] = entry
                index[f"{ws_id}::{local_id}"] = entry
        return index

    def test_only_checked_violations_are_removed(self):
        web_tech = _entry("TECH-101", "TECH", relations={
            "requires": ["api::TECH-202", "platform::TECH-002"], "refines": ["api::REQ-201"],
        })
        self.local["web"]["TECH-101"] = web_tech
        root_req = _entry("REQ-007", "REQ", relations={"refines": ["api::REQ-201"], "requires": ["api::REQ-201"]})
        self.local[ROOT]["REQ-007"] = root_req
        index = self._merged("web")
        filtered = multirelate.direction_filtered_index(
            index, "web", ROOT, self.local, self.stmts, self.known, direction_checked=multirelate.direction_checked_for("web"),
        )
        self.assertEqual(set(filtered), set(index))
        # 起点ワークスペースの文書: すべての関係の違反を除き、向きを満たすエッジは残す。別名のキーも同じビューを指す。
        view = filtered["TECH-101"]
        self.assertIs(filtered["web::TECH-101"], view)
        self.assertEqual(view.frontmatter["relations"], {"requires": ["platform::TECH-002"], "refines": []})
        self.assertEqual(web_tech.frontmatter["relations"]["refines"], ["api::REQ-201"])  # 元の宣言は変えない
        # 他のワークスペースの文書: `requires`だけを検査する。`refines`は向きを検査しないので残す。
        root_view = filtered["platform::REQ-007"]
        self.assertEqual(root_view.frontmatter["relations"], {"refines": ["api::REQ-201"], "requires": []})
        # 違反のない文書は元のエントリのまま。
        self.assertIs(filtered["platform::REQ-001"], self.root_req)
        # `check`の範囲（すべてのエッジ）では、他のワークスペースの文書の`refines`も除く。
        all_checked = multirelate.direction_filtered_index(index, "web", ROOT, self.local, self.stmts, self.known)
        self.assertEqual(all_checked["platform::REQ-007"].frontmatter["relations"], {"refines": [], "requires": []})

    def test_declared_requires_stays_aligned(self):
        view_entry = _entry("REQ-008", "REQ", relations={"requires": ["api::REQ-201", "platform::REQ-001"]})
        view_entry.declared_requires = ["api::REQ-201", "REQ-001"]
        self.local[ROOT]["REQ-008"] = view_entry
        index = self._merged("web")
        filtered = multirelate.direction_filtered_index(
            index, "web", ROOT, self.local, self.stmts, self.known, direction_checked=multirelate.direction_checked_for("web"),
        )
        self.assertEqual(filtered["platform::REQ-008"].declared_requires, ["REQ-001"])

    def test_requires_direction_errors_use_the_declared_spelling(self):
        view_entry = _entry("REQ-008", "REQ", relations={"requires": ["api::REQ-201", "api::ADR-204", "platform::REQ-001"]})
        view_entry.declared_requires = ["api::REQ-201", "api::ADR-204", "REQ-001"]
        self.local[ROOT]["REQ-008"] = view_entry
        errors_for = multirelate.requires_direction_errors("web", ROOT, self.local, self.stmts, self.known)
        # 状態`proposed`のADRへの`requires`は型制約が先なので、向きの誤りにしない。
        self.assertEqual(
            errors_for("platform::REQ-008"),
            [{
                "code": "SPEC-MULTI-DIRECTION-001", "severity": "error", "resultStatus": "failed",
                "summary": "ルートワークスペースからメンバーapiへの関係型requiresは許可されません",
                "suggestedAction": SUGGESTED, "doc_id": "platform::REQ-008", "key": "relations.requires",
                "evidence": "api::REQ-201",
            }],
        )
        self.assertEqual(errors_for("platform::REQ-001"), [])


class CycleSkipTests(unittest.TestCase):
    def test_a_violating_edge_is_not_part_of_a_cycle(self):
        web_a = _entry("TECH-A", "TECH", relations={"requires": ["api::TECH-B"]})
        api_b = _entry("TECH-B", "TECH", relations={"requires": ["web::TECH-A"]})
        entries = {ROOT: [], "web": [web_a], "api": [api_b]}
        self.assertEqual(multirelate.global_cycle_diagnostics(entries, root_ws_id=ROOT), [])
        self.assertEqual(
            multirelate.global_cycle_diagnostics(entries, root_ws_id=ROOT, direction_checked=multirelate.direction_checked_for("web")),
            [],
        )


# --- 3. 操作の経路（実際のGitリポジトリ） -------------------------------------------------------------


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, env={**os.environ, **_GIT_ENV}, check=True, capture_output=True, text=True)


def _write(root: Path, rel: str, content: str) -> None:
    full = root / rel
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")


def _relations(**relations: list[str]) -> str:
    lines = "".join(f"  {k}: [{', '.join(v)}]\n" for k, v in relations.items() if v)
    return f"relations:\n{lines}" if lines else ""


def _req(doc_id: str, *, tested: bool = False, **relations: list[str]) -> str:
    front = f"---\nid: {doc_id}\ntitle: REQ\nstatus: approved\n" + _relations(**relations)
    if tested:
        front += f"tests:\n  - path: tests/t.py\n    covers: [{doc_id}:AC-01]\n    command: t\n"
    return (
        f"{front}---\n\n# {doc_id} REQ\n\n## Intent\n\n意図。\n\n## Acceptance Criteria\n\n"
        f"- [{doc_id}:AC-01] [ACTOR:TargetSystem] [ALWAYS] [MUST] [CONSTRAINT] 秘密情報を出力しない。\n\n"
        "## Verification\n\n未証明。\n"
    )


def _tech(doc_id: str, *, covers: list[str] | None = None, **relations: list[str]) -> str:
    front = f"---\nid: {doc_id}\ntitle: TECH\nstatus: approved\n" + _relations(**relations)
    if covers:
        front += f"tests:\n  - path: tests/t.py\n    covers: [{', '.join(covers)}]\n    command: t\n"
    return f"{front}---\n\n# {doc_id} TECH\n\n## Context\n\n本文。\n"


def _adr(doc_id: str, status: str) -> str:
    return (
        f"---\nid: {doc_id}\ntitle: ADR\nstatus: {status}\n---\n\n# {doc_id} ADR\n\n"
        "## Context\n\n文脈。\n\n## Decision\n\n決定。\n\n## Consequences\n\n結果。\n"
    )


def _without_durations(value):
    if isinstance(value, dict):
        return {k: _without_durations(v) for k, v in value.items() if k != "durationMs"}
    if isinstance(value, list):
        return [_without_durations(v) for v in value]
    return value


class _Repo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(os.path.realpath(tmp.name))
        _git(self.root, "init", "-q", "--initial-branch=main")
        _git(self.root, "config", "user.email", "t@t")
        _git(self.root, "config", "user.name", "t")
        self.build()
        _git(self.root, "add", ".")
        _git(self.root, "commit", "-q", "-m", "base")

    def build(self) -> None:
        raise NotImplementedError

    def _run(self, module, name, argv):
        return module.run(parse_argv([name, *argv, "--format", "json"]), str(self.root), dict(os.environ))

    def context(self, *argv):
        return self._run(context_mod, "context", argv)

    def check(self, *argv):
        return self._run(check_mod, "check", argv)

    def verify(self, *argv):
        return self._run(verify_mod, "verify", argv)

    @staticmethod
    def rows(diagnostics):
        return [(d["code"], d["source"]["workspaceId"], d["source"]["path"], d["source"].get("key"), d.get("evidence"))
                for d in diagnostics]

    def run_cli(self, seed: str, *argv: str) -> str:
        proc = subprocess.run(
            [sys.executable, "-m", "bitz.cli", *argv, "--format", "json"], cwd=self.root,
            env={**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": os.pathsep.join(sys.path)},
            capture_output=True, text=True,
        )
        return json.dumps([proc.returncode, _without_durations(json.loads(proc.stdout))], ensure_ascii=False)


class CompositeRepo(_Repo):
    """ルート`platform`、メンバー`web`（`apps/web`）・`api`（`services/api`）。

    ```
    web::REQ-010 -requires-> api::TECH-201 -requires-> api::ADR-202（proposed）   向きに反するエッジの先の型の不正（skip-edge）
    web::REQ-020 -requires-> platform::REQ-001 -refines-> api::REQ-210            ルートの文書の`refines`は context では検査しない
    web::REQ-030 -requires-> platform::REQ-002 -requires-> api::REQ-210           ルートの文書の`requires`は context でも検査する
    web::REQ-040 -requires-> platform::REQ-003                                    対照（向きを満たす）
    web::TECH-050 covers api::REQ-210:AC-01                                       covers の向き（verify は skip-target）
    ```
    """

    def build(self) -> None:
        r = self.root
        _write(r, ".spec/bitz.yaml", CONFIG + "workspace:\n  id: platform\nmultiWorkspace:\n  members:\n"
               "    - id: web\n      path: apps/web\n    - id: api\n      path: services/api\n" + VERIFY)
        _write(r, "apps/web/.spec/bitz.yaml", CONFIG + "workspace:\n  id: web\n" + VERIFY)
        _write(r, "services/api/.spec/bitz.yaml", CONFIG + "workspace:\n  id: api\n" + VERIFY)
        for base in ("", "apps/web/", "services/api/"):
            _write(r, f"{base}tests/t.py", "x\n")
        web = "apps/web/.spec"
        _write(r, f"{web}/requirements/REQ-010.md", _req("REQ-010", tested=True, requires=["api::TECH-201"]))
        _write(r, f"{web}/requirements/REQ-020.md", _req("REQ-020", tested=True, requires=["platform::REQ-001"]))
        _write(r, f"{web}/requirements/REQ-030.md", _req("REQ-030", tested=True, requires=["platform::REQ-002"]))
        _write(r, f"{web}/requirements/REQ-040.md", _req("REQ-040", tested=True, requires=["platform::REQ-003"]))
        _write(r, f"{web}/technical/TECH-050.md", _tech("TECH-050", covers=["api::REQ-210:AC-01"]))
        _write(r, ".spec/requirements/REQ-001.md", _req("REQ-001", refines=["api::REQ-210"]))
        _write(r, ".spec/requirements/REQ-002.md", _req("REQ-002", requires=["api::REQ-210"]))
        _write(r, ".spec/requirements/REQ-003.md", _req("REQ-003"))
        api = "services/api/.spec"
        _write(r, f"{api}/technical/TECH-201.md", _tech("TECH-201", requires=["ADR-202"]))
        _write(r, f"{api}/decisions/ADR-202.md", _adr("ADR-202", "proposed"))
        _write(r, f"{api}/requirements/REQ-210.md", _req("REQ-210"))


class ContextAndVerifyTests(CompositeRepo):
    def test_skip_edge_does_not_follow_the_violating_edge(self):
        expected = [("SPEC-MULTI-DIRECTION-001", "web", ".spec/requirements/REQ-010.md", "relations.requires", "api::TECH-201")]
        for purpose in ("interpret", "implement", "verify"):
            with self.subTest(purpose=purpose):
                result, code = self.context("web::REQ-010", "--purpose", purpose)
                self.assertEqual((result["status"], code), ("failed", 1))
                # 先の`api::TECH-201 -> ADR-202`（状態proposed）の型の不正は返さない。
                self.assertEqual(self.rows(result["diagnostics"]), expected)
                self.assertEqual(result["resolution"]["unresolvedStrongRelations"], 1)
                self.assertIsNone(result["contextDigest"])
                self.assertEqual(result["diagnostics"][0]["suggestedAction"], SUGGESTED)
        result, code = self.verify("web::REQ-010")
        self.assertEqual((result["status"], code), ("failed", 1))
        (target,) = result["targetResults"]
        self.assertEqual((target["status"], target["bindingRefs"], target["contextDigest"]), ("failed", [], None))
        self.assertEqual(self.rows(target["diagnostics"]), expected)

    def test_unchecked_refines_of_another_workspace_is_followed_and_recorded(self):
        # `context`と`verify`は、閉包に入った他のワークスペースの文書の`refines`の向きを検査せず、従来どおり辿り、
        # 閉包と`crossWorkspaceEdges`に含める（複合ワークスペース仕様 §4.2・§6）。
        result, code = self.context("web::REQ-020", "--purpose", "interpret")
        self.assertEqual((result["status"], code), ("passed", 0), result["diagnostics"])
        self.assertEqual(
            sorted(d["id"] for d in result["documents"]), ["api::REQ-210", "platform::REQ-001", "web::REQ-020"]
        )
        self.assertEqual(
            result["resolution"]["crossWorkspaceEdges"],
            [
                {"relation": "refines", "source": "platform::REQ-001", "target": "api::REQ-210"},
                {"relation": "requires", "source": "web::REQ-020", "target": "platform::REQ-001"},
            ],
        )
        self.assertEqual([w["id"] for w in result["resolution"]["workspaces"]], ["web", "api", "platform"])
        result, code = self.verify("web::REQ-020")
        self.assertEqual((result["status"], code), ("passed", 0), result)
        # 同じ閉包の`verify`のハッシュ値は、目的`verify`のコンテキストと同じ。
        context_verify, _ = self.context("web::REQ-020", "--purpose", "verify")
        self.assertEqual(result["targetResults"][0]["contextDigest"], context_verify["contextDigest"])

    def test_requires_of_another_workspace_is_checked(self):
        result, code = self.context("web::REQ-030", "--purpose", "interpret")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(
            self.rows(result["diagnostics"]),
            [("SPEC-MULTI-DIRECTION-001", "platform", ".spec/requirements/REQ-002.md", "relations.requires", "api::REQ-210")],
        )
        self.assertEqual(
            result["diagnostics"][0]["summary"], "ルートワークスペースからメンバーapiへの関係型requiresは許可されません"
        )
        result, _ = self.verify("web::REQ-030")
        (target,) = result["targetResults"]
        self.assertEqual((target["status"], target["bindingRefs"]), ("failed", []))
        self.assertEqual(
            self.rows(target["diagnostics"]),
            [("SPEC-MULTI-DIRECTION-001", "platform", ".spec/requirements/REQ-002.md", "relations.requires", "api::REQ-210")],
        )

    def test_allowed_direction_passes(self):
        result, code = self.context("web::REQ-040", "--purpose", "interpret")
        self.assertEqual((result["status"], code), ("passed", 0))
        self.assertEqual(
            result["resolution"]["crossWorkspaceEdges"],
            [{"relation": "requires", "source": "web::REQ-040", "target": "platform::REQ-003"}],
        )

    def test_verify_covers_violation_is_skip_target(self):
        result, code = self.verify("web::TECH-050")
        self.assertEqual((result["status"], code), ("failed", 1))
        (target,) = result["targetResults"]
        self.assertEqual((target["status"], target["bindingRefs"]), ("failed", []))
        self.assertIsNotNone(target["contextDigest"])
        self.assertEqual(
            self.rows(target["diagnostics"]),
            [("SPEC-MULTI-DIRECTION-001", "web", ".spec/technical/TECH-050.md", "tests[0].covers", "api::REQ-210:AC-01")],
        )
        self.assertEqual(result["commands"], [])

    def test_output_is_independent_of_hash_seed(self):
        for argv in (("context", "web::REQ-010"), ("context", "web::REQ-020"), ("verify", "--all-workspaces"),
                     ("check", "--all-workspaces")):
            with self.subTest(argv=argv):
                outputs = {seed: self.run_cli(seed, *argv) for seed in ("0", "1", "4242")}
                self.assertEqual(len(set(outputs.values())), 1, outputs)


class CheckTests(CompositeRepo):
    def test_all_workspaces_reports_every_violation_with_its_owner(self):
        result, code = self.check("--all-workspaces")
        self.assertEqual((result["status"], code), ("failed", 1))
        by_ws = {w["id"]: w for w in result["workspaces"]}
        rows = {
            ws: [r for r in self.rows(w["diagnostics"]) if r[0] == "SPEC-MULTI-DIRECTION-001"]
            for ws, w in by_ws.items()
        }
        self.assertEqual(rows["platform"], [
            ("SPEC-MULTI-DIRECTION-001", "platform", ".spec/requirements/REQ-001.md", "relations.refines", "api::REQ-210"),
            ("SPEC-MULTI-DIRECTION-001", "platform", ".spec/requirements/REQ-002.md", "relations.requires", "api::REQ-210"),
        ])
        self.assertEqual(rows["web"], [
            ("SPEC-MULTI-DIRECTION-001", "web", ".spec/requirements/REQ-010.md", "relations.requires", "api::TECH-201"),
            ("SPEC-MULTI-DIRECTION-001", "web", ".spec/technical/TECH-050.md", "tests[0].covers", "api::REQ-210:AC-01"),
        ])
        self.assertEqual(rows["api"], [])

    def test_selected_check_does_not_follow_the_violating_edge(self):
        result, code = self.check("web::REQ-010")
        self.assertEqual((result["status"], code), ("failed", 1))
        # 完全検査の対象は起点だけ（`api::TECH-201`へ辿らないので、その型の不正も返さない）。
        self.assertEqual(result["checkedDocumentCount"], 1)
        self.assertEqual([d["code"] for d in result["diagnostics"]], ["SPEC-MULTI-DIRECTION-001"])

    def test_check_checks_the_refines_of_a_document_of_another_workspace_in_the_closure(self):
        result, code = self.check("web::REQ-020")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(
            [r for r in self.rows(result["diagnostics"]) if r[0] == "SPEC-MULTI-DIRECTION-001"],
            [("SPEC-MULTI-DIRECTION-001", "platform", ".spec/requirements/REQ-001.md", "relations.refines", "api::REQ-210")],
        )
        # `check`の強い関係の閉包は`skip-edge`の先（api::REQ-210）を辿らない: web::REQ-020とplatform::REQ-001。
        self.assertEqual(result["checkedDocumentCount"], 2)


class RootTaskRequiresTests(_Repo):
    """ルートワークスペースのTASKの`requires`はメンバーのTASKだけを指せる。許可される参照は閉包と`crossWorkspaceEdges`に入る。"""

    def build(self) -> None:
        r = self.root
        _write(r, ".spec/bitz.yaml", CONFIG + "workspace:\n  id: platform\nmultiWorkspace:\n  members:\n"
               "    - id: web\n      path: apps/web\n" + VERIFY)
        _write(r, "apps/web/.spec/bitz.yaml", CONFIG + "workspace:\n  id: web\n" + VERIFY)
        _write(r, ".spec/requirements/REQ-001.md", _req("REQ-001"))
        _write(r, "apps/web/.spec/requirements/REQ-100.md", _req("REQ-100"))
        task = "---\nid: {id}\ntitle: TASK\nstatus: {status}\nrelations:\n  addresses: [{addresses}]\n{requires}---\n\n# {id} TASK\n\n## Objective\n\n目的。\n"
        _write(r, ".spec/tasks/TASK-001.md", task.format(
            id="TASK-001", status="open", addresses="REQ-001:AC-01", requires="  requires: [web::TASK-101]\n"))
        _write(r, ".spec/tasks/TASK-002.md", task.format(
            id="TASK-002", status="open", addresses="REQ-001:AC-01", requires="  requires: [web::REQ-100]\n"))
        _write(r, "apps/web/.spec/tasks/TASK-101.md", task.format(
            id="TASK-101", status="done", addresses="platform::REQ-001:AC-01", requires=""))

    def test_task_to_task_is_allowed(self):
        result, code = self.context("TASK-001", "--purpose", "interpret")
        self.assertEqual((result["status"], code), ("passed", 0), result["diagnostics"])
        self.assertIn("web::TASK-101", [d["id"] for d in result["documents"]])
        self.assertIn(
            {"relation": "requires", "source": "platform::TASK-001", "target": "web::TASK-101"},
            result["resolution"]["crossWorkspaceEdges"],
        )

    def test_task_to_member_req_is_a_violation(self):
        result, code = self.context("TASK-002", "--purpose", "interpret")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(
            self.rows(result["diagnostics"]),
            [("SPEC-MULTI-DIRECTION-001", "platform", ".spec/tasks/TASK-002.md", "relations.requires", "web::REQ-100")],
        )


def _doc(kind: str, doc_id: str, status: str = "approved", **relations: list[str]) -> str:
    """REQ（`MUST`1件）、TECH、TASKの文書。"""

    front = f"---\nid: {doc_id}\ntitle: {kind}\nstatus: {status}\n" + _relations(**relations)
    if kind == "REQ":
        return _req(doc_id).replace("status: approved\n", f"status: {status}\n" + _relations(**relations), 1)
    if kind == "TASK":
        return f"{front}---\n\n# {doc_id} TASK\n\n## Objective\n\n目的。\n"
    return f"{front}---\n\n# {doc_id} TECH\n\n## Context\n\n本文。\n"


class _ThreeWorkspaces(_Repo):
    """ルート`platform`、メンバー`web`（`apps/web`）・`api`（`services/api`）。操作は`apps/web`で実行する（作業ワークスペース`web`）。"""

    def files(self) -> dict[str, str]:
        raise NotImplementedError

    def _run(self, module, name, argv):
        return module.run(parse_argv([name, *argv, "--format", "json"]), str(self.root / "apps/web"), dict(os.environ))

    def run_cli(self, seed: str, *argv: str) -> str:
        proc = subprocess.run(
            [sys.executable, "-m", "bitz.cli", *argv, "--format", "json"], cwd=self.root / "apps/web",
            env={**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": os.pathsep.join(sys.path)},
            capture_output=True, text=True,
        )
        return json.dumps([proc.returncode, _without_durations(json.loads(proc.stdout))], ensure_ascii=False)

    def build(self) -> None:
        r = self.root
        _write(r, ".spec/bitz.yaml", CONFIG + "workspace:\n  id: platform\nmultiWorkspace:\n  members:\n"
               "    - id: web\n      path: apps/web\n    - id: api\n      path: services/api\n" + VERIFY)
        _write(r, "apps/web/.spec/bitz.yaml", CONFIG + "workspace:\n  id: web\n" + VERIFY)
        _write(r, "services/api/.spec/bitz.yaml", CONFIG + "workspace:\n  id: api\n" + VERIFY)
        for base in ("", "apps/web/", "services/api/"):
            _write(r, f"{base}tests/t.py", "x\n")
        for rel, content in self.files().items():
            _write(r, rel, content)


class DownwardRefinesTests(_ThreeWorkspaces):
    """下方向の具体化の向き（§4.2の2026-12-05の追記）。起点ワークスペースの文書が閉包の文書（またはその規範文）を向きに反して
    `refines`すると、その`refines`に`SPEC-MULTI-DIRECTION-001`を返し、その文書を閉包に含めない。

    ```
    api::TECH-002 -refines-> web::REQ-001          他のワークスペースの文書の`refines`は検査せずに辿る（Sに入る）
    web::TECH-003 -refines-> api::TECH-002         向きに反する下方向の具体化（返す）
    web::TECH-004 -refines-> api::REQ-900          閉包の外の文書への違反（返さない）
    web::TECH-008（draft）-refines-> api::TECH-002   interpretだけ`advisory`で辿るはずの違反
    web::TECH-009 -refines-> REQ-001, api::TECH-002 別のエッジで閉包に入る文書（関係の検査が1件だけ返す）
    api::REQ-006 -refines-> web::REQ-005:AC-01；web::TECH-007 -refines-> api::REQ-006:AC-01（規範文の具体化）
    ```
    """

    def files(self) -> dict[str, str]:
        web, api = "apps/web/.spec", "services/api/.spec"
        return {
            f"{web}/requirements/REQ-001.md": _req("REQ-001", tested=True),
            f"{api}/technical/TECH-002.md": _doc("TECH", "TECH-002", refines=["web::REQ-001"]),
            f"{web}/technical/TECH-003.md": _doc("TECH", "TECH-003", refines=["api::TECH-002"]),
            f"{web}/technical/TECH-004.md": _doc("TECH", "TECH-004", refines=["api::REQ-900"]),
            f"{api}/requirements/REQ-900.md": _req("REQ-900"),
            f"{web}/technical/TECH-008.md": _doc("TECH", "TECH-008", "draft", refines=["api::TECH-002"]),
            f"{web}/technical/TECH-009.md": _doc("TECH", "TECH-009", refines=["REQ-001", "api::TECH-002"]),
            f"{web}/requirements/REQ-005.md": _req("REQ-005", tested=True),
            f"{api}/requirements/REQ-006.md": _doc("REQ", "REQ-006", refines=["web::REQ-005:AC-01"]),
            f"{web}/technical/TECH-007.md": _doc("TECH", "TECH-007", refines=["api::REQ-006:AC-01"]),
        }

    def _row(self, doc: str, evidence: str):
        return ("SPEC-MULTI-DIRECTION-001", "web", f".spec/technical/{doc}.md", "relations.refines", evidence)

    def test_interpret_reports_the_downward_refines_including_draft(self):
        result, code = self.context("REQ-001", "--purpose", "interpret")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(self.rows(result["diagnostics"]), [
            self._row("TECH-003", "api::TECH-002"),
            self._row("TECH-008", "api::TECH-002"),
            self._row("TECH-009", "api::TECH-002"),
        ])
        self.assertEqual(result["resolution"]["unresolvedStrongRelations"], 3)
        self.assertIsNone(result["contextDigest"])
        for d in result["diagnostics"]:
            self.assertEqual(d["summary"], "メンバーから別のメンバーapiへの関係型refinesは許可されません")
            self.assertEqual(d["suggestedAction"], SUGGESTED)

    def test_implement_does_not_follow_a_draft(self):
        result, code = self.context("REQ-001", "--purpose", "implement")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(self.rows(result["diagnostics"]), [
            self._row("TECH-003", "api::TECH-002"), self._row("TECH-009", "api::TECH-002"),
        ])

    def test_multiple_roots_report_each_edge_once(self):
        result, _code = self.context("REQ-001", "REQ-001:AC-01", "--purpose", "implement")
        self.assertEqual(self.rows(result["diagnostics"]), [
            self._row("TECH-003", "api::TECH-002"), self._row("TECH-009", "api::TECH-002"),
        ])

    def test_verify_reports_the_downward_refines_and_starts_no_test(self):
        result, code = self.verify("REQ-001")
        self.assertEqual((result["status"], code), ("failed", 1))
        target = result["targetResults"][0]
        self.assertEqual(self.rows(target["diagnostics"]), [
            self._row("TECH-003", "api::TECH-002"), self._row("TECH-009", "api::TECH-002"),
        ])
        self.assertIsNone(target["contextDigest"])
        self.assertEqual(result["commands"], [])

    def test_statement_refinement(self):
        expected = [self._row("TECH-007", "api::REQ-006:AC-01")]
        result, code = self.context("REQ-005", "--purpose", "implement")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(self.rows(result["diagnostics"]), expected)
        result, code = self.verify("REQ-005:AC-01")
        self.assertEqual(self.rows(result["targetResults"][0]["diagnostics"]), expected)

    def test_a_violation_outside_the_closure_is_not_reported(self):
        result, code = self.context("REQ-005", "--purpose", "interpret")
        self.assertNotIn("TECH-004", json.dumps(result["diagnostics"]))
        # 修飾した起点は、その文書のワークスペース（api）を起点ワークスペースにする。webの文書TECH-004の`refines`は
        # 他のワークスペースの文書の`refines`なので検査せず、従来どおり辿る。
        result, code = self.context("api::REQ-900", "--purpose", "interpret")
        self.assertEqual((result["status"], code), ("passed", 0), result["diagnostics"])
        self.assertEqual([d["id"] for d in result["documents"]], ["api::REQ-900", "web::TECH-004"])

    def test_check_cuts_the_chain_at_the_first_violation(self):
        # `check`はすべてのエッジを検査するので、api::REQ-006の`refines`も向きに反し、api::REQ-006は閉包に入らない
        # （直接の逆参照として完全検査し、その違反を返す）。web::TECH-007は閉包の文書を具体化しないので返さない。
        result, code = self.check("REQ-005")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(
            self.rows(result["diagnostics"]),
            [("SPEC-MULTI-DIRECTION-001", "api", ".spec/requirements/REQ-006.md", "relations.refines", "web::REQ-005:AC-01")],
        )

    def test_output_is_independent_of_hash_seed(self):
        for argv in (("context", "web::REQ-001"), ("verify", "web::REQ-001"), ("verify", "--all-workspaces")):
            with self.subTest(argv=argv):
                outputs = {seed: self.run_cli(seed, *argv) for seed in ("0", "1", "4242")}
                self.assertEqual(len(set(outputs.values())), 1, outputs)


class VerifyTaskRequiresScopeTests(_ThreeWorkspaces):
    """`verify`の起点のTASKの`requires`で着き、コンテキストへ含めない文書は、起点ワークスペースの文書でも`requires`だけの向きを
    検査し、ほかのエッジは辿る（§4.2の2026-12-05の追記、指摘1）。

    ```
    web::TASK-001（open）-requires-> TASK-002（done）-addresses-> api::REQ-900:AC-01（draft）  辿って適用可能性を検査する
    web::TASK-010（open）-requires-> TASK-011（done）-requires-> api::TASK-012                 `requires`は検査する
    web::TASK-020（open）-requires-> TASK-021（done）-addresses-> api::REQ-901:AC-01（approved）対照
    ```
    """

    def files(self) -> dict[str, str]:
        web, api = "apps/web/.spec", "services/api/.spec"
        return {
            f"{web}/requirements/REQ-001.md": _req("REQ-001", tested=True),
            f"{web}/tasks/TASK-001.md": _doc("TASK", "TASK-001", "open", addresses=["REQ-001:AC-01"], requires=["TASK-002"]),
            f"{web}/tasks/TASK-002.md": _doc("TASK", "TASK-002", "done", addresses=["api::REQ-900:AC-01"]),
            f"{api}/requirements/REQ-900.md": _doc("REQ", "REQ-900", "draft"),
            f"{web}/tasks/TASK-010.md": _doc("TASK", "TASK-010", "open", addresses=["REQ-001:AC-01"], requires=["TASK-011"]),
            f"{web}/tasks/TASK-011.md": _doc("TASK", "TASK-011", "done", requires=["api::TASK-012"]),
            f"{api}/tasks/TASK-012.md": _doc("TASK", "TASK-012", "done", addresses=["REQ-901:AC-01"]),
            f"{api}/requirements/REQ-901.md": _req("REQ-901"),
            f"{web}/tasks/TASK-020.md": _doc("TASK", "TASK-020", "open", addresses=["REQ-001:AC-01"], requires=["TASK-021"]),
            f"{web}/tasks/TASK-021.md": _doc("TASK", "TASK-021", "done", addresses=["api::REQ-901:AC-01"]),
        }

    def test_other_edges_are_followed_and_checked_for_applicability(self):
        expected = [("CTX-STATE-001", "api", ".spec/requirements/REQ-900.md", None, None)]
        result, code = self.verify("TASK-001")
        self.assertEqual((result["status"], code), ("blocked", 2))
        self.assertEqual(self.rows(result["targetResults"][0]["diagnostics"]), expected)
        result, code = self.context("TASK-001", "--purpose", "verify")
        self.assertEqual((result["status"], code), ("blocked", 2))
        self.assertEqual(self.rows(result["diagnostics"]), expected)
        self.assertEqual(result["resolution"]["unresolvedStrongRelations"], 0)

    def test_requires_is_still_checked(self):
        result, code = self.verify("TASK-010")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(
            self.rows(result["targetResults"][0]["diagnostics"]),
            [("SPEC-MULTI-DIRECTION-001", "web", ".spec/tasks/TASK-011.md", "relations.requires", "api::TASK-012")],
        )

    def test_an_unchecked_violation_alone_passes(self):
        result, code = self.verify("TASK-020")
        self.assertEqual((result["status"], code), ("passed", 0), result)

    def test_implement_keeps_checking_every_edge_of_the_context(self):
        # `implement`では起点の`requires`の範囲もコンテキストに入るので、TASK-002の`addresses`を検査する。
        result, code = self.context("TASK-001", "--purpose", "implement")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(
            self.rows(result["diagnostics"]),
            [("SPEC-MULTI-DIRECTION-001", "web", ".spec/tasks/TASK-002.md", "relations.addresses", "api::REQ-900:AC-01")],
        )


class _SupersedesFromRequiresRange(_ThreeWorkspaces):
    """`verify`の起点のTASKの`requires`で着き、コンテキストへ含めない文書の`supersedes`（再検分の指摘A）。

    ```
    web::TASK-001（open）-addresses-> REQ-001:AC-01；-requires-> TASK-002（done）-addresses-> <置換する文書>:AC-01
    web::REQ-001 -requires-> platform::TECH-100 -refines-> api::REQ-003（閉包の文書）
    <置換する文書>（REPLACER）-supersedes-> api::REQ-003
    ```
    REPLACERが作業ワークスペースwebの文書でも、コンテキストへ含めない文書なので`supersedes`の向きを検査せずに辿り、ルートワークスペースに
    置いた場合と同じ結果にする（複合ワークスペース仕様 §4.2の2026-12-05の追記）。``CYCLE``が真ならapi::REQ-003もREPLACERを`supersedes`する。
    """

    REPLACER = "web::REQ-002"
    CYCLE = False

    def files(self) -> dict[str, str]:
        web, api = "apps/web/.spec", "services/api/.spec"
        ws, local = self.REPLACER.split("::")
        replacer_ref = "REQ-002:AC-01" if ws == "web" else f"{self.REPLACER}:AC-01"
        base = {"web": web, "platform": ".spec"}[ws]
        return {
            f"{web}/requirements/REQ-001.md": _req("REQ-001", tested=True, requires=["platform::TECH-100"]),
            ".spec/technical/TECH-100.md": _doc("TECH", "TECH-100", refines=["api::REQ-003"]),
            f"{api}/requirements/REQ-003.md": (
                _doc("REQ", "REQ-003", supersedes=[self.REPLACER]) if self.CYCLE else _req("REQ-003")
            ),
            f"{web}/tasks/TASK-001.md": _doc("TASK", "TASK-001", "open", addresses=["REQ-001:AC-01"], requires=["TASK-002"]),
            f"{web}/tasks/TASK-002.md": _doc("TASK", "TASK-002", "done", addresses=[replacer_ref]),
            f"{base}/requirements/REQ-002.md": _doc("REQ", local, supersedes=["api::REQ-003"]),
        }

    def outcome(self):
        result, code = self.verify("TASK-001")
        target = result["targetResults"][0]
        rows = [(d["code"], d["source"]["workspaceId"], d["source"]["path"], d["source"].get("key"), d.get("evidence"))
                for d in target["diagnostics"]]
        return (result["status"], code), rows, target

    def context_outcome(self):
        result, code = self.context("TASK-001", "--purpose", "verify")
        return (result["status"], code), self.rows(result["diagnostics"])


_SUPERSEDED = ("CTX-STATE-SUPERSEDED-001", "api", ".spec/requirements/REQ-003.md", None, None)


class SupersedesFromRequiresRangeS3Tests(_SupersedesFromRequiresRange):
    def test_the_successor_in_the_requires_range_is_found(self):
        status, rows, target = self.outcome()
        self.assertEqual(status, ("blocked", 2))
        self.assertEqual(rows, [_SUPERSEDED])
        self.assertIsNone(target["contextDigest"])
        self.assertEqual(self.context_outcome(), (("blocked", 2), [_SUPERSEDED]))


class SupersedesFromRequiresRangeS4Tests(_SupersedesFromRequiresRange):
    REPLACER = "platform::REQ-002"

    def test_control_with_the_successor_in_the_root(self):
        status, rows, _target = self.outcome()
        self.assertEqual(status, ("blocked", 2))
        self.assertEqual(rows, [_SUPERSEDED])


_CYCLE = ("CTX-CYCLE-001", "api", ".spec/requirements/REQ-003.md", "relations.supersedes")


class SupersedesFromRequiresRangeS1Tests(_SupersedesFromRequiresRange):
    CYCLE = True

    def test_the_cycle_through_the_requires_range_is_detected(self):
        status, rows, _target = self.outcome()
        # 対照（S2）と同じ形: 循環、api::REQ-003の置換、置換し合うREQ-002の置換（コンテキストへ含めない文書も状態を検査する）。
        expected = [_CYCLE, _SUPERSEDED[:4], ("CTX-STATE-SUPERSEDED-001", "web", ".spec/requirements/REQ-002.md", None)]
        self.assertEqual(status, ("failed", 1))
        self.assertEqual([r[:4] for r in rows], expected)
        context_status, context_rows = self.context_outcome()
        self.assertEqual(context_status, ("failed", 1))
        self.assertEqual([r[:4] for r in context_rows], expected)

    def test_output_is_independent_of_hash_seed(self):
        for argv in (("verify", "TASK-001"), ("context", "TASK-001", "--purpose", "verify")):
            with self.subTest(argv=argv):
                outputs = {seed: self.run_cli(seed, *argv) for seed in ("0", "1", "4242")}
                self.assertEqual(len(set(outputs.values())), 1, outputs)


class SupersedesFromRequiresRangeS2Tests(_SupersedesFromRequiresRange):
    REPLACER = "platform::REQ-002"
    CYCLE = True

    def test_control_with_the_successor_in_the_root(self):
        status, rows, _target = self.outcome()
        self.assertEqual(status, ("failed", 1))
        self.assertEqual(
            [r[:4] for r in rows],
            [_CYCLE, _SUPERSEDED[:4], ("CTX-STATE-SUPERSEDED-001", "platform", ".spec/requirements/REQ-002.md", None)],
        )


class SupersedesOutsideTheClosureTests(_ThreeWorkspaces):
    """閉包の外の起点ワークスペースの文書が、閉包の文書を向きに反して`supersedes`する（置換の後継を逆向きに探す参照）。
    その文書が閉包の外にあっても`SPEC-MULTI-DIRECTION-001`を返し、後継として扱わず、循環の検査にも含めない（§4.2の2026-12-05の追記）。

    ```
    web::REQ-001 -requires-> platform::TECH-100 -refines-> api::REQ-003（閉包の文書。上方向だけで入る）
    web::REQ-009（閉包の外）-supersedes-> api::REQ-003；api::REQ-003 -supersedes-> web::REQ-009（循環になり得る）
    web::REQ-010 -requires-> REQ-011；REQ-011 -supersedes-> api::REQ-012（閉包の文書が宣言する違反は関係の検査の1件だけ）
    api::REQ-020 -supersedes-> web::REQ-021（他のワークスペースの文書の`supersedes`は検査しない）
    ```
    """

    def files(self) -> dict[str, str]:
        web, api = "apps/web/.spec", "services/api/.spec"
        return {
            f"{web}/requirements/REQ-001.md": _req("REQ-001", tested=True, requires=["platform::TECH-100"]),
            ".spec/technical/TECH-100.md": _doc("TECH", "TECH-100", refines=["api::REQ-003"]),
            f"{api}/requirements/REQ-003.md": _doc("REQ", "REQ-003", supersedes=["web::REQ-009"]),
            f"{web}/requirements/REQ-009.md": _doc("REQ", "REQ-009", supersedes=["api::REQ-003"]),
            f"{web}/requirements/REQ-010.md": _req("REQ-010", tested=True, requires=["REQ-011"]),
            f"{web}/requirements/REQ-011.md": _doc("REQ", "REQ-011", supersedes=["api::REQ-012"]),
            f"{api}/requirements/REQ-012.md": _req("REQ-012"),
            f"{web}/requirements/REQ-021.md": _req("REQ-021", tested=True),
            f"{api}/requirements/REQ-020.md": _doc("REQ", "REQ-020", supersedes=["web::REQ-021"]),
        }

    ROW = ("SPEC-MULTI-DIRECTION-001", "web", ".spec/requirements/REQ-009.md", "relations.supersedes", "api::REQ-003")

    def test_context_reports_it_and_finds_no_cycle(self):
        for purpose in ("interpret", "implement", "verify"):
            with self.subTest(purpose=purpose):
                result, code = self.context("REQ-001", "--purpose", purpose)
                self.assertEqual((result["status"], code), ("failed", 1))
                self.assertEqual(self.rows(result["diagnostics"]), [self.ROW])
                self.assertEqual(result["resolution"]["unresolvedStrongRelations"], 1)
                self.assertEqual(
                    result["diagnostics"][0]["summary"], "メンバーから別のメンバーapiへの関係型supersedesは許可されません"
                )
                self.assertEqual(result["diagnostics"][0]["suggestedAction"], SUGGESTED)

    def test_verify_reports_it_without_a_successor(self):
        result, code = self.verify("REQ-001")
        self.assertEqual((result["status"], code), ("failed", 1))
        target = result["targetResults"][0]
        self.assertEqual(self.rows(target["diagnostics"]), [self.ROW])
        self.assertIsNone(target["contextDigest"])
        self.assertEqual(result["commands"], [])

    def test_a_document_in_the_closure_is_reported_once(self):
        result, code = self.context("REQ-010", "--purpose", "implement")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(
            self.rows(result["diagnostics"]),
            [("SPEC-MULTI-DIRECTION-001", "web", ".spec/requirements/REQ-011.md", "relations.supersedes", "api::REQ-012")],
        )

    def test_supersedes_of_another_workspace_is_not_checked(self):
        # api::REQ-020は他のワークスペースの文書なので`supersedes`を検査せず、後継として扱う（従来どおり）。
        result, code = self.context("REQ-021", "--purpose", "implement")
        self.assertEqual((result["status"], code), ("blocked", 2))
        self.assertEqual([d["code"] for d in result["diagnostics"]], ["CTX-STATE-SUPERSEDED-001"])
        self.assertNotIn("SPEC-MULTI-DIRECTION-001", json.dumps(result["diagnostics"]))

    def test_output_is_independent_of_hash_seed(self):
        for argv in (("context", "REQ-001"), ("verify", "REQ-001")):
            with self.subTest(argv=argv):
                outputs = {seed: self.run_cli(seed, *argv) for seed in ("0", "1", "4242")}
                self.assertEqual(len(set(outputs.values())), 1, outputs)


class DuplicateBeyondViolationTests(_ThreeWorkspaces):
    """向きに反すると判定したエッジの参照先は、文書IDの重複を返す範囲に含めない（§4.2の2026-12-05の追記、指摘2）。

    ```
    web::REQ-001 -refines-> api::REQ-500 -requires-> api::TECH-600（2ファイル）   重複を返さない
    web::REQ-002 -requires-> platform::REQ-700 -requires-> TECH-800（2ファイル）   対照（返す）
    ```
    """

    def files(self) -> dict[str, str]:
        web, api = "apps/web/.spec", "services/api/.spec"
        return {
            f"{web}/requirements/REQ-001.md": _req("REQ-001", refines=["api::REQ-500"]),
            f"{api}/requirements/REQ-500.md": _req("REQ-500", requires=["TECH-600"]),
            f"{api}/technical/TECH-600.md": _doc("TECH", "TECH-600"),
            f"{api}/technical/TECH-600-copy.md": _doc("TECH", "TECH-600"),
            f"{web}/requirements/REQ-002.md": _req("REQ-002", requires=["platform::REQ-700"]),
            ".spec/requirements/REQ-700.md": _req("REQ-700", requires=["TECH-800"]),
            ".spec/technical/TECH-800.md": _doc("TECH", "TECH-800"),
            ".spec/technical/TECH-800-copy.md": _doc("TECH", "TECH-800"),
        }

    def test_context_and_check_do_not_report_a_duplicate_beyond_a_violation(self):
        expected = [("SPEC-MULTI-DIRECTION-001", "web", ".spec/requirements/REQ-001.md", "relations.refines", "api::REQ-500")]
        result, code = self.context("REQ-001", "--purpose", "interpret")
        self.assertEqual((result["status"], code), ("failed", 1))
        self.assertEqual(self.rows(result["diagnostics"]), expected)
        result, code = self.check("REQ-001")
        self.assertEqual(self.rows(result["diagnostics"]), expected)
        self.assertEqual(result["checkedDocumentCount"], 1)

    def test_a_duplicate_on_an_allowed_path_is_reported(self):
        for argv in (("context", "REQ-002", "--purpose", "interpret"), ("check", "REQ-002")):
            with self.subTest(argv=argv):
                result, code = getattr(self, argv[0])(*argv[1:])
                self.assertIn(
                    ("SPEC-ID-DUPLICATE-001", "platform"),
                    [(d["code"], d["source"]["workspaceId"]) for d in result["diagnostics"]],
                )

    def test_tracker_without_direction_still_follows_every_edge(self):
        # 向きの検査を渡さない追跡（単一ワークスペースと同じ経路）は、従来どおりすべてのエッジを辿る。
        from bitz import dupclosure, document as document_mod

        entries_by_ws = {}
        for ws, base in (("web", "apps/web"), ("api", "services/api"), (ROOT, ".")):
            entries_by_ws[ws] = document_mod.build_catalog(str(self.root / base), ws).entries
        tracker = dupclosure.tracker_for(entries_by_ws, "web", True)
        self.assertEqual(
            [(g.workspace_id, g.doc_id) for g in tracker.traversed_by_roots(["REQ-001"], "interpret")], [("api", "TECH-600")]
        )
        scope = multirelate.DirectionScope("web", ROOT, *multirelate.merge_indices("web", entries_by_ws)[2:])
        tracker = dupclosure.tracker_for(entries_by_ws, "web", True, direction=scope)
        self.assertEqual(tracker.traversed_by_roots(["REQ-001"], "interpret"), [])


class SingleWorkspaceIsUnaffectedTests(_Repo):
    """単一ワークスペースでは向きを検査せず、向きの検査の関数を呼ばない。"""

    def build(self) -> None:
        r = self.root
        _write(r, ".spec/bitz.yaml", CONFIG + "workspace:\n  id: solo\n" + VERIFY)
        _write(r, "tests/t.py", "x\n")
        _write(r, ".spec/requirements/REQ-001.md", _req("REQ-001", tested=True, requires=["REQ-002"]))
        _write(r, ".spec/requirements/REQ-002.md", _req("REQ-002", tested=True))
        _write(r, ".spec/technical/TECH-003.md", _tech("TECH-003", covers=["REQ-001:AC-01"], refines=["REQ-001:AC-01"]))

    def test_operations_do_not_use_the_direction_check(self):
        def forbidden(*_args, **_kwargs):
            raise AssertionError("単一ワークスペースで向きの検査を呼んだ")

        with mock.patch.object(multirelate, "direction_filtered_index", forbidden), \
                mock.patch.object(multirelate, "requires_direction_errors", forbidden), \
                mock.patch.object(multirelate, "DirectionScope", forbidden), \
                mock.patch.object(multirelate, "direction_violates", forbidden), \
                mock.patch.object(multirelate, "covers_direction_violates", forbidden):
            result, code = self.context("REQ-001", "--purpose", "implement")
            self.assertEqual(result["documents"][0]["id"], "REQ-001")
            self.assertNotIn("SPEC-MULTI-DIRECTION-001", [d["code"] for d in result["diagnostics"]])
            self.assertNotIn("crossWorkspaceEdges", result["resolution"])
            result, code = self.check("--full")
            self.assertEqual((result["status"], code), ("passed", 0), result["diagnostics"])
            result, code = self.verify("REQ-001")
            self.assertEqual((result["status"], code), ("passed", 0), result)


if __name__ == "__main__":
    unittest.main()
