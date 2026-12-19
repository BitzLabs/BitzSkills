"""Gate A で ADR-103・104 の入力と照合器を検査する。Core は起動しない。"""
from copy import deepcopy
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from jsonschema import Draft202012Validator, ValidationError
from ruamel.yaml import YAML

from index import runner


class TestIndex(unittest.TestCase):
    def test_vectors(self):
        cases = runner.VECTORS
        self.assertEqual([v["id"] for v in cases], [f"I{i:02}" for i in range(1, 48)])
        exits = {"passed": 0, "passed_with_warnings": 0, "failed": 1, "blocked": 2, "usage": 4, "help": 0}
        for v in cases:
            self.assertEqual(v["exit"], exits[v["status"]])
            self.assertIn(v["args"][0], ("check", "index"))
        matrix = {(v["setup"], v["multi"], v["args"][0]) for v in cases if "multi" in v}
        self.assertEqual(matrix, set(product(("file", "directory", "link", "similar"),
                                             (False, True), ("check", "index"))))
        self.assertEqual(sum(v["exit"] == 4 for v in cases), 9)

    def test_git_changes(self):
        for case in runner.VECTORS:
            if "allow" not in case:
                continue
            with self.subTest(case=case["id"]), TemporaryDirectory() as tmp:
                root = Path(tmp)
                runner.prepare(root, case)
                staged = runner.git(root, "diff", "--cached", "--name-only").decode().splitlines()
                unstaged = runner.git(root, "diff", "--name-only").decode().splitlines()
                self.assertEqual(bool(staged), case["setup"] == "staged")
                self.assertEqual(bool(unstaged), case["setup"] == "unstaged")
                self.assertEqual(len(staged + unstaged), 14)
                task = YAML(typ="safe").load((root / runner.TASK).read_text().split("---")[1])
                violations = [p for p in staged + unstaged
                              if not p.startswith((".spec/journal/", ".spec/plans/", *task["changes"]))]
                self.assertEqual(len(violations), 0 if case["allow"] else 10)
                self.assertEqual(case["exit"], int(bool(violations) and "TASK-001" in case["args"]))

    def test_reserved(self):
        for setup in ("directory", "file", "link", "similar"):
            with self.subTest(setup=setup), TemporaryDirectory() as tmp:
                root = Path(tmp)
                runner.workspace(root, "api", setup, "", False)
                for name in runner.RESERVED:
                    path = root / name
                    self.assertEqual(path.is_symlink(), setup == "link")
                    self.assertEqual(path.is_file(), setup == "file")
                    self.assertEqual(path.exists(), setup != "similar")
                    if setup == "directory":
                        self.assertTrue((path / "REQ-001.md").exists())

    def test_documents(self):
        Draft202012Validator.check_schema(runner.INDEX)
        schema = Draft202012Validator(runner.read_json(runner.SCHEMAS / "frontmatter.schema.json"))
        yaml = YAML(typ="safe")
        for case in runner.VECTORS[:8]:
            with self.subTest(case=case["id"]), TemporaryDirectory() as tmp:
                root = Path(tmp)
                runner.prepare(root, case)
                setup = case["setup"]
                if setup == "oversize":
                    self.assertGreater((root / runner.REQ).stat().st_size, 1024 * 1024)
                elif setup == "duplicate":
                    self.assertEqual(len(list((root / ".spec/requirements").glob("REQ-001-*.md"))), 2)
                elif setup == "invalid":
                    self.assertFalse(schema.is_valid(yaml.load((root / runner.REQ).read_text().split("---")[1])))
                elif setup == "syntax":
                    self.assertIn(runner.RAW2[:-1] + "\n", (root / runner.REQ).read_text())
                for owner, path in runner.OWNERS.items():
                    if owner != "root" and setup != "multi":
                        continue
                    for doc in runner.documents(setup, owner):
                        text = (root / path / doc["path"]).read_text()
                        meta = yaml.load(text.split("---")[1])
                        schema.validate(meta)
                        for key in ("id", "title", "status"):
                            self.assertEqual(meta[key], doc[key])
                        for statement in doc["statements"]:
                            line = text.splitlines()[statement["source"]["line"] - 1]
                            self.assertEqual(line, statement["raw"])

    def test_comparison(self):
        case = runner.VECTORS[7]
        docs = [doc for owner in ("root", "api", "web") for doc in runner.documents("multi", owner)]
        data = dict(operation="index", schemaVersion="1.1", scope="all-workspaces", status="passed",
                    workspaces=[dict(id=k, path=p) for k, p in runner.OWNERS.items()],
                    documents=docs, documentCount=4, diagnostics=[])
        runner.check_result(case, data)
        for key, value in (("documentCount", 3), ("documents", docs[::-1]),
                           ("workspaces", data["workspaces"][1:]), ("scope", "workspace")):
            with self.assertRaises(ValueError):
                runner.check_result(case, {**data, key: value})
        wrong = deepcopy(data)
        wrong["documents"][2]["tests"][0]["covers"][1]["workspaceId"] = "api"
        with self.assertRaises(ValueError):
            runner.check_result(case, wrong)
        with self.assertRaises(ValidationError):
            runner.check_result(case, {**data, "extra": True})
        with self.assertRaises(ValidationError):
            runner.check_result(runner.VECTORS[11], {**data, "status": "failed"})

    def test_failed(self):
        diag = dict(code="SPEC-FM-REQUIRED-001", severity="error", resultStatus="failed",
                    source=dict(kind="file", workspaceId="root", path=runner.REQ), summary="題がない")
        data = dict(operation="index", schemaVersion="1.1", scope="workspace", status="failed",
                    workspaces=[dict(id="root", path=".")], documents=None, documentCount=None, diagnostics=[diag])
        runner.check_result(runner.VECTORS[4], data)
        with self.assertRaises(ValueError):
            runner.check_result(runner.VECTORS[4], {**data, "diagnostics": []})
