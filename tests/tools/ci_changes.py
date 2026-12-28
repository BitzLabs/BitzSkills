#!/usr/bin/env python3
"""PR の変更範囲を判定し、軽量整合検査経路へ切り替えるかを決める（ADR-107 / ADR-109 / ADR-119）。

`pull_request` で起動した CI に限り、第 1 親（既定では `HEAD^1`）から `HEAD` までの
変更エントリ（パスとファイルモード）を Git から取得する。既定の `HEAD^1` と `HEAD` を
使う場合は `HEAD^2` の存在も検証し、2 親のマージコミットであることを確かめる。

変更エントリが 1 件以上あり、すべてのエントリが `.spec/bitz.yaml`・`.spec/technical/` 配下・
`.spec/decisions/` 配下を除く `.spec/` 配下、または単一ワークスペースの
`bitz-sdd doc build`（`outputDir: docs`）が管理・生成する 9 種の安全な相対パスであり、
かつ変更前後のファイルモードが通常ファイルまたは不在（`000000`・`100644`・`100755`）であるときだけ
軽量経路（`spec_only=true`、`run_full=false`）と判定する。
`.spec/technical/` と `.spec/decisions/` は、適合 fixture の監査と、軽量経路で動かない試験が読むので、
1 件でも変われば通常経路とする（ADR-119）。

`pull_request` 以外のイベントでは Git 差分を参照せず、安全側として通常の全件実行
（`spec_only=false`、`run_full=true`）を返す。
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys

GIT_TIMEOUT = 120
SUMMARY_PATH_LIMIT = 20

# 軽量経路で許容するファイルモード（不在、通常ファイル、実行可能通常ファイル）。
# シンボリックリンク（`120000`）やサブモジュール（`160000`）は安全側で除外する。
ALLOWED_FILE_MODES = frozenset({"000000", "100644", "100755"})

# `.spec/` 直下の置き場のうち、適合 fixture の監査と試験が読むので軽量経路の対象から外すもの（ADR-119）。
FULL_RUN_SPEC_DIRS = frozenset({"technical", "decisions"})

# `bitz-sdd doc build`（`outputDir: docs`）が管理・生成する固定ファイル 6 種（ADR-109）。
DOC_BUILD_FIXED_FILES = frozenset(
    {
        "docs/.bitz-doc-manifest.json",
        "docs/README.md",
        "docs/glossary.md",
        "docs/traceability.md",
        "docs/roadmap.md",
        "docs/review-dashboard.md",
    }
)
# `bitz-sdd doc build` が直下に単一 `.md` ファイルを生成するディレクトリ 3 種（ADR-109）。
DOC_BUILD_MD_DIRS = frozenset({"book", "specs", "archive"})

_HEX_COMMIT_RE = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")
_OCTAL_MODE_RE = re.compile(r"^[0-7]{6}$")

# 利用者の環境変数のうち、差分の出力を変えうるもの。Git を起動するときに除く。
_GIT_ENV_REMOVED = (
    "GIT_EXTERNAL_DIFF",
    "GIT_DIFF_OPTS",
    "GIT_DIFF_PATH_COUNTER",
    "GIT_DIFF_PATH_TOTAL",
)


class GitError(Exception):
    """Git コマンドの起動、リビジョンの解決、または差分の読取りに失敗した。"""


@dataclass(frozen=True)
class ChangeEntry:
    """`git diff --raw --no-renames -z` から取得した 1 件の変更エントリ。"""

    old_mode: str
    new_mode: str
    status: str
    path: str


@dataclass(frozen=True)
class ChangeDecision:
    """CI の変更範囲の判定結果。"""

    spec_only: bool
    run_full: bool
    event_name: str
    changed_paths: tuple[str, ...]


@dataclass(frozen=True)
class EvaluationResult:
    """判定結果と基準コミットの組。"""

    decision: ChangeDecision
    base_sha: str


def _has_control_char(text: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 0x7F for ch in text)


def _safe_relative_parts(path: str) -> list[str] | None:
    if not path or path.startswith("/") or "\\" in path:
        return None
    if _has_control_char(path):
        return None
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return None
    return parts


def is_doc_build_managed_path(path: str) -> bool:
    """パスが `bitz-sdd doc build`（`outputDir: docs`）の管理対象パス 9 種かを判定する（ADR-109）。"""
    parts = _safe_relative_parts(path)
    if parts is None:
        return False
    if path in DOC_BUILD_FIXED_FILES:
        return True
    if len(parts) == 3 and parts[0] == "docs" and parts[1] in DOC_BUILD_MD_DIRS:
        filename = parts[2]
        return filename.endswith(".md") and len(filename) > len(".md")
    return False


def is_spec_only_path(path: str) -> bool:
    """パスが軽量経路の対象かを判定する（ADR-107 / ADR-109 / ADR-119）。

    対象は、`.spec/bitz.yaml`・`.spec/technical/` 配下・`.spec/decisions/` 配下を除く `.spec/` 配下と、
    `doc build` 管理対象パス 9 種。2 つの置き場そのもののパス（ファイルかリンクに替えた変更）も対象にしない。
    """
    parts = _safe_relative_parts(path)
    if parts is None:
        return False
    if parts[0] == ".spec":
        return len(parts) >= 2 and parts[1] not in FULL_RUN_SPEC_DIRS and parts != [".spec", "bitz.yaml"]
    return is_doc_build_managed_path(path)


def is_allowed_file_mode(mode: str) -> bool:
    """ファイルモードが軽量経路で許容する通常ファイルまたは不在かを判定する。"""
    return mode in ALLOWED_FILE_MODES


def is_spec_only_entry(entry: ChangeEntry) -> bool:
    """変更エントリのパスと変更前後のファイルモードが軽量経路の条件を満たすかを判定する。"""
    return (
        is_allowed_file_mode(entry.old_mode)
        and is_allowed_file_mode(entry.new_mode)
        and is_spec_only_path(entry.path)
    )


def classify_change_entries(
    entries: Sequence[ChangeEntry],
    *,
    event_name: str,
) -> ChangeDecision:
    """イベント名と変更エントリ一覧から、軽量経路か通常経路かを判定する。"""
    changed_paths = tuple(entry.path for entry in entries)
    if event_name != "pull_request":
        return ChangeDecision(
            spec_only=False,
            run_full=True,
            event_name=event_name,
            changed_paths=changed_paths,
        )
    spec_only = bool(entries) and all(is_spec_only_entry(entry) for entry in entries)
    return ChangeDecision(
        spec_only=spec_only,
        run_full=not spec_only,
        event_name=event_name,
        changed_paths=changed_paths,
    )


def classify_changes(paths: Sequence[str], *, event_name: str) -> ChangeDecision:
    """イベント名と通常ファイルの変更パス一覧から、軽量経路か通常経路かを判定する。"""
    entries = tuple(
        ChangeEntry(old_mode="100644", new_mode="100644", status="M", path=path)
        for path in paths
    )
    return classify_change_entries(entries, event_name=event_name)


def _git_environment() -> dict[str, str]:
    env = dict(os.environ)
    for key in _GIT_ENV_REMOVED:
        env.pop(key, None)
    return env


def _run_git(repo_root: Path, args: Sequence[str]) -> bytes:
    command = ["git", *args]
    try:
        completed = subprocess.run(
            command,
            cwd=repo_root,
            env=_git_environment(),
            capture_output=True,
            timeout=GIT_TIMEOUT,
        )
    except OSError as error:
        raise GitError(f"`git {args[0]}` を起動できません: {error}") from None
    except subprocess.TimeoutExpired:
        raise GitError(f"`git {args[0]}` が {GIT_TIMEOUT} 秒以内に終了しませんでした") from None

    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        suffix = f": {detail}" if detail else ""
        raise GitError(
            f"`git {args[0]}` が終了コード {completed.returncode} で失敗しました{suffix}"
        )
    return completed.stdout


def resolve_commit(repo_root: Path, revision: str, *, label: str) -> str:
    """リビジョンをコミット ID（40 桁または 64 桁の 16 進文字列）へ解決する。"""
    if not revision or revision.startswith("-") or _has_control_char(revision):
        raise GitError(f"リビジョン `{label}` が不正です: {revision!r}")
    raw = _run_git(
        repo_root,
        ["rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}"],
    )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise GitError(f"`git rev-parse` の出力を UTF-8 として解釈できません: {error}") from None
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) != 1 or not _HEX_COMMIT_RE.fullmatch(lines[0]):
        raise GitError(
            f"`git rev-parse` の出力が有効なコミット ID ではありません（`{label}`）: {text!r}"
        )
    return lines[0]


def resolve_base_commit(repo_root: Path, base: str) -> str:
    """基準リビジョン `base` をコミット ID へ解決する。"""
    return resolve_commit(repo_root, base, label="base")


def parse_raw_diff_z(raw: bytes) -> list[ChangeEntry]:
    """`git diff --raw --no-renames -z` の出力バイト列を `ChangeEntry` の一覧へ解析する。"""
    if not raw:
        return []
    if not raw.endswith(b"\x00"):
        raise GitError("`git diff --raw -z` の出力が NUL で終端されていません")
    tokens = raw[:-1].split(b"\x00")
    if len(tokens) % 2 != 0:
        raise GitError(f"`git diff --raw -z` の出力トークン数が不正です: {len(tokens)}")

    entries: list[ChangeEntry] = []
    for index in range(0, len(tokens), 2):
        try:
            header = tokens[index].decode("utf-8")
            path = tokens[index + 1].decode("utf-8")
        except UnicodeDecodeError as error:
            raise GitError(f"`git diff --raw -z` の出力を UTF-8 として解釈できません: {error}") from None

        if not header.startswith(":"):
            raise GitError(f"`git diff --raw -z` のヘッダー形式が不正です: {header!r}")
        fields = header[1:].split()
        if len(fields) != 5:
            raise GitError(f"`git diff --raw -z` のヘッダー項目数が不正です: {header!r}")
        old_mode, new_mode, _old_oid, _new_oid, status = fields
        if not _OCTAL_MODE_RE.fullmatch(old_mode) or not _OCTAL_MODE_RE.fullmatch(new_mode):
            raise GitError(f"`git diff --raw -z` のファイルモードが不正です: {header!r}")
        if not status or status[0] in ("R", "C"):
            raise GitError(f"`--no-renames` 下で想定外のステータスを受け取りました: {header!r}")
        if not path:
            raise GitError("`git diff --raw -z` に空のパスが含まれています")

        entries.append(
            ChangeEntry(
                old_mode=old_mode,
                new_mode=new_mode,
                status=status,
                path=path,
            )
        )
    return entries


def changed_entries_from_git(repo_root: Path, base: str, head: str) -> list[ChangeEntry]:
    """`base` から `head` までの変更エントリ一覧を Git から NUL 区切りで取得する。"""
    if not base or not head or base.startswith("-") or head.startswith("-") or _has_control_char(base) or _has_control_char(head):
        raise GitError("比較対象のリビジョン `base` または `head` が不正です")
    raw = _run_git(
        repo_root,
        [
            "-c",
            "core.quotepath=false",
            "diff",
            "--raw",
            "--no-renames",
            "-z",
            base,
            head,
            "--",
        ],
    )
    return parse_raw_diff_z(raw)


def changed_paths_from_git(repo_root: Path, base: str, head: str) -> list[str]:
    """`base` から `head` までの変更パス一覧を Git から取得する。"""
    return [entry.path for entry in changed_entries_from_git(repo_root, base, head)]


def evaluate_changes(
    repo_root: Path,
    *,
    event_name: str,
    base: str = "HEAD^1",
    head: str = "HEAD",
) -> EvaluationResult:
    """イベントに応じて変更範囲を評価する。

    `pull_request` 以外では Git を呼び出さず、安全側として通常経路を返す。
    `pull_request` で既定の `HEAD^1`・`HEAD` を比較する場合は、`HEAD^2` の存在も検証して
    2 親のマージコミットであることを確かめる。
    """
    if event_name != "pull_request":
        decision = classify_change_entries((), event_name=event_name)
        return EvaluationResult(decision=decision, base_sha="")

    head_sha = resolve_commit(repo_root, head, label="head")
    base_sha = resolve_commit(repo_root, base, label="base")
    if base == "HEAD^1" and head == "HEAD":
        resolve_commit(repo_root, "HEAD^2", label="head^2")

    entries = changed_entries_from_git(repo_root, base_sha, head_sha)
    decision = classify_change_entries(entries, event_name=event_name)
    return EvaluationResult(decision=decision, base_sha=base_sha)


def _format_bool(value: bool) -> str:
    return "true" if value else "false"


def _escape_character(ch: str) -> str:
    code = ord(ch)
    if code <= 0xFF:
        return f"\\x{code:02x}"
    return f"\\u{code:04x}" if code <= 0xFFFF else f"\\U{code:08x}"


def _format_code_span(text: str) -> str:
    """PR の作成者が決める文字列を、要約 Markdown の1つのコードスパンにする。

    バッククォートと、`str.isprintable` が偽の文字（改行を含む制御文字、双方向の制御文字、行の区切りの文字など）を
    `\\xNN` などの形に替える。中にバッククォートが残らないので、囲みは常に1つでよい。
    """
    return "`" + "".join(_escape_character(ch) if ch == "`" or not ch.isprintable() else ch for ch in text) + "`"


def format_log(payload: dict[str, object]) -> str:
    """CI のログに出す JSON。値を変えずに、表示を崩す文字と、ランナーが命令の印とみなす `##[` を、`\\uXXXX` の形にする。"""
    return json.dumps(payload, ensure_ascii=True, indent=2).replace("##[", "##\\u005b")


def format_github_output(result: EvaluationResult) -> str:
    """GitHub Actions の `GITHUB_OUTPUT` へ追記するテキストを整形する。"""
    decision = result.decision
    lines = [
        f"spec_only={_format_bool(decision.spec_only)}",
        f"run_full={_format_bool(decision.run_full)}",
        f"base_sha={result.base_sha}",
        f"changed_count={len(decision.changed_paths)}",
    ]
    return "\n".join(lines) + "\n"


def format_github_summary(result: EvaluationResult) -> str:
    """GitHub Actions の `GITHUB_STEP_SUMMARY` へ追記する要約 Markdown を整形する。"""
    decision = result.decision
    route_label = (
        "軽量整合検査（`spec_only=true`、`run_full=false`）"
        if decision.spec_only
        else "通常経路（`spec_only=false`、`run_full=true`）"
    )
    lines = [
        "### 変更範囲の判定（ADR-107 / ADR-109 / ADR-119）",
        "",
        f"- イベント: {_format_code_span(decision.event_name)}",
        f"- 判定結果: {route_label}",
    ]
    if result.base_sha:
        lines.append(f"- 基準コミット: {_format_code_span(result.base_sha)}")
    lines.append(f"- 変更ファイル数: {len(decision.changed_paths)} 件")
    lines.append("")

    if decision.changed_paths:
        shown = decision.changed_paths[:SUMMARY_PATH_LIMIT]
        lines.append("#### 変更パス一覧")
        lines.append("")
        for path in shown:
            lines.append(f"- {_format_code_span(path)}")
        remaining = len(decision.changed_paths) - len(shown)
        if remaining > 0:
            lines.append(f"- ほか {remaining} 件（表示上限 {SUMMARY_PATH_LIMIT} 件）")
    elif decision.event_name != "pull_request":
        lines.append("`pull_request` 以外のイベントのため、Git 差分を参照せず通常経路を実行する。")
    else:
        lines.append("変更ファイルが 0 件のため、安全側として通常経路を実行する。")

    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="PR の変更範囲を判定し、軽量整合検査経路へ切り替えるかを決める（ADR-107 / ADR-109 / ADR-119）。"
    )
    parser.add_argument("--event", required=True, help="GitHub Actions のイベント名（`github.event_name`）")
    parser.add_argument("--repo", type=Path, default=Path("."), help="対象リポジトリのルート（既定値: `.`）")
    parser.add_argument("--base", default="HEAD^1", help="比較元の基準リビジョン（既定値: `HEAD^1`）")
    parser.add_argument("--head", default="HEAD", help="比較先のリビジョン（既定値: `HEAD`）")
    parser.add_argument("--github-output", type=Path, help="`GITHUB_OUTPUT` へ追記するファイルパス")
    parser.add_argument("--github-summary", type=Path, help="`GITHUB_STEP_SUMMARY` へ追記するファイルパス")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.event:
        print("エラー: `--event` には空でないイベント名を指定してください", file=sys.stderr)
        return 1

    try:
        result = evaluate_changes(
            args.repo,
            event_name=args.event,
            base=args.base,
            head=args.head,
        )
        # 要約への書込み失敗時に不完全な出力を残さないよう、`--github-summary` を先に書く。
        if args.github_summary is not None:
            with args.github_summary.open("a", encoding="utf-8") as summary_file:
                summary_file.write(format_github_summary(result))
        if args.github_output is not None:
            with args.github_output.open("a", encoding="utf-8") as output_file:
                output_file.write(format_github_output(result))
    except (GitError, OSError) as error:
        print(f"エラー: 変更範囲の判定に失敗しました: {error}", file=sys.stderr)
        return 1

    payload = {
        "event": result.decision.event_name,
        "spec_only": result.decision.spec_only,
        "run_full": result.decision.run_full,
        "base_sha": result.base_sha,
        "changed_count": len(result.decision.changed_paths),
        "changed_paths": list(result.decision.changed_paths),
    }
    print(format_log(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
