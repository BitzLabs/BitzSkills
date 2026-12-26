"""品質証拠の再確認記録（revalidated）の安全条件評価（spec/08_plan_status.md §3.2 手順5）。

純粋核モジュール: 標準ライブラリのみに依存し、ファイル・Git・Core の I/O を一切行わない。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RevalidationInput:
    """再確認記録の評価に必要な確定入力。"""

    original_commit: str  # C0: collectedEvidence[].subjectCommit
    revalidated_commit: str  # C1: collectedEvidence[].revalidated.commit
    is_ancestor: bool  # C0 が C1 の祖先か（git merge-base --is-ancestor C0 C1）
    addresses_c0: frozenset[str]  # C0 の版の TASK の relations.addresses
    addresses_c1: frozenset[str]  # C1 の版の TASK の relations.addresses
    addresses_now: frozenset[str]  # 今の版の TASK の relations.addresses
    between_related_changes: frozenset[str]  # C0..C1 の差分のうち 3 版の関係パスに当たるパス集合
    checked_paths: frozenset[str]  # revalidated.checkedPaths
    after_has_related_change: bool  # C1 から作業ツリーまでに 3 版の関係パスに当たる変更があるか
    unresolved_links: tuple[str, ...] = ()  # §2.4 の未解決シンボリックリンク（ソート済み）


@dataclass(frozen=True)
class RevalidationDecision:
    """再確認記録の評価結果。stale が False なら集まっている、True なら古い、None なら判定できない。"""

    stale: bool | None
    reason: str = ""


def _unresolved_decision(links: tuple[str, ...]) -> RevalidationDecision:
    names = "、".join(links)
    return RevalidationDecision(None, f"範囲のリンクの先か途中がワークスペースの外にあるか、循環しているか、読めない: {names}")


def _check_safety_conditions(data: RevalidationInput) -> RevalidationDecision | None:
    """安全条件 (a)〜(c) を検査し、不成立なら古い理由を返す。すべて成立すれば None。"""
    if data.original_commit == data.revalidated_commit:
        return RevalidationDecision(True, "revalidated.commit が subjectCommit と同じ")
    if not data.is_ancestor:
        return RevalidationDecision(True, "subjectCommit が revalidated.commit の祖先でない")
    if data.addresses_c0 != data.addresses_c1:
        return RevalidationDecision(True, "revalidated の前後で relations.addresses の検証対象が変わった")
    if not data.between_related_changes:
        return RevalidationDecision(True, "revalidated の対象区間に関係するパスの変更がない")
    uncovered = sorted(data.between_related_changes - data.checked_paths)
    if uncovered:
        return RevalidationDecision(True, f"revalidated.checkedPaths に含まれていない関係変更がある: {'、'.join(uncovered)}")
    return None


def evaluate_revalidation(data: RevalidationInput) -> RevalidationDecision:
    """revalidated 付き品質証拠の古さを決定論的に判定する（08_plan_status.md §3.2 手順5）。"""
    # 未解決シンボリックリンクがあり、C0..C1 でも C1 以降でも当たる変更がない場合は安全条件不成立より優先して判定できないとする
    if data.unresolved_links and not data.between_related_changes and not data.after_has_related_change:
        return _unresolved_decision(data.unresolved_links)

    failed = _check_safety_conditions(data)
    if failed is not None:
        return failed

    if data.after_has_related_change:
        return RevalidationDecision(True, "revalidated.commit の後に関係するパスが変わった")
    if data.addresses_c1 != data.addresses_now:
        return RevalidationDecision(True, "revalidated.commit の後に relations.addresses の検証対象が変わった")
    if data.unresolved_links:
        return _unresolved_decision(data.unresolved_links)
    return RevalidationDecision(False)
