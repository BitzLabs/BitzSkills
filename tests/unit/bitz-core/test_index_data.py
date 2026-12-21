"""索引の所有者、順序と JSON 配列の上限。"""

import json
import unittest

from bitz.document import DocEntry
from bitz.indexdata import IndexLimit, append_document, document


class IndexDataTests(unittest.TestCase):
    def test_references_and_command_order(self):
        entry = DocEntry(".spec/tech/TECH-001.md", "TECH", "TECH-001", "設計", "draft", {
            "x-doc": {"names": ["乙", "甲"]},
            "relations": {"refines": ["REQ-001:AC-01", "api::REQ-002:AC-02"]},
            "tests": [
                {"path": "t.py", "command": "unit", "covers": ["TECH-001"]},
                {"path": "t.py", "covers": ["TECH-001"]},
                {"path": "t.py", "covers": ["TECH-001", "api::REQ-002:AC-02"]},
            ],
        })
        local = {"workspaceId": "root", "target": "TECH-001"}
        remote = {"workspaceId": "api", "target": "REQ-002:AC-02"}
        result = document(entry, "root")
        self.assertEqual(result["extensions"], {"x-doc": {"names": ["乙", "甲"]}})
        self.assertEqual(result["relations"], [
            {"type": "refines", **remote},
            {"type": "refines", "workspaceId": "root", "target": "REQ-001:AC-01"},
        ])
        self.assertEqual(result["tests"], [
            {"path": "t.py", "command": None, "covers": [remote, local]},
            {"path": "t.py", "command": None, "covers": [local]},
            {"path": "t.py", "command": "unit", "covers": [local]},
        ])
        entry.frontmatter["verify"] = "verify-all"
        self.assertEqual([t["command"] for t in document(entry, "root")["tests"]],
                         ["unit", "verify-all", "verify-all"])

    def test_task_changes(self):
        entry = DocEntry(".spec/tasks/TASK-001.md", "TASK", "TASK-001", "作業", "open",
                         {"changes": ["src/", "docs/"]})
        self.assertEqual(document(entry, "app")["changes"], ["docs/", "src/"])

    def test_utf8_and_escapes(self):
        documents = []
        size = 2
        for title in ['日本語"\\n\t', "📝\x01"]:
            size = append_document(documents, {"title": title}, size)
            expected = json.dumps(documents, ensure_ascii=False, separators=(",", ":"))
            self.assertEqual(size, len(expected.encode("utf-8")))

    def test_exact_limit_and_one_extra_byte(self):
        documents = []
        size = 2
        # 各文書と直前のカンマで 1 MiB。先頭にはカンマがなく、配列の括弧は 2 バイト。
        payload = "a" * (1024 * 1024 - len(',{"title":""}'))
        for _ in range(63):
            size = append_document(documents, {"title": payload}, size)
        with self.assertRaises(IndexLimit):
            append_document(documents, {"title": payload}, size)
        self.assertEqual(len(documents), 63)
        size = append_document(documents, {"title": payload[:-1]}, size)
        self.assertEqual(size, 64 * 1024 * 1024)
        self.assertEqual(len(documents), 64)


if __name__ == "__main__":
    unittest.main()
