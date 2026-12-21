"""実際の Core の観測を SDD の品質スキーマと正式な検証記録の読取りに通す。"""

import hashlib
import json
import os
import subprocess
import sys
import unittest

from bitz_sdd.records import RecordReader
from bitz_sdd.schemas import Schemas
from sddtestlib import GIT_IDENTITY, REPO, TempWorkspace
from test_plan_status import record_path


class QualityObservations(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        self.ws.git("init", "-q", "-b", "quality-observations")
        self.schemas = Schemas.load()

    def observe(self, *args: str, expected: int = 0, commit: str | None = None) -> dict:
        argv = [sys.executable, "-m", "bitz.cli", *args, "--format", "json"]
        run = subprocess.run(
            argv, cwd=self.ws.root, capture_output=True, timeout=20,
            env={**os.environ, **GIT_IDENTITY, "PYTHONPATH": str(REPO / "plugins/bitz-core/src"),
                 "GIT_CEILING_DIRECTORIES": str(self.ws.tmp), "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(expected, run.returncode, (args, run.stdout, run.stderr))
        raw = json.loads(run.stdout)
        value = {
            "operation": raw["operation"], "status": raw["status"], "exitCode": run.returncode,
            "source": "stdout", "sha256": hashlib.sha256(run.stdout).hexdigest(), "subjectCommit": commit,
            "role": "supplemental" if expected == 5 else "current_gate", "roleReason": "公開 CLI の観測",
            "argv": argv, "cwd": ".", "rawResult": raw, "stderr": run.stderr.decode(),
        }
        self.schemas.observation_validator.validate(value)
        return value

    def test_write_and_index(self) -> None:
        (self.ws.root / ".spec/bitz.yaml").unlink()
        (self.ws.root / ".spec").rmdir()
        for args in (
            ("init", "--language", "ja"),
            ("new", "task", "--title", "sample"),
            ("edit", "TASK-001", "--add-changes", "tests/save.py", "--dry-run"),
            ("status", "TASK-001", "done", "--dry-run"),
            ("index",),
        ):
            with self.subTest(args=args):
                value = self.observe(*args)
                self.assertEqual(args[0], value["operation"])
                self.assertFalse(self.schemas.observation_validator.is_valid({**value, "exitCode": 5}))

    def test_auxiliary_observations_do_not_pass_as_verify(self) -> None:
        # 起動した場合だけ印を残す。事前表示の段階では印があってはいけない。
        argv = [sys.executable, "mark.py", "{tests}"]
        self.ws.write(".spec/bitz.yaml", json.dumps({
            "schemaVersion": "1.0", "language": "ja", "earsAi": "1.0",
            "verify": {"timeoutSeconds": 17, "commands": {"unit": {"argv": argv, "cwd": "."}}},
        }))
        self.ws.write("mark.py", "from pathlib import Path\nPath('started').touch()\n")
        self.ws.write("tests/check.py", "")
        self.ws.write(".spec/requirements/REQ-001.md", """---
id: REQ-001
title: 記録
status: approved
tests: [{path: tests/check.py, covers: ["REQ-001:AC-01"], command: unit}]
---

# REQ-001 記録

## Intent

起動を観測する。

## Acceptance Criteria

- [REQ-001:AC-01] [ACTOR:Test] [ALWAYS] [MUST] [CONSTRAINT] 起動を記録する。

## Verification

起動の印を確認する。
""")
        self.ws.write(".spec/tasks/TASK-001.md", """---
id: TASK-001
title: 観測
status: open
relations: {addresses: ["REQ-001:AC-01"]}
changes: [tests/check.py]
---

# TASK-001 観測

## Objective

試験を確認する。

## Completion Criteria

起動を記録した。
""")
        self.ws.commit_all("検証対象を用意する")
        commit = self.ws.git("rev-parse", "HEAD").strip()
        marker = self.ws.root / "started"
        plan = self.observe("verify", "TASK-001", "--dry-run", expected=5, commit=commit)
        self.assertFalse(marker.exists())
        self.assertEqual(("verify-plan", "planned"), (plan["operation"], plan["status"]))
        self.assertEqual([], plan["rawResult"]["commands"])
        binding, = plan["rawResult"]["bindings"]
        self.assertEqual("not_started", binding["execution"])
        self.assertEqual([sys.executable, "mark.py", "tests/check.py"], binding["argv"])
        self.assertEqual(".", binding["cwd"])
        self.assertEqual(17, binding["timeoutSeconds"])

        selected = self.observe("verify", "TASK-001", "--command", "unit", expected=5, commit=commit)
        self.assertTrue(marker.exists())
        self.assertEqual(("verify-selected", "selected_passed"), (selected["operation"], selected["status"]))
        for value, other in ((plan, selected), (selected, plan)):
            with self.subTest(operation=value["operation"]):
                for changes in (
                    {"exitCode": 0, "role": "current_gate"},
                    {"operation": "verify"},
                    {"status": other["status"]},
                    {"rawResult": other["rawResult"]},
                    {"rawResult": None},
                ):
                    self.assertFalse(self.schemas.observation_validator.is_valid({**value, **changes}), changes)
                self.ws.write(record_path(commit), json.dumps(value))
                found = RecordReader(self.ws.root, self.schemas).verify_records("TASK-001")
                self.assertEqual([], found.records)
                self.assertEqual(1, len(found.problems))

        (self.ws.root / record_path(commit)).unlink()
        marker.unlink()
        self.ws.write(record_path(commit), json.dumps(self.observe("verify", "TASK-001", commit=commit)))
        found = RecordReader(self.ws.root, self.schemas).verify_records("TASK-001")
        self.assertEqual([], found.problems)
        record, = found.records
        self.assertTrue(record.accepted)
        self.assertTrue(record.passed)
