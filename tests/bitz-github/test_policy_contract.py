"""規範の表、JSON Schema、検証が受け付けるキーの一致の試験（REQ-016 AC-05、AC-07 と Verification）。

規範 `spec/01_policy.md` の §4 の表と一覧を読み取って比べる。jsonschema を使うので、`integration-github` で実行する。
"""

import copy
import json
from pathlib import Path
import re
import sys
import tomllib
import unittest

import jsonschema

sys.path.insert(0, str(Path(__file__).resolve().parent))

from github_harness import PLUGIN, SCRIPTS  # noqa: E402

sys.path.insert(0, str(SCRIPTS))

from bitz_github import compare, policy  # noqa: E402
from bitz_github.problem import STATUS_BY_CODE  # noqa: E402

NORM = (PLUGIN / "spec/01_policy.md").read_text(encoding="utf-8")
SCHEMA = json.loads((PLUGIN / "schemas/policy.schema.json").read_text(encoding="utf-8"))
EXAMPLE = (PLUGIN / "examples/bitz-github.toml").read_text(encoding="utf-8")


def section(title: str) -> str:
    """見出し `title` から、次の見出しの前までを返す。"""
    return re.split(r"(?m)^#+ ", NORM.split(f"# {title}\n", 1)[1], maxsplit=1)[0]


def norm_table() -> dict[str, str]:
    """§4 の表の、キーから「省いたときの意味」への対応。`<名前>` と `<操作>` は、表の下の一覧で展開する。"""
    text = section("4. キー")
    names = {}
    for placeholder, label in (("<名前>", "ラベルの名前"), ("<操作>", "自動化の操作")):
        line, = re.findall(rf"(?m)^- {label}: (.+)$", text)
        names[placeholder] = re.findall(r"`([^`]+)`", line)
    table = {}
    for row in re.findall(r"(?m)^\| `([^`]+)` \|(.+)\|$", text):
        key, meaning = row[0], row[1].split(" | ")[-1].strip()
        placeholder = next((mark for mark in names if mark in key), None)
        for name in names.get(placeholder, [""]):
            table[key.replace(placeholder, name) if placeholder else key] = meaning
    return table


def schema_node(node: dict) -> dict:
    """`$ref` をたどった定義と重ねる。"""
    while "$ref" in node:
        rest = {key: value for key, value in node.items() if key != "$ref"}
        node = {**SCHEMA["$defs"][node["$ref"].removeprefix("#/$defs/")], **rest}
    return node


def schema_keys(node: dict, prefix: str = "") -> dict[str, dict]:
    keys = {}
    for name, child in node["properties"].items():
        if "properties" in child:
            keys.update(schema_keys(child, f"{prefix}{name}."))
        else:
            keys[f"{prefix}{name}"] = schema_node(child)
    return keys


def validation_accepts(document: dict) -> bool:
    return not policy.check_document(document)


class KeyAgreementTests(unittest.TestCase):
    def test_norm_table_was_read(self):
        """規範の表の読み取りが空振りしていない。"""
        table = norm_table()
        self.assertEqual(len(table), 26 + 9 + 10)
        for key in ("schemaVersion", "branch.nameStyle", "worktree.use", "worktree.directory", "merge.requiredChecks", "issue.labels.wontfix", "automation.closeIssue"):
            self.assertIn(key, table)

    def test_keys_are_the_same(self):
        """規範の表、JSON Schema、検証が受け付けるキーが一致する。"""
        expected = list(norm_table())
        self.assertCountEqual(schema_keys(SCHEMA), expected)
        self.assertCountEqual([policy.dotted(path) for path in policy.FIELDS], expected)

    def test_required_keys_are_the_same(self):
        expected = [key for key, meaning in norm_table().items() if meaning == "省けない"]
        self.assertEqual(expected, ["schemaVersion"])
        self.assertEqual(SCHEMA["required"], expected)
        self.assertEqual([policy.dotted(path) for path, field in policy.FIELDS.items() if field.required], expected)

    def test_defaults_are_the_same(self):
        """AC-07: 省いたときに値を補うのは、規範が値を示すキーだけである。"""
        expected = {}
        for key, meaning in norm_table().items():
            match = re.match(r"`([^`]+)`", meaning)
            if match:
                expected[key] = match.group(1)
        self.assertEqual(set(expected.values()), {"reporter", "ask", "any", "when-needed", ".worktrees"})
        self.assertEqual({key: node["default"] for key, node in schema_keys(SCHEMA).items() if "default" in node}, expected)
        self.assertEqual({policy.dotted(path): field.default for path, field in policy.FIELDS.items()
                          if field.default is not None}, expected)

    def test_every_table_rejects_unknown_keys_in_the_schema(self):
        def tables(node: dict):
            if "properties" in node:
                yield node
                for child in node["properties"].values():
                    yield from tables(child)

        found = list(tables(SCHEMA))
        self.assertEqual(len(found), 1 + len(policy.TABLES))
        for node in found:
            self.assertIs(node["additionalProperties"], False)

    def test_compared_keys_are_the_items(self):
        """規範 01 §4 の「比較」が「する」のキーが、チェックの項目と順序まで一致する。報告の項目は、必須のチェックの直後にある。"""
        rows = re.findall(r"(?m)^\| `([^`]+)` \|.*\| (する|しない) \|", section("4. キー"))
        compared = {key for key, column in rows if column == "する"}
        self.assertIn("issue.labels.<名前>", compared)
        expected = [key for key in norm_table()
                    if key in compared or key.startswith("issue.labels.")]
        items = list(compare.ITEM_KEYS)
        position = items.index("merge.requiredChecks.reported")
        self.assertEqual(items[position - 1], "merge.requiredChecks")
        self.assertEqual(items[:position] + items[position + 1:], expected)

    def test_error_codes_are_the_same(self):
        """§5.2 の表のコードと状態が、実装と一致する。"""
        rows = re.findall(r"(?m)^\| `([A-Z-]+)` \| `([a-z]+)` \|", section("5.2 誤りのコード"))
        merging = (PLUGIN / "spec/04_merge_check.md").read_text(encoding="utf-8")
        self.assertIn("`PR-NOT-FOUND`（`invalid`、終了コード4）", merging)  # 規範 04 だけが定めるコード
        cleaning = (PLUGIN / "spec/05_cleanup_check.md").read_text(encoding="utf-8")
        own = dict(re.findall(r"`([A-Z-]+)`（`([a-z]+)`、終了コード[34]）", cleaning))  # 規範 05 だけが定めるコード
        self.assertEqual(own, {"BRANCH-NOT-FOUND": "invalid", "GIT-UNRESOLVED": "unresolved"})
        self.assertEqual({**dict(rows), "PR-NOT-FOUND": "invalid", **own}, STATUS_BY_CODE)
        self.assertEqual(len(rows), 15)


class SkillReferenceTests(unittest.TestCase):
    def test_keys_in_the_skill_are_the_copy_of_the_norm(self):
        """スキルだけを導入してもキーを確かめられるように、規範 §4 をそのまま同梱している。"""
        reference = (SCRIPTS.parent / "references/policy-keys.md").read_text(encoding="utf-8")
        copied = reference.split("\n## キー\n\n", 1)[1]
        self.assertIn("| `merge.methods` |", copied)
        self.assertEqual(copied, NORM.split("\n## 4. キー\n\n", 1)[1].split("\n## 5. ", 1)[0])
        self.assertIn("(references/policy-keys.md)", (SCRIPTS.parent / "SKILL.md").read_text(encoding="utf-8"))


class SchemaAgreementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        jsonschema.Draft202012Validator.check_schema(SCHEMA)
        cls.validator = jsonschema.Draft202012Validator(SCHEMA)
        cls.example = tomllib.loads(EXAMPLE)

    def test_example_passes_both(self):
        self.assertEqual(list(self.validator.iter_errors(self.example)), [])
        self.assertEqual(policy.read_policy(EXAMPLE.encode("utf-8")), self.example)

    def test_result_follows_the_order_of_the_norm(self):
        """規範 §5.1: 書かれた順によらず、表とキーを §4 の表の順に並べる。"""
        def reverse(value):
            return {key: reverse(value[key]) for key in reversed(value)} if isinstance(value, dict) else value

        result = policy.completed(reverse(self.example))
        self.assertEqual([key for key, _ in policy.policy_lines(result)], list(norm_table()))

    def test_policy_without_the_worktree_keys_is_still_read(self):
        """TASK-050: 名前とワークツリーのキーのない、このリポジトリの方針ファイルを、これまでどおり読める。"""
        text = (PLUGIN.parents[1] / ".github/bitz-github.toml").read_bytes()
        written = tomllib.loads(text.decode("utf-8"))
        result = policy.read_policy(text)
        self.assertEqual(result["branch"]["nameStyle"], written["branch"].get("nameStyle", "any"))
        self.assertEqual(result["worktree"], {"use": "when-needed", "directory": ".worktrees", **written.get("worktree", {})})
        for name, value in written["merge"].items():
            self.assertEqual(result["merge"][name], value)

    def test_example_shows_every_key(self):
        for path in policy.FIELDS:
            value = self.example
            for name in path:
                self.assertIn(name, value, policy.dotted(path))
                value = value[name]

    def test_schema_and_validation_agree_on_each_value(self):
        """どのキーに、どの値を書いても、JSON Schema と検証の合否が一致する。"""
        values = [
            "kebab", "any", "when-needed", "always", "never", ".worktrees", "a/b", "a/../b", ".git", "a/.GIT/b", "x.git", "a//b", "/a",
            True, False, 0, 1, 10, 11, 365, 366, -1, 1.5, "", "merge", "squash", "auto", "ask", "read", "all", "selected",
            "1.0", "reporter", "ja", "en-US", "x" * 50, "x" * 51, "x" * 201, " x", "x ", "a\nb", "a\n", "a\x9f", "a/", "a/\n",
            [], ["merge"], ["merge", "rebase"], ["merge", "merge"], ["feat/"], ["feat/\n"], ["DeployKey", "Team:3"], ["User:1"],
            [f"f{index}" for index in range(50)], [f"f{index}" for index in range(51)],
            ["Team:0"], ["x" * 200], ["x" * 201], [" x"], [""], [1], [True], ["a/b", ".github/c"], ["a/../b"], ["/a"],
            ["a/"], ["a\\b"], ["a\n"], [["make"]], [["make", "make", ""]], [["make"], ["make"]], [[]], [[""]], [["a", 1]],
            [["a", "\x1b"]], {}, {"a": 1},
        ]
        accepted = 0
        for path in policy.FIELDS:
            for value in values:
                document = copy.deepcopy(self.example)
                # 組合せの規則（JSON Schema にない）に当たらないように、相手のキーを除く
                document["merge"].pop("defaultMethod")
                if path[:2] == ("issue", "labels"):
                    document["issue"]["labels"] = {}
                parent = document
                for name in path[:-1]:
                    parent = parent[name]
                parent[path[-1]] = value
                if path == ("merge", "defaultMethod"):
                    document["merge"]["methods"] = ["merge", "squash", "rebase"]
                with self.subTest(key=policy.dotted(path), value=value):
                    valid = self.validator.is_valid(document)
                    self.assertEqual(validation_accepts(document), valid)
                    accepted += valid
        self.assertGreater(accepted, len(policy.FIELDS))

    def test_automation_of_forbidden_operations_is_rejected_by_both(self):
        """設定の適用、公開などに当たる自動化のキーは、どちらも受け付けない。"""
        for name in ("applySettings", "release", "publish", "dispatchWorkflow", "runExternalCode", "deleteUnmergedBranch"):
            document = copy.deepcopy(self.example)
            document["automation"][name] = "auto"
            with self.subTest(name=name):
                self.assertFalse(self.validator.is_valid(document))
                self.assertEqual([(p.code, p.key) for p in policy.check_document(document)],
                                 [("POLICY-KEY-UNKNOWN", f"automation.{name}")])


if __name__ == "__main__":
    unittest.main()
