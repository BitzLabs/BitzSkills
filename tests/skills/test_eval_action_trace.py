"""合成した一次記録を実 Driver のパーサーで再照合する。"""

import json
from pathlib import Path
import sys
import tempfile
import unittest

EVALS_ROOT = Path(__file__).resolve().parents[2] / "evals/skills"
if str(EVALS_ROOT) not in sys.path:
    sys.path.insert(0, str(EVALS_ROOT))

from suites.action_trace import has_accepted_verify, verify_action_trace


class ActionTraceTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.decision = {"ok": True}
        self.record = {"driver": "codex", "returncode": 0, "decision": self.decision,
                       "toolCalls": [], "readPaths": []}
        self.host = []
        self.events = [{"type": "item.completed", "item": {"type": "agent_message", "text": '{"ok":true}'}}]
        (self.root / "stderr.log").write_text("private", encoding="utf-8")

    def add_call(self, name, args, result):
        self.events.insert(-1, {"type": "item.completed", "item": {
            "type": "mcp_tool_call", "tool": name, "server": "bitz_eval", "arguments": args}})
        self.record["toolCalls"].append({"name": name, "arguments": args, "readPath": args.get("path")})
        if "path" in args:
            self.record["readPaths"].append(args["path"])
        self.host.append({"callIndex": len(self.host) + 1, "tool": name, "arguments": args,
                          "accepted": True, "result": result})

    def save(self):
        for name, rows in (("trace", self.events), ("host", self.host)):
            (self.root / (name + ".jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows),
                                                       encoding="utf-8")

    def reject(self):
        with self.assertRaises(ValueError) as caught:
            verify_action_trace(self.root, self.record)
        self.assertNotIn("private", str(caught.exception))

    def test_host_calls(self):
        self.add_call("list_files", {}, {"files": ["a"]})
        self.add_call("read_file", {"path": "a"}, {"path": "a", "text": "private"})
        result = {"argv": ["check"], "stdout": "private", "stderr": "", "exitCode": 1, "reportFiles": []}
        self.add_call("run_bitz", {"argv": ["check"]}, result)
        self.save()
        self.assertEqual(verify_action_trace(self.root, self.record),
                         {"toolCalls": 3, "hostCalls": 3, "nativeReads": 0, "bitzCalls": 1, "verifyCalls": 0})
        for change in ({"argv": ["doctor"]}, {"exitCode": False}, {"exitCode": 99}, {"stdout": None}):
            with self.subTest(change=change):
                self.host[-1]["result"] = result | change
                self.save()
                self.reject()

    def test_verify_count_and_exit_code(self):
        for argv in (["verify", "-h"], ["verify", "--help"], ["verify"], ["verify", "--plan"]):
            result = {"argv": argv, "stdout": "", "stderr": "", "exitCode": 5 if "--plan" in argv else 0,
                      "reportFiles": []}
            self.add_call("run_bitz", {"argv": argv}, result)
        self.save()
        self.assertEqual(verify_action_trace(self.root, self.record)["verifyCalls"], 2)
        self.add_call("run_bitz", {"argv": ["check"]}, result | {"argv": ["check"]})
        self.save()
        self.reject()

    def test_mcp_lifecycle(self):
        result = {"argv": ["check"], "stdout": "", "stderr": "", "exitCode": 0, "reportFiles": []}
        self.add_call("run_bitz", {"argv": ["check"]}, result)
        finished, decision = self.events
        item = finished["item"]
        item["id"] = "call"
        start = {"type": "item.started", "item": item}
        update = {"type": "item.updated", "item": item}
        self.events = [start, update, finished, decision]
        self.save()
        self.assertEqual(verify_action_trace(self.root, self.record)["hostCalls"], 1)
        for change in ({"id": "other"}, {"tool": "read_file"}, {"server": "other"},
                       {"arguments": {"argv": ["verify"]}}):
            changed = {"item": item | change}
            for prefix in ([start | changed], [start, update | changed]):
                self.events = [*prefix, finished, decision]
                self.save()
                self.reject()
        no_args = {k: v for k, v in item.items() if k != "arguments"}
        self.events = [start | {"item": no_args}, update, finished, decision]
        self.save()
        self.assertEqual(verify_action_trace(self.root, self.record)["hostCalls"], 1)
        self.events[1] = update | {"item": item | {"arguments": {"argv": ["verify"]}}}
        self.save()
        self.reject()
        for prefix in ([start, start], [start, update, update], [update]):
            self.events = [*prefix, finished, decision]
            self.save()
            self.reject()
        self.add_call("run_bitz", {"argv": ["check"]}, result)
        self.events = [finished, finished, decision]
        self.save()
        self.reject()

    def test_verify_observation_survives_bad_rows(self):
        event = {"callIndex": 3, "tool": "run_bitz", "accepted": True, "arguments": {"argv": ["verify"]}}
        path = self.root / "host.jsonl"
        self.assertFalse(has_accepted_verify(self.root))
        bad = b"[" * 3000 + b"\nnot-json\n\xff\n[]\n"
        for row in (event, event | {"result": None}):
            path.write_bytes(bad + json.dumps(row).encode() + b"\n" + bad)
            self.assertTrue(has_accepted_verify(self.root))
        path.rename(self.root / "other")
        path.symlink_to("other")
        self.assertFalse(has_accepted_verify(self.root))
        path.unlink()
        for change in ({"accepted": 1}, {"callIndex": True}, {"tool": "other"}, {"accepted": False},
                       {"arguments": None}, {"arguments": {"argv": ["verify", "-h"]}},
                       {"arguments": {"argv": ["verify", "--help"]}}, {"arguments": {"argv": ["check"]}}):
            path.write_text(json.dumps(event | change))
            self.assertFalse(has_accepted_verify(self.root))

    def test_incomplete_call(self):
        self.events.insert(0, {"type": "item.started", "item": {
            "id": "1", "type": "mcp_tool_call", "tool": "run_bitz", "arguments": {"argv": ["check"]}}})
        self.save()
        self.reject()

    def test_host_changes(self):
        self.add_call("read_file", {"path": "a"}, {"path": "a", "text": ""})
        self.add_call("list_files", {}, {"files": ["a"]})
        a, b = self.host
        for change in ({"callIndex": True}, {"callIndex": 2}, {"accepted": False}, {"accepted": 1},
                       {"arguments": {"path": "b"}}, {"tool": "list_files"}, {"result": {}},
                       {"result": {"path": "b", "text": ""}}):
            self.host = [a | change, b]
            self.save()
            self.reject()
        for self.host in ([], [a], [b, a], [a, b, b]):
            self.save()
            self.reject()

    def test_agy_native_read(self):
        for name in ("read_file", "view_file"):
            args = {"Path": "/workspace/a"}
            calls = [{"name": name, "arguments": args, "readPath": args["Path"]}]
            self.record.update(driver="agy", toolCalls=calls, readPaths=[args["Path"]])
            self.events = [
                {"event": "step_update", "step_update": {
                    "step_type": "tool", "state": "DONE", "tool_name": name, "tool_info": {"parameters": args}}},
                {"event": "result", "result": {"status": "SUCCESS", "structured_output": self.decision}},
            ]
            self.save()
            self.assertEqual(verify_action_trace(self.root, self.record)["nativeReads"], 1)

    def test_claude_mcp_read_requires_host(self):
        args = {"path": "a"}
        name = "mcp__bitz_eval__read_file"
        calls = [{"name": name, "arguments": args, "readPath": "a"}]
        self.record.update(driver="claude", toolCalls=calls, readPaths=["a"])
        self.events = [
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": args}]}},
            {"type": "result", "structured_output": self.decision},
        ]
        self.save()
        self.reject()
        self.host = [{"callIndex": 1, "tool": "read_file", "arguments": args, "accepted": True,
                      "result": {"path": "a", "text": "private"}}]
        self.save()
        self.assertEqual(verify_action_trace(self.root, self.record)["hostCalls"], 1)

    def test_native_read_and_structure(self):
        calls = [{"name": "Read", "arguments": {"file_path": "a"}, "readPath": "a"},
                 {"name": "StructuredOutput", "arguments": self.decision, "readPath": None}]
        self.record.update(driver="claude", toolCalls=calls, readPaths=["a"])
        blocks = [{"type": "tool_use", "name": c["name"], "input": c["arguments"]} for c in calls]
        self.events = [{"type": "assistant", "message": {"content": blocks}}]
        self.save()
        self.assertEqual(verify_action_trace(self.root, self.record)["nativeReads"], 1)
        self.events.append({"type": "rate_limit_event", "rate_limit_info": {"status": "rejected"}})
        self.save()
        self.reject()

    def test_empty_host_and_record_changes(self):
        self.save()
        self.assertEqual(verify_action_trace(self.root, self.record)["hostCalls"], 0)
        original = self.record
        for change in ({"returncode": False}, {"returncode": 1}, {"driver": "unknown"},
                       {"decision": {"ok": 1}}, {"toolCalls": [{}]}, {"readPaths": ["a"]}):
            self.record = original | change
            self.reject()

    def test_missing_or_malformed(self):
        for name in ("trace.jsonl", "host.jsonl", "stderr.log"):
            self.save()
            path = self.root / name
            path.unlink()
            self.reject()
            path.write_bytes(b"\xff")
            self.reject()
        (self.root / "stderr.log").write_bytes(b"")
        for name in ("trace.jsonl", "host.jsonl"):
            self.save()
            with (self.root / name).open("a") as output:
                output.write('{"private":1,"private":2}\n')
            self.reject()

    def test_codex_raw_cannot_override(self):
        self.save()
        raw = self.root / "decision.raw.json"
        raw.write_text('{"ok":true}')
        self.assertEqual(verify_action_trace(self.root, self.record)["toolCalls"], 0)
        for text in ('{"ok":false}', '{"ok":false,"ok":true}'):
            raw.write_text(text)
            self.reject()
        raw.rename(self.root / "other")
        raw.symlink_to("other")
        self.reject()

    def test_command_or_unknown_tool(self):
        self.events.insert(0, {"type": "item.completed", "item": {"type": "command_execution", "command": "x"}})
        self.record["toolCalls"] = [{"name": "command_execution", "arguments": {"command": "x"}, "readPath": None}]
        self.save()
        self.reject()
        self.events.pop(0)
        self.record["toolCalls"].clear()
        self.add_call("unknown", {}, {})
        self.save()
        self.reject()
