"""設定のチェックの試験で使う、`gh api -i` の応答。形は GitHub の REST API の応答に合わせ、使わない項目も少し含める。

既定の応答は、方針 `POLICY` とすべて一致する。試験ごとに、要求のパスを指定して置き換える。
"""

from __future__ import annotations

from github_harness import COMMIT, HEAD, POLICY as POLICY_ENDPOINT, REPOSITORY, SECRET, head, http, policy_file

UPGRADE = "Upgrade to GitHub Pro or make this repository public to enable this feature."
PULL_1, PULL_2 = "3" * 40, "4" * 40

RULES = f"{REPOSITORY}/rules/branches/main?per_page=100&page=1"
RULESET = f"{REPOSITORY}/rulesets/11?includes_parents=true"
CLASSIC = f"{REPOSITORY}/branches/main/protection"
ACTIONS = f"{REPOSITORY}/actions/permissions"
WORKFLOW = f"{REPOSITORY}/actions/permissions/workflow"
ALERTS = f"{REPOSITORY}/vulnerability-alerts"
REPORTING = f"{REPOSITORY}/private-vulnerability-reporting"
LABELS = f"{REPOSITORY}/labels?per_page=100&page=1"
PULLS = f"{REPOSITORY}/pulls?state=all&base=main&sort=updated&direction=desc&per_page=10"
FORK = f"{REPOSITORY}/actions/permissions/fork-pr-contributor-approval"

POLICY = """\
schemaVersion = "1.0"

[branch]
allowForcePush = false
allowDeletion = false
bypassActors = []
deleteAfterMerge = true

[merge]
methods = ["merge", "rebase"]
requirePullRequest = true
requireUpToDate = true
requiredApprovals = 0
requiredChecks = ["test", "lint"]

[actions]
defaultPermissions = "read"
canApprovePullRequests = false
allowedActions = "all"

[security]
secretScanning = true
pushProtection = true
dependencyAlerts = true
privateVulnerabilityReporting = true

[files]
required = ["LICENSE", ".github/pull_request_template.md"]

[issue.labels]
bug = "bug"
needsTriage = "needs-triage"
"""


def page(path: str, number: int) -> str:
    return f"{path.removesuffix('&page=1')}&page={number}"


def checks_endpoint(commit: str, number: int = 1) -> str:
    return f"{REPOSITORY}/commits/{commit}/check-runs?filter=latest&per_page=100&page={number}"


def statuses_endpoint(commit: str, number: int = 1) -> str:
    return f"{REPOSITORY}/commits/{commit}/status?per_page=100&page={number}"


def file_endpoint(path: str, commit: str = COMMIT) -> str:
    return f"{REPOSITORY}/contents/{path}?ref={commit}"


def listed(body: object, *, more: bool = False) -> dict:
    """一覧の1ページ。続きがあれば、`Link` ヘッダーを付ける。リンクの URL は、たどれば試験の誤りになるものとする。"""
    reply = http(200, body)
    if more:
        link = '<https://api.github.com/never-follow?page=999>; rel="next", <https://api.github.com/x?page=9>; rel="last"'
        reply["stdout"] = reply["stdout"].replace("\nContent-Type", f"\nLink: {link}\r\nContent-Type", 1)
    return reply


def message(status: int, text: str = SECRET) -> dict:
    return http(status, {"message": text, "documentation_url": SECRET, "status": str(status)})


def repository_body(**changes: object) -> dict:
    """リポジトリの応答の本文。値に `None` を渡した項目は省く（権限が足りない場合の形）。"""
    body = {
        "id": 1, "full_name": "owner/repo", "default_branch": "main", "fork": False, "private": False,
        "description": "説明", "visibility": "public", "delete_branch_on_merge": True,
        "allow_merge_commit": True, "allow_squash_merge": True, "allow_rebase_merge": True,
        "security_and_analysis": {"secret_scanning": {"status": "enabled"},
                                  "secret_scanning_push_protection": {"status": "enabled"},
                                  "dependabot_security_updates": {"status": "disabled"}}, **changes}
    return {name: value for name, value in body.items() if value is not None}


def rule(kind: str, identifier: int = 11, source: str = "Repository", **parameters: object) -> dict:
    found = {"type": kind, "ruleset_source_type": source, "ruleset_source": "owner/repo", "ruleset_id": identifier}
    return {**found, "parameters": parameters} if parameters else found


def pull_request_rule(count: int = 0, *, identifier: int = 11, source: str = "Repository", **changes: object) -> dict:
    return rule("pull_request", identifier, source, required_approving_review_count=count, dismiss_stale_reviews_on_push=False,
                allowed_merge_methods=["merge", "rebase"], **changes)


def checks_rule(*names: str, strict: bool = True, app: int | None = None, identifier: int = 11,
                source: str = "Repository") -> dict:
    checks = [{"context": name, **({} if app is None else {"integration_id": app})} for name in names]
    return rule("required_status_checks", identifier, source, required_status_checks=checks,
                strict_required_status_checks_policy=strict, do_not_enforce_on_create=False)


def default_rules() -> list[dict]:
    return [rule("deletion"), rule("non_fast_forward"), pull_request_rule(), checks_rule("test", "lint")]


def ruleset(*actors: dict) -> dict:
    return http(200, {"id": 11, "name": "main", "enforcement": "active", "bypass_actors": list(actors)})


def classic_body(*, enforce_admins: bool = True, force: bool = False, deletions: bool = False, linear: bool = False,
                 **changes: object) -> dict:
    """従来のブランチ保護の応答の本文。`required_*` の項目は、設定した場合だけ現れる。"""
    enabled = {"enforce_admins": enforce_admins, "allow_force_pushes": force, "allow_deletions": deletions,
               "required_linear_history": linear, "required_signatures": False, "block_creations": False,
               "required_conversation_resolution": False, "lock_branch": False, "allow_fork_syncing": False}
    return {"url": SECRET, **{name: {"enabled": value} for name, value in enabled.items()}, **changes}


def classic_reviews(count: int = 0, **allowances: list) -> dict:
    found: dict = {"url": SECRET, "required_approving_review_count": count, "dismiss_stale_reviews": False,
                   "require_code_owner_reviews": False}
    if allowances:
        found["bypass_pull_request_allowances"] = {"users": [], "teams": [], "apps": [], **allowances}
    return {"required_pull_request_reviews": found}


def classic_checks(*names: str, strict: bool = True, app: int | None = None) -> dict:
    return {"required_status_checks": {"strict": strict, "contexts": list(names),
                                       "checks": [{"context": name, "app_id": app} for name in names]}}


NOT_PROTECTED = message(404, "Branch not protected")
CLASSIC_FAILURES = (
    (message(403, "Resource not accessible by integration"), "権限不足"),
    (message(403, f"API rate limit exceeded for {SECRET}."), "レート制限"),
    (message(404, "Not Found"), "存在を確認できない"),
)


def labels(*names: str) -> list[dict]:
    return [{"id": index, "name": name, "color": "ffffff", "description": SECRET} for index, name in enumerate(names)]


def pulls(*commits: str) -> list[dict]:
    return [{"number": index, "title": SECRET, "head": {"ref": "x", "sha": commit}} for index, commit in enumerate(commits)]


def check_runs(*names: str, app: int = 15368) -> dict:
    return {"total_count": len(names), "check_runs": [
        {"name": name, "status": "completed", "conclusion": "failure", "app": {"id": app, "slug": "x"}} for name in names]}


def statuses(*names: str) -> dict:
    return {"state": "failure", "total_count": len(names),
            "statuses": [{"context": name, "state": "failure", "description": SECRET} for name in names]}


def settings_routes(policy: str = POLICY, **changes: dict) -> dict[str, dict]:
    """方針 `POLICY` とすべて一致する設定の応答。"""
    return {
        REPOSITORY: http(200, repository_body()), HEAD: head(), POLICY_ENDPOINT: policy_file(policy),
        RULES: listed(default_rules()), RULESET: ruleset(), CLASSIC: NOT_PROTECTED,
        ACTIONS: http(200, {"enabled": True, "allowed_actions": "all"}),
        WORKFLOW: http(200, {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": False}),
        ALERTS: {"stdout": "HTTP/2.0 204 No Content\r\n\r\n", "stderr": "", "exit": 0, "sleep": 0},
        REPORTING: http(200, {"enabled": True}), LABELS: listed(labels("bug", "needs-triage")),
        file_endpoint("LICENSE"): http(200, {"type": "file", "content": ""}),
        file_endpoint(".github/pull_request_template.md"): http(200, {"type": "file", "content": ""}),
        PULLS: listed(pulls(PULL_1)), checks_endpoint(PULL_1): listed(check_runs("test", "lint")),
        statuses_endpoint(PULL_1): listed(statuses()), FORK: http(200, {"approval_policy": "first_time_contributors"}),
        **changes,
    }
