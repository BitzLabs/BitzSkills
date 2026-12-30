"""規則の定数をスキーマから読み、別に持たないこと（spec/README、ADR-091 の Decision 1）と、版の一致の単体試験。"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import Any, Callable

import bitz_sdd
from bitz_sdd import cli, core
from bitz_sdd.notes import schema_violations
from bitz_sdd.schemas import SCHEMA_FILES, Schemas, default_schema_dir

from sddtestlib import PLUGIN, SCHEMA_DIR, TempWorkspace, codes, lint_json, make_fake_core, note_text, run_cli
from test_links import core_entry, core_file, index_result, make_index_core

SOURCE = PLUGIN / "src" / "bitz_sdd"
NOTE = ".spec/notes/NOTE-001.md"


def modified_schemas(change: Callable[[dict[str, dict[str, Any]]], None]) -> tuple[Schemas, Path]:
    """スキーマの写しを一時ディレクトリに作り、change で書き換えて読む。"""
    directory = Path(tempfile.mkdtemp(prefix="bitz-sdd-schemas-"))
    documents = {name: json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8")) for name in SCHEMA_FILES}
    change(documents)
    for name, document in documents.items():
        (directory / name).write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return Schemas.load(directory), directory


def rules(documents: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return documents["note-frontmatter.schema.json"]["$defs"]["rules"]["const"]


class SchemaLocation(unittest.TestCase):
    def test_development_run_reads_the_single_schema_directory(self) -> None:
        directory = Path(str(default_schema_dir()))
        self.assertEqual(directory.resolve(), SCHEMA_DIR.resolve())

    def test_no_copied_schema_files_in_source(self) -> None:
        self.assertEqual(sorted(p.name for p in SOURCE.rglob("*.json")), [])


class Versions(unittest.TestCase):
    def test_versions_agree(self) -> None:
        pyproject = tomllib.loads((PLUGIN / "pyproject.toml").read_text(encoding="utf-8"))
        plugin = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
        compatibility = json.loads((PLUGIN / "core-compatibility.json").read_text(encoding="utf-8"))
        self.assertEqual(bitz_sdd.__version__, "0.23.0")
        self.assertEqual(pyproject["project"]["version"], bitz_sdd.__version__)
        self.assertEqual(plugin["version"], bitz_sdd.__version__)
        self.assertEqual(compatibility["pluginVersion"], bitz_sdd.__version__)
        self.assertEqual(compatibility["coreApi"], core.REQUIRED_CORE_API)
        self.assertEqual(
            sorted(pyproject["project"]["dependencies"]),
            ["jsonschema==4.23.0", "ruamel.yaml==0.19.1"],
        )


class NoDuplicatedConstants(unittest.TestCase):
    """規則の定数の値が、実装のソースに書かれていないこと。"""

    def test_source_does_not_spell_rule_constants(self) -> None:
        loaded = Schemas.load()
        literals = [
            str(loaded.document_max_bytes),
            str(loaded.frontmatter_max_bytes),
            str(loaded.attachment_file_max_bytes),
            str(loaded.attachment_total_max_bytes),
            str(loaded.config_max_bytes),
            "1 << 20",
            "1024 * 1024",
            "NOTE-[0-9]",
            "#{1,6}",
            "{3,}",
            "[ \\t]",
        ]
        words = [
            "問いと背景",
            "検討の内容",
            "推奨と未解決の点",
            "選択肢と評価",
            "結論",
            "出典",
            "現状の構成",
            "反映の案",
            "検証の目的",
            "論点",
            "実測",
            "コード",
            "OPTION",
            "DECISION",
            "RATIONALE",
            "REJECTED",
            "superseded",
            "rejected",
            "investigation",
            "architecture",
            "進行中",
            "停止",
            "完了待ち",
            "訂正",
            "再確認",
            "止まった理由",
            "訂正の理由",
            "要約",
            "done",
            "cancelled",
            "経過の記録",
            "sandbox",
            ".spec/journal",
            ".spec/plans",
            ".spec/extensions",
            ".github/workflows/",
            "observations",
            "plan.json",
            "review.json",
            "current_gate",
            "not_ready",
            "ready_with_conditions",
            "required",
            "approved",
            "active",
            "Q0",
            "Q1",
            "Q2",
            "Q3",
            "planned",
            "draft",
            "superseded",
            "実装と検証",
            "bitz-sdd record verify が subjectCommit の作業ツリーで実行した結果",
            "20000",
            "30000",
            "5000",
            "3000",
            "600",
            "120",
            "80",
            "60",
            *loaded.attachment_extensions,
        ]
        quoted = [f'"{word}"' for word in words] + [f"'{word}'" for word in words]
        # 診断コードと重大度の対応（"NOTE-SIZE": "warning" の形）
        severity_pair = re.compile(r"[\"'][A-Z]+(?:-[A-Z]+)+[\"']\s*:\s*[\"'](?:error|warning|info)[\"']")
        for file in sorted(SOURCE.glob("*.py")):
            text = file.read_text(encoding="utf-8")
            # 説明（docstring と注釈）は除いて、コードの部分だけを見る
            code = re.sub(r'"""[\s\S]*?"""', "", text)
            code = "\n".join(line.split("  #")[0] for line in code.splitlines() if not line.lstrip().startswith("#"))
            self.assertIsNone(severity_pair.search(code), file.name)
            # schemas.py はスキーマのキーの名前（"rejected" など）で値を読むので、語の検査から除く
            for literal in literals + (quoted if file.name != "schemas.py" else []):
                with self.subTest(file=file.name, literal=literal):
                    self.assertNotIn(literal, code)


class BehaviourFollowsSchema(unittest.TestCase):
    """スキーマの値を変えた写しを使うと、挙動が変わる。"""

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.fake = make_fake_core(self.ws.tmp)
        self.dirs: list[Path] = []

    def tearDown(self) -> None:
        self.ws.cleanup()
        for directory in self.dirs:
            shutil.rmtree(directory, ignore_errors=True)

    def lint_with(self, change: Callable[[dict[str, dict[str, Any]]], None] | None) -> list[tuple[str, str | None, int | None]]:
        schemas = None
        if change is not None:
            schemas, directory = modified_schemas(change)
            self.dirs.append(directory)
        _, result = lint_json(self.ws.root, self.fake, schemas)
        return codes(result)

    def test_severity_by_code(self) -> None:
        self.ws.write(NOTE, note_text())

        def change(documents: dict[str, dict[str, Any]]) -> None:
            documents["lint-result.schema.json"]["$defs"]["severityByCode"]["const"]["DOC-ORPHAN"] = "error"

        schemas, directory = modified_schemas(change)
        self.dirs.append(directory)
        code, result = lint_json(self.ws.root, self.fake)
        self.assertEqual((code, result["status"]), (0, "passed"))
        code, result = lint_json(self.ws.root, self.fake, schemas)
        self.assertEqual((code, result["status"]), (1, "failed"))
        self.assertEqual(result["diagnostics"][0]["severity"], "error")

    def test_config_default(self) -> None:
        self.ws.write(NOTE, note_text())

        def change(documents: dict[str, dict[str, Any]]) -> None:
            documents["config.schema.json"]["properties"]["sizeGuidelines"]["properties"]["note"]["properties"]["lines"]["default"] = "5"

        self.assertNotIn(("NOTE-SIZE", NOTE, None), self.lint_with(None))
        self.assertIn(("NOTE-SIZE", NOTE, None), self.lint_with(change))

    def test_attachment_extensions(self) -> None:
        self.ws.write(NOTE, note_text(extra_body="NOTE-001/a.json\n"))
        self.ws.write(".spec/notes/NOTE-001/a.json", b"{}")

        def change(documents: dict[str, dict[str, Any]]) -> None:
            rules(documents)["attachments"]["extensions"].remove(".json")

        self.assertNotIn(("NOTE-ATTACH-TYPE", ".spec/notes/NOTE-001/a.json", None), self.lint_with(None))
        self.assertIn(("NOTE-ATTACH-TYPE", ".spec/notes/NOTE-001/a.json", None), self.lint_with(change))

    def test_required_sections(self) -> None:
        self.ws.write(NOTE, note_text())

        def change(documents: dict[str, dict[str, Any]]) -> None:
            rules(documents)["requiredSections"]["all"]["names"].append("追加の節")

        self.assertNotIn(("NOTE-SECTIONS", NOTE, None), self.lint_with(None))
        self.assertIn(("NOTE-SECTIONS", NOTE, None), self.lint_with(change))

    def test_x_diagnostic_mapping(self) -> None:
        self.ws.write(NOTE, note_text(question='""'))

        def change(documents: dict[str, dict[str, Any]]) -> None:
            documents["note-frontmatter.schema.json"]["properties"]["question"]["x-diagnostic"] = "NOTE-ABANDONED"

        self.assertIn(("NOTE-QUESTION", NOTE, None), self.lint_with(None))
        changed = self.lint_with(change)
        self.assertIn(("NOTE-ABANDONED", NOTE, None), changed)
        self.assertNotIn(("NOTE-QUESTION", NOTE, None), changed)

    def test_note_file_pattern(self) -> None:
        self.ws.write(NOTE, note_text())

        def change(documents: dict[str, dict[str, Any]]) -> None:
            rules(documents)["noteFilePattern"] = "^NOTE-[0-9]{3,}(-.+)?\\.markdown$"

        self.assertNotIn(("NOTE-FILE-UNKNOWN", NOTE, None), self.lint_with(None))
        self.assertIn(("NOTE-FILE-UNKNOWN", NOTE, None), self.lint_with(change))

    def test_fact_evidence_kinds(self) -> None:
        self.ws.write(NOTE, note_text(extra_body="- [FACT] 観察: a/b\n"))

        def change(documents: dict[str, dict[str, Any]]) -> None:
            evidence = rules(documents)["factEvidence"]
            evidence["kindPattern"] = "^(実測|コード|出典|観察)[:：]"
            evidence["kinds"]["観察"] = evidence["kinds"]["実測"]

        self.assertIn(("NOTE-FACT-EVIDENCE", NOTE, 30), self.lint_with(None))
        self.assertNotIn(("NOTE-FACT-EVIDENCE", NOTE, 30), self.lint_with(change))

    def test_journal_constants(self) -> None:
        self.ws.write(".spec/tasks/TASK-001.md", "---\nid: TASK-001\nstatus: open\n---\n\n# TASK-001 作業\n")
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n## 2026-01-01T00:00Z\n- 状態: 進行中\n- 行ったこと: a\n\n## 2026-01-02T00:00Z\n- 状態: 進行中\n- 行ったこと: b\n",
        )
        journal = ".spec/journal/TASK-001.md"

        def year_range(documents: dict[str, dict[str, Any]]) -> None:
            documents["journal-entry.schema.json"]["$defs"]["rules"]["const"]["timestampRanges"]["year"] = [1, 2025]

        def entries(documents: dict[str, dict[str, Any]]) -> None:
            documents["config.schema.json"]["properties"]["journal"]["properties"]["entriesSinceSummary"]["default"] = "1"

        def statuses(documents: dict[str, dict[str, Any]]) -> None:
            documents["journal-entry.schema.json"]["properties"]["状態"]["enum"].remove("進行中")

        self.assertEqual([c for c in self.lint_with(None) if c[0].startswith("JOURNAL")], [])
        self.assertIn(("JOURNAL-FORMAT", journal, 3), self.lint_with(year_range))
        self.assertIn(("JOURNAL-SIZE", journal, None), self.lint_with(entries))
        self.assertIn(("JOURNAL-ENTRY", journal, 7), self.lint_with(statuses))

    def test_journal_closed_allowed_statuses_follows_schema(self) -> None:
        """REQ-043:AC-05: closedAllowedStatuses の変更に lint・journal add・plan status が追従する。"""
        self.ws.git("init", "-q")
        self.ws.write(".spec/tasks/TASK-001.md", "---\nid: TASK-001\nstatus: done\n---\n\n# TASK-001 作業\n")
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n## 2026-01-01T00:00Z\n- 状態: 進行中\n- 行ったこと: 初回\n",
        )
        self.ws.commit_all("base")

        def only_correction(documents: dict[str, dict[str, Any]]) -> None:
            documents["journal-entry.schema.json"]["$defs"]["rules"]["const"]["closedAllowedStatuses"] = ["訂正"]

        restricted, directory = modified_schemas(only_correction)
        self.dirs.append(directory)

        # スキーマから 再確認 を外すと、完了済み TASK への journal add --status 再確認 は拒否される
        refused_code, refused_out, _ = run_cli(
            [
                "journal",
                "add",
                "TASK-001",
                "--status",
                "再確認",
                "--did",
                "証拠を再確認した",
                "--at",
                "2026-01-02T00:00Z",
                "--format",
                "json",
            ],
            self.ws.root,
            self.fake,
            restricted,
        )
        self.assertEqual(refused_code, 3)
        self.assertEqual([d["code"] for d in json.loads(refused_out)["diagnostics"]], ["EXT-WRITE-REFUSED"])

        # 既定スキーマでは追記が通り、lint でも JOURNAL-CLOSED にならない
        ok_code, _, err = run_cli(
            [
                "journal",
                "add",
                "TASK-001",
                "--status",
                "再確認",
                "--did",
                "証拠を再確認した",
                "--at",
                "2026-01-02T00:00Z",
                "--format",
                "json",
            ],
            self.ws.root,
            self.fake,
        )
        self.assertEqual(ok_code, 0, err)
        self.assertEqual([c for c in self.lint_with(None) if c[0] == "JOURNAL-CLOSED"], [])
        self.assertIn(("JOURNAL-CLOSED", ".spec/journal/TASK-001.md", 7), self.lint_with(only_correction))

    def test_spike_root(self) -> None:
        self.ws.write("lab/x/README.md", "x")

        def change(documents: dict[str, dict[str, Any]]) -> None:
            rules(documents)["spikeRoot"] = "lab"

        self.assertNotIn(("SPIKE-NOTE", "lab/x", None), self.lint_with(None))
        self.assertIn(("SPIKE-NOTE", "lab/x", None), self.lint_with(change))

    def test_stage_three_constants(self) -> None:
        self.ws.write(".spec/plans/MS-001.md", "---\nid: MS-001\ntitle: a\nstatus: planned\ntarget: 2027-Q1\n---\n\n# MS-001 a\n")
        self.ws.write(".spec/extensions/bitz-sdd.yaml", 'schemaVersion: "1.0"\nriskFloors:\n  - {paths: [src/], band: Q2, aspect: function}\n')
        self.ws.write(".spec/tasks/TASK-001.md", "---\nid: TASK-001\nstatus: open\nchanges: [src/a.py]\nx-risk: Q1\n---\n")
        ms = ".spec/plans/MS-001.md"
        task = ".spec/tasks/TASK-001.md"

        def year_range(documents: dict[str, dict[str, Any]]) -> None:
            documents["ms-frontmatter.schema.json"]["$defs"]["rules"]["const"]["yearRange"] = [1, 2026]

        def band_order(documents: dict[str, dict[str, Any]]) -> None:
            documents["task-extension.schema.json"]["$defs"]["rules"]["const"]["bandOrder"] = ["Q0", "Q2", "Q1", "Q3"]

        def target_x_diagnostic(documents: dict[str, dict[str, Any]]) -> None:
            documents["ms-frontmatter.schema.json"]["properties"]["target"]["x-diagnostic"] = "MS-SCHEMA"
            documents["ms-frontmatter.schema.json"]["properties"]["target"]["pattern"] = "^never$"

        baseline = self.lint_with(None)
        self.assertNotIn(("MS-TARGET-FORMAT", ms, None), baseline)
        self.assertIn(("TASK-RISK-FLOOR", task, None), baseline)
        self.assertIn(("MS-TARGET-FORMAT", ms, None), self.lint_with(year_range))
        self.assertNotIn(("TASK-RISK-FLOOR", task, None), self.lint_with(band_order))
        def unknown_target_form(documents: dict[str, dict[str, Any]]) -> None:
            documents["ms-frontmatter.schema.json"]["$defs"]["rules"]["const"]["targetForms"]["week"] = "^([0-9]{4})-W([0-9]{2})$"

        # 期間の意味を知らない形がスキーマにあれば、黙って月として扱わず、読み込みで止める（独立検分の指摘）
        with self.assertRaises(ValueError):
            modified_schemas(unknown_target_form)
        routed = self.lint_with(target_x_diagnostic)
        self.assertIn(("MS-SCHEMA", ms, None), routed)
        self.assertNotIn(("MS-TARGET-FORMAT", ms, None), routed)

    def test_write_command_constants(self) -> None:
        """書くコマンドの定数も、スキーマから読む（09_write_commands）。"""

        def change(documents: dict[str, dict[str, Any]]) -> None:
            write = documents["write-result.schema.json"]["$defs"]["rules"]["const"]
            write["timeoutMax"] = 10
            write["singlePhaseTitle"] = "全部"
            write["planNumberDigits"] = 4
            write["planExit"] = [{"lint": "clean"}]
            write["journalOptions"][1][0] = "--done"
            documents["plan-status.schema.json"]["$defs"]["rules"]["const"]["verifyRecordPattern"] = "^v-([0-9a-f]{40})\\.txt$"

        schemas, directory = modified_schemas(change)
        self.dirs.append(directory)
        with self.assertRaises(cli.ArgumentError):
            cli.parse_arguments(["record", "verify", "TASK-001", "--timeout", "11"], schemas)
        with self.assertRaises(cli.ArgumentError):
            cli.parse_arguments(["journal", "add", "TASK-001", "--status", "進行中", "--did", "a"], schemas)
        cli.parse_arguments(["journal", "add", "TASK-001", "--status", "進行中", "--done", "a"], schemas)
        self.assertEqual(schemas.verify_record_name("a" * 40), f"v-{'a' * 40}.txt")
        code, _, _ = run_cli(["plan", "new", "--title", "題", "--single-phase"], self.ws.root, self.fake, schemas)
        self.assertEqual(code, 0)
        text = (self.ws.root / ".spec/plans/PLAN-0001.md").read_text(encoding="utf-8")
        self.assertIn('    title: "全部"\n    exit:\n      - lint: clean\n---\n', text)

    def test_transitions(self) -> None:
        self.ws.git("init", "-q")
        self.ws.write(NOTE, note_text(status="concluded", extra_frontmatter="no_decision_reason: 決めない\n", extra_body="\n## 結論\n\n結論。\n"))
        self.ws.commit_all("base")
        self.ws.write(NOTE, note_text(status="open"))

        def change(documents: dict[str, dict[str, Any]]) -> None:
            rules(documents)["transitions"]["concluded"].append("open")

        self.assertIn(("NOTE-TRANSITION", NOTE, None), self.lint_with(None))
        self.assertNotIn(("NOTE-TRANSITION", NOTE, None), self.lint_with(change))


class SchemaViolationCodes(unittest.TestCase):
    """違反を出したキーワードを直接持つサブスキーマの x-diagnostic で、診断コードを決める（02 §4.1）。"""

    BASE = {"id": "NOTE-001", "title": "t", "status": "open", "kind": "discussion", "question": "q"}

    def codes_for(self, **changes: Any) -> list[str]:
        frontmatter = dict(self.BASE)
        for key, value in changes.items():
            if value is None:
                frontmatter.pop(key, None)
            else:
                frontmatter[key] = value
        return sorted(schema_violations(Schemas.load(), frontmatter))

    def test_codes(self) -> None:
        self.assertEqual(self.codes_for(), [])
        self.assertEqual(self.codes_for(question="x" * 201), ["NOTE-QUESTION"])
        self.assertEqual(self.codes_for(question="x" * 200), [])
        self.assertEqual(self.codes_for(question="　"), ["NOTE-QUESTION"])
        self.assertEqual(self.codes_for(question="a\n"), ["NOTE-QUESTION"])
        self.assertEqual(self.codes_for(question=["a"]), ["NOTE-QUESTION"])
        self.assertEqual(self.codes_for(question=None), ["NOTE-SCHEMA"])
        self.assertEqual(self.codes_for(status="abandoned"), ["NOTE-ABANDONED"])
        self.assertEqual(self.codes_for(status="abandoned", abandoned_reason=""), ["NOTE-SCHEMA"])
        self.assertEqual(self.codes_for(status="abandoned", abandoned_reason="理由"), [])
        self.assertEqual(self.codes_for(kind="spike"), ["NOTE-SCHEMA"])
        self.assertEqual(self.codes_for(status="abandoned", question=""), ["NOTE-ABANDONED", "NOTE-QUESTION"])
        self.assertEqual(self.codes_for(unknown="x"), ["NOTE-SCHEMA"])
        self.assertEqual(self.codes_for(**{"x-any": {"a": ["b"]}}), [])
        self.assertEqual(self.codes_for(relations={"related": ["NOTE-001", "TASK-001", "X-001"]}), ["NOTE-SCHEMA"])
        self.assertEqual(self.codes_for(relations={"follows": ["NOTE-001", "NOTE-001"]}), ["NOTE-SCHEMA"])
        # $ は末尾の改行の前で一致させない（01 §10）
        self.assertEqual(self.codes_for(id="NOTE-001\n"), ["NOTE-SCHEMA"])
        self.assertEqual(self.codes_for(id="NOTE-01"), ["NOTE-SCHEMA"])
        self.assertEqual(self.codes_for(title="x" * 120), [])
        self.assertEqual(self.codes_for(title="x" * 121), ["NOTE-SCHEMA"])


if __name__ == "__main__":
    unittest.main()


def connection_rules(documents: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return documents["links-result.schema.json"]["$defs"]["rules"]["const"]


class ConnectionsFollowSchema(unittest.TestCase):
    """つながりの定数（links-result の $defs/rules）を変えた写しを使うと、links、graph、候補の挙動が変わる（spec/11_links.md）。"""

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.dirs: list[Path] = []

    def tearDown(self) -> None:
        self.ws.cleanup()
        for directory in self.dirs:
            shutil.rmtree(directory, ignore_errors=True)

    def schemas_with(self, change: Callable[[dict[str, Any]], None]) -> Schemas:
        schemas, directory = modified_schemas(lambda documents: change(connection_rules(documents)))
        self.dirs.append(directory)
        return schemas

    def links_status(self, schemas: Schemas | None) -> tuple[int, str, list[str]]:
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001"))
        self.ws.write(NOTE, note_text(extra_frontmatter="relations:\n  analyzes: [REQ-001]\n"))
        core = make_index_core(self.ws.tmp, json.dumps(index_result([core_entry("REQ-001", ".spec/requirements/REQ-001.md")])).encode("utf-8"))
        # 索引が通らなくても文書が決まるように、note を対象にする（Core の文書がないものとして欠けた結果になる）
        code, out, _ = run_cli(["links", "NOTE-001", "--format", "json"], self.ws.root, core, schemas)
        result = json.loads(out)
        return code, result["status"], [item["code"] for item in result["diagnostics"]]

    def test_suggestion_encoded(self) -> None:
        self.ws.write(NOTE, note_text(extra_body="\n[続き](NOTE-002.md)\n"))
        self.ws.write(".spec/notes/NOTE-002-(a).md", note_text("NOTE-002", extra_frontmatter="relations:\n  follows: [NOTE-001]\n"))
        fake = make_fake_core(self.ws.tmp)

        def suggested(schemas: Schemas | None) -> str:
            _, result = lint_json(self.ws.root, fake, schemas)
            return next(item for item in result["diagnostics"] if item["code"] == "LINK-BROKEN")["suggestions"][0]["path"]

        self.assertEqual(suggested(None), "NOTE-002-%28a%29.md")
        changed = self.schemas_with(lambda rules: rules.__setitem__("suggestionEncoded", rules["suggestionEncoded"].replace("(", "")))
        self.assertEqual(suggested(changed), "NOTE-002-(a%29.md")

    def test_mermaid_replaced_separators(self) -> None:
        from bitz_sdd.doclinks import mermaid_label

        self.assertEqual(mermaid_label(Schemas.load(), "a\u2028x"), "a\ufffdx")
        changed = self.schemas_with(lambda rules: rules.__setitem__("mermaidReplacedSeparators", "x"))
        self.assertEqual(mermaid_label(changed, "a\u2028x"), "a\u2028\ufffd")

    def test_core_index(self) -> None:
        self.assertEqual(self.links_status(None), (0, "passed", []))
        version = self.schemas_with(lambda rules: rules["coreIndex"].__setitem__("schemaVersion", "9.9"))
        self.assertEqual(self.links_status(version), (3, "error", ["EXT-CORE-INDEX-UNAVAILABLE"]))
        operation = self.schemas_with(lambda rules: rules["coreIndex"].__setitem__("operation", "catalog"))
        self.assertEqual(self.links_status(operation), (3, "error", ["EXT-CORE-INDEX-UNAVAILABLE"]))
        scope = self.schemas_with(lambda rules: rules["coreIndex"].__setitem__("scope", "all-workspaces"))
        self.assertEqual(self.links_status(scope)[:2], (1, "failed"))
        passing = self.schemas_with(lambda rules: rules["coreIndex"].__setitem__("passingStatuses", ["passed_with_warnings"]))
        self.assertEqual(self.links_status(passing)[:2], (1, "failed"))


class IdsFollowsSchema(unittest.TestCase):
    """ids の定数が、スキーマに追従すること（spec/17_ids.md）。"""

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        self.ws.git("init", "-q", "-b", "main")
        self.ws.write(".spec/tasks/TASK-007.md", "x")
        self.ws.write(".spec/tasks/a/TASK-009.md", "x")
        self.ws.write("jobs/TASK-020.md", "x")
        self.ws.commit_all("c")

    def next(self, *arguments: str, form: str = "json", **changes: Any) -> tuple[int, str]:
        def change(documents: dict[str, dict[str, Any]]) -> None:
            documents["ids-result.schema.json"]["$defs"]["rules"]["const"].update(changes)

        schemas, directory = modified_schemas(change)
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        code, out, _ = run_cli(["ids", "next", *(arguments or ("TASK",)), "--format", form], self.ws.root, "/no-core", schemas)
        return code, out

    def ids(self, *arguments: str, **changes: Any) -> list[str]:
        return json.loads(self.next(*arguments, **changes)[1])["ids"]

    def test_constants(self) -> None:
        self.assertEqual(self.ids(), ["TASK-010"])
        kinds = Schemas.load().ids_kinds
        self.assertEqual(self.ids(kinds={**kinds, "TASK": {"directory": "jobs", "recursive": True}}), ["TASK-021"])
        self.assertEqual(self.ids(kinds={**kinds, "TASK": {"directory": ".spec/tasks", "recursive": False}}), ["TASK-008"])
        self.assertEqual(self.ids(fileNamePattern="^(TASK)-(00[0-8])()\\.md$"), ["TASK-008"])
        self.assertEqual(self.ids(minimumDigits=5), ["TASK-00010"])
        self.assertEqual(self.ids(defaultCount=2), ["TASK-010", "TASK-011"])
        self.assertEqual(self.next("TASK", "--count", "2", countPattern="^1$")[0], 4)
        self.assertEqual(self.next("TASK", kinds={"REQ": kinds["REQ"]})[0], 4)
        self.assertIn("ほか 2 件", self.next(form="text", textPlaceLimit=1)[1])


class DocBuildFollowsSchema(unittest.TestCase):
    """doc build・章立てマニフェスト・管理マニフェストの定数がスキーマに追従すること（spec/13_doc_build.md）。"""

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.dirs: list[Path] = []

    def tearDown(self) -> None:
        self.ws.cleanup()
        for directory in self.dirs:
            shutil.rmtree(directory, ignore_errors=True)

    def schemas_with(self, change: Callable[[dict[str, dict[str, Any]]], None]) -> Schemas:
        schemas, directory = modified_schemas(change)
        self.dirs.append(directory)
        return schemas

    def _detailed_entry(self, doc_id: str, path: str, title: str = "題", status: str = "approved") -> dict[str, Any]:
        return {
            **core_entry(doc_id, path, title=title, status=status),
            "statements": [],
            "implements": [],
            "tests": [],
            "changes": [],
        }

    def test_doc_config_rules_followed(self) -> None:
        from test_glossary import make_lint_index_core

        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        payload = json.dumps(index_result([self._detailed_entry("REQ-001", ".spec/requirements/REQ-001.md")])).encode("utf-8")
        fake_core = make_lint_index_core(self.ws.tmp, index_stdout=payload)

        def change(documents: dict[str, dict[str, Any]]) -> None:
            doc_rules = documents["doc-config.schema.json"]["$defs"]["rules"]["const"]
            doc_rules["defaultOutputDir"] = "custom-out"
            doc_rules["generatedMarker"] = "<!-- CUSTOM MARKER -->"
            doc_rules["manifestFileName"] = ".custom-manifest.json"

        schemas = self.schemas_with(change)
        code, out, err = run_cli(["doc", "build", "--format", "json"], self.ws.root, fake_core, schemas)
        self.assertEqual(code, 0, err)
        result = json.loads(out)
        schemas.doc_build_result_validator.validate(result)
        self.assertEqual(result["outputDir"], "custom-out")
        readme = (self.ws.root / "custom-out" / "README.md").read_text(encoding="utf-8")
        self.assertTrue(readme.startswith("<!-- CUSTOM MARKER -->\n"))
        self.assertTrue((self.ws.root / "custom-out" / ".custom-manifest.json").is_file())

    def test_doc_manifest_schema_followed(self) -> None:
        from test_glossary import make_lint_index_core

        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        self.ws.write("docs/.bitz-doc-manifest.json", json.dumps({"schemaVersion": "1.0", "generator": "bitz-sdd", "files": []}))
        payload = json.dumps(index_result([self._detailed_entry("REQ-001", ".spec/requirements/REQ-001.md")])).encode("utf-8")
        fake_core = make_lint_index_core(self.ws.tmp, index_stdout=payload)

        def change(documents: dict[str, dict[str, Any]]) -> None:
            documents["doc-manifest.schema.json"]["properties"]["generator"]["const"] = "other-tool"

        schemas = self.schemas_with(change)
        code, out, _ = run_cli(["doc", "build", "--format", "json"], self.ws.root, fake_core, schemas)
        self.assertEqual(code, 1)
        result = json.loads(out)
        self.assertEqual([d["code"] for d in result["diagnostics"]], ["DOC-MANIFEST-INVALID"])

    def test_multi_doc_build_constants_followed(self) -> None:
        from test_glossary import make_lint_index_core

        self.ws.git("init", "-q")
        self.ws.write(
            ".spec/bitz.yaml",
            'schemaVersion: "1.0"\n'
            "language: ja\n"
            'earsAi: "1.0"\n'
            "workspace:\n  id: platform\n"
            "multiWorkspace:\n"
            "  members:\n"
            "    - id: web\n"
            "      path: apps/web\n",
        )
        self.ws.write("apps/web/.spec/bitz.yaml", 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: web\n')
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        self.ws.write("apps/web/.spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        multi_payload = json.dumps(
            {
                "schemaVersion": "1.1",
                "operation": "index",
                "status": "passed",
                "scope": "all-workspaces",
                "workspaces": [{"id": "platform", "path": "."}, {"id": "web", "path": "apps/web"}],
                "documentCount": 2,
                "documents": [
                    {**self._detailed_entry("REQ-001", ".spec/requirements/REQ-001.md"), "workspaceId": "platform"},
                    {**self._detailed_entry("REQ-001", ".spec/requirements/REQ-001.md"), "workspaceId": "web"},
                ],
                "diagnostics": [],
            },
            ensure_ascii=False,
        ).encode("utf-8")
        fake_core = make_lint_index_core(self.ws.tmp, index_stdout=multi_payload)

        # allWorkspacesScope を変えると EXT-CORE-INDEX-FAILED になる
        def change_scope(documents: dict[str, dict[str, Any]]) -> None:
            documents["doc-config.schema.json"]["$defs"]["rules"]["const"]["allWorkspacesScope"] = "custom-all"

        code, out, _ = run_cli(["doc", "build", "--format", "json"], self.ws.root, fake_core, self.schemas_with(change_scope))
        self.assertEqual(code, 1)
        self.assertEqual([d["code"] for d in json.loads(out)["diagnostics"]], ["EXT-CORE-INDEX-FAILED"])

        # workspaceIdPattern を変えると EXT-CORE-INDEX-UNAVAILABLE になる
        def change_ws_pattern(documents: dict[str, dict[str, Any]]) -> None:
            documents["doc-config.schema.json"]["$defs"]["rules"]["const"]["workspaceIdPattern"] = "^ws-[0-9]+$"

        code2, out2, _ = run_cli(["doc", "build", "--format", "json"], self.ws.root, fake_core, self.schemas_with(change_ws_pattern))
        self.assertEqual(code2, 3)
        self.assertEqual([d["code"] for d in json.loads(out2)["diagnostics"]], ["EXT-CORE-INDEX-UNAVAILABLE"])
