"""品質証拠の再確認記録（revalidated）の実 Git 結合試験（integration 層。REQ-031 AC-02〜AC-04・AC-07）。"""

from __future__ import annotations

import hashlib
import json
import os
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from sddtestlib import BITZ_YAML, GIT_IDENTITY, TempWorkspace, codes, make_fake_core, run_cli
from test_plan_status import commit, git, observation, put, quality_plan, quality_review, record_path

PLAN_PATH = ".spec/plans/PLAN-001.md"
TASK_PATH = ".spec/tasks/TASK-001.md"
REQ_PATH = ".spec/requirements/REQ-001.md"
EVIDENCE_PATH = ".spec/extensions/bitz-quality/TASK-001/evidence.txt"
PLAN_JSON = ".spec/extensions/bitz-quality/TASK-001/plan.json"
REVIEW_JSON = ".spec/extensions/bitz-quality/TASK-001/review.json"


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _plan_md(*, phase_passed: str | None = None) -> str:
    passed_block = (
        f'    passed:\n      commit: "{phase_passed}"\n      at: "2026-01-01"\n      by: "reviewer"\n'
        if phase_passed
        else ""
    )
    return (
        "---\n"
        "id: PLAN-001\n"
        "title: 再確認試験計画\n"
        "status: active\n"
        "phases:\n"
        "  - id: P1\n"
        "    title: 段階1\n"
        "    exit:\n"
        "      - quality: {scope: phase}\n"
        f"{passed_block}"
        "---\n\n"
        "# PLAN-001 再確認試験計画\n"
    )


def _req_md() -> str:
    return (
        "---\n"
        "id: REQ-001\n"
        "title: 試験要件\n"
        "status: approved\n"
        "---\n\n"
        "# REQ-001 試験要件\n"
    )


def _task_md(
    *,
    changes: list[str] | None = None,
    addresses: list[str] | None = None,
    status: str = "done",
) -> str:
    chg = changes if changes is not None else ["src/"]
    addr = addresses if addresses is not None else ["REQ-001:AC-01"]
    changes_yaml = "\n".join(f'  - "{item}"' for item in chg)
    addr_yaml = "\n".join(f"    - {item}" for item in addr)
    return (
        "---\n"
        "id: TASK-001\n"
        "title: 試験タスク\n"
        f"status: {status}\n"
        "relations:\n"
        "  addresses:\n"
        f"{addr_yaml}\n"
        "changes:\n"
        f"{changes_yaml}\n"
        "x-plan: PLAN-001\n"
        "x-phase: P1\n"
        "x-risk: Q2\n"
        "---\n\n"
        "# TASK-001 試験タスク\n"
    )


class EvidenceRevalidationIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        patch = mock.patch.dict(os.environ, {**GIT_IDENTITY, "GIT_CEILING_DIRECTORIES": str(self.ws.tmp)})
        patch.start()
        self.addCleanup(patch.stop)
        self.root = self.ws.root
        self.core = make_fake_core(self.ws.tmp)
        git(self.root, "init", "-q")
        git(self.root, "symbolic-ref", "HEAD", "refs/heads/main")
        put(self.root, ".spec/bitz.yaml", BITZ_YAML)
        put(self.root, PLAN_PATH, _plan_md())
        put(self.root, REQ_PATH, _req_md())
        put(self.root, TASK_PATH, _task_md())
        put(self.root, "src/a.py", "a = 1\n")
        put(self.root, EVIDENCE_PATH, "evidence body\n")
        self.evidence_sha = _sha256_text("evidence body\n")
        self.c0 = commit(self.root, ".spec/bitz.yaml", PLAN_PATH, REQ_PATH, TASK_PATH, "src/a.py", EVIDENCE_PATH)
        self._write_records(verify_commit=self.c0, evidence_commit=self.c0)

    def _write_records(
        self,
        *,
        verify_commit: str,
        evidence_commit: str,
        revalidated: dict[str, Any] | None = None,
    ) -> None:
        put(self.root, record_path(verify_commit), json.dumps(observation(verify_commit)))
        put(self.root, PLAN_JSON, json.dumps(quality_plan(("diff-review", "required"))))
        item: dict[str, Any] = {
            "evidenceId": "diff-review",
            "source": EVIDENCE_PATH,
            "sha256": self.evidence_sha,
            "subjectCommit": evidence_commit,
        }
        if revalidated is not None:
            item["revalidated"] = revalidated
        review = quality_review(decision="ready", collected=[item])
        review["subjectCommit"] = evidence_commit
        put(self.root, REVIEW_JSON, json.dumps(review))

    def _revalidated(self, commit_id: str, checked_paths: list[str]) -> dict[str, Any]:
        return {
            "commit": commit_id,
            "by": "independent-reviewer",
            "at": "2026-12-26T00:00:00Z",
            "reason": "無関係なファイル追加のみであり元の証拠は今も有効",
            "checkedPaths": checked_paths,
        }

    def _run_json(self, argv: list[str]) -> tuple[int, dict[str, Any]]:
        code, out, err = run_cli(argv, self.root, self.core)
        self.assertTrue(out, err)
        return code, json.loads(out)

    def _run_plan_status(self) -> tuple[int, dict[str, Any]]:
        return self._run_json(["plan", "status", "PLAN-001", "--workspace", str(self.root), "--format", "json"])

    def _quality_result(self, data: dict[str, Any]) -> str:
        return data["phases"][0]["conditions"][0]["result"]

    def test_without_revalidated_backward_compatibility(self) -> None:
        code, data = self._run_plan_status()
        self.assertEqual(code, 0)
        self.assertEqual(self._quality_result(data), "passed")

        put(self.root, "src/b.py", "b = 2\n")
        c1 = commit(self.root, "src/b.py")
        put(self.root, record_path(c1), json.dumps(observation(c1)))
        code, data = self._run_plan_status()
        self.assertEqual(code, 0)
        self.assertEqual(self._quality_result(data), "stale")

    def test_valid_revalidated_recovers_plan_status_next_and_lint_regression(self) -> None:
        put(self.root, "src/b.py", "b = 2\n")
        c1 = commit(self.root, "src/b.py")
        put(self.root, PLAN_PATH, _plan_md(phase_passed=self.c0))
        c2 = commit(self.root, PLAN_PATH)
        self._write_records(verify_commit=c2, evidence_commit=self.c0, revalidated=self._revalidated(c1, ["src/b.py"]))

        head_before = git(self.root, "rev-parse", "HEAD")
        status_before = git(self.root, "status", "--porcelain")

        code, status_data = self._run_plan_status()
        self.assertEqual(code, 0)
        self.assertEqual(self._quality_result(status_data), "passed")

        next_code, next_data = self._run_json(
            ["plan", "next", "PLAN-001", "--workspace", str(self.root), "--format", "json"]
        )
        self.assertEqual(next_code, 0)
        self.assertEqual(next_data["status"], "passed")

        lint_code, lint_data = self._run_json(["lint", "--workspace", str(self.root), "--format", "json"])
        self.assertEqual(lint_code, 0)
        self.assertNotIn("PLAN-REGRESSION", [code_id for code_id, _, _ in codes(lint_data)])

        # AC-07: 判定はワークスペース・Git 参照・インデックスを変更しない
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), head_before)
        self.assertEqual(git(self.root, "status", "--porcelain"), status_before)

    def test_missing_checked_path_and_directory_prefix_are_stale(self) -> None:
        put(self.root, "src/b.py", "b = 2\n")
        put(self.root, "src/c.py", "c = 3\n")
        c1 = commit(self.root, "src/b.py", "src/c.py")

        self._write_records(verify_commit=c1, evidence_commit=self.c0, revalidated=self._revalidated(c1, ["src/b.py"]))
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

        self._write_records(verify_commit=c1, evidence_commit=self.c0, revalidated=self._revalidated(c1, ["src"]))
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

    def test_same_commit_and_non_ancestor_are_stale(self) -> None:
        # C0 == C1
        self._write_records(verify_commit=self.c0, evidence_commit=self.c0, revalidated=self._revalidated(self.c0, ["src/a.py"]))
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

        # 別ブランチ（非祖先）
        git(self.root, "checkout", "-q", "-b", "side")
        put(self.root, "src/side.py", "side = 1\n")
        side_commit = commit(self.root, "src/side.py")
        git(self.root, "checkout", "-q", "main")
        put(self.root, "src/main_extra.py", "main = 1\n")
        main_commit = commit(self.root, "src/main_extra.py")

        self._write_records(
            verify_commit=main_commit,
            evidence_commit=main_commit,
            revalidated=self._revalidated(side_commit, ["src/side.py", "src/main_extra.py"]),
        )
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

    def test_no_related_change_between_c0_and_c1_is_stale(self) -> None:
        put(self.root, "docs/readme.txt", "unrelated\n")
        c1 = commit(self.root, "docs/readme.txt")
        self._write_records(
            verify_commit=c1,
            evidence_commit=self.c0,
            revalidated=self._revalidated(c1, ["docs/readme.txt"]),
        )
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

    def test_addresses_change_between_c0_c1_and_after_c1_are_stale(self) -> None:
        # C0..C1 で addresses 変更
        put(self.root, "src/b.py", "b = 2\n")
        put(self.root, TASK_PATH, _task_md(addresses=["REQ-001:AC-01", "REQ-001:AC-02"]))
        c1 = commit(self.root, "src/b.py", TASK_PATH)
        self._write_records(verify_commit=c1, evidence_commit=self.c0, revalidated=self._revalidated(c1, ["src/b.py"]))
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

        # C1..now で addresses 変更
        put(self.root, TASK_PATH, _task_md(addresses=["REQ-001:AC-01"]))
        c_reset = commit(self.root, TASK_PATH)
        put(self.root, "src/c.py", "c = 3\n")
        c_reval = commit(self.root, "src/c.py")
        put(self.root, TASK_PATH, _task_md(addresses=["REQ-001:AC-01", "REQ-001:AC-03"]))
        c_after = commit(self.root, TASK_PATH)
        self._write_records(
            verify_commit=c_after,
            evidence_commit=c_reset,
            revalidated=self._revalidated(c_reval, ["src/c.py"]),
        )
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

    def test_changes_shrinking_bypass_prevented_and_after_change_detected(self) -> None:
        put(self.root, TASK_PATH, _task_md(changes=["a/", "b/"]))
        put(self.root, "a/x.py", "x = 1\n")
        put(self.root, "b/y.py", "y = 1\n")
        c0 = commit(self.root, TASK_PATH, "a/x.py", "b/y.py")

        put(self.root, TASK_PATH, _task_md(changes=["a/"]))
        put(self.root, "a/z.py", "z = 1\n")
        c1 = commit(self.root, TASK_PATH, "a/z.py")

        # C1 時点では有効
        self._write_records(verify_commit=c1, evidence_commit=c0, revalidated=self._revalidated(c1, ["a/z.py"]))
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "passed")

        # C1 以降に旧 changes の b/y.py を変更すると 3 版和集合により stale
        put(self.root, "b/y.py", "y = 2\n")
        c2 = commit(self.root, "b/y.py")
        self._write_records(verify_commit=c2, evidence_commit=c0, revalidated=self._revalidated(c1, ["a/z.py"]))
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

    def test_worktree_untracked_change_after_c1_is_stale(self) -> None:
        put(self.root, "src/b.py", "b = 2\n")
        c1 = commit(self.root, "src/b.py")
        self._write_records(verify_commit=c1, evidence_commit=self.c0, revalidated=self._revalidated(c1, ["src/b.py"]))
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "passed")

        put(self.root, "src/untracked.py", "u = 1\n")
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

    def test_unknown_when_commit_unresolvable_or_task_missing_or_no_hittable_path(self) -> None:
        # 存在しないコミット
        self._write_records(
            verify_commit=self.c0,
            evidence_commit=self.c0,
            revalidated=self._revalidated("f" * 40, ["src/a.py"]),
        )
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "unknown")

        # C1 の木に TASK がない
        git(self.root, "rm", "-q", TASK_PATH)
        put(self.root, "src/b.py", "b = 2\n")
        c_no_task = commit(self.root, "src/b.py")
        put(self.root, TASK_PATH, _task_md())
        c_restored = commit(self.root, TASK_PATH)
        self._write_records(
            verify_commit=c_restored,
            evidence_commit=self.c0,
            revalidated=self._revalidated(c_no_task, ["src/b.py"]),
        )
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "unknown")

    def test_unknown_when_unresolved_symlink_has_no_hitting_changes(self) -> None:
        outside = self.ws.tmp / "outside-target.py"
        outside.write_text("x = 1\n", encoding="utf-8")
        link_path = self.root / "src/ext_link"
        link_path.symlink_to(outside)
        put(self.root, TASK_PATH, _task_md(changes=["src/ext_link"]))
        c_link = commit(self.root, TASK_PATH, "src/ext_link")
        # C0 == C1（安全条件 (a) 不成立）だが未解決 symlink があり当たる変更がないので unknown が優先される
        old_verify = self.root / record_path(self.c0)
        if old_verify.exists():
            old_verify.unlink()
        self._write_records(
            verify_commit=c_link,
            evidence_commit=c_link,
            revalidated=self._revalidated(c_link, ["src/a.py"]),
        )
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "unknown")

    def test_three_version_nested_workspace_exclusion(self) -> None:
        # C0・C1・作業ツリーすべてに sub/.spec/bitz.yaml がある入れ子内の変更は除外される
        put(self.root, TASK_PATH, _task_md(changes=["src/", "sub/"]))
        put(self.root, "sub/.spec/bitz.yaml", BITZ_YAML)
        put(self.root, "sub/file.py", "v1\n")
        c0 = commit(self.root, TASK_PATH, "sub/.spec/bitz.yaml", "sub/file.py")

        put(self.root, "src/b.py", "b = 2\n")
        put(self.root, "sub/file.py", "v2\n")
        c1 = commit(self.root, "src/b.py", "sub/file.py")

        put(self.root, "sub/file.py", "v3\n")
        c2 = commit(self.root, "sub/file.py")
        self._write_records(verify_commit=c2, evidence_commit=c0, revalidated=self._revalidated(c1, ["src/b.py"]))
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "passed")

        # 作業ツリーで sub/.spec/bitz.yaml を消すと 3 版すべてには存在しないため除外されず stale
        (self.root / "sub/.spec/bitz.yaml").unlink()
        _, data = self._run_plan_status()
        self.assertEqual(self._quality_result(data), "stale")

    def test_plan_pass_preserves_original_subject_commit_c0_for_history(self) -> None:
        # C0 時点で保護パス .github/workflows/ci.yml を置き、C0..C1 の間に変更して C1 で元へ戻す。
        # plan pass の used_commits は元の C0 を保持するため、C0 からの保護パス変更が監視対象に含まれる。
        put(self.root, ".github/workflows/ci.yml", "strict-v1\n")
        c0 = commit(self.root, ".github/workflows/ci.yml")

        put(self.root, ".github/workflows/ci.yml", "relaxed-v2\n")
        put(self.root, "src/b.py", "b = 2\n")
        c1 = commit(self.root, ".github/workflows/ci.yml", "src/b.py")

        self._write_records(verify_commit=c1, evidence_commit=c0, revalidated=self._revalidated(c1, ["src/b.py"]))
        # setUp が作った旧 verify 記録を削除し、作業ツリーを clean にしてから plan pass を実行する
        old_verify = self.root / record_path(self.c0)
        if old_verify.exists():
            old_verify.unlink()
        c2 = commit(self.root, record_path(c1), PLAN_JSON, REVIEW_JSON)

        code, data = self._run_json(
            ["plan", "pass", "PLAN-001", "P1", "--workspace", str(self.root), "--format", "json"]
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ready"], data)
        check_items = [item for item in data["confirmations"] if item["kind"] == "check-change"]
        self.assertEqual(len(check_items), 1, data["confirmations"])
        self.assertIn(".github/workflows/ci.yml", check_items[0]["paths"])
        # changeCommands に元の subjectCommit (c0) と HEAD (c2) の diff が含まれること
        self.assertTrue(
            any("diff" in cmd and c0 in cmd and c2 in cmd for cmd in data["changeCommands"]),
            data["changeCommands"],
        )
        self.assertEqual(data["commit"], c2)


if __name__ == "__main__":
    unittest.main()
