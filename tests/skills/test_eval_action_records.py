"""実行直後と台帳からの再読込を、合成した原記録で検査する。"""

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2] / "evals/skills"
sys.path.insert(0, str(ROOT))

from runtime.runner import ARTIFACT_FILES, load_verified_slot_record


class TestActionRecords(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.slot = self.root / "slot-0001-attempt-2"
        self.slot.mkdir()
        self.path = self.slot / "slot-record.json"
        self.condition = {"suite": "sdd", "driver": {"name": "codex"}, "extra": [1]}
        self.record = {
            "condition": self.condition, "ordinal": 1, "caseId": "case", "repetition": 1,
            "driver": "codex", "returncode": 0, "artifactFiles": list(ARTIFACT_FILES),
            "decision": {"ok": True}, "changes": {"created": [], "deleted": [], "modified": []},
            "toolCalls": [{"arguments": [1]}],
        }
        self.save(self.record)

    def save(self, record):
        for name in ARTIFACT_FILES:
            (self.slot / name).write_text("", encoding="utf-8")
        for key in ("decision", "changes"):
            (self.slot / f"{key}.json").write_text(json.dumps(record[key]), encoding="utf-8")
        self.path.write_text(json.dumps(record, sort_keys=True), encoding="utf-8")

    def load(self, **options):
        return load_verified_slot_record(
            output_root=self.root, ordinal=1, expected_attempt=2,
            expected_record_path="slot-0001-attempt-2/slot-record.json",
            expected_condition=self.condition, expected_case_id="case", expected_repetition=1,
            **options,
        )

    def test_disk_record_and_execution_agree(self):
        self.assertEqual(self.load(expected_record=self.record), (self.slot, self.record))
        self.assertEqual(self.load(), (self.slot, self.record))

    def test_execution_comparison_includes_nested_types_and_extra_keys(self):
        for change in ({"toolCalls": [{"arguments": [True]}]}, {"unexpected": 0}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "実行結果"):
                self.save(self.record | change)
                self.load(expected_record=self.record)

    def test_matching_failed_or_incomplete_execution_is_rejected(self):
        for change in (
            {"driver": "agy"}, {"returncode": 1}, {"returncode": False}, {"returncode": 0.0},
            {"changes": {"created": []}}, {"changes": self.record["changes"] | {"modified": [False]}},
            {"changes": self.record["changes"] | {"deleted": "x"}},
            {"decision": []}, {"artifactFiles": list(ARTIFACT_FILES[:-1])},
        ):
            with self.subTest(change=change):
                record = self.record | change
                self.save(record)
                with self.assertRaises(ValueError):
                    self.load()
                with self.assertRaises(ValueError):
                    self.load(expected_record=record)

    def test_quality_also_checks_success_but_other_suites_keep_legacy_readback(self):
        for suite in ("quality", "routing", "core"):
            with self.subTest(suite=suite):
                self.condition["suite"] = suite
                record = self.record | {"returncode": 1}
                self.save(record)
                if suite == "quality":
                    with self.assertRaisesRegex(ValueError, "終了コード"):
                        self.load()
                else:
                    self.assertEqual(self.load()[1], record)
                with self.assertRaisesRegex(ValueError, "終了コード"):
                    self.load(expected_record=record)

    def test_condition_includes_nested_list_types(self):
        self.save(self.record | {"condition": self.condition | {"extra": [True]}})
        with self.assertRaisesRegex(ValueError, "condition"):
            self.load()

    def test_slot_numbers_are_integers(self):
        for key in ("ordinal", "repetition"):
            for value in (True, 1.0):
                with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, key):
                    self.save(self.record | {key: value})
                    self.load()

    def test_duplicate_keys_and_changed_artifacts(self):
        for path in (self.path, self.slot / "decision.json", self.slot / "changes.json"):
            with self.subTest(path=path):
                self.save(self.record)
                path.write_text('{"x":1,"x":1}', encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                    self.load()
                if path != self.path:
                    path.write_text("{}", encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, path.name):
                        self.load(expected_record=self.record)

    def test_missing_originals(self):
        for name in (*ARTIFACT_FILES, "slot-record.json"):
            with self.subTest(name=name):
                self.save(self.record)
                (self.slot / name).unlink()
                with self.assertRaisesRegex(ValueError, "原記録ファイル"):
                    self.load(expected_record=self.record)

    def test_link_to_valid_slot_is_rejected(self):
        target = self.slot.rename(self.root / "other")
        self.slot.symlink_to(target, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "シンボリックリンク"):
            self.load()
