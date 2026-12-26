"""配布元の操作案内と担当スキルの接続を検査する。"""
from pathlib import Path
import re
import unittest


PLUGINS = Path(__file__).resolve().parents[2] / "plugins"


def skill(name):
    package = name.split("-")[0]
    return PLUGINS / f"bitz-{package}/skills" / name / "SKILL.md"


class ExtensionGuidanceTests(unittest.TestCase):
    def section(self, caller, filename, heading):
        source = skill(caller)
        links = re.findall(r"\]\(([^)#]+)#([^)]+)\)", source.read_text(encoding="utf-8"))
        targets = [source.parent / path for path, anchor in links
                   if Path(path).name == filename and anchor == heading.lower()]
        self.assertTrue(targets, (caller, filename, heading))
        content = targets[0].read_text(encoding="utf-8")
        self.assertIn(f"## {heading}\n", content)
        return content.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]

    def test_scope_and_warning_baselines(self):
        for caller in ("sdd-plan", "sdd-implement", "sdd-converge"):
            scope = self.section(caller, "extension-cli.md", "変更範囲の確認")
            for term in ("bitz-sdd scope --base", "inside[].tasks", "outsideWorkspace",
                         "EXT-BASE-UNAVAILABLE"):
                self.assertIn(term, scope)
            self.assertIn('`inside`（`"tasks": ["TASK-002"]`）', scope)
            self.assertIn("`TASK-001` を指定して再比較", scope)
        for caller in ("sdd-plan", "sdd-implement"):
            lint = self.section(caller, "extension-cli.md", "増えた警告の確認")
            self.assertIn("bitz-sdd lint --only-new-warnings --base", lint)
            self.assertIn("EXT-BASE-UNAVAILABLE", lint)

    def test_completion_preview_and_partial_results(self):
        section = self.section("sdd-converge", "completion.md", "TASKの完了処理")
        self.assertRegex(section, r"bitz-sdd task done [^\n]*--dry-run")
        for term in ("--no-doc-build", "writtenPaths", "not_run", "bitz check <TASK-ID>"):
            self.assertIn(term, section)

    def test_evidence_identity_and_review_ownership(self):
        track = self.section("sdd-track", "evidence-record.md", "品質証拠の再確認")
        review = skill("quality-review").read_text(encoding="utf-8")
        for term in ("revalidated", "subjectCommit", "source", "sha256",
                     "relations.addresses", "checkedPaths", "全面再レビュー"):
            self.assertIn(term, track)
            self.assertIn(term, review)
        self.assertNotIn("revalidate-evidence", skill("sdd-track").read_text(encoding="utf-8"))
        self.assertIn("quality_doc.py revalidate-evidence", review)
        self.assertRegex(review, r"同じIDでは[^\n]*revalidated[^\n]*置換の許可を別に確認する")

    def test_quality_helpers_are_packaged_and_linked_to_each_role(self):
        for role in ("plan", "review"):
            source = skill(f"quality-{role}")
            guide = source.read_text(encoding="utf-8")
            for example in (f"quality_doc.py init-{role}", "quality_doc.py add-core",
                            f"validate_quality.py {role}"):
                self.assertIn(example, guide)
                self.assertTrue((source.parent / "../../scripts" / example.split()[0]).is_file())
