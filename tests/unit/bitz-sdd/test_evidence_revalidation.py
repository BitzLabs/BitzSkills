"""`bitz_sdd.evidence_revalidation` 純粋核の単体試験（unit 層・UnitRunner 対応。REQ-031 AC-03・AC-04・AC-07）。"""

from __future__ import annotations

import unittest

from bitz_sdd.evidence_revalidation import RevalidationDecision, RevalidationInput, evaluate_revalidation

C0 = "a" * 40
C1 = "b" * 40


def _make_input(**overrides: object) -> RevalidationInput:
    base: dict[str, object] = {
        "original_commit": C0,
        "revalidated_commit": C1,
        "is_ancestor": True,
        "addresses_c0": frozenset({"REQ-031:AC-01"}),
        "addresses_c1": frozenset({"REQ-031:AC-01"}),
        "addresses_now": frozenset({"REQ-031:AC-01"}),
        "between_related_changes": frozenset({"src/other.py"}),
        "checked_paths": frozenset({"src/other.py"}),
        "after_has_related_change": False,
        "unresolved_links": (),
    }
    base.update(overrides)
    return RevalidationInput(**base)  # type: ignore[arg-type]


class EvaluateRevalidationTests(unittest.TestCase):
    def test_valid_revalidation_returns_not_stale(self) -> None:
        decision = evaluate_revalidation(_make_input())
        self.assertEqual(decision, RevalidationDecision(False, ""))

    def test_valid_revalidation_allows_superset_checked_paths(self) -> None:
        decision = evaluate_revalidation(
            _make_input(
                between_related_changes=frozenset({"src/b.py"}),
                checked_paths=frozenset({"src/b.py", "src/extra.py"}),
            )
        )
        self.assertEqual(decision, RevalidationDecision(False, ""))

    def test_same_commit_c0_equals_c1_is_stale(self) -> None:
        decision = evaluate_revalidation(_make_input(revalidated_commit=C0))
        self.assertIs(decision.stale, True)
        self.assertIn("subjectCommit", decision.reason)

    def test_non_ancestor_is_stale(self) -> None:
        decision = evaluate_revalidation(_make_input(is_ancestor=False))
        self.assertIs(decision.stale, True)
        self.assertIn("祖先", decision.reason)

    def test_addresses_changed_between_c0_and_c1_is_stale(self) -> None:
        decision = evaluate_revalidation(
            _make_input(
                addresses_c0=frozenset({"REQ-031:AC-01"}),
                addresses_c1=frozenset({"REQ-031:AC-01", "REQ-031:AC-02"}),
                addresses_now=frozenset({"REQ-031:AC-01", "REQ-031:AC-02"}),
            )
        )
        self.assertIs(decision.stale, True)
        self.assertIn("relations.addresses", decision.reason)

    def test_empty_between_related_changes_is_stale(self) -> None:
        decision = evaluate_revalidation(_make_input(between_related_changes=frozenset()))
        self.assertIs(decision.stale, True)
        self.assertIn("関係するパスの変更がない", decision.reason)

    def test_missing_checked_path_is_stale_with_sorted_uncovered_paths(self) -> None:
        decision = evaluate_revalidation(
            _make_input(
                between_related_changes=frozenset({"src/z.py", "src/a.py", "src/ok.py"}),
                checked_paths=frozenset({"src/ok.py"}),
            )
        )
        self.assertIs(decision.stale, True)
        self.assertIn("src/a.py、src/z.py", decision.reason)

    def test_directory_prefix_does_not_cover_file_path(self) -> None:
        decision = evaluate_revalidation(
            _make_input(
                between_related_changes=frozenset({"src/b.py"}),
                checked_paths=frozenset({"src"}),
            )
        )
        self.assertIs(decision.stale, True)
        self.assertIn("src/b.py", decision.reason)

    def test_after_related_change_is_stale(self) -> None:
        decision = evaluate_revalidation(_make_input(after_has_related_change=True))
        self.assertIs(decision.stale, True)
        self.assertIn("revalidated.commit の後", decision.reason)

    def test_addresses_changed_after_c1_is_stale(self) -> None:
        decision = evaluate_revalidation(
            _make_input(addresses_now=frozenset({"REQ-031:AC-01", "REQ-031:AC-03"}))
        )
        self.assertIs(decision.stale, True)
        self.assertIn("relations.addresses", decision.reason)

    def test_unresolved_link_without_any_related_change_prioritizes_unknown_over_safety_failure(self) -> None:
        # 08_plan_status.md §3.2 手順5 の4: 未解決 symlink があり C0..C1 でも C1 以降でも当たる変更がない場合は
        # 安全条件 (a)(b)(c) 不成立より優先して判定できない（stale=None）を返す
        for overrides in (
            {"revalidated_commit": C0},
            {"is_ancestor": False},
            {"addresses_c1": frozenset({"REQ-999"})},
            {},
        ):
            with self.subTest(overrides=overrides):
                decision = evaluate_revalidation(
                    _make_input(
                        between_related_changes=frozenset(),
                        after_has_related_change=False,
                        unresolved_links=("src/broken-link",),
                        **overrides,
                    )
                )
                self.assertIsNone(decision.stale)
                self.assertIn("src/broken-link", decision.reason)

    def test_unresolved_link_with_between_change_and_safety_failure_returns_stale(self) -> None:
        decision = evaluate_revalidation(
            _make_input(
                is_ancestor=False,
                between_related_changes=frozenset({"src/b.py"}),
                unresolved_links=("src/broken-link",),
            )
        )
        self.assertIs(decision.stale, True)

    def test_unresolved_link_with_after_change_and_safety_failure_returns_stale(self) -> None:
        decision = evaluate_revalidation(
            _make_input(
                between_related_changes=frozenset(),
                after_has_related_change=True,
                unresolved_links=("src/broken-link",),
            )
        )
        self.assertIs(decision.stale, True)

    def test_unresolved_link_after_safety_conditions_pass_and_no_after_change_returns_unknown(self) -> None:
        decision = evaluate_revalidation(
            _make_input(
                between_related_changes=frozenset({"src/b.py"}),
                checked_paths=frozenset({"src/b.py"}),
                after_has_related_change=False,
                unresolved_links=("src/link-a", "src/link-b"),
            )
        )
        self.assertIsNone(decision.stale)
        self.assertIn("src/link-a、src/link-b", decision.reason)

    def test_unresolved_link_with_after_change_after_safety_pass_returns_stale(self) -> None:
        decision = evaluate_revalidation(
            _make_input(
                between_related_changes=frozenset({"src/b.py"}),
                checked_paths=frozenset({"src/b.py"}),
                after_has_related_change=True,
                unresolved_links=("src/link-a",),
            )
        )
        self.assertIs(decision.stale, True)


if __name__ == "__main__":
    unittest.main()
