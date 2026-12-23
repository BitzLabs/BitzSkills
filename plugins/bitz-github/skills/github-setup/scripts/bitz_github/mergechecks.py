"""先頭のコミットのチェックとステータスの判定（規範 04 §4）。"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from bitz_github.findings import Findings
from bitz_github.protection import CHECKS, Protection
from bitz_github.reading import Listing
from bitz_github.reports import designations

PENDING, SUCCESS = "pending", "success"
OPTIONAL_CHECKS = "OPTIONAL-CHECKS"
_SOFT = ("skipped", "neutral")  # 合格だが、動いていないかもしれない結論
_PASSED = (SUCCESS, *_SOFT)


@dataclass(frozen=True)
class Report:
    """チェックかステータスの1件。ステータスには提供元が付かないので、`app` を `None` とする。"""

    name: str
    state: str
    app: int | None = None
    is_status: bool = False

    @property
    def is_passed(self) -> bool:
        return self.state == SUCCESS if self.is_status else self.state in _PASSED


@dataclass(frozen=True)
class NamedStates:
    name: str
    states: tuple[str, ...]


@dataclass(frozen=True)
class ChecksResult:
    required: tuple[NamedStates, ...] = ()
    other: tuple[NamedStates, ...] = ()


def parse_run(element: object) -> Report | None:
    """チェックを読む。終わったのに結論がないものは、形が違うものとする。"""
    if not isinstance(element, dict) or not isinstance(element.get("name"), str) or not isinstance(element.get("status"), str):
        return None
    app = element.get("app")
    number = app.get("id") if isinstance(app, dict) else None
    state = element.get("conclusion") if element["status"] == "completed" else PENDING
    return Report(element["name"], state, number if type(number) is int else None) if isinstance(state, str) else None


def parse_status(element: object) -> Report | None:
    if not isinstance(element, dict) or not all(isinstance(element.get(name), str) for name in ("context", "state")):
        return None
    return Report(element["context"], element["state"], is_status=True)


@dataclass(frozen=True)
class _Demand:
    """必須のチェックの1つの求め。`app` は提供元の指定で、`None` なら指定がない。"""

    name: str
    app: int | None

    @property
    def shown(self) -> str:
        return f"`{self.name}`" if self.app is None else f"`{self.name}`（提供元 {self.app}）"

    def accepts(self, report: Report) -> bool:
        return report.name == self.name and (self.app is None or (not report.is_status and report.app == self.app))

    def cannot_tell(self, report: Report) -> bool:
        """名前は等しいが、提供元が示されていない報告かを返す。"""
        return self.app is not None and report.name == self.name and report.app is None


def _demands(names: Iterable[str], protection: Protection) -> list[_Demand]:
    apps = designations(names, protection)
    return [_Demand(name, app) for name in sorted(apps) for app in sorted(apps[name]) or (None,)]


def _states(names: Iterable[str], reports: Sequence[Report]) -> tuple[NamedStates, ...]:
    return tuple(NamedStates(name, tuple(sorted({report.state for report in reports if report.name == name})))
                 for name in sorted(set(names)))


def _shown_states(name: str, reports: Sequence[Report]) -> str:
    return f"`{name}`（{'、'.join(sorted({report.state for report in reports}))}）"


def _judge_reports(found: Findings, demand: _Demand, reports: Sequence[Report]) -> None:
    """必須のチェックの報告の状態を、終わっていないもの、合格でないもの、動いていないかもしれないものに分ける。"""
    pending = [report for report in reports if report.state == PENDING]
    failed = [report for report in reports if report.state != PENDING and not report.is_passed]
    soft = [report for report in reports if report.is_passed and report.state in _SOFT]
    if pending:
        found.block("CHECK-PENDING", f"必須のチェック {demand.shown} が終わっていない")
    if failed:
        found.block("CHECK-FAILED", f"必須のチェックが合格でない: {_shown_states(demand.name, failed)}")
    if soft:
        found.ask("SKIPPED-CHECKS", f"必須のチェックが動いていないかもしれない: {_shown_states(demand.name, soft)}")


def judge_checks(policy_names: Iterable[str], protection: Protection, runs: Listing,
                 statuses: Listing) -> tuple[Findings, ChecksResult]:
    """必須のチェックの報告と、必須でないものを分けて判定する。"""
    found = Findings()
    reports: list[Report] = [*runs.items, *statuses.items]
    unread = [f"{name}の一覧: {listing.reason}" for name, listing in (("チェック", runs), ("ステータス", statuses))
              if listing.reason is not None]
    unknown = [f"必須のチェック: {reason}" for reason in protection.reasons(CHECKS)]
    for reason in (*unread, *unknown):
        found.doubt("CHECKS-UNRESOLVED", reason)
    names = {*policy_names, *(name for name, _ in protection.checks)}
    used: set[int] = set()
    for demand in _demands(names, protection):
        matched = [index for index, report in enumerate(reports) if demand.accepts(report)]
        used.update(matched)
        if matched:
            _judge_reports(found, demand, [reports[index] for index in matched])
        elif any(demand.cannot_tell(report) for report in reports):
            found.doubt("CHECKS-UNRESOLVED", f"必須のチェック {demand.shown} の提供元を確かめられない")
        elif not unread:
            found.block("CHECK-MISSING", f"必須のチェック {demand.shown} の報告がない")
    others = [report for index, report in enumerate(reports) if index not in used and not report.is_passed]
    for name in sorted({report.name for report in others}):
        states = _shown_states(name, [report for report in others if report.name == name])
        found.ask(OPTIONAL_CHECKS, f"必須でないチェックが、終わっていないか合格でない: {states}")
    if not names and not unknown:
        found.ask("NO-CI", "必須のチェックが1つもない")
    if not reports and not unread:
        found.ask("NO-CI", "先頭のコミットに、チェックもステータスもない")
    taken = [reports[index] for index in used]
    return found, ChecksResult(_states(names, taken), _states((report.name for report in others), others))
