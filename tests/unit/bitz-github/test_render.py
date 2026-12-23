"""結果の組立てと表示の安全の単体試験（規範 §5.1〜§5.3）。"""

import json
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.policy import read_policy  # noqa: E402
from bitz_github.problem import EXIT_CODES, STATUS_BY_CODE, Problem  # noqa: E402
from bitz_github.render import DEFAULT_BRANCH_SOURCE, Outcome, Source, render, usage_error, visible  # noqa: E402

COMMIT = "a" * 40
SOURCE = Source("default-branch", ".github/bitz-github.toml", "main", COMMIT)


class JsonTests(unittest.TestCase):
    def test_valid_result(self):
        """AC-01 の結果の形: キーの順序、値、末尾の改行。"""
        policy = read_policy(b'schemaVersion = "1.0"\n')
        text = render(Outcome("o/r", SOURCE, policy), "json")
        self.assertTrue(text.endswith("}\n"))
        self.assertFalse(text.endswith("\n\n"))
        document = json.loads(text)
        self.assertEqual(list(document), ["schemaVersion", "operation", "status", "repository", "source", "policy", "errors"])
        self.assertEqual(list(document["source"]), ["kind", "path", "branch", "commit"])
        self.assertEqual(document, {
            "schemaVersion": "1.0", "operation": "policy", "status": "valid", "repository": "o/r",
            "source": {"kind": "default-branch", "path": ".github/bitz-github.toml", "branch": "main", "commit": COMMIT},
            "policy": policy, "errors": [],
        })

    def test_errors_are_sorted_and_unknown_values_are_null(self):
        """`errors` は `key`（`null` は先頭）、`code` の順に並ぶ。"""
        problems = [Problem("POLICY-VALUE", "b", "3"), Problem("POLICY-TYPE", "b", "2"),
                    Problem("POLICY-VALUE", "a[10]", "1"), Problem("POLICY-TOML", None, "0")]
        document = json.loads(render(Outcome(None, DEFAULT_BRANCH_SOURCE, None, problems), "json"))
        self.assertEqual([error["message"] for error in document["errors"]], ["0", "1", "2", "3"])
        self.assertEqual(list(document["errors"][0]), ["code", "key", "message"])
        self.assertEqual(document["status"], "invalid")
        self.assertEqual((document["repository"], document["policy"], document["errors"][0]["key"]), (None, None, None))
        self.assertEqual(document["source"], {"kind": "default-branch", "path": ".github/bitz-github.toml",
                                              "branch": None, "commit": None})

    def test_control_characters_are_escaped(self):
        source = Source("draft", "a\x1b\x7f\x9b\ud800い\n\u202e\u2028\U000e0001\U0001f600")
        text = render(Outcome(None, source, None, [Problem("DRAFT-UNREADABLE", None, "x")]), "json")
        self.assertNotRegex(text.replace("\n", ""), "[\x00-\x1f\x7f-\x9f\ud800-\udfff\u202e\u2028\U000e0001]")
        self.assertIn("い", text)
        self.assertIn("\U0001f600", text)
        self.assertEqual(json.loads(text)["source"]["path"], source.path)


class TextTests(unittest.TestCase):
    def test_valid_result_shows_the_target_the_source_and_the_policy(self):
        policy = read_policy(b'schemaVersion = "1.0"\nmerge.methods = ["merge"]\nverify.commands = [["a", "\xe3\x81\x82"]]\n')
        text = render(Outcome("o/r", SOURCE, policy), "text")
        for part in ("valid", "o/r", ".github/bitz-github.toml", "main", COMMIT, 'merge.methods = ["merge"]',
                     'verify.commands = [["a", "あ"]]', 'automation.push = "ask"'):
            self.assertIn(part, text)
        self.assertTrue(text.endswith("\n"))

    def test_draft_and_errors_are_shown(self):
        problems = [Problem("POLICY-VALUE", "merge.methods[0]", "理由"), Problem("POLICY-TOML", None, "別の理由")]
        text = render(Outcome(None, Source("draft", "x.toml"), None, problems), "text")
        for part in ("invalid", "草案", "x.toml", "POLICY-VALUE merge.methods[0]: 理由", "POLICY-TOML: 別の理由"):
            self.assertIn(part, text)

    def test_control_characters_from_outside_are_made_visible(self):
        """GitHub、方針ファイル、引数から得た文字列の制御文字は、`\\x1b` のような表記になる。"""
        self.assertEqual(visible("a\x1b[31m\n\t\x00\x7f\x9b\u200bあ"), "a\\x1b[31m\\x0a\\x09\\x00\\x7f\\x9b\\u200bあ")
        problems = [Problem("POLICY-KEY-UNKNOWN", "a\x1b]0;x\x07", "m\r")]
        outcome = Outcome("o/r", Source("default-branch", "p", "b\x9b2J", None), None, problems)
        text = render(outcome, "text")
        self.assertNotRegex(text.replace("\n", ""), "[\x00-\x1f\x7f-\x9f]")
        for part in ("a\\x1b]0;x\\x07", "m\\x0d", "b\\x9b2J"):
            self.assertIn(part, text)

    def test_format_characters_are_made_visible(self):
        """規範 §5.3: `Cf`、U+2028、U+2029 も替える。U+00FF 以下、BMP の中、BMP の外で表記が違う。"""
        self.assertEqual(visible("a\u202eb\u2066\u200d\ufeff\xad\u2028\u2029\U000e0001"),
                         "a\\u202eb\\u2066\\u200d\\ufeff\\xad\\u2028\\u2029\\U000e0001")
        self.assertEqual(visible("日本語 é \U0001f600\u3000"), "日本語 é \U0001f600\u3000")

    def test_usage_error(self):
        self.assertEqual(usage_error(["一\x1b", "二"], "使い方\n 続き"), "エラー: 一\\x1b\nエラー: 二\n使い方\n 続き\n")


class StatusTests(unittest.TestCase):
    def test_codes_and_statuses(self):
        """規範 §5.2、05 §1: 確かめられない4つのコードは終了コード3、ほかは4とする。"""
        unresolved = {"GIT-UNRESOLVED", "GITHUB-UNRESOLVED", "GH-UNAVAILABLE", "INTERNAL"}
        self.assertEqual({code for code, status in STATUS_BY_CODE.items() if status == "unresolved"}, unresolved)
        for code in STATUS_BY_CODE:
            with self.subTest(code=code):
                status = Outcome(None, SOURCE, None, [Problem(code, None, "")]).status
                self.assertEqual(EXIT_CODES[status], 3 if code in unresolved else 4)
        self.assertEqual(EXIT_CODES[Outcome("o/r", SOURCE, {}).status], 0)


if __name__ == "__main__":
    unittest.main()
