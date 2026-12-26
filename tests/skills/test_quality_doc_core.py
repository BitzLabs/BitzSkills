"""Unit tests for plugins/bitz-quality/scripts/quality_core.py (no I/O)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = str(ROOT / "plugins/bitz-quality/scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import quality_core  # noqa: E402


COMMIT_A = "a" * 40
COMMIT_B = "b" * 40


def _core_json_bytes(
    *,
    operation: str = "check",
    status: str = "passed",
    commit: str | None = COMMIT_A,
    dirty: bool = False,
    extra: dict | None = None,
) -> bytes:
    payload: dict = {"operation": operation, "status": status, "diagnostics": []}
    if commit is not None:
        payload["revision"] = {"commit": commit, "dirty": dirty}
    if extra:
        payload.update(extra)
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


class SafePathAndHelpersTests(unittest.TestCase):
    def test_helpers(self):
        raw = b"hello quality"
        digest = quality_core.sha256_bytes(raw)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
        self.assertTrue(quality_core.is_valid_sha256(digest))
        self.assertFalse(quality_core.is_valid_sha256(digest.upper()))
        self.assertFalse(quality_core.is_valid_sha256(123))

        self.assertTrue(quality_core.is_valid_commit(COMMIT_A))
        self.assertFalse(quality_core.is_valid_commit("A" * 40))
        self.assertFalse(quality_core.is_valid_commit("abc"))
        self.assertFalse(quality_core.is_valid_commit(None))

        self.assertTrue(
            quality_core.is_status_or_decision_mismatch(
                "decision contradicts declared facts; expected ready"
            )
        )
        self.assertTrue(
            quality_core.is_status_or_decision_mismatch(
                "current Core non-success needs information or blocked planning status"
            )
        )
        self.assertFalse(
            quality_core.is_status_or_decision_mismatch(
                "schema: : 'kind' is a required property"
            )
        )
        multi_err = quality_core.QualityCoreError(["e1", "e2"])
        self.assertEqual(["e1", "e2"], multi_err.errors)
        self.assertEqual("e1; e2", str(multi_err))

    def test_parse_safe_relative_path_valid(self):
        self.assertEqual(
            ("a/b.txt", ("a", "b.txt")),
            quality_core.parse_safe_relative_path("a/b.txt"),
        )
        self.assertEqual(
            ("a/c.txt", ("a", "c.txt")),
            quality_core.parse_safe_relative_path("./a//b/../c.txt"),
        )
        # Percent-encoding and #/? are preserved lexically (08_plan_status.md §3.2)
        self.assertEqual(
            ("dir/file%20name#1?v=2", ("dir", "file%20name#1?v=2")),
            quality_core.parse_safe_relative_path("dir/file%20name#1?v=2"),
        )

    def test_parse_safe_relative_path_rejects_unsafe(self):
        invalid_paths = [
            "",
            "a\x00b.txt",
            "https://example.com/a.json",
            "file:///etc/passwd",
            "C:foo/bar",
            "/abs/path.txt",
            "..",
            "../outside.txt",
            "a/../../outside.txt",
            ".",
            "./",
        ]
        for path in invalid_paths:
            with self.subTest(path=path):
                with self.assertRaises(quality_core.QualityCoreError):
                    quality_core.parse_safe_relative_path(path)
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.parse_safe_relative_path(None)  # type: ignore[arg-type]

    def test_parse_evidence_spec(self):
        self.assertEqual(("diff-review", "a/b=1.txt"), quality_core.parse_evidence_spec("diff-review=a/b=1.txt"))
        for bad in ("no-equals", "=a.txt", "   =a.txt", "id="):
            with self.subTest(bad=bad):
                with self.assertRaises(quality_core.QualityCoreError):
                    quality_core.parse_evidence_spec(bad)


class BuildPlanTemplateTests(unittest.TestCase):
    def test_build_plan_template_bands(self):
        cases = [
            (None, None, False),
            ("Q0", "simple", False),
            ("Q1", "simple", False),
            ("Q2", "full", True),
            ("Q3", "full", True),
        ]
        for band, expected_flow, expected_review in cases:
            with self.subTest(band=band):
                doc = quality_core.build_plan_template(
                    subject_commit=COMMIT_A if band else None,
                    origin_ids=["REQ-028", "REQ-028", "TASK-060"],
                    goal="Custom goal" if band == "Q2" else None,
                    band=band,
                )
                self.assertEqual("1.0", doc["schemaVersion"])
                self.assertEqual("quality-plan", doc["kind"])
                self.assertTrue(doc["advisory"])
                self.assertTrue(doc["humanDecisionPending"])
                self.assertEqual("needs_information", doc["planningStatus"])
                self.assertEqual(COMMIT_A if band else None, doc["subjectCommit"])
                self.assertEqual(["REQ-028", "TASK-060"], doc["originIds"])
                self.assertEqual(band, doc["risk"]["band"])
                self.assertEqual(expected_flow, doc["flow"])
                self.assertEqual(expected_review, doc["independentReviewPlanned"])
                self.assertEqual(set(quality_core.RISK_AREAS), set(doc["risk"]["areas"].keys()))
                self.assertTrue(all(a["minimumBand"] is None for a in doc["risk"]["areas"].values()))
                self.assertTrue(any(e["priority"] == "required" for e in doc["evidencePlan"]))
                self.assertGreaterEqual(len(doc["stopConditions"]), 1)

    def test_build_plan_template_errors(self):
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_plan_template(subject_commit="invalid")
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_plan_template(band="Q9")
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_plan_template(origin_ids=["  "])
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_plan_template(goal="   ")


class BuildReviewTemplateTests(unittest.TestCase):
    def test_build_review_without_plan(self):
        doc_q1 = quality_core.build_review_template(
            subject_commit=COMMIT_A,
            band="Q1",
            impl_run_id="impl-1",
            review_run_id="rev-1",
        )
        self.assertEqual("quality-review", doc_q1["kind"])
        self.assertTrue(doc_q1["advisory"])
        self.assertTrue(doc_q1["humanDecisionPending"])
        self.assertEqual("unknown", doc_q1["decision"])
        self.assertFalse(doc_q1["independence"]["independent"])
        self.assertEqual("impl-1", doc_q1["independence"]["implementationRunId"])
        self.assertEqual("rev-1", doc_q1["independence"]["reviewRunId"])
        self.assertIsNone(doc_q1["riskAssessment"]["minimumBand"])
        self.assertEqual([], doc_q1["collectedEvidence"])
        self.assertEqual(["requirements", "diff-review"], doc_q1["requiredEvidenceIds"])
        self.assertEqual(["requirements", "diff-review"], doc_q1["missingEvidenceIds"])
        self.assertEqual([], doc_q1["notRerun"])

        doc_q2 = quality_core.build_review_template(band="Q2")
        self.assertEqual("Q2", doc_q2["riskBand"])
        self.assertIn("quality-plan", doc_q2["requiredEvidenceIds"])
        self.assertIn("quality-plan", doc_q2["missingEvidenceIds"])
        self.assertEqual(1, len(doc_q2["notRerun"]))
        self.assertEqual(["quality-plan"], doc_q2["notRerun"][0]["evidenceIds"])
        self.assertFalse(doc_q2["notRerun"][0]["evidenceAvailable"])

    def test_build_review_with_plan(self):
        plan = quality_core.build_plan_template(band="Q3")
        plan["evidencePlan"].append(
            {
                "evidenceId": "unit-tests",
                "priority": "required",
                "reason": "r",
                "checksCondition": "c",
                "method": "m",
                "command": None,
                "cwd": None,
                "safetyPrerequisites": [],
                "owner": None,
            }
        )
        plan["evidencePlan"].append(
            {
                "evidenceId": "requirements",
                "priority": "required",
                "reason": "dup",
                "checksCondition": "c",
                "method": "m",
                "command": None,
                "cwd": None,
                "safetyPrerequisites": [],
                "owner": None,
            }
        )
        plan["evidencePlan"].append(
            {
                "evidenceId": "optional-note",
                "priority": "recommended",
                "reason": "opt",
                "checksCondition": "c",
                "method": "m",
                "command": None,
                "cwd": None,
                "safetyPrerequisites": [],
                "owner": None,
            }
        )

        review = quality_core.build_review_template(plan_doc=plan)
        self.assertEqual("Q3", review["riskBand"])
        self.assertEqual(
            ["requirements", "diff-review", "unit-tests", "quality-plan"],
            review["requiredEvidenceIds"],
        )
        self.assertEqual(review["requiredEvidenceIds"], review["missingEvidenceIds"])
        self.assertEqual(1, len(review["notRerun"]))

        # When quality-plan is already in required evidence, it is not duplicated
        plan["evidencePlan"].append(
            {
                "evidenceId": "quality-plan",
                "priority": "required",
                "reason": "qp",
                "checksCondition": "c",
                "method": "m",
                "command": None,
                "cwd": None,
                "safetyPrerequisites": [],
                "owner": None,
            }
        )
        review2 = quality_core.build_review_template(plan_doc=plan)
        self.assertEqual(1, review2["requiredEvidenceIds"].count("quality-plan"))

    def test_build_review_errors(self):
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_review_template(impl_run_id=" ")
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_review_template(review_run_id="")
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_review_template(plan_doc={"kind": "quality-review"})
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_review_template(plan_doc={"kind": "quality-plan", "risk": {}})
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_review_template(
                plan_doc={"kind": "quality-plan", "risk": {"band": "Q1"}, "evidencePlan": "bad"}
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_review_template(
                plan_doc={"kind": "quality-plan", "risk": {"band": "Q1"}, "evidencePlan": ["bad"]}
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_review_template(
                plan_doc={
                    "kind": "quality-plan",
                    "risk": {"band": "Q1"},
                    "evidencePlan": [{"priority": "required", "evidenceId": ""}],
                }
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.build_review_template(
                plan_doc={
                    "kind": "quality-plan",
                    "risk": {"band": "Q1"},
                    "evidencePlan": [{"priority": "recommended", "evidenceId": "opt"}],
                }
            )


class AddCoreObservationTests(unittest.TestCase):
    def test_add_and_replace_core_observation(self):
        review = quality_core.build_review_template(subject_commit=COMMIT_A, band="Q1")
        raw1 = _core_json_bytes(operation="check", status="passed", commit=COMMIT_A, extra={"extraField": 123})
        updated1, action1 = quality_core.add_core_observation(
            review,
            quality_core.CoreObservationInput(
                raw_bytes=raw1,
                source="evidence/check.json",
                argv=["bitz", "check", "--format", "json"],
            ),
        )
        self.assertEqual("appended", action1)
        self.assertEqual(1, len(updated1["coreResults"]))
        entry = updated1["coreResults"][0]
        self.assertEqual(quality_core.sha256_bytes(raw1), entry["sha256"])
        self.assertEqual(123, entry["rawResult"]["extraField"])
        self.assertEqual("unknown", updated1["decision"])

        # Replace when 1 match exists
        raw2 = _core_json_bytes(operation="check", status="passed_with_warnings", commit=COMMIT_A)
        updated2, action2 = quality_core.add_core_observation(
            updated1,
            quality_core.CoreObservationInput(
                raw_bytes=raw2,
                source="evidence/check2.json",
                operation="check",
                exit_code=0,
                subject_commit=COMMIT_A,
            ),
            replace=True,
        )
        self.assertEqual("replaced", action2)
        self.assertEqual(1, len(updated2["coreResults"]))
        self.assertEqual("passed_with_warnings", updated2["coreResults"][0]["status"])

        # Replace when 0 matches exist appends
        raw3 = _core_json_bytes(operation="context", status="passed", commit=COMMIT_A)
        updated3, action3 = quality_core.add_core_observation(
            updated2,
            quality_core.CoreObservationInput(
                raw_bytes=raw3,
                source="evidence/context.json",
            ),
            replace=True,
        )
        self.assertEqual("appended", action3)
        self.assertEqual(2, len(updated3["coreResults"]))

        # Append duplicate (operation, role), then --replace fails
        updated4, _ = quality_core.add_core_observation(
            updated3,
            quality_core.CoreObservationInput(
                raw_bytes=raw1,
                source="evidence/check-dup.json",
            ),
            replace=False,
        )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                updated4,
                quality_core.CoreObservationInput(
                    raw_bytes=raw2,
                    source="evidence/check3.json",
                ),
                replace=True,
            )

    def test_add_core_exit_code_4_does_not_parse_json(self):
        plan = quality_core.build_plan_template(subject_commit=COMMIT_A, band="Q2")
        non_json = b"not json at all \xff\xfe"
        updated, action = quality_core.add_core_observation(
            plan,
            quality_core.CoreObservationInput(
                raw_bytes=non_json,
                source="evidence/invalid-invocation.txt",
                operation="verify",
                exit_code=4,
                role="expected_negative",
                role_reason="引数不正の確認",
                stderr="usage error: unknown option",
            ),
        )
        self.assertEqual("appended", action)
        entry = updated["coreResults"][0]
        self.assertIsNone(entry["status"])
        self.assertIsNone(entry["rawResult"])
        self.assertEqual(4, entry["exitCode"])
        self.assertEqual(quality_core.sha256_bytes(non_json), entry["sha256"])
        self.assertEqual(COMMIT_A, entry["subjectCommit"])

    def test_add_core_auxiliary_verify_and_supplemental(self):
        review = quality_core.build_review_template(subject_commit=COMMIT_A, band="Q2")
        raw = _core_json_bytes(operation="verify-plan", status="planned", commit=COMMIT_A)
        updated, _ = quality_core.add_core_observation(
            review,
            quality_core.CoreObservationInput(
                raw_bytes=raw,
                source="evidence/verify-plan.json",
                role="supplemental",
                role_reason="事前確認",
            ),
        )
        self.assertEqual(5, updated["coreResults"][0]["exitCode"])
        self.assertEqual("supplemental", updated["coreResults"][0]["role"])

        # Historical without revision falls back to document or cli commit
        raw_no_rev = _core_json_bytes(operation="doctor", status="passed", commit=None)
        updated2, _ = quality_core.add_core_observation(
            updated,
            quality_core.CoreObservationInput(
                raw_bytes=raw_no_rev,
                source="evidence/doctor.json",
                role="historical",
                subject_commit=COMMIT_B,
            ),
        )
        self.assertEqual(COMMIT_B, updated2["coreResults"][1]["subjectCommit"])

    def test_add_core_validation_errors(self):
        review = quality_core.build_review_template(subject_commit=COMMIT_A, band="Q2")
        valid_raw = _core_json_bytes(operation="check", status="passed", commit=COMMIT_A)

        def obs(**kwargs):
            return quality_core.CoreObservationInput(**kwargs)

        # Invalid document or basic arguments
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation({"kind": "other"}, obs(raw_bytes=valid_raw, source="s"))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source=""))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", role="bad"))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", cwd=""))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", role_reason=" "))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", stderr=123))  # type: ignore[arg-type]
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", exit_code=True))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", exit_code=6))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", operation="bad"))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", argv=["bitz", 1]))  # type: ignore[list-item]

        # exit_code == 4 errors
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=b"x", source="s", exit_code=4, stderr="err"))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                review, obs(raw_bytes=b"x", source="s", operation="check", exit_code=4, stderr="")
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                review,
                obs(raw_bytes=b"x", source="s", operation="check", exit_code=4, role="supplemental", stderr="err"),
            )

        # JSON and public contract contradictions
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=b"{bad", source="s"))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=b"[1, 2]", source="s"))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", operation="context"))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                review,
                obs(raw_bytes=json.dumps({"operation": "unknown", "status": "passed"}).encode(), source="s"),
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                review,
                obs(raw_bytes=json.dumps({"operation": "check", "status": "weird"}).encode(), source="s"),
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", exit_code=1))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                review,
                obs(raw_bytes=_core_json_bytes(operation="check", status="planned", commit=COMMIT_A), source="s"),
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                review,
                obs(raw_bytes=_core_json_bytes(operation="verify-plan", status="passed", commit=COMMIT_A), source="s"),
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", role="supplemental"))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                review,
                obs(
                    raw_bytes=json.dumps({"operation": "check", "status": "passed", "revision": "bad"}).encode(),
                    source="s",
                ),
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                review,
                obs(raw_bytes=_core_json_bytes(operation="check", status="passed", commit="short"), source="s"),
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(review, obs(raw_bytes=valid_raw, source="s", subject_commit=COMMIT_B))
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.add_core_observation(
                review,
                obs(raw_bytes=_core_json_bytes(operation="check", status="passed", commit=COMMIT_B), source="s", role="current_gate"),
            )


class UpdateReviewEvidenceTests(unittest.TestCase):
    def test_update_evidence_syncs_missing_quality_plan_and_not_rerun(self):
        review = quality_core.build_review_template(subject_commit=None, band="Q2")
        review["notRerun"].append(
            {
                "check": "複合未収集",
                "reason": "未取得",
                "evidenceIds": ["requirements", "diff-review"],
                "evidenceAvailable": False,
            }
        )
        review["notRerun"].append(
            {
                "check": "一次資料あり未再実行",
                "reason": "直接検分",
                "evidenceIds": ["requirements"],
                "evidenceAvailable": True,
            }
        )

        sha1 = quality_core.sha256_bytes(b"plan")
        sha2 = quality_core.sha256_bytes(b"req")
        updated = quality_core.update_review_evidence(
            review,
            evidence_entries=[
                {"evidenceId": "quality-plan", "source": "./plan.json", "sha256": sha1},
                {"evidenceId": "requirements", "source": "docs/req.md", "sha256": sha2},
            ],
            subject_commit=COMMIT_A,
        )
        self.assertEqual(COMMIT_A, updated["subjectCommit"])
        self.assertTrue(updated["qualityPlanPresent"])
        self.assertEqual(["diff-review"], updated["missingEvidenceIds"])
        self.assertEqual("plan.json", updated["collectedEvidence"][0]["source"])
        self.assertEqual("unknown", updated["decision"])
        # quality-plan notRerun removed; composite notRerun reduced to diff-review; evidenceAvailable=True kept
        self.assertEqual(2, len(updated["notRerun"]))
        self.assertEqual(["diff-review"], updated["notRerun"][0]["evidenceIds"])
        self.assertEqual(["requirements"], updated["notRerun"][1]["evidenceIds"])
        self.assertTrue(updated["notRerun"][1]["evidenceAvailable"])

        # Updating an existing evidenceId replaces in-place
        sha2_new = quality_core.sha256_bytes(b"req-v2")
        updated2 = quality_core.update_review_evidence(
            updated,
            evidence_entries=[
                {"evidenceId": "requirements", "source": "docs/req-v2.md", "sha256": sha2_new}
            ],
        )
        self.assertEqual(2, len(updated2["collectedEvidence"]))
        self.assertEqual(sha2_new, updated2["collectedEvidence"][1]["sha256"])

    def test_update_evidence_errors(self):
        review = quality_core.build_review_template(subject_commit=COMMIT_A, band="Q1")
        sha = quality_core.sha256_bytes(b"x")

        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.update_review_evidence({"kind": "quality-plan"}, evidence_entries=[])
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.update_review_evidence(
                review,
                evidence_entries=[{"evidenceId": "requirements", "source": "a.txt", "sha256": sha}],
                subject_commit=COMMIT_B,
            )
        review_no_commit = quality_core.build_review_template(subject_commit=None, band="Q1")
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.update_review_evidence(
                review_no_commit,
                evidence_entries=[{"evidenceId": "requirements", "source": "a.txt", "sha256": sha}],
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.update_review_evidence(review, evidence_entries=["bad"])  # type: ignore[list-item]
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.update_review_evidence(
                review,
                evidence_entries=[{"evidenceId": " ", "source": "a.txt", "sha256": sha}],
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.update_review_evidence(
                review,
                evidence_entries=[
                    {"evidenceId": "requirements", "source": "a.txt", "sha256": sha},
                    {"evidenceId": "requirements", "source": "b.txt", "sha256": sha},
                ],
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.update_review_evidence(
                review,
                evidence_entries=[{"evidenceId": "requirements", "source": "../escape.txt", "sha256": sha}],
            )
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.update_review_evidence(
                review,
                evidence_entries=[{"evidenceId": "requirements", "source": "a.txt", "sha256": "not-a-sha"}],
            )


class RevalidateEvidenceCoreTests(unittest.TestCase):
    def _review_with_evidence(self) -> dict:
        review = quality_core.build_review_template(subject_commit=COMMIT_A, band="Q2")
        sha = quality_core.sha256_bytes(b"evidence")
        return quality_core.update_review_evidence(
            review,
            evidence_entries=[
                {"evidenceId": "requirements", "source": "docs/req.md", "sha256": sha},
                {"evidenceId": "diff-review", "source": "docs/diff.txt", "sha256": sha},
            ],
        )

    def test_canonical_relative_path_and_revalidated_at_helpers(self):
        self.assertEqual("src/a.py", quality_core.validate_canonical_relative_path("src/a.py"))
        for bad_path in ("", "/a.py", "a/", "a//b", "a\\b", ".", "..", "a/./b", "a/../b", "a\x00b", "a\nb", "a\rb", 123):
            with self.subTest(bad_path=repr(bad_path)):
                self.assertFalse(quality_core.is_valid_canonical_relative_path(bad_path))
                with self.assertRaises(quality_core.QualityCoreError):
                    quality_core.validate_canonical_relative_path(bad_path)

        for ok_at in ("2026-12-26", "2024-02-29", "2026-12-26T00:00Z", "2026-12-26T23:59:59+09:00", "2026-12-26T12:30-05:30"):
            with self.subTest(ok_at=ok_at):
                self.assertEqual(ok_at, quality_core.validate_revalidated_at(ok_at))
        for bad_at in (
            "2026-02-30",
            "2025-02-29",
            "2026-13-01",
            "2026-12-26T24:00:00Z",
            "2026-12-26T12:60:00Z",
            "2026-12-26T12:00:60Z",
            "2026-12-26T12:00:00+24:00",
            "2026-12-26T12:00:00+09:60",
            "2026-12-26T12:00:00",
            "2026-12-26\n",
            123,
        ):
            with self.subTest(bad_at=repr(bad_at)):
                self.assertFalse(quality_core.is_valid_revalidated_at(bad_at))
                with self.assertRaises(quality_core.QualityCoreError):
                    quality_core.validate_revalidated_at(bad_at)

    def test_revalidate_evidence_preserves_original_fields_and_supports_replace(self):
        review = self._review_with_evidence()
        original_entry = dict(review["collectedEvidence"][0])
        req = quality_core.RevalidateEvidenceInput(
            evidence_ids=["requirements", "diff-review"],
            commit=COMMIT_B,
            by="independent-reviewer",
            reason="別ファイル追加のみ",
            checked_paths=["src/other.py"],
            at="2026-12-26T01:02:03Z",
        )
        updated = quality_core.revalidate_evidence(review, req)
        # 入力 dict は変更されない
        self.assertNotIn("revalidated", review["collectedEvidence"][0])
        for item in updated["collectedEvidence"]:
            self.assertEqual(COMMIT_A, item["subjectCommit"])
            self.assertEqual(
                {
                    "commit": COMMIT_B,
                    "by": "independent-reviewer",
                    "at": "2026-12-26T01:02:03Z",
                    "reason": "別ファイル追加のみ",
                    "checkedPaths": ["src/other.py"],
                },
                item["revalidated"],
            )
        self.assertEqual(original_entry["source"], updated["collectedEvidence"][0]["source"])
        self.assertEqual(original_entry["sha256"], updated["collectedEvidence"][0]["sha256"])

        # replace=False で既存 revalidated の上書きを拒否
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.revalidate_evidence(updated, req)

        # replace=True なら上書き可能
        req_replace = quality_core.RevalidateEvidenceInput(
            evidence_ids=["requirements"],
            commit="c" * 40,
            by="reviewer-2",
            reason="再確認更新",
            checked_paths=["src/other.py", "src/other2.py"],
            at="2026-12-27",
            replace=True,
        )
        replaced = quality_core.revalidate_evidence(updated, req_replace)
        self.assertEqual("c" * 40, replaced["collectedEvidence"][0]["revalidated"]["commit"])
        self.assertEqual(COMMIT_B, replaced["collectedEvidence"][1]["revalidated"]["commit"])

    def test_revalidate_evidence_error_cases(self):
        review = self._review_with_evidence()
        base_kwargs = {
            "evidence_ids": ["requirements"],
            "commit": COMMIT_B,
            "by": "reviewer",
            "reason": "valid reason",
            "checked_paths": ["src/other.py"],
            "at": "2026-12-26",
        }
        # 非 review 文書
        with self.assertRaises(quality_core.QualityCoreError):
            quality_core.revalidate_evidence(
                {"kind": "quality-plan"},
                quality_core.RevalidateEvidenceInput(**base_kwargs),
            )
        error_overrides = [
            {"evidence_ids": []},
            {"evidence_ids": ["  "]},
            {"evidence_ids": ["requirements", "requirements"]},
            {"evidence_ids": ["nonexistent"]},
            {"commit": "INVALID"},
            {"commit": COMMIT_A},
            {"by": "   "},
            {"reason": ""},
            {"at": "2026-02-30"},
            {"checked_paths": []},
            {"checked_paths": ["../escape.py"]},
            {"checked_paths": ["src/other.py", "src/other.py"]},
        ]
        for overrides in error_overrides:
            with self.subTest(overrides=overrides):
                params = {**base_kwargs, **overrides}
                with self.assertRaises(quality_core.QualityCoreError):
                    quality_core.revalidate_evidence(
                        review,
                        quality_core.RevalidateEvidenceInput(**params),
                    )


if __name__ == "__main__":
    unittest.main()
