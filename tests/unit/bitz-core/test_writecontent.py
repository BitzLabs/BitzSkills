"""書込み操作 §1〜3。引数の検査と本文を保持する編集をファイル操作から分けて試す。"""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest

from bitz import writecontent as wc
from bitz.yamlsafe import parse_yaml_subset


def fields(document):
    return parse_yaml_subset(document.decode("utf-8-sig").replace("\r\n", "\n").split("---\n")[1])


def make(kind="task", *options):
    args = wc.parse_args(["new", kind, "--title", "保存", *options])
    return wc.create(args, kind.upper() + "-001")


def edit(data, *options):
    return wc.update(wc.parse_args(["edit", fields(data)["id"], *options]), data)


def status(data, state):
    return wc.update(wc.parse_args(["status", fields(data)["id"], state]), data)


class WriteArguments(unittest.TestCase):
    def test_help_precedes_errors(self):
        stdout = StringIO()
        with redirect_stdout(stdout), self.assertRaises(SystemExit) as result:
            wc.parse_args(["edit", "--other", "--help"])
        self.assertEqual(result.exception.code, 0)
        self.assertIn("edit", stdout.getvalue())

    def test_invalid_arguments(self):
        for argv in (
            ["init", "--base", "HEAD"], ["init", "--language", "en_US"],
            ["init", "--language", "en-a-abc-A-def"], ["init", "--language", "x"],
            ["edit", "TASK-001"], ["edit", "TASK-001", "--title", "変更"],
            ["new", "req", "--title", "  "], ["new", "req", "--title", "a\nb"],
            ["new", "req", "--title", "--dry-run"], ["new", "req", "--title", "a", "--title", "b"],
            ["new", "adr", "--title", "a", "--changes", "a.py"],
            ["status", "TASK-001", "approved"], ["status", "x::TASK-001", "done"],
            ["edit", "TASK-001", "--add-requires", "x::REQ-001"],
            ["edit", "REQ-001", "--add-tests", "[]"],
            ["edit", "TECH-001", "--add-tests", '{"path":"p","path":"t","covers":[]}'],
            ["edit", "TASK-001", "--add-refines", "REQ-001"],
            ["init", "--dry-run", "--dry-run"], ["init", "--format=json"], ["init", "-h"],
            ["new", "req", "--title", "a", "--status", "approved"],
        ):
            stdout, stderr = StringIO(), StringIO()
            with self.subTest(argv=argv), redirect_stdout(stdout), redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as result:
                    wc.parse_args(argv)
                self.assertEqual(result.exception.code, 4)
                self.assertEqual(stdout.getvalue(), "")
                self.assertEqual(len(stderr.getvalue().splitlines()), 1)

    def test_config(self):
        for language in ("ja", "de-CH-1901", "zh-Hant-TW", "en-u-ca-buddhist", "x-abc"):
            args = wc.parse_args(["init", "--language", language, "--dry-run"])
            self.assertTrue(args.dry_run)
            self.assertEqual(parse_yaml_subset(wc.config(args).decode()),
                             dict(schemaVersion="1.0", earsAi="1.0", language=language))

    def test_request_template(self):
        args = wc.parse_args(["new", "req", "--title", "true: # 副題", "--format", "json"])
        data = wc.create(args, "REQ-001")
        self.assertEqual(fields(data), dict(id="REQ-001", title="true: # 副題", status="draft"))
        self.assertIn("# REQ-001 true: # 副題\n", data.decode())
        self.assertEqual(data.decode().count("未記入"), 3)

    def test_available_fields(self):
        item = {"path": "t.py", "covers": ["TECH-001"], "command": "unit"}
        data = make("tech", "--tests", json.dumps(item), "--verify", "unit",
                    "--implements", "src/a", "--refines", "REQ-007", "--related", "ADR-003")
        self.assertEqual(fields(data)["tests"], [item])
        self.assertEqual(fields(data)["relations"], {"refines": ["REQ-007"], "related": ["ADR-003"]})
        changed = edit(data, "--remove-tests", json.dumps(item, sort_keys=True),
                       "--verify", "other", "--add-implements", "src/b", "--remove-refines", "REQ-007")
        result = fields(changed)
        self.assertEqual(result["tests"], [])
        self.assertEqual(result["verify"], "other")
        self.assertEqual(result["implements"], ["src/a", "src/b"])
        self.assertEqual(result["relations"], {"refines": [], "related": ["ADR-003"]})


class WriteUpdates(unittest.TestCase):
    def test_preserve_crlf_comments_bom_and_body(self):
        data = ('\ufeff---\nid: TASK-001\ntitle: "保存" # 保持\nstatus: open\n'
                "changes: ['file.py'] # 説明\nx-note: '値'\n---\n\n# TASK-001 保存\n\n本文\n---\n")
        before = data.replace("\n", "\r\n").encode()
        after = edit(before, "--add-changes", "z.py", "--add-changes", "a.py")
        self.assertEqual(after, before.replace(b"'file.py']", b"""'file.py', "z.py", "a.py"]"""))
        self.assertEqual(status(before, "done"), before.replace(b"open", b"done"))

    def test_add_and_remove_nested_blocks(self):
        data = (b'---\nid: TASK-001\ntitle: X\nstatus: open\nrelations:\n  requires:\n    - REQ-002\n'
                b"  related: ['TASK-003']\nchanges:\n  - 'src/a' # note\n  - src/b\nx-note: yes\n---\n# TASK-001 X\n")
        changed = edit(data, "--add-requires", "TECH-002", "--add-addresses", "REQ-002:AC-01",
                       "--remove-changes", "src/b", "--add-changes", "src/c")
        self.assertEqual(fields(changed)["relations"], {"requires": ["REQ-002", "TECH-002"],
                                                        "related": ["TASK-003"], "addresses": ["REQ-002:AC-01"]})
        self.assertEqual(fields(changed)["changes"], ["src/a", "src/c"])
        self.assertIn(b"  - 'src/a' # note\n", changed)
        self.assertIn(b"  related: ['TASK-003']\n", changed)

    def test_empty_block(self):
        before = b"---\nid: TASK-001\ntitle: X\nstatus: open\nchanges:\n- a\n---\n# TASK-001 X\n"
        self.assertEqual(fields(edit(before, "--remove-changes", "a"))["changes"], [])

    def test_new_fields(self):
        changed = edit(make(), "--add-addresses", "TECH-123", "--add-requires", "ADR-001",
                       "--add-changes", "src/")
        self.assertEqual(fields(changed)["relations"], {"addresses": ["TECH-123"], "requires": ["ADR-001"]})
        self.assertEqual(fields(changed)["changes"], ["src/"])

    def test_invalid_edit(self):
        data = make("task", "--changes", "a")
        for options in (["--add-changes", "a"], ["--add-changes", "b", "--remove-changes", "x"],
                        ["--add-changes", "b", "--remove-changes", "b"],
                        ["--add-changes", "b", "--add-changes", "b"]):
            with self.subTest(options=options), self.assertRaises(ValueError):
                edit(data, *options)
        with self.assertRaises(ValueError):
            edit(make("req", "--verify", "unit"), "--verify", "unit")

    def test_transition(self):
        done = status(make(), "done")
        with self.assertRaises(ValueError):
            status(done, "open")
        with self.assertRaises(ValueError):
            status(done, "done")
        with self.assertRaises(ValueError):
            status(make("tech"), "outdated")
        self.assertEqual(fields(status(make("adr"), "accepted"))["status"], "accepted")

    def test_no_partial_adr_replacement(self):
        accepted = status(make("adr"), "accepted")
        with self.assertRaises(ValueError):
            status(accepted, "superseded")
        with self.assertRaises(ValueError):
            edit(accepted, "--add-supersedes", "ADR-002")
        successor = make("adr", "--supersedes", "ADR-002")
        with self.assertRaises(ValueError):
            status(successor, "accepted")
        with self.assertRaises(ValueError):
            edit(successor.replace(b"proposed", b"accepted"), "--remove-supersedes", "ADR-002")
        self.assertEqual(fields(edit(accepted, "--add-related", "TASK-003"))["relations"],
                         {"related": ["TASK-003"]})

    def test_marker(self):
        req = make("req")
        with self.assertRaises(ValueError):
            status(req.replace("未記入".encode(), "  未記入　".encode()), "approved")
        self.assertEqual(fields(status(req.replace("未記入".encode(), "未記入の欄".encode()),
                                       "approved"))["status"], "approved")

    def test_reject_unsafe_yaml(self):
        args = wc.parse_args(["status", "TASK-001", "done"])
        for field in (b"status: open", b"x-note: &anchor X", b"x-note: !!str X", b"x-note: ["):
            with self.subTest(field=field), self.assertRaises(ValueError):
                wc.update(args, make().replace(b"id:", field + b"\nid:"))
