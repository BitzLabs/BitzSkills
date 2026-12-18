"""索引のフロントマターにある拡張値も安全に読み取る。"""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from bitz import cli, config
from bitz.yamlsafe import parse_yaml_subset


class IndexYamlTests(unittest.TestCase):
    def check_invalid(self, scalar):
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            decisions = Path(".spec/decisions")
            decisions.mkdir(parents=True)
            Path(config.CONFIG_PATH).write_text('schemaVersion: "1.0"\nearsAi: "1.0"\nworkspace: {id: root}\n')
            (decisions / "ADR-001.md").write_text(
                f"---\nid: ADR-001\ntitle: 採用\nstatus: proposed\nx-test: {scalar}\n---\n# ADR-001 採用\n"
            )
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = cli.main(["index"])
            result = json.loads(out.getvalue().encode("utf-8"))
            self.assertEqual(code, 1, result)
            self.assertIsNone(result["documents"])
            self.assertIsNone(result["documentCount"])
            self.assertIn("SPEC-FM-SCHEMA-001", [d["code"] for d in result["diagnostics"]])

    def test_surrogate_in_value_or_key(self):
        for scalar in (r'"\uD800"', r'{"\uDC00": 1}'):
            with self.subTest(scalar=scalar):
                self.check_invalid(scalar)

    @unittest.skipUnless(sys.get_int_max_str_digits(), "整数の桁数制限が無効")
    def test_integer_over_runtime_limit(self):
        self.check_invalid("9" * (sys.get_int_max_str_digits() + 1))

    def test_unicode_and_decimal_integer(self):
        self.assertEqual(parse_yaml_subset(r'{"\U0001F600": [日本語, -123]}'), {"😀": ["日本語", -123]})


if __name__ == "__main__":
    unittest.main()
