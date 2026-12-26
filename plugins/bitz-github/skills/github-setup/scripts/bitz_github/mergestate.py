"""統合の前の確認のための、GitHub の状態の取得（外殻。規範 04 §2）。

PR と既定のブランチの先頭は、始めと終わりの2回読む。始めの値は呼び出し側が渡し、終わりの値は、ほかをすべて読んだ後にここで読む。
"""

from __future__ import annotations

from collections.abc import Mapping

from bitz_github import api, settings
from bitz_github.collect import Requests
from bitz_github.compare import Snapshot, repository_methods
from bitz_github.mergechecks import parse_run, parse_status
from bitz_github.mergereviews import deciders
from bitz_github.mergerules import MergeQuestion, MergeState
from bitz_github.problem import Problem
from bitz_github.protection import classic, parse_rule, rulesets
from bitz_github.pulls import (
    PullRequest, compare_path, counted, counted_by_reply, parse_commit, parse_file, parse_review, permission_path,
    pull_path, read_behind, read_permission, read_pull,
)
from bitz_github.reading import Listing, Reading, read_fields


class MergeReader(Requests):
    """1つの PR の状態を読む。"""

    def __init__(self, question: MergeQuestion):
        super().__init__(question.repository)
        self._question = question
        self._path = pull_path(question.number)

    def pull(self) -> PullRequest | Problem:
        return read_pull(self.get(self._path), self._question.number)

    def state(self, first: PullRequest, repository: api.RawReply) -> MergeState:
        """`first` は始めに読んだ PR、`repository` は対象を確かめたときの応答。"""
        question = self._question
        reviews = self.list(f"{self._path}/reviews", parse_review)
        parts = {
            "behind": read_behind(self.get(compare_path(question.base_commit, first.head))),
            "commits": counted(self.list(f"{self._path}/commits", parse_commit), first.commits),
            "files": counted(self.list(f"{self._path}/files", parse_file), first.changed_files),
            "permissions": self._permissions(reviews, first.author),
            "runs": counted_by_reply(self.list(settings.check_runs_path(first.head), parse_run, "check_runs")),
            "statuses": counted_by_reply(self.list(settings.statuses_path(first.head), parse_status, "statuses")),
            "rulesets": rulesets(self.list(settings.rules_path(question.default_branch), parse_rule), {}),
            "classic": classic(self.get(settings.classic_path(question.default_branch))),
            "methods": repository_methods(Snapshot(read_fields(repository, settings.REPOSITORY_FIELDS))),
        }
        return MergeState(first, self._last_pull(), self._last_base(), reviews=reviews, **parts)  # type: ignore[arg-type]

    def _permissions(self, reviews: Listing, author: str | None) -> Mapping[str, Reading]:
        return {login: read_permission(self.get(permission_path(login))) for login in deciders(reviews, author)}

    def _last_pull(self) -> Reading:
        last = self.pull()
        return Reading(reason=last.message) if isinstance(last, Problem) else Reading(last)

    def _last_base(self) -> Reading:
        branch = self._question.default_branch
        commit = api.read_head_commit(self.get(api.branch_path(branch)), branch)
        return Reading(commit) if isinstance(commit, str) else Reading(reason=commit.message)
