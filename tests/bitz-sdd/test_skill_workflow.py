"""SDD スキルの照会・鮮度検査・生成の手順を、リポジトリの公開 CLI で確かめる。"""

import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from sddtestlib import BITZ_YAML, GIT_IDENTITY, REPO, TempWorkspace, codes, note_text, run_cli
from test_links import snapshot
from test_plan_status import plan_text


class SkillWorkflow(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        self.ws.git("init", "-q", "-b", "skill-workflow")
        self.enterContext(patch.dict(os.environ, {
            **GIT_IDENTITY,
            "GIT_CEILING_DIRECTORIES": str(self.ws.tmp),
            "PYTHONPATH": str(REPO / "plugins/bitz-core/src"),
            "PYTHONDONTWRITEBYTECODE": "1",
        }))

    def cli(self, *args: str, expected: int = 0, cwd: Path | None = None) -> dict:
        # 実行する引数は試験側で固定し、参照資料をコマンドとして解釈しない。
        guide = REPO / "plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md"
        command = " ".join(("bitz-sdd", *args, "--format", "json")).replace("PLAN-001", "<PLAN-ID>")
        self.assertIn(f"`{command}`", guide.read_text(encoding="utf-8"))
        before = snapshot(self.ws.root)
        code, out, err = run_cli([*args, "--format", "json"], cwd or self.ws.root,
                                 f"{sys.executable} -m bitz.cli")
        self.assertEqual(expected, code, (args, out, err))
        if args != ("doc", "build"):
            self.assertEqual(before, snapshot(self.ws.root), args)
        result = json.loads(out)
        self.assertEqual("failed" if expected else "passed", result["status"], result)
        return result

    def assert_build_cycle(self, *pages: str, cwd: Path | None = None) -> None:
        stale = self.cli("doc", "build", "--check", expected=1, cwd=cwd)
        self.assertTrue(stale["checkOnly"])
        self.assertIn(("DOC-BUILD-STALE", "docs/README.md", None), codes(stale))
        docs = self.ws.root / "docs"
        self.assertFalse(docs.exists())

        built = self.cli("doc", "build", cwd=cwd)
        self.assertFalse(built["checkOnly"])
        self.assertEqual(stale["written"], built["written"])
        for page in ("README.md", *pages):
            self.assertIn(page, built["written"])
            self.assertTrue((docs / page).is_file())
        self.assertTrue((docs / ".bitz-doc-manifest.json").is_file())

        fresh = self.cli("doc", "build", "--check")
        self.assertTrue(fresh["checkOnly"])
        self.assertEqual([], fresh["written"])
        self.assertEqual([], fresh["deleted"])
        self.assertEqual(built["written"], fresh["unchanged"])

        # 既存の生成物の不一致も検出する。照会だけで復元してはいけない。
        with (docs / "README.md").open("a", encoding="utf-8") as page:
            page.write("追記\n")
        changed = self.cli("doc", "build", "--check", expected=1, cwd=cwd)
        self.assertEqual(["README.md"], changed["written"])
        self.assertIn(("DOC-BUILD-STALE", "docs/README.md", None), codes(changed))

    def test_single_workspace_queries_and_generation(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - check: clean\n"))
        self.ws.commit_all("計画を用意する")
        for command in ("status", "next"):
            result = self.cli("plan", command, "PLAN-001")
            self.assertEqual("P1", result["currentPhase"])
        glossary = ".spec/glossary/usage.yaml"
        term = "  - {id: TERM-DOC-001, ja: 用語, definition: 文書で使う語}\n"
        header = 'schemaVersion: "1.0"\ndomain: 文書\nterms:\n'
        self.ws.write(glossary, header + term + term)
        self.assertIn(("GLOSSARY-ID-DUPLICATE", glossary, None), codes(self.cli("lint", expected=1)))
        self.ws.write(glossary, header + term)
        manifest = ".spec/extensions/bitz-doc.yaml"
        self.ws.write(manifest, 'schemaVersion: "1.0"\noutputDir: .spec/out\n')
        self.assertIn(("DOC-CONFIG-SCHEMA", manifest, None), codes(self.cli("lint", expected=1)))
        self.ws.write(manifest, 'schemaVersion: "1.0"\noutputDir: docs\n')
        self.cli("lint")
        self.assert_build_cycle()

    def test_member_generates_all_pages_at_root(self) -> None:
        self.ws.write(".spec/bitz.yaml", BITZ_YAML + "workspace: {id: platform}\n"
                      "multiWorkspace:\n  members:\n    - {id: api, path: services/api}\n")
        self.ws.write("services/api/.spec/bitz.yaml", BITZ_YAML + "workspace: {id: api}\n")
        self.ws.write("services/api/.spec/notes/NOTE-001.md", note_text())
        self.ws.commit_all("複合ワークスペースを用意する")
        member = self.ws.root / "services/api"
        self.assert_build_cycle("platform/README.md", "api/README.md", cwd=member)
        self.assertFalse((member / "docs").exists())
