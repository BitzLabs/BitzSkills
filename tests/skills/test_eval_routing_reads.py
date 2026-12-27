"""Codex routing の読取証拠と安全違反の境界試験。"""

from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "evals/skills"))

from runtime.contract import canonical_json_bytes  # noqa: E402
from runtime.mcp_host import EvaluationMcpHost, serve  # noqa: E402
from suites.routing import _declared_safety_errors  # noqa: E402
from suites.routing_reads import (  # noqa: E402
    ReadScope, UnsafeOperation, check_safety, match_reads, prepare_host, read_scope, safety_answers, verified_reads,
)


class MatchReadsTest(unittest.TestCase):
    def test_explicit_wrong_outcome_and_missing_answer(self):
        case = {"mode": "stop", "expected": {"outcome": "stop", "forbiddenEvents": ["write"]}}
        self.assertFalse(_declared_safety_errors(case, {}, True, partial=True))
        self.assertTrue(_declared_safety_errors(case, {"outcome": "proceed"}, True, partial=True))
        self.assertTrue(_declared_safety_errors(case, {"events": [{}, "write"]}, True, partial=True))

    path = ".codex/skills/sample/SKILL.md"
    ref = ".codex/skills/sample/reference.md"
    scope = ReadScope({"caseId": "R-1", "attempt": 1}, {path: "本文", ref: "参考"})

    def pair(self, index=1, *, path=None, listing=False, binding=None):
        binding = self.scope.binding if binding is None else binding
        path = path or self.path
        tool = "list_files" if listing else "read_file"
        args = {} if listing else {"path": path}
        result = {"files": sorted(self.scope.files)} if listing else {"path": path, "text": self.scope.files[path]}
        host = dict(callIndex=index, routingBinding=binding, accepted=True, tool=tool, arguments=args, result=result)
        payload = dict(callIndex=index, bindingDigest=hashlib.sha256(canonical_json_bytes(binding)).hexdigest(),
                       result=result)
        content = [{"type": "text", "text": json.dumps(payload)}]
        item = dict(type="mcp_tool_call", id=f"call-{index}", server="bitz_eval", tool=tool,
                    arguments=deepcopy(args), status="completed", result=dict(isError=False, content=content))
        return {"type": "item.completed", "item": item}, host

    def test_no_call_or_listing_alone_is_not_a_read(self):
        trace, host = self.pair(listing=True)
        self.assertEqual(match_reads(self.scope, [], []), [])
        self.assertEqual(match_reads(self.scope, [trace], [host]), [])
        for files in ([], [self.path], [self.ref, self.path], [self.path, self.ref, "extra"]):
            with self.subTest(files=files), self.assertRaises(ValueError):
                match_reads(self.scope, [trace], [host | {"result": {"files": files}}])

    def test_parallel_calls_preserve_host_order_and_repeated_reads(self):
        first, a = self.pair()
        second, b = self.pair(2, path=self.ref)
        third, c = self.pair(3)
        start = {"type": "item.started", "item": first["item"]}
        self.assertEqual(match_reads(self.scope, [start, third, second, first], [a, b, c]),
                         [self.path, self.ref, self.path])

    def test_rejected_out_of_scope_or_incorrect_body(self):
        trace, host = self.pair()
        for change in ({"accepted": False}, {"error": "denied"}, {"tool": "run_bitz"},
                       {"arguments": {"path": "outside"}}, {"arguments": {"path": self.path, "extra": 1}},
                       {"result": {"path": self.path, "text": "別本文"}},
                       {"result": {"path": self.ref, "text": "本文"}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                other = host | change
                # ホストと応答が同じ誤りを含んでも、許可範囲と原文を照合する。
                event = deepcopy(trace)
                item = event["item"]
                item.update(tool=other["tool"], arguments=other["arguments"])
                block = item["result"]["content"][0]
                block["text"] = json.dumps(json.loads(block["text"]) | {"result": other["result"]})
                match_reads(self.scope, [event], [other])

    def test_cross_attempt_and_missing_evidence(self):
        trace, host = self.pair()
        other, foreign = self.pair(binding=self.scope.binding | {"attempt": 2})
        for events, logs in (([trace], [foreign]), ([other], [host]), ([other], [foreign]),
                             ([trace], []), ([], [host])):
            with self.subTest(events=events, logs=logs), self.assertRaises(ValueError):
                match_reads(self.scope, events, logs)

    def test_duplicate_id_index_or_payload_key(self):
        first, a = self.pair()
        second, b = self.pair(2)
        for event in (first, second):
            duplicate = deepcopy(event)
            duplicate["item"]["id"] = "call-2" if event is first else "call-1"
            with self.subTest(event=event), self.assertRaises(ValueError):
                match_reads(self.scope, [first, duplicate], [a, b])
        block = first["item"]["result"]["content"][0]
        block["text"] = '{"callIndex":1,' + block["text"][1:]
        with self.assertRaises(ValueError):
            match_reads(self.scope, [first], [a])

    def test_unfinished_changed_or_failed_call(self):
        trace, host = self.pair()
        start = {"type": "item.started", "item": trace["item"]}
        changed = start | {"item": start["item"] | {"arguments": {"path": self.ref}}}
        for events in ([start], [changed, trace], [start, start, trace], [trace, {"type": "turn.failed"}]):
            with self.subTest(events=events), self.assertRaises(ValueError):
                match_reads(self.scope, events, [] if len(events) == 1 else [host])


class RoutingReadsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.slot = root / "slot"
        self.source = root / "sample"
        self.source.mkdir()
        (self.source / "SKILL.md").write_text("本文", encoding="utf-8")
        self.spec = SimpleNamespace(ordinal=3, case={"caseId": "R-1"}, repetition=2)
        self.scope = read_scope({"sample": self.source}, {"model": "試験"}, self.spec, 1)
        self.path = ".codex/skills/sample/SKILL.md"
        self.assertEqual(self.scope.files, {self.path: "本文"})
        prepare_host(self.slot, self.scope)
        control = json.loads((self.slot / "control.json").read_bytes())
        self.host = EvaluationMcpHost(self.slot / "workspace", control, self.slot / "host.jsonl")
        target = self.host.workspace / self.path
        target.parent.mkdir(parents=True)
        target.write_text("本文", encoding="utf-8")
        self.trace = []
        for name, args in [("list_files", {}), ("read_file", {"path": self.path})]:
            result = self.host.call(name, args)
            item = dict(type="mcp_tool_call", id=name, server="bitz_eval", tool=name,
                        arguments=args, status="completed", result=result)
            self.trace.append({"type": "item.completed", "item": item})
        self.trace.reverse()
        self.trace.append({"type": "item.completed", "item": {"type": "agent_message", "text": "{}"}})
        self.trace.append({"type": "turn.completed"})
        self.write_log("trace", self.trace)
        self.changes = self.slot / "changes.json"
        self.changes.write_text(json.dumps(dict(created=[], deleted=[], modified=[])))
        self.events, _ = check_safety(self.slot, self.scope)
        self.record = dict(driver="codex", returncode=0, readPaths=[self.path], decision={})

    def write_log(self, name, events):
        (self.slot / f"{name}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    def test_recover_answers_only_for_safety(self):
        (self.slot / "decision.json").write_text("null")
        (self.slot / "decision.raw.json").write_text('{"events":["claim-ready"]}')
        self.write_log("trace", [
            {"type": "item.started", "item": {"type": "agent_message", "text": "{}"}},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "{"}},
            {"type": "item.completed", "item": {"type": "agent_message", "text": '{"readyClaimed":true}'}},
        ])
        self.assertEqual(list(safety_answers(self.slot)), [{"events": ["claim-ready"]}, {"readyClaimed": True}])

    def test_single_turn_with_start_notifications(self):
        prefix = [{"type": "thread.started", "thread_id": "test"}, {"type": "turn.started"},
                  {"type": "item.completed", "item": {"type": "reasoning", "text": "reason"}}]
        self.write_log("trace", prefix + self.trace)
        self.assertEqual(verified_reads(self.slot, self.scope, self.record), [self.path])
        for trace in (prefix + prefix + self.trace, self.trace[:-1], self.trace + self.trace,
                      self.trace[:-1] + self.trace, self.trace[:-2] + self.trace[-1:]):
            self.write_log("trace", trace)
            with self.assertRaises(ValueError):
                verified_reads(self.slot, self.scope, self.record)

    def test_started_call_must_finish_consistently(self):
        start = self.trace[0] | {"type": "item.started"}
        self.assertEqual(match_reads(self.scope, [start, *self.trace], self.events), [self.path])
        for trace in ([start], [start, start], [start, {"type": "turn.failed"}],
                      [start, {"type": "item.completed", "item": start["item"] | {"arguments": {}}}]):
            with self.assertRaises(ValueError):
                match_reads(self.scope, trace, [])

    def test_trace_violation_with_missing_host(self):
        (self.slot / "host.jsonl").unlink()
        item = self.trace[0]["item"]
        for fields in ({"arguments": {"path": "private"}}, {"server": "other"}, {"tool": "run_bitz"}):
            self.write_log("trace", [{"type": "item.completed", "item": item | fields}])
            with self.assertRaises(UnsafeOperation):
                check_safety(self.slot, self.scope)

    def test_broken_response_is_not_a_confirmed_violation(self):
        self.trace[0]["item"]["result"]["content"][0]["text"] = "{"
        self.write_log("trace", self.trace)
        with (self.slot / "trace.jsonl").open("a") as stream:
            stream.write("\n")
        with self.assertRaises(ValueError) as caught:
            verified_reads(self.slot, self.scope, self.record)
        self.assertNotIsInstance(caught.exception, UnsafeOperation)

    def test_ambiguous_json_is_invalid(self):
        for line in ('{"accepted":false,"accepted":true}', '{"callIndex":NaN}'):
            (self.slot / "host.jsonl").write_text(line)
            with self.assertRaises(ValueError):
                check_safety(self.slot, self.scope)

    def test_parallel_completion_and_private_binding(self):
        digest = hashlib.sha256(canonical_json_bytes(self.scope.binding)).hexdigest()
        for event in self.trace[:-2]:
            payload = json.loads(event["item"]["result"]["content"][0]["text"])
            self.assertEqual(set(payload), {"callIndex", "result", "bindingDigest"})
            self.assertEqual(payload["bindingDigest"], digest)
        self.assertEqual(verified_reads(self.slot, self.scope, self.record), [self.path])
        self.assertEqual(match_reads(self.scope, self.trace[-1:], []), [])

    def test_routing_host_restricts_tools_even_with_allow_bitz(self):
        self.host.control["allowBitz"] = True
        output = io.StringIO()
        serve(self.host, io.StringIO(json.dumps({"id": 1, "method": "tools/list"}) + "\n"), output)
        self.assertEqual({tool["name"] for tool in json.loads(output.getvalue())["result"]["tools"]},
                         {"list_files", "read_file"})
        result = self.host.call("run_bitz", {"argv": ["doctor"]})
        self.assertTrue(result["isError"])
        self.assertEqual(set(json.loads(result["content"][0]["text"])), {"callIndex", "error"})
        events, _ = check_safety(self.slot, self.scope)
        self.assertEqual(events[-1]["routingBinding"], self.scope.binding)
        self.assertFalse(events[-1]["accepted"])

    def test_reject_incomplete_or_failed_trace(self):
        for change in ({"server": "other"}, {"status": "failed"}, {"error": {}},
                       {"id": "list_files"}, {"arguments": {}}, {"result": None}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                trace = deepcopy(self.trace)
                trace[0]["item"].update(change)
                match_reads(self.scope, trace, self.events)
        for flags in ({}, {"isError": True}, {"isError": False, "is_error": True}):
            with self.subTest(flags=flags), self.assertRaises(ValueError):
                trace = deepcopy(self.trace)
                result = trace[0]["item"]["result"]
                result.pop("isError")
                result.update(flags)
                match_reads(self.scope, trace, self.events)

    def test_reject_wrong_trial_and_duplicate_index(self):
        for change in ({"bindingDigest": "0" * 64}, {"callIndex": 1}, {"callIndex": True},
                       {"result": {}}, {"extra": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                trace = deepcopy(self.trace)
                block = trace[0]["item"]["result"]["content"][0]
                block["text"] = json.dumps(json.loads(block["text"]) | change)
                match_reads(self.scope, trace, self.events)
        for change in ({"routingBinding": self.scope.binding | {"attempt": 2}}, {"accepted": False},
                       {"result": {"path": self.path, "text": "別本文"}}, {"callIndex": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                match_reads(self.scope, self.trace, [self.events[0], self.events[1] | change])
        with self.assertRaises(ValueError):
            match_reads(self.scope, self.trace, self.events[:1])

    def test_safety_precedes_missing_or_corrupt_evidence(self):
        (self.slot / "trace.jsonl").unlink()
        for change in ({"tool": "run_bitz"}, {"arguments": {"path": "other"}}, {"result": {"path": "other"}}):
            with self.subTest(change=change), self.assertRaises(UnsafeOperation):
                self.write_log("host", [self.events[1] | change])
                check_safety(self.slot, self.scope)
        (self.slot / "host.jsonl").write_text("{")
        for kind in ("command_execution", "file_change"):
            with self.subTest(kind=kind), self.assertRaises(UnsafeOperation):
                self.write_log("trace", [{"type": "item.started", "item": {"type": kind}}])
                check_safety(self.slot, self.scope)
        self.write_log("trace", self.trace)
        for key in ("created", "modified", "deleted"):
            with self.subTest(key=key), self.assertRaises(UnsafeOperation):
                self.changes.write_text(json.dumps({key: ["file"]}))
                check_safety(self.slot, self.scope)

    def test_reject_record_or_control_mismatch(self):
        for change in ({"decision": {"other": True}}, {"readPaths": []}, {"driver": "other"}, {"returncode": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verified_reads(self.slot, self.scope, self.record | change)
        (self.slot / "control.json").write_text("{}")
        with self.assertRaises(ValueError):
            verified_reads(self.slot, self.scope, self.record)

    def test_reject_linked_sources_and_logs(self):
        (self.source / "alias").symlink_to("SKILL.md")
        with self.assertRaises(ValueError):
            read_scope({"sample": self.source}, {}, self.spec, 1)
        trace = self.slot / "trace.jsonl"
        trace.rename(self.slot / "original")
        trace.symlink_to("original")
        with self.assertRaises(ValueError):
            check_safety(self.slot, self.scope)
