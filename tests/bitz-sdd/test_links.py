"""文書のつながり（links、graph）と、切れたリンクの正しいパスの提示の単体試験（spec/11_links.md、REQ-004）。

fixture の Core は本物の文書索引を持ち、索引の後に文書を変えられないので、索引の読み方の誤り（EXT-CORE-INDEX-UNAVAILABLE）、
索引の後の変更（EXT-INPUT-CHANGED）、別のワークスペースへの関係、性能は、偽の Core で確かめる。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import textwrap
import time
import unittest
from pathlib import Path
from typing import Any

from bitz_sdd import doclinks, suggestions
from bitz_sdd.schemas import Schemas

from sddtestlib import PLUGIN, TempWorkspace, codes, lint_json, make_fake_core, note_text, run_cli

SCHEMAS = Schemas.load()
DOCTOR_OK = {"checks": [{"name": "plugin", "status": "passed"}]}


def core_entry(
    document_id: str,
    path: str,
    *,
    title: str = "題",
    status: str = "draft",
    relations: list[tuple[str, str, str]] | None = None,
    extensions: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """索引の文書の要素（relations は（type、workspaceId、target））。"""
    return {
        "workspaceId": "root",
        "id": document_id,
        "path": path,
        "title": title,
        "status": status,
        "extensions": extensions or {},
        "statements": [],
        "relations": [{"type": t, "workspaceId": w, "target": g} for t, w, g in relations or []],
        "implements": [],
        "changes": [],
        "tests": [],
    }


def index_result(entries: list[dict[str, Any]], **overrides: Any) -> dict[str, Any]:
    result = {
        "schemaVersion": "1.1",
        "operation": "index",
        "scope": "workspace",
        "status": "passed",
        "workspaces": [{"id": "root", "path": "."}],
        "diagnostics": [],
        "documents": entries,
        "documentCount": len(entries),
    }
    result.update(overrides)
    return result


def core_file(document_id: str, *, title: str = "題", status: str = "draft", body: str = "", frontmatter: str = "") -> str:
    return f"---\nid: {document_id}\ntitle: {title}\nstatus: {status}\n{frontmatter}---\n\n# {document_id} {title}\n{body}"


def make_index_core(directory: Path, stdout: bytes | None, exit_code: int = 0) -> str:
    """doctor は通過し、index は stdout（None なら index を持たない Core 1.0 の振る舞い）を返す偽の Core。"""
    payload = directory / "index_stdout.bin"
    if stdout is None:
        if payload.exists():
            payload.unlink()
    else:
        payload.write_bytes(stdout)
    script = directory / "fake_index_core.py"
    script.write_text(
        textwrap.dedent(
            f"""\
            import os, sys
            payload = {str(payload)!r}
            if "doctor" in sys.argv[1:]:
                print({json.dumps(json.dumps(DOCTOR_OK))})
            elif "index" in sys.argv[1:] and os.path.exists(payload):
                with open(payload, "rb") as stream:
                    sys.stdout.buffer.write(stream.read())
                sys.exit({exit_code})
            else:
                print("unknown command", file=sys.stderr)
                sys.exit(4)
            """
        ),
        encoding="utf-8",
    )
    return f"{sys.executable} {script}"


def snapshot(root: Path) -> dict[str, str]:
    """作業ツリーのファイルの内容の hash（書き換えの検査に使う）。"""
    found: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() or path.is_symlink():
            found[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "link"
    return found


class LinksCase(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)

    def core(self, entries: list[dict[str, Any]], **overrides: Any) -> str:
        return make_index_core(self.ws.tmp, json.dumps(index_result(entries, **overrides), ensure_ascii=False).encode("utf-8"))

    def run_json(self, argv: list[str], core: str) -> tuple[int, dict[str, Any], str]:
        code, out, err = run_cli([*argv, "--format", "json"], self.ws.root, core)
        self.assertTrue(out, err)
        result = json.loads(out)
        validator = SCHEMAS.links_result_validator if argv[0] == "links" else SCHEMAS.graph_result_validator
        self.assertEqual([error.message for error in validator.iter_errors(result)], [])
        return code, result, err

    def standard(self) -> str:
        """REQ-001 と TASK-001（索引と同じ内容のファイル）と、REQ-001 を調べる note。"""
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", title="要求", body="\nNOTE-001 を見る。\n"))
        self.ws.write(
            ".spec/tasks/TASK-001.md",
            core_file("TASK-001", title="作業", status="open", body="\n[要求](../requirements/REQ-001.md)\n"),
        )
        self.ws.write(
            ".spec/notes/NOTE-001.md",
            note_text(
                "NOTE-001",
                title="調査",
                extra_frontmatter="relations:\n  analyzes: [REQ-001]\n",
                extra_body="\n[要求](../requirements/REQ-001.md) と REQ-001 と TASK-001。\n",
            ),
        )
        return self.core(
            [
                core_entry("REQ-001", ".spec/requirements/REQ-001.md", title="要求"),
                core_entry(
                    "TASK-001",
                    ".spec/tasks/TASK-001.md",
                    title="作業",
                    status="open",
                    relations=[("addresses", "root", "REQ-001:AC-01"), ("related", "other", "REQ-001")],
                ),
            ]
        )


class LinksReturnsConnections(LinksCase):
    """REQ-004:AC-01 出るつながりと入るつながりを、型のある関係、本文のリンク、本文での言及に分けて返す。"""

    def test_outgoing_and_incoming_are_split(self) -> None:
        core = self.standard()
        code, result, _ = self.run_json(["links", "REQ-001"], core)
        self.assertEqual((code, result["status"]), (0, "passed"))
        self.assertEqual(result["document"], {"id": "REQ-001", "kind": "requirement", "path": ".spec/requirements/REQ-001.md", "title": "要求"})
        self.assertEqual(result["outgoing"]["relations"], [])
        self.assertEqual(result["outgoing"]["mentions"], [{"id": "NOTE-001", "path": ".spec/notes/NOTE-001.md", "lines": [9]}])
        incoming = result["incoming"]
        self.assertEqual(
            [(item["relation"], item["value"], item["id"]) for item in incoming["relations"]],
            [("addresses", "REQ-001:AC-01", "TASK-001"), ("analyzes", "REQ-001", "NOTE-001")],
        )
        self.assertEqual([(item["id"], item["line"]) for item in incoming["links"]], [("NOTE-001", 33), ("TASK-001", 9)])
        self.assertEqual([(item["id"], item["lines"]) for item in incoming["mentions"]], [("NOTE-001", [33])])

    def test_relations_to_another_workspace_are_not_used(self) -> None:
        """workspaceId が workspaces[0].id でない関係（related、other）は、同じ ID のローカルの REQ-001 へ入る関係にしない。"""
        core = self.standard()
        _, result, _ = self.run_json(["links", "TASK-001"], core)
        self.assertEqual([item["relation"] for item in result["outgoing"]["relations"]], ["addresses"])
        _, result, _ = self.run_json(["links", "REQ-001"], core)
        self.assertNotIn("related", [item["relation"] for item in result["incoming"]["relations"]])

    def test_text_form(self) -> None:
        core = self.standard()
        code, out, err = run_cli(["links", "REQ-001"], self.ws.root, core)
        self.assertEqual(code, 0, err)
        for expected in ("出るもの:", "入るもの:", "    TASK-001 作業 .spec/tasks/TASK-001.md: addresses REQ-001:AC-01\n", "NOTE-001 調査"):
            self.assertIn(expected, out)

    def test_text_form_groups_rows_and_replaces_control_characters(self) -> None:
        """同じ文書の行をまとめ、文書がないのか2つ以上あるのかを区別し、題とパスの制御文字、U+2028、U+2029 を U+FFFD に替える。"""
        self.ws.write(
            ".spec/notes/NOTE-001-a\x1bb.md",
            note_text(
                "NOTE-001",
                title='"題\\x07\\u2028"',
                extra_frontmatter="relations:\n  related: [NOTE-002, NOTE-003, REQ-009]\n",
                extra_body="\n[x](NOTE-002-a.md) [y](NOTE-002-a.md#s)\n",
            ),
        )
        self.ws.write(".spec/notes/NOTE-002-a.md", note_text("NOTE-002", extra_body="\n[1](NOTE-001-a%1Bb.md) [2](NOTE-001-a%1Bb.md#x)\n"))
        self.ws.write(".spec/notes/NOTE-003-a.md", note_text("NOTE-003"))
        self.ws.write(".spec/notes/NOTE-003-b.md", note_text("NOTE-003"))
        code, out, err = run_cli(["links", "NOTE-001"], self.ws.root, self.core([]))
        self.assertEqual(code, 0, err)
        self.assertNotIn("\x1b", out)
        self.assertNotIn("\x07", out)
        self.assertNotIn("\u2028", out)
        self.assertIn("対象: NOTE-001 題\ufffd\ufffd .spec/notes/NOTE-001-a\ufffdb.md（note）", out)
        self.assertIn("    NOTE-003（文書が2つ以上ある）: related NOTE-003\n", out)
        self.assertIn("    REQ-009（文書がない）: related REQ-009\n", out)
        self.assertIn("    NOTE-002 検討 .spec/notes/NOTE-002-a.md: 33行 NOTE-002-a.md、33行 NOTE-002-a.md#s\n", out)
        self.assertIn("    NOTE-002 検討 .spec/notes/NOTE-002-a.md: 31行 NOTE-001-a%1Bb.md、31行 NOTE-001-a%1Bb.md#x\n", out)

    def test_self_relation_is_only_outgoing(self) -> None:
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", extra_frontmatter="relations:\n  related: [NOTE-001]\n"))
        _, result, _ = self.run_json(["links", "NOTE-001"], self.core([]))
        self.assertEqual(result["outgoing"]["relations"], [{"relation": "related", "value": "NOTE-001", "id": "NOTE-001", "path": ".spec/notes/NOTE-001.md"}])
        self.assertEqual(result["incoming"]["relations"], [])

    def test_x_derived_from_is_a_relation_only_of_adr(self) -> None:
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001"))
        self.ws.write(".spec/tasks/TASK-001.md", core_file("TASK-001", status="open"))
        self.ws.write(".spec/decisions/ADR-001.md", core_file("ADR-001", status="proposed"))
        derived = {"x-derived-from": ["NOTE-001"]}
        core = self.core(
            [
                core_entry("ADR-001", ".spec/decisions/ADR-001.md", status="proposed", extensions=derived),
                core_entry("TASK-001", ".spec/tasks/TASK-001.md", status="open", extensions=derived),
            ]
        )
        _, result, _ = self.run_json(["links", "TASK-001"], core)
        self.assertEqual(result["outgoing"]["relations"], [])
        _, result, _ = self.run_json(["links", "NOTE-001"], core)
        self.assertEqual([(item["relation"], item["id"]) for item in result["incoming"]["relations"]], [("x-derived-from", "ADR-001")])


class GraphReturnsMermaid(LinksCase):
    """REQ-004:AC-02 指定した深さまでの型のある関係を、Mermaid の図として返す。"""

    def test_depth_limits_nodes(self) -> None:
        core = self.standard()
        _, result, _ = self.run_json(["graph", "TASK-001"], core)
        self.assertEqual([node["id"] for node in result["nodes"]], ["TASK-001", "REQ-001"])
        _, result, _ = self.run_json(["graph", "TASK-001", "--depth", "2"], core)
        self.assertEqual([(node["id"], node["distance"]) for node in result["nodes"]], [("TASK-001", 0), ("REQ-001", 1), ("NOTE-001", 2)])
        self.assertEqual(
            result["mermaid"],
            "graph LR\n"
            '  TASK_001["TASK-001<br/>作業"]\n'
            '  REQ_001["REQ-001<br/>要求"]\n'
            '  NOTE_001["NOTE-001<br/>調査"]\n'
            "  NOTE_001 -->|analyzes| REQ_001\n"
            "  TASK_001 -->|addresses| REQ_001\n"
            "  style TASK_001 stroke-width:4px\n",
        )

    def test_mermaid_label_replacement(self) -> None:
        """題の & # % < > " ` は #<10進>; に替え、`\\` は替えない。制御文字と U+2028、U+2029 は U+FFFD に替える。"""
        label = doclinks.mermaid_label(SCHEMAS, 'a\\b "c" `d` #1&<>% \t\u2028\u2029\x7f')
        self.assertEqual(label, "a\\b #34;c#34; #96;d#96; #35;1#38;#60;#62;#37; \ufffd\ufffd\ufffd\ufffd")

    def test_colon_in_title_does_not_break_mermaid(self) -> None:
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", title="'style:a\"'"))
        code, out, err = run_cli(["graph", "NOTE-001"], self.ws.root, self.core([]))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, 'graph LR\n  NOTE_001["NOTE-001<br/>style#58;a#34;"]\n  style NOTE_001 stroke-width:4px\n')

    def test_backslash_in_title_is_kept_in_mermaid(self) -> None:
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", title="'C:\\dir `x`'"))
        code, out, err = run_cli(["graph", "NOTE-001"], self.ws.root, self.core([]))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, 'graph LR\n  NOTE_001["NOTE-001<br/>C#58;\\dir #96;x#96;"]\n  style NOTE_001 stroke-width:4px\n')


class BrokenLinkSuggestions(LinksCase):
    """REQ-004:AC-03 切れたリンクの参照先のファイル名にある ID の文書が別のパスにちょうど1つあれば、lint の診断に正しい相対パスを示す。"""

    def test_lint_suggests_relative_path(self) -> None:
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", extra_body="\n[続き](NOTE-002.md) [図](missing.md)\n"))
        self.ws.write(".spec/notes/NOTE-002-続き (案).md", note_text("NOTE-002", extra_frontmatter="relations:\n  follows: [NOTE-001]\n"))
        _, result = lint_json(self.ws.root, make_fake_core(self.ws.tmp))
        broken = [item for item in result["diagnostics"] if item["code"] == "LINK-BROKEN"]
        self.assertEqual(len(broken), 1)
        self.assertEqual(broken[0]["suggestions"], [{"target": "NOTE-002.md", "path": "NOTE-002-続き%20%28案%29.md"}])

    def test_relative_path_and_encoding(self) -> None:
        self.assertEqual(
            suggestions.relative_path(SCHEMAS, (".spec", "notes"), (".spec", "requirements", "a b", "REQ-001.md")),
            "../requirements/a%20b/REQ-001.md",
        )
        self.assertEqual(suggestions.relative_path(SCHEMAS, (".spec", "notes"), (".spec", "notes", "NOTE-1.md")), "NOTE-1.md")
        self.assertEqual(
            suggestions.encode_component(SCHEMAS, 'x\u3000"#%?:`\\<>()\x01'), "x%E3%80%80%22%23%25%3F%3A%60%5C%3C%3E%28%29%01"
        )
        self.assertEqual(suggestions.target_suffix("a.md?x#y"), "?x#y")

    def test_write_command_message_has_candidate(self) -> None:
        self.ws.write(".spec/tasks/TASK-001.md", core_file("TASK-001", title="作業", status="open"))
        self.ws.write(".spec/notes/NOTE-002-x.md", note_text("NOTE-002"))
        code, out, err = run_cli(
            ["journal", "add", "TASK-001", "--status", "進行中", "--did", "[調査](../notes/NOTE-002.md)", "--at", "2026-12-01T10:00Z", "--format", "json"],
            self.ws.root,
            make_fake_core(self.ws.tmp),
        )
        self.assertEqual(code, 3, err)
        message = json.loads(out)["diagnostics"][0]["message"]
        self.assertIn("../notes/NOTE-002-x.md", message)

    def journal_add_message(self, did: str) -> str:
        self.ws.write(".spec/tasks/TASK-001.md", core_file("TASK-001", title="作業", status="open"))
        code, out, err = run_cli(
            ["journal", "add", "TASK-001", "--status", "進行中", "--did", did, "--at", "2026-12-01T10:00Z", "--format", "json"],
            self.ws.root,
            make_fake_core(self.ws.tmp),
        )
        self.assertEqual(code, 3, err)
        self.assertFalse((self.ws.root / ".spec/journal/TASK-001.md").exists())
        return json.loads(out)["diagnostics"][0]["message"]

    def test_journal_add_does_not_suggest_when_the_new_journal_overlaps(self) -> None:
        """最後の要素がちょうど TASK-001.md なら、これから書く TASK-001 の JOURNAL と TASK の文書のどちらか決まらないので、候補を出さない。"""
        self.assertNotIn("候補", self.journal_add_message("[作業](../TASK-001.md)"))
        self.assertIn("候補: ../tasks/TASK-001.md", self.journal_add_message("[作業](../TASK-001-x.md)"))

    def test_plan_new_message_has_candidate(self) -> None:
        self.ws.write(".spec/notes/NOTE-002-x.md", note_text("NOTE-002"))
        code, out, err = run_cli(
            ["plan", "new", "--title", "[調査](NOTE-002.md)の計画", "--single-phase", "--format", "json"],
            self.ws.root,
            make_fake_core(self.ws.tmp),
        )
        self.assertEqual(code, 3, err)
        result = json.loads(out)
        self.assertEqual([item["code"] for item in result["diagnostics"]], ["EXT-WRITE-REFUSED"])
        self.assertIn("../notes/NOTE-002-x.md", result["diagnostics"][0]["message"])
        self.assertFalse((self.ws.root / ".spec/plans").exists())

    def test_lint_text_shows_candidates(self) -> None:
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", extra_body="\n[続き](NOTE-002.md)\n"))
        self.ws.write(".spec/notes/NOTE-002-x.md", note_text("NOTE-002", extra_frontmatter="relations:\n  follows: [NOTE-001]\n"))
        code, out, err = run_cli(["lint"], self.ws.root, make_fake_core(self.ws.tmp))
        self.assertEqual(code, 1, err)
        self.assertIn("LINK-BROKEN .spec/notes/NOTE-001.md:31", out)
        self.assertIn("\n    候補: NOTE-002.md → NOTE-002-x.md\n", out)


class MissingDocument(LinksCase):
    """REQ-004:AC-04 指定した ID の文書がなければ、つながりを返さず、文書がないことを示す診断と、0でない終了コードを返す。"""

    def test_links_and_graph_of_missing_document(self) -> None:
        core = self.standard()
        code, result, _ = self.run_json(["links", "NOTE-009"], core)
        self.assertEqual((code, result["status"], result["document"]), (3, "error", None))
        self.assertEqual(result["outgoing"], {"relations": [], "links": [], "mentions": []})
        self.assertEqual(codes(result), [("EXT-DOCUMENT-UNAVAILABLE", None, None)])
        code, result, _ = self.run_json(["graph", "REQ-009", "--depth", "4"], core)
        self.assertEqual((code, result["root"], result["depth"], result["nodes"], result["mermaid"]), (3, None, 4, [], None))
        code, out, err = run_cli(["graph", "REQ-009"], self.ws.root, core)
        self.assertEqual((code, out), (3, ""))
        self.assertIn("EXT-DOCUMENT-UNAVAILABLE", err)


class ReadOnlyAndDeterministic(LinksCase):
    """REQ-004:AC-05 links と graph はファイルを書き換えず、同じ内容のワークスペースに同じ結果を返す。"""

    def test_no_files_change_and_results_repeat(self) -> None:
        core = self.standard()
        self.ws.write(".spec/journal/TASK-001.md", "# TASK-001 経過の記録\n\n## 2026-12-01T10:00Z\n- 状態: 進行中\n- 行ったこと: REQ-001 を読んだ\n")
        before = snapshot(self.ws.root)
        first = [run_cli([*argv, "--format", "json"], self.ws.root, core) for argv in (["links", "REQ-001"], ["graph", "NOTE-001", "--depth", "3"])]
        second = [run_cli([*argv, "--format", "json"], self.ws.root, core) for argv in (["links", "REQ-001"], ["graph", "NOTE-001", "--depth", "3"])]
        self.assertEqual(first, second)
        self.assertEqual(snapshot(self.ws.root), before)

    def test_hash_seed_does_not_change_results(self) -> None:
        core = self.standard()
        outputs = []
        for seed in ("0", "12345"):
            env = dict(os.environ, PYTHONHASHSEED=seed, BITZ_SDD_CORE=core)
            done = subprocess.run(
                [sys.executable, "-m", "bitz_sdd", "links", "REQ-001", "--format", "json"],
                cwd=self.ws.root,
                env=env,
                capture_output=True,
                text=True,
            )
            graph = subprocess.run(
                [sys.executable, "-m", "bitz_sdd", "graph", "TASK-001", "--depth", "3", "--format", "json"],
                cwd=self.ws.root,
                env=env,
                capture_output=True,
                text=True,
            )
            outputs.append((done.returncode, done.stdout, graph.returncode, graph.stdout))
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(outputs[0][0], 0)


class IndexUnavailable(LinksCase):
    """EXT-CORE-INDEX-UNAVAILABLE（11_links §2.1 の1と3）。fixture の Core は索引を持つので、ここで確かめる。"""

    def assert_unavailable(self, core: str) -> None:
        for argv in (["links", "REQ-001"], ["graph", "REQ-001"]):
            code, result, _ = self.run_json(argv, core)
            self.assertEqual((code, result["status"]), (3, "error"), argv)
            self.assertEqual(codes(result), [("EXT-CORE-INDEX-UNAVAILABLE", None, None)])
            self.assertIn("Core 1.1", result["diagnostics"][0]["message"])

    def test_core_without_index(self) -> None:
        self.standard()
        self.assert_unavailable(make_index_core(self.ws.tmp, None))

    def test_output_not_json(self) -> None:
        self.standard()
        for stdout in (b"not json", b"\xff\xfe", b"[]", b""):
            with self.subTest(stdout=stdout):
                self.assert_unavailable(make_index_core(self.ws.tmp, stdout))

    def test_operation_and_schema_version(self) -> None:
        self.standard()
        for overrides in ({"operation": "check"}, {"schemaVersion": "1.0"}, {"schemaVersion": 1.1}):
            with self.subTest(overrides=overrides):
                self.assert_unavailable(self.core([], **overrides))

    def test_element_shape(self) -> None:
        self.standard()
        good = core_entry("REQ-001", ".spec/requirements/REQ-001.md")
        broken: list[dict[str, Any]] = [
            {**good, "id": "NOTE-001"},
            {**good, "id": "REQ-1"},
            {**good, "title": None},
            {**good, "status": 1},
            {**good, "path": None},
            {**good, "extensions": []},
            {**good, "relations": {}},
            {**good, "relations": [{"type": "requires", "workspaceId": "root"}]},
            {**good, "relations": ["REQ-002"]},
            "REQ-001",
        ]
        for element in broken:
            with self.subTest(element=element):
                self.assert_unavailable(self.core([element]))

    def test_exit_code_of_index_is_not_used(self) -> None:
        self.standard()
        payload = json.dumps(index_result([core_entry("REQ-001", ".spec/requirements/REQ-001.md", title="要求")])).encode("utf-8")
        code, result, _ = self.run_json(["links", "REQ-001"], make_index_core(self.ws.tmp, payload, exit_code=1))
        self.assertEqual((code, result["status"]), (0, "passed"))


class IndexFailed(LinksCase):
    """EXT-CORE-INDEX-FAILED の範囲と件数の照合（11_links §2.1 の2）。"""

    def test_scope_workspaces_and_count(self) -> None:
        self.standard()
        entry = core_entry("REQ-001", ".spec/requirements/REQ-001.md", title="要求")
        cases: list[dict[str, Any]] = [
            {"status": "failed", "documents": None, "documentCount": None},
            {"scope": "all-workspaces"},
            {"workspaces": [{"id": "root", "path": "."}, {"id": "m", "path": "m"}]},
            {"workspaces": []},
            {"documentCount": 2},
            {"documentCount": True},
        ]
        for overrides in cases:
            with self.subTest(overrides=overrides):
                code, result, _ = self.run_json(["links", "NOTE-001"], self.core([entry], **overrides))
                self.assertEqual((code, result["status"]), (1, "failed"))
                self.assertIn(("EXT-CORE-INDEX-FAILED", None, None), codes(result))
                # Core の文書がないものとして求める
                self.assertEqual(result["outgoing"]["relations"][0]["path"], None)


class InputChanged(LinksCase):
    """EXT-INPUT-CHANGED（11_links §2.2）。索引を読んだ後に Core の文書の id か status が変わった場合を、索引と違うファイルで作る。"""

    def run_changed(self, entry: dict[str, Any]) -> dict[str, Any]:
        core = self.standard()
        documents = json.loads(Path(core.split()[-1]).with_name("index_stdout.bin").read_text(encoding="utf-8"))["documents"]
        documents = [entry if item["id"] == "TASK-001" else item for item in documents]
        code, result, _ = self.run_json(["links", "REQ-001"], self.core(documents))
        self.assertEqual((code, result["status"]), (0, "passed"))
        return result

    def test_status_changed(self) -> None:
        result = self.run_changed(core_entry("TASK-001", ".spec/tasks/TASK-001.md", title="作業", status="done"))
        self.assertEqual(codes(result), [("EXT-INPUT-CHANGED", ".spec/tasks/TASK-001.md", None)])
        self.assertEqual([item["id"] for item in result["incoming"]["links"]], ["NOTE-001"])  # TASK-001 の本文を使わない

    def test_id_changed_or_file_missing(self) -> None:
        for entry in (
            core_entry("TASK-002", ".spec/tasks/TASK-001.md", status="open"),
            core_entry("TASK-001", ".spec/tasks/TASK-009.md", status="open"),
            core_entry("TASK-001", ".spec/tasks/../tasks/TASK-001.md", status="open"),
        ):
            with self.subTest(entry=entry["path"]):
                result = self.run_changed(entry)
                self.assertEqual([item[0] for item in codes(result)], ["EXT-INPUT-CHANGED"])

    def test_unchanged_document_has_no_warning(self) -> None:
        result = self.run_changed(core_entry("TASK-001", ".spec/tasks/TASK-001.md", title="作業", status="open"))
        self.assertEqual(result["diagnostics"], [])


class Performance(LinksCase):
    """文書が多くても、極端に遅くならない（つながりの計算は文書の数とおおむね比例する）。"""

    def test_many_documents(self) -> None:
        count = 1500
        entries = []
        for number in range(1, count + 1):
            requirement = f"REQ-{number:04d}"
            path = f".spec/requirements/{requirement}.md"
            body = f"\n[前](REQ-{max(number - 1, 1):04d}.md) と REQ-{(number % count) + 1:04d} を見る。\n"
            self.ws.write(path, core_file(requirement, body=body))
            relations = [("requires", "root", f"REQ-{number - 1:04d}")] if number > 1 else []
            entries.append(core_entry(requirement, path, relations=relations))
            note_id = f"NOTE-{number:04d}"
            self.ws.write(
                f".spec/notes/{note_id}.md",
                note_text(note_id, extra_frontmatter=f"relations:\n  analyzes: [{requirement}]\n", extra_body=f"\n{requirement} と [r](../requirements/{requirement}.md)\n"),
            )
        core = self.core(entries)
        started = time.monotonic()
        code, result, _ = self.run_json(["links", "REQ-0750"], core)
        links_seconds = time.monotonic() - started
        self.assertEqual(code, 0)
        self.assertEqual(len(result["incoming"]["relations"]), 2)
        started = time.monotonic()
        code, result, _ = self.run_json(["graph", "REQ-0750", "--depth", "9"], core)
        graph_seconds = time.monotonic() - started
        # 要求の鎖の前後9つずつと、距離8までの要求を調べる note（距離9）
        self.assertEqual((code, len(result["nodes"])), (0, (1 + 2 * 9) + (1 + 2 * 8)))
        self.assertLess(links_seconds, 60)
        self.assertLess(graph_seconds, 60)


class HelpMentionsCommands(unittest.TestCase):
    def test_help(self) -> None:
        done = subprocess.run([sys.executable, "-m", "bitz_sdd", "--help"], capture_output=True, text=True, cwd=PLUGIN)
        self.assertEqual(done.returncode, 0)
        for word in ("bitz-sdd links <ID>", "bitz-sdd graph <ID> [--depth <深さ>]", "Core 1.1"):
            self.assertIn(word, done.stdout)


if __name__ == "__main__":
    unittest.main()
