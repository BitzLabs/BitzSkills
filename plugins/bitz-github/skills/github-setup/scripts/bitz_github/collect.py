"""GitHub の設定の取得（外殻）。要求のパスと応答の解釈は純粋核に任せ、ここでは順に `gh` を起動する。

期待値のない項目だけに使う要求は送らない。ラベル、ルール、従来の保護、表示だけの情報は、いつも読む（規範 02 §4）。
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

from bitz_github import api, ghclient, settings
from bitz_github.compare import REPORTED, Snapshot
from bitz_github.protection import Protection, classic, combine, parse_rule, ruleset_bypass, ruleset_ids, rulesets
from bitz_github.reading import Listing, Reading, first_page_only, listing, next_page, read_fields, read_page, text_member
from bitz_github.reports import (
    CommitReports, Evidence, designation_reasons, designations, parse_check_run, parse_pull, unreported,
)


class GhUnavailable(Exception):
    """途中で `gh` を起動できなくなったことを表す。"""


class Requests:
    """1つのリポジトリへの GET の要求。"""

    def __init__(self, repository: str):
        self._base = api.repository_endpoint(repository)

    def get(self, path: str) -> api.RawReply:
        raw = ghclient.get(self._base + path)
        if raw.outcome == api.UNAVAILABLE:
            raise GhUnavailable
        return raw

    def list(self, path: str, parse: Callable[[object], object | None], member: str | None = None,
             *, protection: bool = False) -> Listing:
        pages = []
        while (page := next_page(pages)) is not None:
            pages.append(read_page(self.get(settings.paged(path, page)), member, protection=protection))
        return listing(pages, parse)

    def rules(self, branch: str) -> Listing:
        return self.list(settings.rules_path(branch), parse_rule, protection=True)

    def branches(self) -> Listing:
        """ブランチの名前の一覧（規範 03 §2）。"""
        return self.list("/branches", text_member("name"))


class Collector(Requests):
    """1つのリポジトリの設定を読む。`expected` は、項目ごとの期待値。"""

    def __init__(self, repository: str, branch: str, expected: Mapping[str, object]):
        super().__init__(repository)
        self._branch = branch
        self._expected = expected

    def snapshot(self, repository: api.RawReply, commit: Reading) -> Snapshot:
        """`repository` は対象を確かめたときの応答、`commit` は既定のブランチの先頭のコミット。"""
        values = read_fields(repository, settings.REPOSITORY_FIELDS)
        for source in settings.SOURCES:
            if any(key in self._expected or key in settings.INFORMATION for key in source.keys):
                values |= source.read(self.get(source.path))
        labels = self.list("/labels", text_member("name"))
        rules = self._rulesets()
        protection = classic(self.get(settings.classic_path(self._branch)))
        return Snapshot(values, self._files(commit), labels, rules, protection, self._evidence([rules, protection]))

    def _rulesets(self) -> Protection:
        rules = self.rules(self._branch)
        wanted = ruleset_ids(rules) if "branch.bypassActors" in self._expected else []
        return rulesets(rules, {number: ruleset_bypass(self.get(settings.ruleset_path(number))) for number in wanted})

    def _files(self, commit: Reading) -> dict[str, Reading]:
        paths = self._expected.get("files.required", [])
        if commit.reason is not None:
            return dict.fromkeys(paths, commit)  # type: ignore[call-overload]
        return {path: settings.read_file(self.get(settings.file_path(path, str(commit.value))))
                for path in paths}  # type: ignore[attr-defined]

    def _evidence(self, mechanisms: list[Protection]) -> Evidence:
        """報告を新しい PR から順に調べる。提供元の指定が分からなければ結果が決まらないので、調べない。"""
        composed = combine(mechanisms)
        names = self._expected.get(REPORTED)
        if names is None or designation_reasons(composed):
            return Evidence()
        required = designations(names, composed)  # type: ignore[arg-type]
        pulls = first_page_only(read_page(self.get(settings.pulls_path(self._branch))), parse_pull)
        commits: list[CommitReports] = []
        for commit in dict.fromkeys(pulls.items):
            commits.append(CommitReports(
                self.list(settings.check_runs_path(commit), parse_check_run, "check_runs"),
                self.list(settings.statuses_path(commit), text_member("context"), "statuses")))
            if not unreported(required, commits):
                break
        return Evidence(pulls, tuple(commits))
