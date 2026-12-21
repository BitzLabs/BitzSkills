"""用語集 spec（.spec/glossary/*.yaml）と lint の用語集検査の単体試験（spec/12_glossary.md、REQ-009）。

REQ-009:AC-01〜AC-06、fixture で作れない EXT-CORE-INDEX-UNAVAILABLE / EXT-CORE-INDEX-FAILED、
および glossary.schema.json の $defs/rules の変更に挙動が追従することを検証する。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path
from typing import Any, Callable

from bitz_sdd.schemas import Schemas

from sddtestlib import PLUGIN, TempWorkspace, codes, lint_json, note_text
from test_links import DOCTOR_OK, core_entry, core_file, index_result, snapshot
from test_schema_constants import modified_schemas

GLOSSARY_PATH = ".spec/glossary/core.yaml"


def make_lint_index_core(
    directory: Path,
    *,
    check: dict[str, Any] | None = None,
    index_stdout: bytes | None = None,
    index_exit: int = 0,
    record: Path | None = None,
) -> str:
    """doctor・check・index を返す偽の Core。index_stdout が None なら index 未実装（Core 1.0 相当）。"""
    check_result = check if check is not None else {"status": "passed"}
    payload = directory / "glossary_index_stdout.bin"
    if index_stdout is None:
        if payload.exists():
            payload.unlink()
    else:
        payload.write_bytes(index_stdout)
    script = directory / "fake_glossary_core.py"
    script.write_text(
        textwrap.dedent(
            f"""\
            import json, os, sys
            record = {str(record) if record else None!r}
            if record:
                with open(record, "a", encoding="utf-8") as stream:
                    stream.write(json.dumps({{"argv": sys.argv[1:], "cwd": os.getcwd()}}) + "\\n")
            payload = {str(payload)!r}
            argv = sys.argv[1:]
            if "doctor" in argv:
                print({json.dumps(json.dumps(DOCTOR_OK))})
            elif "check" in argv:
                print({json.dumps(json.dumps(check_result))})
            elif "index" in argv and os.path.exists(payload):
                with open(payload, "rb") as stream:
                    sys.stdout.buffer.write(stream.read())
                sys.exit({index_exit})
            else:
                print("unknown command", file=sys.stderr)
                sys.exit(4)
            """
        ),
        encoding="utf-8",
    )
    return f"{sys.executable} {script}"


def glossary_yaml(terms_yaml: str, *, domain: str = "基本用語") -> str:
    return f'schemaVersion: "1.0"\ndomain: {domain}\nterms:\n{terms_yaml}'


class GlossaryCase(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)

    def core_with_index(
        self,
        entries: list[dict[str, Any]],
        *,
        check: dict[str, Any] | None = None,
        record: Path | None = None,
        **overrides: Any,
    ) -> str:
        payload = json.dumps(index_result(entries, **overrides), ensure_ascii=False).encode("utf-8")
        return make_lint_index_core(self.ws.tmp, check=check, index_stdout=payload, record=record)


class GlossaryAcceptanceCriteria(GlossaryCase):
    """REQ-009:AC-01〜AC-06 の検証。"""

    def test_ac01_schema_size_and_duplicates(self) -> None:
        # 1 MiB 超過は中身を読まずに GLOSSARY-SCHEMA
        max_bytes = Schemas.load().glossary_max_bytes
        self.ws.write(".spec/glossary/too-large.yaml", b"a" * (max_bytes + 1))
        # BOM 付き・YAML 構文不正・スキーマ違反
        self.ws.write(".spec/glossary/bom.yaml", b"\xef\xbb\xbfschemaVersion: \"1.0\"\ndomain: a\nterms: []\n")
        self.ws.write(".spec/glossary/bad-yaml.yaml", 'schemaVersion: "1.0"\ndomain: &a x\nterms: []\n')
        self.ws.write(".spec/glossary/bad-schema.yaml", 'schemaVersion: "2.0"\ndomain: a\nterms: []\n')
        # id 重複（ファイル間）と ja 重複（同一ファイル内）
        self.ws.write(
            ".spec/glossary/a.yaml",
            glossary_yaml(
                "  - id: TERM-CORE-001\n"
                "    ja: 仕様\n"
                "    definition: 定義1\n"
                "  - id: TERM-CORE-002\n"
                "    ja: 仕様\n"
                "    definition: 定義2\n"
            ),
        )
        self.ws.write(
            ".spec/glossary/b.yaml",
            glossary_yaml(
                "  - id: TERM-CORE-001\n"
                "    ja: 別名\n"
                "    definition: 定義3\n"
            ),
        )
        code, result = lint_json(self.ws.root, self.core_with_index([]))
        self.assertEqual((code, result["status"]), (1, "failed"))
        found = codes(result)
        for path in (
            ".spec/glossary/too-large.yaml",
            ".spec/glossary/bom.yaml",
            ".spec/glossary/bad-yaml.yaml",
            ".spec/glossary/bad-schema.yaml",
        ):
            self.assertIn(("GLOSSARY-SCHEMA", path, None), found)
        self.assertIn(("GLOSSARY-ID-DUPLICATE", ".spec/glossary/a.yaml", None), found)
        self.assertIn(("GLOSSARY-ID-DUPLICATE", ".spec/glossary/b.yaml", None), found)
        by_code = {d["code"]: d["severity"] for d in result["diagnostics"]}
        self.assertEqual(by_code["GLOSSARY-SCHEMA"], "error")
        self.assertEqual(by_code["GLOSSARY-ID-DUPLICATE"], "error")

    def test_ac02_defined_by_missing(self) -> None:
        self.ws.write(
            GLOSSARY_PATH,
            glossary_yaml(
                "  - id: TERM-CORE-001\n"
                "    ja: 仕様\n"
                "    definition: 定義\n"
                "    definedBy: [REQ-001, REQ-999]\n"
            ),
        )
        core = self.core_with_index([core_entry("REQ-001", ".spec/requirements/REQ-001.md", status="approved")])
        code, result = lint_json(self.ws.root, core)
        self.assertEqual((code, result["status"]), (1, "failed"))
        self.assertEqual(codes(result), [("GLOSSARY-DEFINED-BY-MISSING", GLOSSARY_PATH, None)])
        self.assertEqual(result["diagnostics"][0]["severity"], "error")

    def test_ac02_index_unavailable_and_failed(self) -> None:
        """fixture で作れない EXT-CORE-INDEX-UNAVAILABLE と EXT-CORE-INDEX-FAILED を確認する。"""
        self.ws.write(
            GLOSSARY_PATH,
            glossary_yaml(
                "  - id: TERM-CORE-001\n"
                "    ja: 仕様\n"
                "    definition: 定義\n"
                "    definedBy: [REQ-001]\n"
                "    related: [TERM-CORE-999]\n"
                "    forbid: [旧称]\n"
            ),
        )
        self.ws.write(".spec/notes/NOTE-001.md", note_text(extra_body="本文に旧称がある。\n"))
        # 1. index を持たない Core 1.0 → EXT-CORE-INDEX-UNAVAILABLE（failed、終了コード1、他規則は継続）
        core_no_index = make_lint_index_core(self.ws.tmp, index_stdout=None)
        code, result = lint_json(self.ws.root, core_no_index)
        self.assertEqual((code, result["status"]), (1, "failed"))
        found = codes(result)
        self.assertIn(("EXT-CORE-INDEX-UNAVAILABLE", None, None), found)
        self.assertIn(("GLOSSARY-RELATED-MISSING", GLOSSARY_PATH, None), found)
        self.assertTrue(any(c == "GLOSSARY-FORBID-TERM" and p == ".spec/notes/NOTE-001.md" for c, p, _ in found))
        self.assertFalse(any(c.startswith("GLOSSARY-DEFINED-BY") for c, _, _ in found))

        # 2. index の JSON が壊れている → EXT-CORE-INDEX-UNAVAILABLE
        core_bad_json = make_lint_index_core(self.ws.tmp, index_stdout=b"not-json")
        code, result = lint_json(self.ws.root, core_bad_json)
        self.assertEqual((code, result["status"]), (1, "failed"))
        self.assertIn(("EXT-CORE-INDEX-UNAVAILABLE", None, None), codes(result))

        # 3. index の status が failed → EXT-CORE-INDEX-FAILED（failed、終了コード1、他規則は継続）
        core_failed_index = self.core_with_index([], status="failed")
        code, result = lint_json(self.ws.root, core_failed_index)
        self.assertEqual((code, result["status"]), (1, "failed"))
        found = codes(result)
        self.assertIn(("EXT-CORE-INDEX-FAILED", None, None), found)
        self.assertIn(("GLOSSARY-RELATED-MISSING", GLOSSARY_PATH, None), found)
        self.assertFalse(any(c.startswith("GLOSSARY-DEFINED-BY") for c, _, _ in found))

    def test_ac02_index_not_called_when_check_failed_or_no_usable_glossary(self) -> None:
        record = self.ws.tmp / "calls.jsonl"
        # 値を使える用語集ファイルが0件のときは index を呼ばない
        self.ws.write(".spec/glossary/broken.yaml", "not: [valid")
        core = self.core_with_index([], record=record)
        code, result = lint_json(self.ws.root, core)
        self.assertEqual((code, result["status"]), (1, "failed"))
        calls = [json.loads(line)["argv"] for line in record.read_text(encoding="utf-8").splitlines()]
        self.assertFalse(any("index" in argv for argv in calls))

        # check が失敗しているときは index を呼ばないが、related と拡張文書の forbid は行う
        record.unlink()
        (self.ws.root / ".spec/glossary/broken.yaml").unlink()
        self.ws.write(
            GLOSSARY_PATH,
            glossary_yaml(
                "  - id: TERM-CORE-001\n"
                "    ja: 仕様\n"
                "    definition: 定義\n"
                "    definedBy: [REQ-001]\n"
                "    related: [TERM-CORE-999]\n"
                "    forbid: [旧称]\n"
            ),
        )
        self.ws.write(".spec/notes/NOTE-001.md", note_text(extra_body="旧称を使う。\n"))
        core_check_fail = self.core_with_index([], check={"status": "failed"}, record=record)
        code, result = lint_json(self.ws.root, core_check_fail)
        self.assertEqual((code, result["status"]), (1, "failed"))
        calls = [json.loads(line)["argv"] for line in record.read_text(encoding="utf-8").splitlines()]
        self.assertFalse(any("index" in argv for argv in calls))
        found = codes(result)
        self.assertIn(("EXT-CORE-CHECK-FAILED", None, None), found)
        self.assertIn(("GLOSSARY-RELATED-MISSING", GLOSSARY_PATH, None), found)
        self.assertTrue(any(c == "GLOSSARY-FORBID-TERM" and p == ".spec/notes/NOTE-001.md" for c, p, _ in found))

    def test_ac03_superseded_related_and_unknown_entries(self) -> None:
        self.ws.write(
            GLOSSARY_PATH,
            glossary_yaml(
                "  - id: TERM-CORE-001\n"
                "    ja: 用語1\n"
                "    definition: 定義1\n"
                "    definedBy: [REQ-001, ADR-001, TECH-001]\n"
                "    related: [TERM-CORE-999]\n"
            ),
        )
        self.ws.write(".spec/glossary/readme.txt", "extra\n")
        self.ws.write(".spec/glossary/.hidden.yaml", 'schemaVersion: "1.0"\ndomain: a\nterms: []\n')
        self.ws.write(".spec/glossary/sub/nested.yaml", 'schemaVersion: "1.0"\ndomain: a\nterms: []\n')
        os.symlink(self.ws.root / GLOSSARY_PATH, self.ws.root / ".spec/glossary/link.yaml")

        entries = [
            core_entry("REQ-001", ".spec/requirements/REQ-001.md", status="approved"),
            # 同種別の approved な別文書が supersedes → REQ-001 は置換済み
            core_entry("REQ-002", ".spec/requirements/REQ-002.md", status="approved", relations=[("supersedes", "root", "REQ-001")]),
            # ADR-001 は status: rejected
            core_entry("ADR-001", ".spec/decisions/ADR-001.md", status="rejected"),
            # TECH-001 は draft の別文書から supersedes されているだけ → 置換済みではない
            core_entry("TECH-001", ".spec/technical/TECH-001.md", status="approved"),
            core_entry("TECH-002", ".spec/technical/TECH-002.md", status="draft", relations=[("supersedes", "root", "TECH-001")]),
        ]
        code, result = lint_json(self.ws.root, self.core_with_index(entries))
        self.assertEqual((code, result["status"]), (0, "passed_with_warnings"))
        found = codes(result)
        self.assertIn(("GLOSSARY-DEFINED-BY-SUPERSEDED", GLOSSARY_PATH, None), found)
        self.assertIn(("GLOSSARY-RELATED-MISSING", GLOSSARY_PATH, None), found)
        for unknown in (
            ".spec/glossary/.hidden.yaml",
            ".spec/glossary/link.yaml",
            ".spec/glossary/readme.txt",
            ".spec/glossary/sub",
        ):
            self.assertIn(("GLOSSARY-FILE-UNKNOWN", unknown, None), found)
        self.assertTrue(all(d["severity"] == "warning" for d in result["diagnostics"]))

    def test_ac04_forbid_detection_and_exclusions(self) -> None:
        self.ws.write(
            GLOSSARY_PATH,
            glossary_yaml(
                "  - id: TERM-CORE-001\n"
                "    ja: 正式語\n"
                "    definition: 定義\n"
                "    definedBy: [REQ-001]\n"
                "    forbid: [旧語, foobar]\n"
            ),
        )
        # 定義元文書 REQ-001: 5つの除外領域と、実際の検出行・非連結を確認
        req1_body = (
            "\n"
            "定義元の英語初出: 正式語 (旧語) と 正式語（旧語） は除外。\n"  # line 9: 除外
            "```\n旧語 in fence\n```\n"  # lines 10-12: 除外
            "> 旧語 in quote\n"  # line 13: 除外
            "インライン `旧語` は除外。\n"  # line 14: 除外
            "リンク URL [正常](旧語.md) は除外。\n"  # line 15: 除外
            "断片非連結 foo`x`bar は除外。\n"  # line 16: 除外
            "リンクテキスト [旧語](ok.md) は検出。\n"  # line 17: 検出
            "通常の旧語は検出。\n"  # line 18: 検出
        )
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved", body=req1_body))
        # 非定義元文書 REQ-002: 英語初出括弧でも除外されない
        self.ws.write(
            ".spec/requirements/REQ-002.md",
            core_file("REQ-002", status="approved", body="\n非定義元では 正式語 (旧語) も検出。\n"),
        )
        # 除外状態の文書（rejected）と JOURNAL は対象外
        self.ws.write(".spec/requirements/REQ-003.md", core_file("REQ-003", status="rejected", body="\n旧語\n"))
        self.ws.write(".spec/tasks/TASK-001.md", core_file("TASK-001", status="open", body="\n作業\n"))
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n## 2026-01-01T00:00Z\n- 状態: 進行中\n- 行ったこと: 旧語を記録\n",
        )

        entries = [
            core_entry("REQ-001", ".spec/requirements/REQ-001.md", status="approved"),
            core_entry("REQ-002", ".spec/requirements/REQ-002.md", status="approved"),
            core_entry("REQ-003", ".spec/requirements/REQ-003.md", status="rejected"),
            core_entry("TASK-001", ".spec/tasks/TASK-001.md", status="open"),
        ]
        code, result = lint_json(self.ws.root, self.core_with_index(entries))
        self.assertEqual((code, result["status"]), (0, "passed_with_warnings"))
        forbid_diags = [(p, ln) for c, p, ln in codes(result) if c == "GLOSSARY-FORBID-TERM"]
        self.assertEqual(
            forbid_diags,
            [
                (".spec/requirements/REQ-001.md", 17),
                (".spec/requirements/REQ-001.md", 18),
                (".spec/requirements/REQ-002.md", 9),
            ],
        )

    def test_ac05_no_glossary_dir_preserves_existing_behavior(self) -> None:
        record = self.ws.tmp / "calls.jsonl"
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved", body="\n本文\n"))
        core = self.core_with_index([], record=record)
        code, result = lint_json(self.ws.root, core)
        self.assertEqual((code, result["status"]), (0, "passed"))
        self.assertEqual(result["diagnostics"], [])
        calls = [json.loads(line)["argv"] for line in record.read_text(encoding="utf-8").splitlines()]
        self.assertFalse(any("index" in argv for argv in calls))

    def test_ac06_read_only_and_deterministic_across_hash_seeds(self) -> None:
        self.ws.write(
            ".spec/glossary/z.yaml",
            glossary_yaml(
                "  - id: TERM-CORE-002\n"
                "    ja: 重複\n"
                "    definition: 定義\n"
                "    definedBy: [REQ-999]\n"
                "    related: [TERM-CORE-999]\n"
                "    forbid: [旧語]\n"
            ),
        )
        self.ws.write(
            ".spec/glossary/a.yaml",
            glossary_yaml(
                "  - id: TERM-CORE-001\n"
                "    ja: 重複\n"
                "    definition: 定義\n"
            ),
        )
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved", body="\n旧語\n"))
        core = self.core_with_index([core_entry("REQ-001", ".spec/requirements/REQ-001.md", status="approved")])
        before = snapshot(self.ws.root)

        outputs: list[list[tuple[str, str, str | None, int | None]]] = []
        for seed in ("1", "98765"):
            env = {**os.environ, "BITZ_SDD_CORE": core, "PYTHONHASHSEED": seed, "PYTHONPATH": str(PLUGIN / "src")}
            proc = subprocess.run(
                [sys.executable, "-m", "bitz_sdd", "lint", "--format", "json"],
                cwd=self.ws.root,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1, proc.stderr)
            parsed = json.loads(proc.stdout)
            outputs.append([(d["code"], d["severity"], d["path"], d["line"]) for d in parsed["diagnostics"]])

        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(snapshot(self.ws.root), before)


class GlossaryFollowsSchema(GlossaryCase):
    """glossary.schema.json の $defs/rules を変えた写しで挙動が変わること（ADR-091 Decision 1）。"""

    def setUp(self) -> None:
        super().setUp()
        self.dirs: list[Path] = []

    def tearDown(self) -> None:
        for directory in self.dirs:
            shutil.rmtree(directory, ignore_errors=True)
        super().tearDown()

    def schemas_with(self, change: Callable[[dict[str, Any]], None]) -> Schemas:
        def mutate(documents: dict[str, dict[str, Any]]) -> None:
            change(documents["glossary.schema.json"]["$defs"]["rules"]["const"])

        schemas, directory = modified_schemas(mutate)
        self.dirs.append(directory)
        return schemas

    def test_rules_constants_drive_behavior(self) -> None:
        self.ws.write(
            GLOSSARY_PATH,
            glossary_yaml(
                "  - id: TERM-CORE-001\n"
                "    ja: 正式語\n"
                "    definition: 定義\n"
                "    definedBy: [REQ-001]\n"
                "    forbid: [旧語]\n"
            ),
        )
        self.ws.write(
            ".spec/requirements/REQ-001.md",
            core_file("REQ-001", status="approved", body="\n> 旧語\n正式語 (旧語)\n"),
        )
        entries = [core_entry("REQ-001", ".spec/requirements/REQ-001.md", status="approved")]
        core = self.core_with_index(entries)

        # 既定ではクリーン
        _, baseline = lint_json(self.ws.root, core)
        self.assertEqual(codes(baseline), [])

        # glossaryDir を変えると .spec/glossary は読まれない（代わりに別ディレクトリを読む）
        self.ws.write(".spec/custom-glossary/bad.txt", "x")
        s_dir = self.schemas_with(lambda r: r.__setitem__("glossaryDir", ".spec/custom-glossary"))
        _, res = lint_json(self.ws.root, core, s_dir)
        self.assertIn(("GLOSSARY-FILE-UNKNOWN", ".spec/custom-glossary/bad.txt", None), codes(res))

        # glossaryFilePattern を変えると .yaml が未知エントリになる
        s_pat = self.schemas_with(lambda r: r.__setitem__("glossaryFilePattern", "^never\\.yaml$"))
        _, res = lint_json(self.ws.root, core, s_pat)
        self.assertIn(("GLOSSARY-FILE-UNKNOWN", GLOSSARY_PATH, None), codes(res))

        # maxBytes を小さくすると GLOSSARY-SCHEMA になる
        s_max = self.schemas_with(lambda r: r.__setitem__("maxBytes", 10))
        _, res = lint_json(self.ws.root, core, s_max)
        self.assertIn(("GLOSSARY-SCHEMA", GLOSSARY_PATH, None), codes(res))

        # quoteLinePattern を変えると引用行が除外されず GLOSSARY-FORBID-TERM が出る
        s_quote = self.schemas_with(lambda r: r.__setitem__("quoteLinePattern", "^NEVER>"))
        _, res = lint_json(self.ws.root, core, s_quote)
        self.assertIn(("GLOSSARY-FORBID-TERM", ".spec/requirements/REQ-001.md", 9), codes(res))

        # definedByParenPattern を変えると英語初出括弧が除外されず GLOSSARY-FORBID-TERM が出る
        s_paren = self.schemas_with(lambda r: r.__setitem__("definedByParenPattern", "\\[never\\]"))
        _, res = lint_json(self.ws.root, core, s_paren)
        self.assertIn(("GLOSSARY-FORBID-TERM", ".spec/requirements/REQ-001.md", 10), codes(res))

        # definedByExcludedStatuses に approved を足すと GLOSSARY-DEFINED-BY-SUPERSEDED が出る
        s_excl = self.schemas_with(lambda r: r["definedByExcludedStatuses"].append("approved"))
        _, res = lint_json(self.ws.root, core, s_excl)
        self.assertIn(("GLOSSARY-DEFINED-BY-SUPERSEDED", GLOSSARY_PATH, None), codes(res))

        # forbidExcludedStatuses に approved を足すと引用行変更時でも REQ-001 自体が除外される
        s_forbid_excl = self.schemas_with(
            lambda r: (r.__setitem__("quoteLinePattern", "^NEVER>"), r["forbidExcludedStatuses"].append("approved"))
        )
        _, res = lint_json(self.ws.root, core, s_forbid_excl)
        self.assertNotIn(("GLOSSARY-FORBID-TERM", ".spec/requirements/REQ-001.md", 9), codes(res))

        # definedByActiveSuccessorStatus を変えると supersedes の置換済み判定が変わる
        entries_sup = [
            core_entry("REQ-001", ".spec/requirements/REQ-001.md", status="approved"),
            core_entry("REQ-002", ".spec/requirements/REQ-002.md", status="draft", relations=[("supersedes", "root", "REQ-001")]),
        ]
        core_sup = self.core_with_index(entries_sup)
        _, res_default = lint_json(self.ws.root, core_sup)
        self.assertNotIn(("GLOSSARY-DEFINED-BY-SUPERSEDED", GLOSSARY_PATH, None), codes(res_default))
        s_succ = self.schemas_with(lambda r: r["definedByActiveSuccessorStatus"].__setitem__("REQ", "draft"))
        _, res_changed = lint_json(self.ws.root, core_sup, s_succ)
        self.assertIn(("GLOSSARY-DEFINED-BY-SUPERSEDED", GLOSSARY_PATH, None), codes(res_changed))


if __name__ == "__main__":
    unittest.main()
