"""ADR-101 の選択範囲と、通常の検査を省略してはならない境界。"""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bitz import verify
from bitz.cliargs import parse_argv


class VerifyAuxEngine(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q")
        config = 'schemaVersion: "1.0"\nearsAi: "1.0"\nworkspace:\n  id: '
        self.write(".spec/bitz.yaml", config + """platform
multiWorkspace:
  members:
    - id: web
      path: web
    - id: other
      path: other
verify:
  commands:
    unused: [/bin/true]
""")
        self.write("other/.spec/bitz.yaml", config + """other
verify:
  commands:
    elsewhere: [/bin/true]
""")
        self.write("web/.spec/bitz.yaml", config + """web
verify:
  commands:
    fast: [/bin/true]
    slow: [/bin/true, "{tests}"]
    spare: [/bin/true]
""")
        for index, name in enumerate(("fast", "slow"), 1):
            req, tech = f"REQ-{index:03}", f"TECH-{index:03}"
            self.write(f".spec/requirements/{req}.md", f"""---
id: {req}
title: 入力
status: approved
---
# {req} 入力

## Intent

意図。

## Acceptance Criteria

- [{req}:AC-01] [ACTOR:TargetSystem] [ALWAYS] [MUST] [CONSTRAINT] 秘密情報を出力しない。

## Verification

自動試験。
""")
            self.write(f"web/.spec/technical/{tech}.md", f"""---
id: {tech}
title: TECH
status: approved
relations:
  refines: [platform::{req}:AC-01]
tests:
  - path: {name}.py
    covers: [platform::{req}:AC-01]
    command: {name}
---
# {tech} TECH

## Context

本文。
""")
            self.write(f"web/{name}.py", "")
        self.git("add", "--", ".spec", "web", "other")
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base")

    def git(self, *args):
        subprocess.run(["git", *args], env=self.env, cwd=self.root, check=True, capture_output=True)

    def write(self, path, contents):
        dest = self.root / path
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_text(contents, encoding="utf-8")

    def invoke(self, *args):
        return verify.run(parse_argv(["verify", *args]), str(self.root), self.env)

    def limit(self, name):
        with (self.root / ".spec/bitz.yaml").open("a", encoding="utf-8") as config:
            config.write(f"limits:\n  {name}: 1\n")

    def test_shared_owner_execution_and_member_warning(self):
        data, code = self.invoke("--all-workspaces", "--command", "fast")
        self.assertEqual(code, 5, data)
        self.assertEqual([cmd["bindingId"] for cmd in data["commands"]], ["web::fast"])
        self.assertEqual([b["execution"] for b in data["bindings"]], ["passed", "not_started"])
        self.assertEqual([t["target"] for t in data["targetResults"] if "web::fast" in t["bindingRefs"]],
                         ["platform::REQ-001", "web::TECH-001"])
        self.assertEqual([d["resultStatus"] for d in data["diagnostics"]], ["passed_with_warnings"])

    def test_unknown_and_unassigned_names_stop_all_launches(self):
        with patch.object(verify.procrun, "run") as launch:
            data, code = self.invoke("REQ-001", "--command", "fast", "--command", "elsewhere",
                                     "--command", "unused", "--command", "spare")
            launch.assert_not_called()
        self.assertEqual(code, 2, data)
        self.assertEqual([b["id"] for b in data["bindings"]], ["web::fast"])
        # web は参照した所有者、other は選択範囲外。
        self.assertEqual(len(data["diagnostics"]), 3)
        for name, kind in (("unused", "UNASSIGNED"), ("spare", "UNASSIGNED"), ("elsewhere", "UNKNOWN")):
            self.assertTrue(any(name in d["summary"] and d["code"] == f"SPEC-VERIFY-{kind}-001"
                                for d in data["diagnostics"]), data)

    def test_excluded_argv_limit_blocks_status_but_independent_command_runs(self):
        self.limit("expandedArgvCount")
        data, code = self.invoke("--command", "fast")
        self.assertEqual(code, 2, data)
        self.assertEqual([c["bindingId"] for c in data["commands"]], ["web::fast"])
        self.assertEqual(data["diagnostics"][0]["source"]["key"], "verify.commands.slow.argv")

    def test_whole_plan_limit_precedes_name_selection(self):
        self.limit("verifyBindingCount")
        for scope in ([], ["--all-workspaces"]):
            with self.subTest(scope=scope), patch.object(verify.procrun, "run") as launch:
                data, code = self.invoke(*scope, "--command", "fast", "--command", "missing")
                launch.assert_not_called()
                self.assertEqual(code, 2, data)
                self.assertEqual(data["bindings"], [])
                self.assertEqual([d["code"] for d in data["diagnostics"]], ["SPEC-MULTI-LIMIT-001"])

    def test_discovery_error_preserves_auxiliary_contract(self):
        original = os.listdir

        def fail(path):
            if str(path) == str(self.root / ".spec/requirements"):
                raise PermissionError(path)
            return original(path)

        for scope in ([], ["--all-workspaces"]):
            with self.subTest(scope=scope), patch.object(os, "listdir", fail):
                data, code = self.invoke(*scope, "--dry-run", "--command", "missing")
                self.assertEqual(code, 3, data)
                self.assertEqual(data["operation"], "verify-plan")
                self.assertEqual(data["bindings"], [])
                self.assertEqual([d["code"] for d in data["diagnostics"]], ["SPEC-INPUT-READ-001"])

    def test_spawn_error_has_no_execution_but_records_attempt(self):
        with patch.object(verify.execfile, "resolve_executable", return_value="/bin/true"):
            config = self.root / "web/.spec/bitz.yaml"
            self.write("web/.spec/bitz.yaml", config.read_text().replace("/bin/true", "./does-not-exist"))
            data, code = self.invoke("--command", "fast")
        self.assertEqual(code, 3, data)
        self.assertEqual(data["commands"][0]["termination"], "spawn_error")
        self.assertEqual(data["bindings"][0]["execution"], "not_started")
