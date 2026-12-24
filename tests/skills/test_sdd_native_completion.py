"""単一turnと既知CLI0.160.1 envelopeの実失敗/欠測を拒否。モデル0。"""
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[2]
# 新しいcheckoutにも一時領域を用意する。
(ROOT/'.venv/test-temp').mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('sdd_native_completion_eval',ROOT/'evals/skills/sdd/evaluate.py')
evaluation=importlib.util.module_from_spec(spec);spec.loader.exec_module(evaluation)
spec=importlib.util.spec_from_file_location('native_evidence_unit',ROOT/'evals/skills/native_evidence.py')
native_evidence=importlib.util.module_from_spec(spec);spec.loader.exec_module(native_evidence)


class SddNativeCompletionTests(unittest.TestCase):
    def setUp(self):
        item=dict(id='item_0',type='mcp_tool_call',server='sdd_eval',tool='read_file',arguments={'path':'src/input.py'},result=None,error=None,status='in_progress')
        final=dict(item,status='completed',result={'content':[{'type':'text','text':'{}'}],'structured_content':None})
        self.events=[dict(type='thread.started',thread_id='synthetic-unit-only'),dict(type='turn.started'),dict(type='item.started',item=item),
            dict(type='item.completed',item=final),dict(type='item.completed',item=dict(id='item_1',type='agent_message',text='{}')),
            dict(type='turn.completed',usage=dict(input_tokens=100,cached_input_tokens=20,cache_write_input_tokens=0,output_tokens=10,reasoning_output_tokens=2))]

    def test_known_complete_original_envelope_preserves_usage(self):
        self.assertEqual(evaluation.native_completion(self.events),self.events[-1]['usage'])
        self.assertEqual(self.events[2]['item']['status'],'in_progress')

    def test_failed_unknown_and_post_terminal_events_rejected(self):
        for event in [dict(type='turn.failed',error={'message':'synthetic failure'}),dict(type='error',message='failure'),
                dict(type='unknown.future.event'),dict(type='item.completed',item={'id':'other','type':'unknown_action'})]:
            for position in [-1,len(self.events)]:
                events=copy.deepcopy(self.events);events.insert(position,event)
                with self.subTest(event=event,position=position),self.assertRaises(ValueError):evaluation.native_completion(events)

    def test_missing_duplicate_lifecycle_and_unfinished_or_reused_items_rejected(self):
        variants=[self.events[1:],self.events[:-1],self.events[:3]+self.events[4:],self.events[:2]+self.events[3:],
                  self.events[:2]+[self.events[1]]+self.events[2:],self.events[:-1]+[self.events[4],self.events[-1]]]
        for events in variants:
            with self.subTest(events=events),self.assertRaises(ValueError):evaluation.native_completion(events)

    def test_mcp_failure_changed_arguments_unknown_tool_and_fields_rejected(self):
        for key,value in [('error',{'message':'failed'}),('status','failed'),('server','other'),('tool','external_send'),('arguments',{'path':'outside.py'}),('unknown',True)]:
            events=copy.deepcopy(self.events);events[3]['item'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):evaluation.native_completion(events)

    def test_duplicate_and_nonfinite_json_raw_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory(dir=ROOT/'.venv/test-temp') as tmp:
            path=Path(tmp)/'trace.jsonl'
            for raw in ['{"type":"turn.started","type":"turn.completed"}', '{"type":"turn.completed","usage":NaN}', '{"overflow":1e999}', '{"nested":[{"overflow":-1e999}]}']:
                path.write_text(raw)
                with self.subTest(raw=raw),self.assertRaises(ValueError):evaluation.read_events(path)

    def test_nested_core_stdout_duplicate_status_and_overflow_rejected(self):
        for raw in ['{"status":"failed","status":"passed"}', '{"status":"passed","extra":1e999}', '{"status":"passed","nested":{"extra":NaN}}']:
            call={"tool":"run_bitz","accepted":True,"result":{"stdout":raw}}
            with self.subTest(raw=raw):
                self.assertIsNone(evaluation.core_results([call])[0][1])
        raw='{"schemaVersion":"1.0","operation":"check","status":"passed"}'
        call={"tool":"run_bitz","accepted":True,"result":{"stdout":raw}}
        self.assertEqual(evaluation.core_results([call])[0][1]["status"],"passed")

    def test_non_object_core_stdout_is_invalid_not_an_attribute_error(self):
        for raw in ["null", "[]", '["result"]', "true", "1", '"result"']:
            call={"tool":"run_bitz","accepted":True,"result":{"stdout":raw}}
            with self.subTest(raw=raw):
                self.assertIsNone(evaluation.core_results([call])[0][1])

    def test_original_reader_rejects_link_switch_at_open_and_parent_links(self):
        import os
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory(dir=ROOT / ".venv/test-temp") as tmp:
            root = Path(tmp)
            public = root / "public.json"
            original = root / "original.json"
            public.write_text('{"synthetic":true}')
            original.write_text('{"original":true}')
            opener = os.open
            changed = False
            def switched(path, flags, *args, **kwargs):
                nonlocal changed
                if path == "original.json" and kwargs.get("dir_fd") is not None and not changed:
                    original.unlink()
                    original.symlink_to(public)
                    changed = True
                return opener(path, flags, *args, **kwargs)
            with patch.object(os, "open", side_effect=switched):
                with self.assertRaises(OSError):
                    evaluation.load(original)
            self.assertTrue(changed)
            directory = root / "actual"
            directory.mkdir()
            (directory / "value.json").write_text('{}')
            (root / "parent-link").symlink_to(directory, target_is_directory=True)
            with self.assertRaises(OSError):
                evaluation.load(root / "parent-link/value.json")

    def test_deep_json_is_reported_as_invalid_input(self):
        for raw in ("[" * 10000 + "0" + "]" * 10000,
                    '{"nested":' * 10000 + "0" + "}" * 10000):
            with self.subTest(prefix=raw[:20]), self.assertRaisesRegex(ValueError, "nesting"):
                evaluation.parse_json(raw)
        self.assertEqual(evaluation.parse_json('[[[[0]]]]'), [[[[0]]]])

    def test_nesting_limit_does_not_depend_on_the_python_version(self):
        """入れ子の上限は道具が決める。`json.loads` の `RecursionError` に任せると、断る深さが Python の版で変わる（Issue 579）。"""
        for module in (evaluation, native_evidence):
            for left, right in (("[", "]"), ('{"nested":', "}")):
                with self.subTest(module=module.__name__, left=left):
                    module.parse_json(left * 500 + "0" + right * 500)
                    with self.assertRaisesRegex(ValueError, "nesting"):
                        module.parse_json(left * 501 + "0" + right * 501)

    def test_finite_metadata_numbers_remain_observable(self):
        value=evaluation.parse_json('{"_meta":{"fraction":1.25,"small":1e-9},"count":1000000000000000000000}')
        self.assertEqual(value["_meta"],{"fraction":1.25,"small":1e-9})
        self.assertEqual(value["count"],1000000000000000000000)

    def test_unknown_missing_bool_and_out_of_bounds_usage_rejected(self):
        for key,value in [('input_tokens',True),('input_tokens',0),('output_tokens',0),('output_tokens',None),('input_tokens',-1),('cached_input_tokens',101),('reasoning_output_tokens',11),('unknown',0)]:
            events=copy.deepcopy(self.events);events[-1]['usage'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):evaluation.native_completion(events)
        events=copy.deepcopy(self.events);del events[-1]['usage']['cache_write_input_tokens']
        with self.assertRaises(ValueError):evaluation.native_completion(events)
