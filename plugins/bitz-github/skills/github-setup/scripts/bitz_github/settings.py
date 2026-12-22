"""合成しない項目と、表示だけの情報の読み取り（規範 02 §2、§3.1、§4）。要求ごとに、読む項目を表に宣言する。"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from urllib.parse import quote

from bitz_github.api import RawReply, split_reply, status_reason, success_json
from bitz_github.reading import PER_PAGE, FieldSpec, Reading, message_of, read_field, read_fields, read_object

_ALERTS_DISABLED = "Vulnerability alerts are disabled."
_ENABLED = {"enabled": True, "disabled": False}

DESCRIPTION, VISIBILITY, FORK_APPROVAL = "description", "visibility", "forkPullRequestApproval"
INFORMATION = (DESCRIPTION, VISIBILITY, FORK_APPROVAL)

# リポジトリの応答から読む項目。統合の方法は、方法の名前をキーにする
REPOSITORY_FIELDS: Mapping[str, FieldSpec] = {
    "branch.deleteAfterMerge": FieldSpec(("delete_branch_on_merge",), bool),
    "security.secretScanning": FieldSpec(("security_and_analysis", "secret_scanning", "status"), str, _ENABLED),
    "security.pushProtection": FieldSpec(
        ("security_and_analysis", "secret_scanning_push_protection", "status"), str, _ENABLED),
    "merge": FieldSpec(("allow_merge_commit",), bool),
    "squash": FieldSpec(("allow_squash_merge",), bool),
    "rebase": FieldSpec(("allow_rebase_merge",), bool),
    DESCRIPTION: FieldSpec(("description",), str, nullable=True),
    VISIBILITY: FieldSpec(("visibility",), str),
}


def _reader(**specs: FieldSpec) -> Callable[[RawReply], dict[str, Reading]]:
    return lambda raw: read_fields(raw, {name.replace("__", "."): spec for name, spec in specs.items()})


def _read_actions(raw: RawReply) -> dict[str, Reading]:
    """Actions が無効なら、許可の範囲によらず `disabled` とする。"""
    fields, reason = read_object(raw)
    if reason is not None:
        return {"actions.allowedActions": Reading(reason=reason)}
    enabled = read_field(fields, FieldSpec(("enabled",), bool))
    if enabled.value is False:
        return {"actions.allowedActions": Reading("disabled")}
    allowed = read_field(fields, FieldSpec(("allowed_actions",), str))
    return {"actions.allowedActions": enabled if enabled.reason is not None else allowed}


def _read_alerts(raw: RawReply) -> dict[str, Reading]:
    """有効なら204、無効なら文面の決まった404が返る。ほかの404は、権限が足りない場合と見分けられない。"""
    reply = split_reply(raw)
    if isinstance(reply, str):
        reading = Reading(reason=reply)
    elif reply.status == 204:
        reading = Reading(True)
    elif reply.status == 404 and message_of(reply) == _ALERTS_DISABLED:
        reading = Reading(False)
    else:
        reading = Reading(reason=status_reason(reply.status))
    return {"security.dependencyAlerts": reading}


@dataclass(frozen=True)
class Source:
    """1つの要求で読む項目。`keys` は項目か情報の名前、`path` は `repos/<owner>/<repo>` の後の部分。"""

    keys: tuple[str, ...]
    path: str
    read: Callable[[RawReply], dict[str, Reading]]


SOURCES = (
    Source(("actions.allowedActions",), "/actions/permissions", _read_actions),
    Source(("actions.defaultPermissions", "actions.canApprovePullRequests"), "/actions/permissions/workflow", _reader(
        actions__defaultPermissions=FieldSpec(("default_workflow_permissions",), str),
        actions__canApprovePullRequests=FieldSpec(("can_approve_pull_request_reviews",), bool))),
    Source(("security.dependencyAlerts",), "/vulnerability-alerts", _read_alerts),
    Source(("security.privateVulnerabilityReporting",), "/private-vulnerability-reporting", _reader(
        security__privateVulnerabilityReporting=FieldSpec(("enabled",), bool))),
    Source((FORK_APPROVAL,), "/actions/permissions/fork-pr-contributor-approval", _reader(
        forkPullRequestApproval=FieldSpec(("approval_policy",), str))),
)


def read_file(raw: RawReply) -> Reading:
    """必須のファイルがあるかを読む。ディレクトリ、リンク、サブモジュールは、ファイルがないものとする。"""
    reply = split_reply(raw)
    if isinstance(reply, str):
        return Reading(reason=reply)
    if reply.status == 404:
        return Reading(False)
    value, reason = success_json(reply)
    if reason is not None:
        return Reading(reason=reason)
    if isinstance(value, list):  # ディレクトリの応答は配列になる
        return Reading(False)
    kind = read_field(value if isinstance(value, dict) else {}, FieldSpec(("type",), str))
    return kind if kind.reason is not None else Reading(kind.value == "file")


# ---------------------------------------------------------------- 要求のパス。`repos/<owner>/<repo>` の後の部分


def paged(path: str, page: int) -> str:
    """一覧の要求に、ページの番号を付ける。応答が示す次のページの URL は使わない。"""
    return f"{path}{'&' if '?' in path else '?'}per_page={PER_PAGE}&page={page}"


def rules_path(branch: str) -> str:
    return f"/rules/branches/{quote(branch, safe='')}"


def ruleset_path(identifier: int) -> str:
    return f"/rulesets/{identifier}?includes_parents=true"


def classic_path(branch: str) -> str:
    return f"/branches/{quote(branch, safe='')}/protection"


def file_path(path: str, commit: str) -> str:
    return f"/contents/{quote(path, safe='/')}?ref={commit}"


def pulls_path(branch: str) -> str:
    return f"/pulls?state=all&base={quote(branch, safe='')}&sort=updated&direction=desc&per_page=10"


def check_runs_path(commit: str) -> str:
    return f"/commits/{commit}/check-runs?filter=latest"


def statuses_path(commit: str) -> str:
    return f"/commits/{commit}/status"
