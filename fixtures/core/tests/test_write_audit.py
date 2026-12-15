"""書込み試験の網羅性、入力の安全性、期待結果の破損を検出する。"""
from copy import deepcopy
from pathlib import Path
import unittest

from write.audit import expected_content, loads, validate, validate_case


class WriteAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "write" / "vectors.json"
        cls.vectors = loads(path.read_text(encoding="utf-8"))
        cls.cases = {case["fixtureId"]: case for case in cls.vectors}

    def case(self, number):
        return deepcopy(self.cases[f"WRITE-{number:03}"])

    def test_complete_matrix_and_unique_ids(self):
        self.assertEqual(validate(self.vectors), [])
        self.assertEqual(validate(self.vectors[::-1]), [])
        for index in range(len(self.vectors)):
            with self.subTest(index=index):
                self.assertTrue(validate(self.vectors[:index] + self.vectors[index + 1:]))
                self.assertTrue(validate(self.vectors + [self.vectors[index]]))

    def test_malformed_inputs_report_errors(self):
        for item in (None, 1, {}, [], {"fixtureId": []}, {"fixtureId": "WRITE-001"}):
            self.assertTrue(validate(item))
            self.assertTrue(validate([item]))
        for key in self.case(1):
            for invalid in (None, False, {}, [None], ""):
                with self.subTest(key=key, invalid=invalid):
                    case = self.case(4)
                    case[key] = invalid
                    self.assertTrue(validate_case(case))

    def test_invalid_json_values_and_duplicates(self):
        for text in ('[{"expect":{"fields":{}, "fields":{}}}]', '[NaN]', '[-Infinity]'):
            with self.assertRaises(ValueError):
                loads(text)

    def test_path_confinement(self):
        for path in ("../outside", "/tmp/file", ".git/HEAD", ".spec/../x", ".spec//bitz.yaml",
                     ".spec/./x", r".spec\..\x", "C:/file", "x\0y"):
            with self.subTest(path=path):
                case = self.case(10)
                case["setup"][path] = "x"
                self.assertTrue(validate_case(case))
                case = self.case(4)
                case["expect"]["writtenPaths"] = [path]
                self.assertTrue(validate_case(case))
                case = self.case(3)
                case["expect"]["preview"] = path
                self.assertTrue(validate_case(case))

    def test_reject_wrong_operation_and_sections(self):
        for key, value in (("sections", [True, 4]), ("sections", [1, 5]), ("sections", [3, 4]),
                           ("invocation", ["edit"]), ("invocation", ["init", "--dry-run"])):
            case = self.case(1)
            case[key] = value
            self.assertTrue(validate_case(case))

    def test_preview_content(self):
        for preview, full in ((3, 1), (8, 4), (14, 15)):
            self.assertEqual(expected_content(self.case(preview)), expected_content(self.case(full)))
        self.assertEqual(expected_content(self.case(11)), {"fields": {"changes": ["src/save.py", "tests/a.py"]}})

    def test_no_writes_on_failure_or_preview(self):
        for case in self.vectors:
            if not case["expect"]["writtenPaths"]:
                bad = deepcopy(case)
                bad["expect"]["writtenPaths"] = [".spec/bitz.yaml"]
                self.assertTrue(validate_case(bad))
        case = self.case(4)
        case["expect"]["exitCode"] = False
        self.assertTrue(validate_case(case))

    def test_incomplete_expectation(self):
        for case in self.vectors:
            for key in case["expect"]:
                bad = deepcopy(case)
                del bad["expect"][key]
                self.assertTrue(validate_case(bad))

    def test_inconsistent_document(self):
        for key, value in (("h1", "REQ-002 保存"), ("fields", {"id": "REQ-001"}),
                           ("sections", [["Intent", "未記入"]])):
            case = self.case(4)
            case["expect"][key] = value
            self.assertTrue(validate_case(case))
        case = self.case(10)
        case["expect"]["fields"]["changes"].sort()
        self.assertTrue(validate_case(case))

    def test_status_preconditions(self):
        for number, source in ((12, 13), (13, 12), (16, 15)):
            case = self.case(number)
            case["setup"] = self.case(source)["setup"]
            self.assertTrue(validate_case(case))
        case = self.case(15)
        case["expect"]["fields"]["status"] = "cancelled"
        self.assertTrue(validate_case(case))
