"""index の停止条件。読取りの途中で入力を変え、部分的な索引を返さないことを確かめる。"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bitz import config, discovery, document, index, index_inputs, indexdata
from bitz.cliargs import ParsedArgs

CONFIG = 'schemaVersion: "1.0"\nearsAi: "1.0"\nworkspace: {id: root}\n'
DOC = "---\nid: ADR-001\ntitle: 採用\nstatus: proposed\n---\n# ADR-001 採用\n"


class IndexEngine(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.doc = self.root / ".spec/decisions/ADR-001.md"
        self.doc.parent.mkdir(parents=True)
        self.doc.write_text(DOC)
        self.cfg = self.root / config.CONFIG_PATH
        self.cfg.write_text(CONFIG)
        self.args = ParsedArgs("index")
        self.env = dict(os.environ, PATH="", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def check_stop(self, code, expected):
        result, actual = index.run(self.args, str(self.root), self.env)
        self.assertEqual(actual, code, result)
        self.assertIsNone(result["documents"])
        self.assertIsNone(result["documentCount"])
        self.assertIn(expected, [d["code"] for d in result["diagnostics"]], result)
        self.assertIsNone(index_inputs._current.get())
        return result["diagnostics"]

    def test_unsupported_ears_stops_before_catalog(self):
        self.cfg.write_text(CONFIG.replace('earsAi: "1.0"', 'earsAi: "2.0"') + "unknown: true\n")
        with patch.object(document, "build_catalog") as build:
            items = self.check_stop(2, "SPEC-EARS-VERSION-001")
            build.assert_not_called()
        self.assertTrue(any(d["severity"] == "warning" for d in items))

    def test_check_only_conditions_do_not_drop_declarations(self):
        req = self.root / ".spec/requirements/other.md"
        req.parent.mkdir()
        header = "---\nid: REQ-001\ntitle: 登録\nstatus: approved\n---\n"
        line = "- [REQ-001:AC-01] [ACTOR:Store] [ALWAYS] [MAY] [CONSTRAINT] 通知する。"
        for body, count in (("", 0), (line, 1), ("```\n" + line + "\n```", 0)):
            with self.subTest(body=body):
                req.write_text(header + body + "\n")
                result, code = index.run(self.args, str(self.root), self.env)
                self.assertEqual(code, 0, result)
                self.assertEqual(result["diagnostics"], [])
                self.assertEqual(result["documentCount"], 2)
                self.assertEqual(len(result["documents"][1]["statements"]), count)

    def test_legacy_refs(self):
        self.doc.write_text(DOC.replace("title:", "refs: [REQ-002]\ntitle:"))
        items = self.check_stop(1, "SPEC-RELATION-LEGACY-001")
        self.assertEqual(items[0]["source"]["key"], "refs")

    def test_single_inside_unrelated_workspace(self):
        self.env["PATH"] = os.environ["PATH"]
        subprocess.run(["git", "init", "-q"], cwd=self.root, env=self.env, check=True)
        self.cfg.write_text("invalid: [")
        self.doc.write_text("invalid")
        inner = self.root / "other"
        (inner / ".spec").mkdir(parents=True)
        (inner / config.CONFIG_PATH).write_text(CONFIG.replace("root", "other"))
        result, code = index.run(self.args, str(inner), self.env)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["workspaces"], [{"id": "other", "path": "."}])
        self.assertEqual(result["documents"], [])

    def test_read_failure(self):
        with patch.object(document, "_read_bytes", return_value=(None, False)):
            items = self.check_stop(3, "SPEC-INPUT-READ-001")
        self.assertEqual(items[0]["source"]["workspaceId"], "root")
        with patch.object(os, "listdir", side_effect=PermissionError):
            self.check_stop(3, "SPEC-INPUT-READ-001")

    def test_config_link(self):
        target = self.root / "external"
        self.cfg.rename(target)
        self.cfg.symlink_to(target)
        self.check_stop(3, "SPEC-INPUT-READ-001")

    def test_limit(self):
        with patch.object(indexdata, "append_document", side_effect=indexdata.IndexLimit):
            self.check_stop(1, "SPEC-INDEX-LIMIT-001")

    def after_read(self, change):
        original = document._read_bytes

        def read(path):
            value = original(path)
            change()
            return value

        with patch.object(document, "_read_bytes", read):
            self.check_stop(3, "SPEC-INDEX-CHANGED-001")

    def test_added(self):
        self.after_read(lambda: self.doc.with_name("ADR-002.md").write_text(DOC))

    def test_removed(self):
        self.after_read(self.doc.unlink)

    def test_missing_only_during_catalog(self):
        walk = discovery.walk
        calls = 0

        def transient_gap(spec, directory):
            nonlocal calls
            calls += 1
            return iter(()) if calls == 2 else walk(spec, directory)

        with patch.object(discovery, "walk", transient_gap):
            self.check_stop(3, "SPEC-INDEX-CHANGED-001")

    def test_removed_at_final_enumeration(self):
        before = index_inputs._documents(str(self.root))
        with patch.object(index_inputs, "_documents", side_effect=[before, {}]):
            self.check_stop(3, "SPEC-INDEX-CHANGED-001")

    def test_identity_changed_at_final_enumeration(self):
        before = index_inputs._documents(str(self.root))
        path = str(self.doc)
        for field in range(len(before[path])):
            with self.subTest(field=field):
                changed = list(before[path])
                changed[field] += 1
                with patch.object(index_inputs, "_documents", side_effect=[before, {path: tuple(changed)}]):
                    self.check_stop(3, "SPEC-INDEX-CHANGED-001")

    def test_replaced_with_same_size_and_time(self):
        other = self.root / "other"
        other.write_text(DOC)
        stamp = self.doc.stat().st_mtime_ns
        os.utime(other, ns=(stamp, stamp))
        self.after_read(lambda: other.replace(self.doc))

    def test_modified(self):
        stamp = self.doc.stat().st_mtime_ns
        self.after_read(lambda: os.utime(self.doc, ns=(stamp, stamp + 1_000_000_000)))

    def test_config_modified(self):
        self.after_read(lambda: self.cfg.write_text(CONFIG + "# edit\n"))

    def test_link_substitution_before_nested_listing(self):
        target = self.doc.parent
        (target / "nested").mkdir()
        moved = self.root / "moved"
        original = discovery._entries

        def swap(directory, relative):
            if relative == ".spec/decisions/nested":
                target.rename(moved)
                target.symlink_to(moved)
            return original(directory, relative)

        with patch.object(discovery, "_entries", swap):
            items = self.check_stop(3, "SPEC-INPUT-READ-001")
        self.assertEqual(items[0]["source"]["path"], ".spec/decisions/nested")

    def test_link_substitution_during_listdir(self):
        target = self.doc.parent
        # 文書の読取りで再検査されない項目だけでも、親の差替えを検出する。
        self.doc.rename(target / "original.txt")
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "external.md").write_text(DOC)
        original = os.listdir
        listed = []

        def swap(path):
            if os.path.samestat(os.stat(path), target.stat()):
                target.rename(self.root / "moved")
                target.symlink_to(outside)
                listed.extend(original(path))
                return listed
            return original(path)

        with patch.object(os, "listdir", swap):
            self.check_stop(3, "SPEC-INDEX-CHANGED-001")
        self.assertEqual(listed, ["original.txt"])

    def test_link_substitution_during_open(self):
        original = document._read_bytes
        for target in (self.doc, self.doc.parent):
            with self.subTest(target=target):
                moved = self.root / "moved"

                def read(path):
                    target.rename(moved)
                    target.symlink_to(moved)
                    value = original(path)
                    self.assertEqual(value, (None, False))
                    return value

                with patch.object(document, "_read_bytes", read):
                    self.check_stop(3, "SPEC-INDEX-CHANGED-001")
                target.unlink()
                moved.rename(target)

    def test_changed_between_precheck_and_catalog(self):
        self.env["PATH"] = os.environ["PATH"]
        subprocess.run(["git", "init", "-q"], cwd=self.root, env=self.env, check=True)
        self.cfg.write_text(CONFIG + "multiWorkspace:\n  members: [{id: api, path: api}]\n")
        member = self.root / "api" / config.CONFIG_PATH
        member.parent.mkdir(parents=True)
        member.write_text(CONFIG.replace("root", "api"))
        self.args.flags.add("--all-workspaces")
        original = document.build_catalog

        def build(*args, **kwargs):
            self.doc.write_text(DOC + "更新\n")
            return original(*args, **kwargs)

        with patch.object(document, "build_catalog", build):
            self.check_stop(3, "SPEC-INDEX-CHANGED-001")


if __name__ == "__main__":
    unittest.main()
