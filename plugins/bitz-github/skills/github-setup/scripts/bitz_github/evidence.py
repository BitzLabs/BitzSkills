"""統合の証拠の合成（規範 05 §3）。履歴と PR のそれぞれを、ある、ない、確かめられない、のどれかとする。

同じ変更のコミットが起点にあるかは、差分から推測しない（ADR-111 の Decision 8）。
"""

from __future__ import annotations

from dataclasses import dataclass

from bitz_github.pulls import AssociatedPull
from bitz_github.reading import NOT_READ, Listing, Reading


@dataclass(frozen=True)
class Evidence:
    """`ancestor` の値は、履歴の証拠の有無。`pulls` の値は、証拠になった PR の番号の並び（なければ空）。"""

    ancestor: Reading = NOT_READ
    pulls: Reading = NOT_READ

    @property
    def merged(self) -> bool:
        """どちらかの証拠があるか。もう一方を確かめられなくてもよい。"""
        return self.ancestor.value is True or bool(self.pulls.value)

    @property
    def absent(self) -> bool:
        """どちらも調べられ、どちらもないか。"""
        return self.ancestor.reason is None and self.pulls.reason is None and not self.merged


def ancestor_evidence(base: str, present: Reading, contained: Reading, shallow: Reading) -> Reading:
    """履歴の証拠。

    `present` は起点 `base` が手元にあるか、`contained` は対象の先頭が起点か起点の祖先であるか、`shallow` は浅い履歴かどうか。
    浅い履歴では、祖先であることは確かだが、祖先でないことは確かめられない。
    """
    if present.reason is not None:
        return present
    if not present.value:
        return Reading(reason=f"起点のコミット {base} が手元にない。取得が要る")
    if contained.reason is not None or contained.value:
        return contained
    if shallow.reason is not None:
        return shallow
    if shallow.value:
        return Reading(reason="手元の履歴が浅く、祖先でないと確かめられない。履歴の取得が要る")
    return Reading(False)


def pull_evidence(pulls: Listing, repository: str, default_branch: str, tip: str) -> Reading:
    """PR の証拠。先頭のブランチの名前と、フォークかどうかは問わない。先頭のコミットが等しければ、中身が同じためである。"""
    def proves(pull: AssociatedPull) -> bool:
        return (pull.merged and pull.head == tip and pull.base == default_branch
                and pull.base_repository.lower() == repository.lower())

    numbers = tuple(sorted({pull.number for pull in pulls.items if proves(pull)}))
    if not numbers and pulls.reason is not None:
        return Reading(reason=pulls.reason)
    return Reading(numbers)
