#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "ruamel.yaml==0.19.1", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""PLAN の通過の条件の評価を、規範から独立に書いた計算（03_fixtureの形式 §5.1）。

plugins/bitz-sdd/spec/08_plan_status.md を節の順に書き下し、`plan status`、`plan next`、`lint` の fixture の期待値と突き合わせる。
10_plan_pass.md の §3〜§6（`plan pass`）と §9（`record verify --plan` が選ぶ TASK）も、同じく書き下す。
期待値の書き誤りを、CLI がなくても見つけるためのもので、`bitz_sdd` を import せず、その実装を写さない。規範を改めたら、実装とは別に直す。
期待値と同じ読み方で書くので、規範の読み違いは見つけられない。

計算しないもの（期待値の `diagnostics` から読む）: Core の文書を読めるか（`EXT-CORE-CHECK-FAILED`）、基準版を使えるか（`EXT-BASE-UNAVAILABLE`）、
`lint: clean` の結果（severity が error の診断の有無）。ほかの lint の規則は、fixture の期待値が受け持つ。`plan pass` が書く中身（10 §8）も計算しない。

実行の例:
    uv run fixtures/bitz-sdd/plan_reference.py
    uv run fixtures/bitz-sdd/plan_reference.py --only PLAN-STATUS-GATE-001
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path

import jsonschema
from referencing import Registry, Resource
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
for entry in (str(REPO / "fixtures" / "bitz-sdd"), str(REPO / "fixtures" / "core")):
    if entry not in sys.path:
        sys.path.append(entry)
from conformance import harness  # noqa: E402

PASSED, FAILED, STALE, UNKNOWN = "passed", "failed", "stale", "unknown"
BANDS = ("Q0", "Q1", "Q2", "Q3")
DOCUMENT_DIRS = ("requirements", "technical", "decisions", "tasks")
FILE_MODES = (b"100644", b"100755")
PLAN_FILE = re.compile(r"(PLAN-[0-9]{3,})(-.+)?\.md")
VERIFY_FILE = re.compile(r"verify-([0-9a-f]{40}|[0-9a-f]{64})\.json")
TASK_ID = re.compile(r"TASK-[0-9]{3,}")
PLAN_ID = re.compile(r"PLAN-[0-9]{3,}")
PHASE_ID = re.compile(r"P[1-9][0-9]*")
COMMIT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
CONFIG = ".spec/extensions/bitz-sdd.yaml"
OPERATIONS = ("lint", "plan-status", "plan-next", "plan-pass", "record-verify")
# これより先に止まる error では、評価が行われない（08 §1 の1）。
STOPPED = {"EXT-WORKSPACE-MISSING", "EXT-MULTI-UNSUPPORTED", "EXT-CORE-UNAVAILABLE"}
CONFIRM_RULES = ("EXT-CONFIRM-INVALID", "EXT-CONFIRM-MISSING")  # plan pass の確認の照らし合わせの診断（10 §6）。lint の診断ではない
RULES = ("PLAN-REGRESSION", "PLAN-CHECK-CHANGED", *CONFIRM_RULES)
# 10 §7 の <共通>
DIFF_OPTIONS = ("--ignore-submodules=none", "--text", "--no-ext-diff", "--no-textconv", "--no-renames")


# ---- 文書と記録の読み方 ----


@cache
def validators() -> dict[str, jsonschema.Draft202012Validator]:
    quality = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in (REPO / "plugins/bitz-quality/schemas").glob("*.json")}
    registry = Registry().with_resources([(name, Resource.from_contents(body)) for name, body in quality.items()])
    own = {
        name: json.loads((REPO / "plugins/bitz-sdd/schemas" / name).read_text(encoding="utf-8"))
        for name in ("plan-frontmatter.schema.json", "task-extension.schema.json", "config.schema.json")
    }
    return {name: jsonschema.Draft202012Validator(body, registry=registry) for name, body in {**quality, **own}.items()}


def load_yaml(text: str):
    """スカラーをすべて文字列として読む（01 §5）。読めなければ None。"""
    try:
        return YAML(typ="base").load(text)
    except YAMLError:
        return None


def frontmatter(raw: bytes, *, strip_bom: bool) -> dict | None:
    """フロントマター。Core の文書は先頭の BOM を除いて読む（01 §4.3、§5）。読めなければ None。"""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if text.startswith("﻿"):
        if not strip_bom:
            return None
        text = text[1:]
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        return None
    data = load_yaml("\n".join(lines[1 : lines.index("---", 1)]) + "\n")
    return data if isinstance(data, dict) else None


def real_date(value: str) -> bool:
    try:
        datetime.date(*map(int, value.split("-")))
    except ValueError:
        return False
    return True


def usable_plan(data: dict | None) -> bool:
    """値を使える PLAN（07 §2）。PLAN-PASS-BY だけの違反は妨げない。H1 とファイル名の不一致も妨げない。"""
    if data is None:
        return False
    errors = validators()["plan-frontmatter.schema.json"].iter_errors(data)
    if any(error.schema.get("x-diagnostic") != "PLAN-PASS-BY" for error in errors):
        return False
    names = [phase["id"] for phase in data["phases"]]
    return len(set(names)) == len(names) and all(real_date(p["passed"]["at"]) for p in data["phases"] if "passed" in p)


def valid_task(data: dict) -> bool:
    """TASK-EXT-INVALID でない TASK（07 §5）。"""
    return validators()["task-extension.schema.json"].is_valid(data)


def merge(results: list[str]) -> str:
    """まとめの順（08 §5）。"""
    return next((r for r in (FAILED, STALE, UNKNOWN) if r in results), PASSED)


def strip_slash(path: str) -> str:
    return path[:-1] if path.endswith("/") else path


def under(path: str, directory: str) -> bool:
    return path == directory or path.startswith(directory + "/")


def overlaps(changed: str, path: str) -> bool:
    """パスの当たり（08 §2.4、07 §6.1 の重なり）。"""
    f, p = strip_slash(changed), strip_slash(path)
    return p == "." or f == p or f.startswith(p + "/") or p.startswith(f + "/")


def unique_keys(pairs: list[tuple[str, object]]) -> dict:
    if len({key for key, _ in pairs}) != len(pairs):
        raise ValueError("キーが重複している")
    return dict(pairs)


class Evaluation:
    """1つの作業ツリーの評価。core は Core の文書を読めるか、base_usable は基準版を使えるか（01 §9）。"""

    def __init__(self, root: Path, *, base: str | None, core: bool, base_usable: bool) -> None:
        self.root, self.core, self.base_usable = root, core, base_usable
        top = self.try_git("rev-parse", "--show-toplevel")
        self.prefix = ""  # リポジトリのルートから見たワークスペースのルート
        self.in_git = top is not None
        if top is not None:
            relative = os.path.relpath(root.resolve(), Path(os.fsdecode(top).rstrip("\n")).resolve())
            self.prefix = "" if relative == "." else relative + "/"
        self.docs = self.current_documents() if core else []
        self.plans = self.current_plans()
        self.changed_cache: dict[str, set[str] | None] = {}
        self.raw_changed_cache: dict[str, set[str]] = {}
        self.nested: dict[str, set[str]] = {}
        self.docs_cache: dict[str, list[tuple[str, dict, str]]] = {}
        # 基準版のコミット。空として扱う場合（コミットがない、Git の外）と使えない場合は None。
        self.base = self.resolve(base or "HEAD") if base_usable else None
        self.protected = self.protected_paths()

    # ---- Git ----

    def git(self, *args: str) -> bytes:
        return harness.git(self.root, *args, environment={"GIT_CEILING_DIRECTORIES": tempfile.gettempdir()})

    def try_git(self, *args: str) -> bytes | None:
        try:
            return self.git(*args)
        except subprocess.CalledProcessError:
            return None

    def git_silent(self, *args: str) -> bytes | None:
        """Git を起動し、非0終了または標準エラー出力に何かがあれば None を返す（08 §2.3）。"""
        env = {
            "PATH": os.environ["PATH"],
            "LANG": "C",
            "LC_ALL": "C",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CEILING_DIRECTORIES": tempfile.gettempdir(),
        }
        try:
            completed = subprocess.run(
                ["git", "-c", "core.autocrlf=false", "-c", "core.fileMode=true", *args],
                cwd=self.root,
                env=env,
                capture_output=True,
                timeout=harness.GIT_TIMEOUT_SECONDS,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if completed.returncode != 0 or completed.stderr:
            return None
        return completed.stdout

    def resolve(self, revision: str) -> str | None:
        if not self.in_git:
            return None
        found = self.try_git("rev-parse", "--verify", "-q", revision + "^{commit}")
        return found.decode("ascii").strip() if found else None

    def tree(self, commit: str, *paths: str) -> list[tuple[str, str]]:
        """コミットの木の通常のファイルの (ワークスペースからのパス, blob の ID)。"""
        found = []
        for line in self.git("ls-tree", "-r", "-z", commit, "--", *paths).split(b"\0"):
            if line:
                meta, name = line.split(b"\t", 1)
                mode, _, blob = meta.split()
                if mode in FILE_MODES:
                    found.append((os.fsdecode(name), blob.decode("ascii")))
        return found

    def blob(self, blob: str) -> bytes:
        return self.git("cat-file", "blob", blob)

    # ---- 文書 ----

    def current_documents(self) -> list[tuple[str, dict, str]]:
        """今の版の Core の文書の (種別のディレクトリ, フロントマター, パス)（01 §4.3）。"""
        found = []
        for kind in DOCUMENT_DIRS:
            for path in sorted((self.root / ".spec" / kind).rglob("*.md")):
                data = frontmatter(path.read_bytes(), strip_bom=True)
                if data:
                    found.append((kind, data, path.relative_to(self.root).as_posix()))
        return found

    def documents_at(self, commit: str) -> list[tuple[str, dict, str]]:
        """コミットの木の Core の文書（08 §2.2、01 §9）。読めない文書は、ないものとする。"""
        if commit not in self.docs_cache:
            found = []
            for name, blob in self.tree(commit, *(f".spec/{kind}" for kind in DOCUMENT_DIRS)):
                data = frontmatter(self.blob(blob), strip_bom=True) if name.endswith(".md") else None
                if data:
                    found.append((name.split("/")[1], data, name))
            self.docs_cache[commit] = found
        return self.docs_cache[commit]

    def current_plans(self) -> list[tuple[str, dict | None, str, bool]]:
        """今の版の PLAN ファイルの (ID, フロントマター, パス, 値を使えるか)（07 §1、§2）。"""
        directory = self.root / ".spec/plans"
        found = []
        if directory.is_dir() and not directory.is_symlink():
            for path in sorted(directory.iterdir()):
                match = PLAN_FILE.fullmatch(path.name)
                if match and path.is_file() and not path.is_symlink():
                    data = frontmatter(path.read_bytes(), strip_bom=False)
                    found.append((match.group(1), data, path.relative_to(self.root).as_posix(), usable_plan(data)))
        return found

    def plan_files(self, commit: str) -> list[tuple[str, dict | None]]:
        """コミットの木の .spec/plans/ の直下の PLAN ファイルの (ID, フロントマター)。"""
        found = []
        for name, blob in self.tree(commit, ".spec/plans/"):
            match = PLAN_FILE.fullmatch(posixpath.basename(name))
            if match and posixpath.dirname(name) == ".spec/plans":
                found.append((match.group(1), frontmatter(self.blob(blob), strip_bom=False)))
        return found

    def plan_at(self, commit: str, plan_id: str) -> dict | None:
        """コミットの版の PLAN（08 §6.2 の「基準版の PLAN」）。その ID のファイルがちょうど1つあり、値を使えるもの。"""
        found = [data for name, data in self.plan_files(commit) if name == plan_id]
        return found[0] if len(found) == 1 and usable_plan(found[0]) else None

    def base_plan(self, plan_id: str) -> dict | None:
        return self.plan_at(self.base, plan_id)

    def tasks_by_id(self, task_id: str) -> list[tuple[dict, str]]:
        return [(data, path) for kind, data, path in self.docs if kind == "tasks" and data.get("id") == task_id]

    # ---- 2.1 段階の TASK ----

    def phase_tasks(self, plan_id: str, phase_id: str) -> list[tuple[dict, str]]:
        found = [(d, p) for kind, d, p in self.docs if kind == "tasks" and valid_task(d) and d.get("x-plan") == plan_id and d.get("x-phase") == phase_id]
        return sorted(found, key=lambda item: (item[0]["id"], item[1]))

    @staticmethod
    def unbound_tasks(docs: list[tuple[str, dict, str]], plan_id: str, plan: dict, phase_id: str) -> list[dict]:
        """段階 phase_id に unknown を加える、段階に結び付けられない TASK。"""
        names = [phase["id"] for phase in plan["phases"]]
        found = []
        for kind, data, _ in docs:
            if kind != "tasks" or data.get("x-plan") != plan_id:
                continue
            points = isinstance(data.get("x-phase"), str) and data["x-phase"] in names
            if valid_task(data) and points:
                continue
            if not points or data["x-phase"] == phase_id:
                found.append(data)
        return found

    # ---- 2.2 TASK の範囲 ----

    @staticmethod
    def scope_documents(task: dict, docs: list[tuple[str, dict, str]]) -> list[str]:
        """範囲の文書のパスと、その implements、tests[].path（関係するパスの2と3）。"""
        found = []
        for value in (task.get("relations") or {}).get("addresses") or []:
            for _, data, path in docs:
                if data.get("id") == value.split(":")[0]:
                    found.append(path)
                    found += data.get("implements") or []
                    found += [test["path"] for test in data.get("tests") or []]
        return found

    def related_paths(self, task: dict, docs: list[tuple[str, dict, str]]) -> list[str]:
        return list(task.get("changes") or []) + self.scope_documents(task, docs)

    def cannot_hit(self, path: str, own: tuple[str, str], commit: str) -> bool:
        """何が変わっても当たらないパスか。own は T 自身の文書の、今の版とコミットの版での位置。"""
        p = strip_slash(path)
        record_dir = re.match(r"\.spec/extensions/[^/]+/", path) or (
            re.fullmatch(r"\.spec/extensions/[^/]+", path) and not path.endswith(".yaml") and not (self.root / path).is_file()
        )
        return bool(
            under(p, ".spec/plans")
            or under(p, ".spec/journal")
            or record_dir
            or any(under(p, document) for document in own)
            or any(under(p, nested) for nested in self.nested[commit])
        )

    # ---- 2.3 変えたパスの集合 ----

    def changed_paths(self, revision: str | None) -> set[str] | None:
        """コミットから作業ツリーまでの変えたパス。求められなければ None。"""
        commit = self.resolve(revision) if revision else None
        if commit is None:
            return None
        if commit not in self.changed_cache:
            diff_cfg = ("-c", "core.safecrlf=false", "-c", "diff.autoRefreshIndex=true", "-c", "status.showUntrackedFiles=all")
            diff = ("--name-only", "-z", "--no-renames", "--no-relative", "--ignore-submodules=none")
            parts = (
                self.git_silent(*diff_cfg, "diff", "--cached", *diff, commit, "--"),
                self.git_silent(*diff_cfg, "diff", *diff, "--"),
                self.git_silent("ls-files", "--others", "--exclude-standard", "--full-name", "-z"),
            )
            if any(part is None for part in parts):
                self.changed_cache[commit] = None
                return None
            output = b"".join(part for part in parts if part is not None)
            names = {os.fsdecode(name) for name in output.split(b"\0") if name}
            inside = {name[len(self.prefix) :] for name in names if name.startswith(self.prefix)}
            self.raw_changed_cache[commit] = inside
            self.nested[commit] = self.nested_workspaces(commit)
            self.changed_cache[commit] = {name for name in inside if not self.excluded(name, commit)}
        return self.changed_cache[commit]

    def nested_workspaces(self, commit: str) -> set[str]:
        """コミットの木と作業ツリーの両方で d/.spec/bitz.yaml が通常のファイルである d。"""
        suffix = "/.spec/bitz.yaml"
        in_tree = {name[: -len(suffix)] for name, _ in self.tree(commit) if name.endswith(suffix)}
        in_work = set()
        for directory, names, files in os.walk(self.root):
            names[:] = [name for name in names if name != ".git"]
            setting = Path(directory, "bitz.yaml")
            if Path(directory).name == ".spec" and "bitz.yaml" in files and not setting.is_symlink():
                in_work.add(os.path.relpath(Path(directory).parent, self.root))
        return {d for d in in_tree & in_work if ".spec" not in d.split("/")}

    def excluded(self, name: str, commit: str) -> bool:
        directories = (".spec/plans", ".spec/journal", *self.nested[commit])
        return any(under(name, directory) for directory in directories) or bool(re.match(r"\.spec/extensions/[^/]+/", name))

    # ---- 2.4 実の位置 ----

    def real_positions(self, path: str) -> tuple[list[str], bool]:
        """パスに加える位置（通ったリンクと、たどった先）と、ワークスペースの中で解決できたか。リンクがなければ ([], True)。"""
        root = os.path.realpath(self.root)
        rest = [part for part in path.split("/") if part]
        current, links, outside, followed = root, [], False, 0
        while rest:
            part = rest.pop(0)
            if part == ".":
                continue
            if part == "..":
                current = os.path.dirname(current)
                continue
            current = os.path.join(current, part)
            if os.path.islink(current):
                followed += 1
                if under(current, root):
                    links.append(os.path.relpath(current, root))
                else:
                    outside = True
                if followed > 40:
                    return links, False
                target = os.readlink(current)
                rest = [part for part in target.split("/") if part] + rest
                current = "/" if target.startswith("/") else os.path.dirname(current)
        if not followed:
            return [], True
        if outside or not under(current, root):
            return links, False
        return [*links, os.path.relpath(current, root)], True

    def widen(self, paths: list[str]) -> tuple[list[str], bool]:
        """各パスに実の位置を加える。解決できないパスがあるかも返す。"""
        found, unresolved = list(paths), False
        for path in paths:
            positions, resolved = self.real_positions(path)
            found += positions
            unresolved |= not resolved
        return found, unresolved

    # ---- 3 記録 ----

    def outdated(self, task: dict, path: str, revision: str) -> bool | None:
        """コミットの後に、TASK の関係するパスか対象の規範文が変わったか。判定できなければ None（08 §2.2、§3）。"""
        changed = self.changed_paths(revision)
        if changed is None:
            return None
        commit = self.resolve(revision)
        docs = self.documents_at(commit)
        before = [(data, name) for kind, data, name in docs if kind == "tasks" and data.get("id") == task["id"]]
        if len(before) != 1:
            return None
        own = (path, before[0][1])
        related, unresolved = self.widen(self.related_paths(task, self.docs) + self.related_paths(before[0][0], docs))
        if all(self.cannot_hit(p, own, commit) for p in related):
            return None
        current = (task.get("relations") or {}).get("addresses") or []
        previous = (before[0][0].get("relations") or {}).get("addresses") or []
        if set(current) != set(previous):
            return True
        hit = any(overlaps(f, p) for f in changed if f not in own for p in related)
        return None if unresolved and not hit else hit

    def plain_file(self, relative: str) -> Path | None:
        """途中がシンボリックリンクでないディレクトリで、シンボリックリンクでない通常のファイル。"""
        current = self.root
        *directories, name = relative.split("/")
        for part in directories:
            current = current / part
            if current.is_symlink() or not current.is_dir():
                return None
        current = current / name
        return current if current.is_file() and not current.is_symlink() else None

    def record(self, relative: str, schema: str) -> dict | None:
        """妥当な記録の1〜3（§3）。"""
        path = self.plain_file(relative)
        if path is None or path.stat().st_size > 1048576:
            return None
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            return None
        try:
            value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
        except ValueError:
            return None
        return value if isinstance(value, dict) and validators()[schema].is_valid(value) else None

    @staticmethod
    def sound_verify(value: dict | None, task_id: str, commit: str) -> bool:
        """verify の記録に加える条件（§3.1）。"""
        if value is None or value["operation"] != "verify" or value["subjectCommit"] != commit or task_id not in value["argv"]:
            return False
        if value["status"] in ("passed", "passed_with_warnings") and value["exitCode"] != 0:
            return False
        raw = value["rawResult"]
        if not isinstance(raw, dict) or raw.get("operation") != "verify" or raw.get("status") != value["status"]:
            return False
        revision = raw.get("revision")
        return isinstance(revision, dict) and set(revision) == {"commit", "dirty"} and revision["commit"] == commit and isinstance(revision["dirty"], bool)

    def quality_record(self, task_id: str, kind: str) -> dict | None:
        return self.record(f".spec/extensions/bitz-quality/{task_id}/{kind}.json", f"quality-{kind}.schema.json")

    def outdated_revalidated(self, task: dict, path: str, item: dict) -> bool | None:
        """revalidated 付きの証拠の古さ判定（08 §3.2 手順 5、REQ-031）。判定できなければ None。"""
        revalidated = item["revalidated"]
        c0 = self.resolve(item["subjectCommit"])
        c1 = self.resolve(revalidated["commit"])
        if c0 is None or c1 is None:
            return None
        try:
            docs0 = self.documents_at(c0)
            docs1 = self.documents_at(c1)
            diff_out = self.git("diff-tree", "-r", "--name-only", "-z", "--no-renames", "--no-relative", "--ignore-submodules=none", c0, c1)
            if self.changed_paths(c1) is None:
                return None
            after_inside = self.raw_changed_cache[c1]
            nested_key = f"{c0}..{c1}"
            self.nested[nested_key] = self.nested_workspaces(c0) & self.nested_workspaces(c1)
        except subprocess.CalledProcessError:
            return None
        before0 = [(data, name) for kind, data, name in docs0 if kind == "tasks" and data.get("id") == task["id"]]
        before1 = [(data, name) for kind, data, name in docs1 if kind == "tasks" and data.get("id") == task["id"]]
        if len(before0) != 1 or len(before1) != 1:
            return None
        own = (path, before0[0][1], before1[0][1])
        related, unresolved = self.widen(
            self.related_paths(task, self.docs)
            + self.related_paths(before0[0][0], docs0)
            + self.related_paths(before1[0][0], docs1)
        )
        if all(self.cannot_hit(p, own, nested_key) for p in related):
            return None
        diff_names = {os.fsdecode(name) for name in diff_out.split(b"\0") if name}
        diff_inside = {name[len(self.prefix) :] for name in diff_names if name.startswith(self.prefix)}
        diff_filtered = {name for name in diff_inside if not self.excluded(name, nested_key) and name not in own}
        after_filtered = {name for name in after_inside if not self.excluded(name, nested_key) and name not in own}

        # 安全条件 (a)〜(c)
        ancestor_ok = c0 != c1 and self.try_git("merge-base", "--is-ancestor", c0, c1) is not None
        addr0 = set((before0[0][0].get("relations") or {}).get("addresses") or [])
        addr1 = set((before1[0][0].get("relations") or {}).get("addresses") or [])
        addr_c0_c1_ok = addr0 == addr1
        hit_c0_c1 = {f for f in diff_filtered if any(overlaps(f, p) for p in related)}
        checked_ok = bool(hit_c0_c1) and hit_c0_c1 <= set(revalidated["checkedPaths"])
        hit_after = any(overlaps(f, p) for f in after_filtered for p in related)
        if not (ancestor_ok and addr_c0_c1_ok and checked_ok):
            return None if unresolved and not hit_c0_c1 and not hit_after else True
        addr_now = set((task.get("relations") or {}).get("addresses") or [])
        if hit_after or addr1 != addr_now:
            return True
        return None if unresolved else False

    def evidence(self, task: dict, path: str, item: dict) -> str:
        """証拠の項目の判定（§3.2）。"""
        source = item["source"]
        if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", source) or source.startswith("/") or "\0" in source:
            return "不足"
        position = posixpath.normpath(source)
        file = None if under(position, "..") else self.plain_file(position)
        if file is None or hashlib.sha256(file.read_bytes()).hexdigest() != item["sha256"]:
            return "不足"
        outdated = self.outdated_revalidated(task, path, item) if "revalidated" in item else self.outdated(task, path, item["subjectCommit"])
        return "判定できない" if outdated is None else "古い" if outdated else "集まっている"

    # ---- 5 条件の評価 ----

    def verify_records(self, task: dict, path: str) -> tuple[list[bool], list[str], bool, bool]:
        """新しい verify の記録が通過かと、そのコミット、古い記録と壊れた記録があるか（§5.1）。"""
        directory = f".spec/extensions/bitz-sdd/{task['id']}/observations"
        fresh, commits, old, broken = [], [], False, False
        for name in sorted(os.listdir(self.root / directory)) if (self.root / directory).is_dir() else []:
            match = VERIFY_FILE.fullmatch(name)
            if not match:
                continue
            value = self.record(f"{directory}/{name}", "core-observation.schema.json")
            if not self.sound_verify(value, task["id"], match.group(1)):
                broken = True
                continue
            if value["role"] != "current_gate" or value["rawResult"]["revision"]["dirty"]:
                continue
            outdated = self.outdated(task, path, match.group(1))
            if outdated:
                old = True
            elif outdated is False:
                fresh.append(value["status"] in ("passed", "passed_with_warnings"))
                commits.append(match.group(1))
        return fresh, commits, old, broken

    def verify(self, task: dict, path: str) -> str:
        """TASK の verify（§5.1）。"""
        if task["status"] == "cancelled":
            return FAILED
        fresh, _, old, broken = self.verify_records(task, path)
        if False in fresh:
            return FAILED
        if fresh:
            return UNKNOWN if broken else PASSED
        return STALE if old else UNKNOWN

    def required_evidence(self, task: dict, path: str, plan: dict, review: dict) -> str:
        """品質計画が求める証拠（§5.2 の (e)）。"""
        required = {item["evidenceId"] for item in plan["evidencePlan"] if item["priority"] == "required"}
        if not required:
            return UNKNOWN
        results = []
        for evidence_id in required:
            judged = [self.evidence(task, path, item) for item in review["collectedEvidence"] if item["evidenceId"] == evidence_id]
            order = (("集まっている", PASSED), ("古い", STALE), ("判定できない", UNKNOWN))
            results.append(next((result for name, result in order if name in judged), FAILED))
        return merge(results)

    def quality(self, task: dict, path: str, *, passed: bool, check: str, lint: str, in_lint: bool) -> str:
        """TASK の quality（§5.2、§5.3）。lint の中では (a)(b)(g) を passed とみなす（§7）。"""
        band = task.get("x-risk")
        if band is None:
            return UNKNOWN
        results = [] if in_lint else [check, lint]
        if band == "Q0":
            return merge(results)
        results.append(self.verify(task, path))
        if band == "Q1":
            return merge(results)
        plan, review = self.quality_record(task["id"], "plan"), self.quality_record(task["id"], "review")

        def lower(value: str | None) -> bool:
            return value is None or BANDS.index(value) < BANDS.index(band)

        ready = plan is not None and plan["planningStatus"] == "proposed" and not lower(plan["risk"]["band"])
        results.append(PASSED if ready else UNKNOWN)
        results.append(UNKNOWN if plan is None or review is None else self.required_evidence(task, path, plan, review))
        if review is None:
            results.append(UNKNOWN)
        else:
            independence = review["independence"]
            if not independence["independent"] or independence["implementationRunId"] == independence["reviewRunId"]:
                results.append(FAILED)
            else:
                results.append(UNKNOWN if lower(review["riskBand"]) else PASSED)
        needs_human = (review is not None and review["decision"] in ("not_ready", "unknown")) or not self.base_usable or bool(self.check_changes(task))
        if not in_lint and needs_human and not passed:
            results.append(UNKNOWN)
        return merge(results)

    def condition(self, plan_id: str, plan: dict, phase: dict, item: dict, *, check: str = PASSED, lint: str = PASSED, in_lint: bool = False, confirmed: bool = False) -> str:
        """1つの通過の条件の結果（§5 の表）。confirmed は、quality の人の確認を満たされたものとみなす（10 §4）。"""
        ((kind, value),) = item.items()
        if kind == "phase":
            usable = [data for name, data, _, ok in self.plans if name == value["plan"] and ok]
            target = [p for p in usable[0]["phases"] if p["id"] == value["phase"]] if len(usable) == 1 else []
            return UNKNOWN if not target else PASSED if "passed" in target[0] else FAILED
        if kind == "manual":
            answers = (phase.get("passed") or {}).get("manual") or []
            return PASSED if any(entry["condition"] == value for entry in answers) else UNKNOWN
        if kind in ("check", "lint", "review"):
            return {"check": check, "lint": lint, "review": PASSED}[kind]
        if not self.core:
            return UNKNOWN
        if kind == "spec":
            found = [data for _, data, _ in self.docs if data.get("id") == value["id"]]
            return UNKNOWN if len(found) != 1 else PASSED if found[0]["status"] == value["status"] else FAILED
        if kind in ("tasks", "verify") and "ids" in value:
            results = []
            for task_id in value["ids"]:
                found = self.tasks_by_id(task_id)
                if len(found) != 1:
                    results.append(UNKNOWN)
                elif kind == "verify":
                    results.append(self.verify(*found[0]))
                else:
                    results.append(PASSED if found[0][0]["status"] == value["status"] else FAILED)
            return merge(results)
        results = [UNKNOWN] * len(self.unbound_tasks(self.docs, plan_id, plan, phase["id"]))
        for task, path in self.phase_tasks(plan_id, phase["id"]):
            if kind == "tasks":
                results.append(PASSED if task["status"] == "done" else FAILED)
            elif kind == "verify":
                results.append(self.verify(task, path))
            else:
                results.append(self.quality(task, path, passed="passed" in phase or confirmed, check=check, lint=lint, in_lint=in_lint))
        return merge(results) if results else UNKNOWN

    # ---- 6 検査の保護 ----

    def protected_paths(self, commits: tuple[str, ...] | None = None) -> list[str]:
        """保護するパス（§6.1）。今の版と基準版のどちらかで保護されているもの。commits を渡せば、それらの版のどれかで保護されているもの（10 §3.3）。"""
        if commits is not None:
            return self.widen([path for commit in commits for path in self.protected_at(self.documents_at(commit), self.settings_at(commit))])[0]
        found = []
        for docs in [self.docs] + ([self.documents_at(self.base)] if self.base else []):
            found += self.protected_at(docs, [])
        settings = []
        if (self.root / CONFIG).is_file():
            settings.append((self.root / CONFIG).read_bytes())
        if self.base:
            settings += self.settings_at(self.base)
        return self.widen(found + self.protected_at([], settings))[0]

    def settings_at(self, commit: str) -> list[bytes]:
        return [self.blob(blob) for _, blob in self.tree(commit, CONFIG)]

    @staticmethod
    def protected_at(docs: list[tuple[str, dict, str]], settings: list[bytes]) -> list[str]:
        """1つの版の文書と設定が保護するパス。"""
        found = [".spec/bitz.yaml", ".github/workflows/"]
        for kind, data, _ in docs:
            if kind in ("requirements", "technical") and data.get("status") == "approved":
                found += [test["path"] for test in data.get("tests") or []]
        for raw in settings:
            try:
                config = load_yaml(raw.decode("utf-8"))
            except UnicodeDecodeError:
                continue
            if isinstance(config, dict) and validators()["config.schema.json"].is_valid(config):
                found += (config.get("protectedChecks") or {}).get("paths") or []
        return found

    def is_protected(self, name: str, protected: list[str] | None = None) -> bool:
        direct = re.fullmatch(r"\.spec/extensions/[^/]+\.yaml", name) or name in (".spec", ".spec/extensions")
        return bool(direct) or any(overlaps(name, path) for path in (self.protected if protected is None else protected))

    def check_changes(self, task: dict) -> list[str]:
        """TASK に当たる検査の変更（§6.2）。範囲は、今の版と基準版の両方で見る。"""
        changed = self.changed_paths(self.base)
        if not changed:
            return []
        scope = self.related_paths(task, self.docs)
        docs = self.documents_at(self.base)
        before = [data for kind, data, _ in docs if kind == "tasks" and data.get("id") == task["id"]]
        if len(before) == 1:
            scope += self.related_paths(before[0], docs)
        scope = self.widen(scope)[0]
        return [name for name in sorted(changed) if self.is_protected(name) and any(overlaps(name, path) for path in scope)]

    def exit_changed(self, plan_id: str, plan: dict, phase: dict) -> bool | None:
        """exit の変更（§6.2 の1〜3）。判定できなければ None。"""
        current = current_phase(plan)
        if "passed" not in phase and phase["id"] != current:
            return False
        if not self.base_usable:
            return None
        if self.base is None:
            return False
        before = self.base_plan(plan_id)
        if before is not None:
            # 1. 同じ段階の exit が変わった
            if any(old["id"] == phase["id"] and old["exit"] != phase["exit"] for old in before["phases"]):
                return True
            # 2. 段階が消えた
            gone = {old["id"] for old in before["phases"]} - {new["id"] for new in plan["phases"]}
            if gone and phase["id"] == (current or plan["phases"][-1]["id"]):
                return True
        if not self.core:
            return None
        # 3. TASK に当たる exit が変わった
        tasks = [task for task, _ in self.phase_tasks(plan_id, phase["id"])] + self.unbound_tasks(self.docs, plan_id, plan, phase["id"])
        return any(self.moved_from_other_exit(task, plan_id, phase) for task in tasks)

    def moved_from_other_exit(self, task: dict, plan_id: str, phase: dict) -> bool:
        before = [data for kind, data, _ in self.documents_at(self.base) if kind == "tasks" and data.get("id") == task["id"]]
        if len(before) != 1:
            return False
        old_plan, old_phase = before[0].get("x-plan"), before[0].get("x-phase")
        if not isinstance(old_plan, str) or not isinstance(old_phase, str) or (old_plan, old_phase) == (plan_id, phase["id"]):
            return False
        source = self.base_plan(old_plan)
        return source is not None and any(old["id"] == old_phase and old["exit"] != phase["exit"] for old in source["phases"])

    # ---- 4 段階 ----

    def needs_confirmation(self, plan_id: str, plan: dict, phase: dict) -> bool:
        """条件の変更の確認に当たるか（§4.1）。"""
        changed = self.exit_changed(plan_id, plan, phase)
        if "passed" in phase or changed is False:
            return False
        if changed is None or not self.core:
            return True
        # Q0 と Q1 だけの段階の例外
        before, docs = self.base_plan(plan_id), self.documents_at(self.base)

        def members(version: list, source: dict, phase_id: str) -> set[str]:
            bound = [d for kind, d, _ in version if kind == "tasks" and valid_task(d) and d.get("x-plan") == plan_id and d.get("x-phase") == phase_id]
            return {d.get("id") for d in bound + self.unbound_tasks(version, plan_id, source, phase_id)}

        ids = members(self.docs, plan, phase["id"])
        if before is not None:
            ids |= members(docs, before, phase["id"])
            for phase_id in {old["id"] for old in before["phases"]} - {new["id"] for new in plan["phases"]}:
                ids |= members(docs, before, phase_id)
        risks = [data.get("x-risk") for version in (self.docs, docs) for kind, data, _ in version if kind == "tasks" and data.get("id") in ids]
        return not ids or any(risk not in ("Q0", "Q1") for risk in risks)

    # ---- 7 lint の規則 ----

    def lint_rules(self) -> set[tuple[str, str]]:
        """PLAN-REGRESSION と PLAN-CHECK-CHANGED の (コード, パス)。"""
        found = set()
        for plan_id, plan, path, usable in self.plans:
            if not usable:
                continue
            active = plan["status"] == "active"
            before = self.base_plan(plan_id) if self.base else None
            watched = active or (before is not None and before["status"] == "active")
            for phase in plan["phases"]:
                if active and "passed" in phase:
                    judged = [item for item in phase["exit"] if next(iter(item)) in ("tasks", "spec", "verify", "quality", "phase")]
                    if any(self.condition(plan_id, plan, phase, item, in_lint=True) in (FAILED, STALE) for item in judged):
                        found.add(("PLAN-REGRESSION", path))
                if watched and ("passed" in phase or phase["id"] == current_phase(plan)):
                    changed = any(self.check_changes(task) for task, _ in self.phase_tasks(plan_id, phase["id"]))
                    if changed or self.exit_changed(plan_id, plan, phase):
                        found.add(("PLAN-CHECK-CHANGED", path))
        return found

    # ---- 8 結果 ----

    def display(self, task: dict) -> str:
        """TASK の表示（§8.3）。"""
        if task["status"] != "open":
            return {"done": "完了", "cancelled": "取りやめ"}[task["status"]]
        path = self.root / f".spec/journal/{task['id']}.md"
        state = None
        if path.is_file() and not path.read_bytes().startswith(b"\xef\xbb\xbf"):
            for section in re.split(r"(?m)^ {0,3}##[ \t]", path.read_text(encoding="utf-8"))[1:]:
                match = re.search(r"(?m)^- 状態[:：][ \t]?(.*)$", section)
                if match and match.group(1).strip() in ("進行中", "停止", "完了待ち", "訂正", "再確認"):
                    state = match.group(1).strip()
        return "未着手" if state in (None, "訂正", "再確認") else state

    def next_tasks(self, plan_id: str, plan: dict) -> list[dict]:
        """着手できる TASK（§8.2）。"""
        current = current_phase(plan)
        if plan["status"] != "active" or current is None:
            return []
        return [{"id": task["id"], "path": path} for task, path in self.phase_tasks(plan_id, current) if task["status"] == "open" and not self.waiting(task)]

    def waiting(self, task: dict) -> list[dict]:
        """先行する TASK のうち、done であるとはいえないもの（§8.2 の otherTasks[].requires）。"""
        found = []
        for name in sorted({v for v in (task.get("relations") or {}).get("requires") or [] if TASK_ID.fullmatch(v)}):
            docs = self.tasks_by_id(name)
            status = docs[0][0]["status"] if len(docs) == 1 else None
            if status != "done":
                found.append({"id": name, "status": status})
        return found

    def unbound_with_paths(self, plan_id: str, plan: dict, phase_id: str) -> list[tuple[dict, str]]:
        """段階に unknown を加える、段階に結び付けられない TASK と、そのパス（§2.1）。"""
        paths = {id(data): path for _, data, path in self.docs}
        return [(task, paths[id(task)]) for task in self.unbound_tasks(self.docs, plan_id, plan, phase_id)]

    def next_tasks_reason(self, plan_id: str, plan: dict) -> str | None:
        """着手できる TASK がない理由（§8.2 の nextTasksReason）。"""
        if self.next_tasks(plan_id, plan):
            return None
        current = current_phase(plan)
        if not self.core:
            return "core-check-failed"
        if plan["status"] != "active":
            return "plan-not-active"
        if current is None:
            return "all-phases-passed"
        statuses = [task["status"] for task, _ in self.phase_tasks(plan_id, current)]
        if not statuses:
            return "no-tasks"
        if set(statuses) == {"done"} and not self.unbound_with_paths(plan_id, plan, current):
            return "tasks-done"
        return "tasks-closed" if "open" not in statuses else "tasks-waiting"

    def other_tasks(self, plan_id: str, plan: dict) -> list[dict]:
        """着手できる TASK でないもの（§8.2 の otherTasks）。"""
        current = current_phase(plan)
        if not self.core or plan["status"] != "active" or current is None:
            return []
        ready = {entry["path"] for entry in self.next_tasks(plan_id, plan)}
        found = []
        for task, path in self.unbound_with_paths(plan_id, plan, current):
            reason = "phase-unknown" if valid_task(task) else "invalid-extension"
            found.append({"id": task["id"], "path": path, "reason": reason, "requires": []})
        for task, path in self.phase_tasks(plan_id, current):
            if path not in ready:
                closed = task["status"] != "open"
                found.append({"id": task["id"], "path": path, "reason": task["status"] if closed else "requires-open", "requires": [] if closed else self.waiting(task)})
        return sorted(found, key=lambda entry: (entry["id"], entry["path"]))

    def review(self, plan_id: str, phase_id: str) -> list[dict]:
        found = []
        for task, _ in self.phase_tasks(plan_id, phase_id):
            value = self.quality_record(task["id"], "review")
            unresolved = sum(not finding["resolved"] for finding in value["findings"]) if value else 0
            found.append({"task": task["id"], "decision": value["decision"] if value else None, "unresolvedFindings": unresolved})
        return found

    def phase_result(self, plan_id: str, plan: dict, phase: dict, *, check: str, lint: str, confirmed: bool = False) -> dict:
        """段階の結果（§8.1.1）。reasons は契約でないので持たない。"""
        conditions = []
        for item in phase["exit"]:
            kind = next(iter(item))
            entry = {"kind": kind, "blocking": kind != "review", "result": self.condition(plan_id, plan, phase, item, check=check, lint=lint, confirmed=confirmed)}
            if kind == "review":
                entry["review"] = self.review(plan_id, phase["id"])
            conditions.append(entry)
        tasks = self.phase_tasks(plan_id, phase["id"])
        met = all(entry["result"] == PASSED for entry in conditions if entry["blocking"])
        return {
            "id": phase["id"],
            "title": phase["title"],
            "passed": "passed" in phase,
            "passable": met and not self.needs_confirmation(plan_id, plan, phase),
            "tasks": [{"id": task["id"], "path": path, "status": task["status"], "display": self.display(task)} for task, path in tasks],
            "conditions": conditions,
            "checkChanges": [{"task": task["id"], "path": name} for task, _ in tasks for name in self.check_changes(task)] if self.base_usable else None,
            "exitChanged": self.exit_changed(plan_id, plan, phase),
        }


class Passage:
    """1つの段階の通過（10_plan_pass §3〜§5）。作業ツリーはきれいで、段階は今の段階とする（§2 の3と5を済ませている）。"""

    def __init__(self, evaluation: Evaluation, plan_id: str, plan: dict, phase: dict) -> None:
        self.evaluation, self.plan_id, self.plan, self.phase = evaluation, plan_id, plan, phase
        self.head = evaluation.resolve("HEAD")
        versions = [(commit, evaluation.plan_at(commit, plan_id)) for commit in self.commits("HEAD", ".spec/plans")]
        versions = [(commit, version) for commit, version in versions if version is not None]
        first = next(i for i, (_, version) in enumerate(versions) if version["status"] == "active")
        self.activated = versions[first][0]
        # 後の版。C の版も含める。
        self.later = [versions[first]] + [(c, v) for c, v in versions[first + 1 :] if v["status"] != "draft" and not self.descends(self.activated, c)]
        if self.later[-1][0] != self.head:
            self.later.append((self.head, evaluation.plan_at(self.head, plan_id)))
        self.since, self.reason = self.start()
        self.from_activated = self.reason == "activated"  # 「S が X から」。1で決めた S がたまたま X と同じ場合は含めない
        self.parent = evaluation.resolve(self.activated + "^1")
        self.tasks = evaluation.phase_tasks(plan_id, phase["id"])

    def commits(self, revisions: str, *paths: str) -> list[str]:
        limit = ("--full-history", revisions, "--", *paths) if paths else (revisions, "--")
        return self.evaluation.git("rev-list", "--topo-order", "--reverse", *limit).decode("ascii").split()

    def descends(self, commit: str, ancestor: str) -> bool:
        """ancestor が commit の祖先か（commit 自身を除く）。"""
        return commit != ancestor and self.evaluation.try_git("merge-base", "--is-ancestor", ancestor, commit) is not None

    # ---- 3.1 始まり ----

    def start(self) -> tuple[str, str]:
        index = self.plan["phases"].index(self.phase)
        if index:
            previous = self.plan["phases"][index - 1]
            commit = previous["passed"]["commit"]
            recorded = [(c, p["passed"]["commit"]) for c, version in self.later for p in version["phases"] if p["id"] == previous["id"] and "passed" in p]
            known = COMMIT_ID.fullmatch(commit) and self.evaluation.resolve(commit) == commit and self.descends(self.head, commit)
            if known and all(value == commit for _, value in recorded) and self.descends(recorded[0][0], commit):
                return commit, "previous-phase"
        return self.activated, "activated"

    # ---- 3.2 通過の条件と段階の変更 ----

    def exit_history(self) -> list[dict]:
        found: list[dict] = []
        for commit, version in self.later:
            for phase in version["phases"]:
                if phase["id"] == self.phase["id"] and (not found or found[-1]["exit"] != phase["exit"]):
                    found.append({"commit": commit, "exit": phase["exit"]})
        return found

    def removed_phases(self) -> list[str]:
        at_start = self.evaluation.plan_at(self.since, self.plan_id)
        versions = [at_start or self.later[0][1]]
        versions += [version for commit, version in self.later if not self.descends(self.since, commit)]
        gone = {phase["id"] for version in versions for phase in version["phases"]} - {phase["id"] for phase in self.plan["phases"]}
        return sorted(gone, key=lambda name: int(name[1:]))

    def replaced_plans(self) -> list[str]:
        repeated = not self.from_activated and (self.since == self.activated or self.descends(self.since, self.activated))
        if self.parent is None or repeated:
            return []
        here = {name for name, _ in self.evaluation.plan_files(self.activated)}
        return sorted({name for name, data in self.evaluation.plan_files(self.parent) if usable_plan(data) and data["status"] == "active" and name not in here})

    # ---- 3.3 検査の変更 ----

    def used_commits(self) -> set[str]:
        """使った記録のコミット。"""
        named = [i for item in self.phase["exit"] if "verify" in item for i in item["verify"].get("ids") or []]
        others = [found[0] for i in named if len(found := self.evaluation.tasks_by_id(i)) == 1]
        used = {commit for task, path in self.tasks + others for commit in self.evaluation.verify_records(task, path)[1]}
        for task, path in self.tasks:
            review = self.evaluation.quality_record(task["id"], "review")
            for item in review["collectedEvidence"] if review else []:
                if self.evaluation.evidence(task, path, item) == "集まっている":
                    used.add(item["subjectCommit"])
        return used

    def check_changes(self) -> list[str]:
        at_x = self.from_activated
        between = self.commits(f"{self.since}..{self.head}") + ([self.activated] if at_x else [])
        start = self.parent if at_x else self.since
        used = sorted(self.used_commits())
        names = b"".join(self.diff("--root", "-c", "--no-commit-id", commit) for commit in between)
        names += b"".join(self.diff(commit, self.head) for commit in [start, *used] if commit)
        prefix = self.evaluation.prefix
        changed = {os.fsdecode(name)[len(prefix) :] for name in names.split(b"\0") if name and os.fsdecode(name).startswith(prefix)}
        before = {self.since, *used, *between} - {self.head}
        if at_x and self.parent:
            before.add(self.parent)
        protected = self.evaluation.protected_paths((self.head, *before))
        found = {name for name in changed if self.evaluation.is_protected(name, protected)}
        return sorted(found.union(*(self.rebound_documents(commit) for commit in before)))

    def diff(self, *args: str) -> bytes:
        options = ("-r", "--name-only", "--no-renames", "--no-relative", "--ignore-submodules=none", "-z")
        return self.evaluation.git("diff-tree", *options, *args)

    def rebound_documents(self, commit: str) -> set[str]:
        """その版から C までに tests の値が変わった REQ と TECH の、両方の版のパス。"""

        def by_id(version: str) -> dict[str, list[tuple[dict, str]]]:
            found: dict[str, list[tuple[dict, str]]] = {}
            for kind, data, path in self.evaluation.documents_at(version):
                if kind in ("requirements", "technical") and isinstance(data.get("id"), str):
                    found.setdefault(data["id"], []).append((data, path))
            return found

        old, new = by_id(commit), by_id(self.head)
        pairs = [(*old[name][0], *new[name][0]) for name in old.keys() & new.keys() if len(old[name]) == len(new[name]) == 1]
        return {path for a, before, b, after in pairs for path in (before, after) if "approved" in (a.get("status"), b.get("status")) and (a.get("tests") or []) != (b.get("tests") or [])}

    # ---- 7 変更の中身を見るコマンド ----

    def change_commands(self, items: list[dict]) -> list[list[str]]:
        """changeCommands（10 §7）。items は確認が要る項目。"""
        paths = next((item["paths"] for item in items if item["kind"] == "check-change"), [])
        if not paths:
            return []
        span = [self.head, "--not", f"{self.activated}^@"] if self.from_activated else [f"{self.since}..{self.head}"]
        log = ["git", "-c", "log.showRoot=true", "-c", "log.follow=false", "-c", "core.quotePath=false", "--literal-pathspecs", "log", "-p", "--diff-merges=separate", "--full-history"]
        found = [[*log, *DIFF_OPTIONS, *span, "--", *paths]]
        start = self.parent if self.from_activated else self.since
        compared = []
        for commit in [start, *sorted(self.used_commits())]:
            if commit not in (None, self.head, *compared):
                compared.append(commit)
                found.append(["git", "-c", "core.quotePath=false", "--literal-pathspecs", "diff", *DIFF_OPTIONS, commit, self.head, "--", *paths])
        return found

    # ---- 3.4 TASK の変更 ----

    def task_changes(self) -> list[dict]:
        """task-change の項目の {task, causes, risk}。"""
        versions = [self.activated]
        for commit in self.commits(f"{self.activated}..{self.head}", ".spec/tasks", ".spec/plans"):
            plan = self.evaluation.plan_at(commit, self.plan_id)
            if plan is not None and plan["status"] != "draft":
                versions.append(commit)
        homes: dict[str, set[tuple[str, str]]] = {}
        bands: dict[str, set[str]] = {}
        for commit in [*versions, self.head]:
            for kind, data, _ in self.evaluation.documents_at(commit):
                name, plan_id, phase_id, band = (data.get(key) for key in ("id", "x-plan", "x-phase", "x-risk"))
                if kind != "tasks" or not isinstance(name, str) or not TASK_ID.fullmatch(name):
                    continue
                if isinstance(plan_id, str) and isinstance(phase_id, str) and PLAN_ID.fullmatch(plan_id) and PHASE_ID.fullmatch(phase_id):
                    homes.setdefault(name, set()).add((plan_id, phase_id))
                if band in BANDS:
                    bands.setdefault(name, set()).add(band)
        here = (self.plan_id, self.phase["id"])
        now = {task["id"]: task.get("x-risk") for task, _ in self.tasks}
        found = []
        for name in sorted(homes.keys() | now.keys()):
            causes, risk = [], None
            if name in now:
                others = sorted(f"{plan_id}/{phase_id}" for plan_id, phase_id in homes[name] - {here})
                if others:
                    causes.append({"cause": "joined", "ids": others})
                highest = max(bands.get(name, set()), default=None)
                if highest is not None and (now[name] is None or now[name] < highest):
                    causes.append({"cause": "risk-lowered", "ids": []})
                    risk = {"from": highest, "to": now[name]}
            elif here in homes[name]:
                causes.append({"cause": "left", "ids": []})
            if causes:
                found.append({"task": name, "causes": causes, "risk": risk})
        return found

    # ---- 5 人の確認が要る項目 ----

    def confirmations(self) -> list[dict]:
        found: list[dict] = []

        def add(kind: str, **values: object) -> None:
            found.append({"number": len(found) + 1, "kind": kind} | dict(condition=None, task=None, decision=None, paths=[], causes=[], risk=None, result=None) | values)

        for condition in dict.fromkeys(item["manual"] for item in self.phase["exit"] if "manual" in item):
            add("manual", condition=condition)
        if self.evaluation.core:
            for task, _ in self.tasks:
                review = self.evaluation.quality_record(task["id"], "review")
                if review and review["decision"] in ("not_ready", "unknown"):
                    add("review", task=task["id"], decision=review["decision"])
            if paths := self.check_changes():
                add("check-change", paths=paths)
        causes = [{"cause": "history", "ids": []}] if len(self.exit_history()) > 1 else []
        causes += [{"cause": name, "ids": ids} for name, ids in (("removed-phase", self.removed_phases()), ("plan-replaced", self.replaced_plans())) if ids]
        if causes:
            add("exit-change", causes=causes)
        if self.evaluation.core:
            for item in self.task_changes():
                add("task-change", **item)
        return found

    def review_conditions(self) -> list[dict]:
        reviews = [(task["id"], self.evaluation.quality_record(task["id"], "review")) for task, _ in self.tasks]
        return [{"task": name, **item} for name, review in reviews if review and review["decision"] == "ready_with_conditions" for item in review["conditions"]]

    def result(self, args: list[str], *, check: str, lint: str) -> dict:
        """plan pass の結果（§4、§6、§7）。"""
        evaluated = self.evaluation.phase_result(self.plan_id, self.plan, self.phase, check=check, lint=lint, confirmed=True)
        ready = self.evaluation.core and all(c["result"] == PASSED for c in evaluated["conditions"] if c["blocking"] and c["kind"] != "manual")
        items = self.confirmations()
        recording, invalid = "--by" in args, False
        if recording:
            answers = dict(value.split("=", 1) for flag, value in zip(args, args[1:], strict=False) if flag == "--confirm")
            invalid = option(args, "--commit") != self.head or bool({int(number) for number in answers} - {item["number"] for item in items})
            if not invalid:
                for item in items:
                    item["result"] = answers.get(str(item["number"]), "").strip() or None
        missing = recording and not invalid and any(item["result"] is None for item in items)
        complete = not invalid and all(item["result"] is not None for item in items)
        status = "ready" if ready and not recording else "passed" if ready and recording and complete else "failed"
        if status == "passed":
            # 記録したなら、manual の条件は、書いた通過の記録で評価し直す（10 §7）。ほかの条件は §4 の評価のまま。
            written = {**self.phase, "passed": {"manual": [{"condition": item["condition"], "result": item["result"]} for item in items if item["kind"] == "manual"]}}
            for item, entry in zip(self.phase["exit"], evaluated["conditions"], strict=True):
                if "manual" in item:
                    entry["result"] = self.evaluation.condition(self.plan_id, self.plan, written, item)
        return {
            "status": status,
            "commit": self.head,
            "phase": {key: evaluated[key] for key in ("id", "title", "tasks", "conditions")},
            "ready": ready,
            "since": {"commit": self.since, "reason": self.reason},
            "exitHistory": self.exit_history(),
            "reviewConditions": self.review_conditions(),
            "confirmations": items,
            "changeCommands": self.change_commands(items),
            "refused": [code for code, hit in zip(CONFIRM_RULES, (invalid, missing), strict=True) if hit],
        }


def record_tasks(evaluation: Evaluation, plan_id: str, plan: dict, *, all_phases: bool = False) -> list[str]:
    """record verify --plan が確かめる TASK（10_plan_pass §9）。all_phases は、最初の段階から今の段階（なければ最後の段階）までを見る。"""
    names, current = [phase["id"] for phase in plan["phases"]], current_phase(plan)
    if all_phases:
        phases = plan["phases"] if current is None else plan["phases"][: names.index(current) + 1]
    else:
        phases = [phase for phase in plan["phases"] if phase["id"] == current]
    chosen: dict[str, tuple[dict, str]] = {}
    for phase, item in [(phase, item) for phase in phases for item in phase["exit"]]:
        ((kind, value),) = item.items()
        if kind not in ("verify", "quality"):
            continue
        if "ids" in value:
            found = [evaluation.tasks_by_id(task_id)[0] for task_id in value["ids"]]
        else:
            found = [(task, path) for task, path in evaluation.phase_tasks(plan_id, phase["id"]) if kind == "verify" or task.get("x-risk") in BANDS[1:]]
        chosen |= {task["id"]: (task, path) for task, path in found}
    return sorted(name for name, (task, path) in chosen.items() if task["status"] != "cancelled" and evaluation.verify(task, path) != PASSED)


def current_phase(plan: dict) -> str | None:
    """今の段階（08 §4）。"""
    return next((phase["id"] for phase in plan["phases"] if "passed" not in phase), None)


# ---- fixture との突き合わせ ----


def applies(expected: dict) -> bool:
    """この計算で確かめる fixture か。Core を呼ぶ前に止まる error は評価が行われないので、確かめない。"""
    result = expected.get("result")
    if not isinstance(result, dict) or result.get("operation") not in OPERATIONS:
        return False
    if result["operation"] in ("plan-pass", "record-verify"):  # 計算するのは、止まらなかったものだけ（03 §5.1）
        return result.get("status") != "error"
    return not {d["code"] for d in result["diagnostics"]} & STOPPED


def option(args: list[str], name: str) -> str | None:
    return args[args.index(name) + 1] if name in args else None


def workspace_root(work: Path, manifest: dict) -> Path:
    root = work / manifest.get("workspace", ".") / (option(manifest["args"], "--workspace") or ".")
    root = Path(os.path.normpath(root))
    while not (root / ".spec/bitz.yaml").exists() and root != work:
        root = root.parent
    return root


def compute(work: Path, manifest: dict, expected: dict) -> dict:
    """準備した作業ツリーを評価する。期待値から読むのは、診断（Core、基準版、lint: clean の結果）だけ。{{commit:N}} は置き換えてから渡す。"""
    args, operation = manifest["args"], expected["result"]["operation"]
    if operation == "record-verify":
        if "--plan" not in args:
            return {}
        evaluation = Evaluation(workspace_root(work, manifest), base=None, core=True, base_usable=True)
        plan_id = option(args, "--plan")
        return {"recordTasks": record_tasks(evaluation, plan_id, next(entry[1] for entry in evaluation.plans if entry[0] == plan_id), all_phases="--all-phases" in args)}
    diagnostics = expected["result"]["diagnostics"]
    codes = {d["code"] for d in diagnostics}
    core, base_usable = "EXT-CORE-CHECK-FAILED" not in codes, "EXT-BASE-UNAVAILABLE" not in codes
    evaluation = Evaluation(workspace_root(work, manifest), base=option(manifest["args"], "--base"), core=core, base_usable=base_usable)
    computed: dict = {"rules": sorted(evaluation.lint_rules())}
    if operation == "lint":
        return computed
    plan_id = args[2]
    files = [entry for entry in evaluation.plans if entry[0] == plan_id]
    if len(files) != 1 or not files[0][3]:
        stopped = {"status": "error", "plan": None, "currentPhase": None, "nextTasks": [], "phases": []}
        return computed | stopped | ({"nextTasksReason": None, "otherTasks": []} if operation == "plan-next" else {})
    _, plan, path, _ = files[0]
    # --base を解決できないと、Core の check は JSON を返さない（01 §9、08 §5 の check）。
    check = PASSED if core else UNKNOWN if not base_usable else FAILED
    lint = FAILED if any(d["severity"] == "error" for d in diagnostics if d["code"] not in CONFIRM_RULES) else PASSED
    if operation == "plan-pass":
        phase = next(p for p in plan["phases"] if p["id"] == args[3])
        result = Passage(evaluation, plan_id, plan, phase).result(args, check=check, lint=lint)
        rules = sorted(computed["rules"] + [(code, path) for code in result.pop("refused")])
        return result | {"rules": rules, "plan": {"id": plan_id, "path": path, "status": plan["status"]}}
    if operation == "plan-next":
        computed |= {"nextTasksReason": evaluation.next_tasks_reason(plan_id, plan), "otherTasks": evaluation.other_tasks(plan_id, plan)}
    return computed | {
        "status": PASSED if core else FAILED,
        "plan": {"id": plan_id, "path": path, "status": plan["status"]},
        "currentPhase": current_phase(plan),
        "nextTasks": evaluation.next_tasks(plan_id, plan),
        "phases": [evaluation.phase_result(plan_id, plan, phase, check=check, lint=lint) for phase in plan["phases"]],
    }


def compare(computed: dict, expected: dict) -> list[str]:
    """計算と期待値の違い。"""
    result = expected["result"]
    rules = sorted((d["code"], d["path"]) for d in result["diagnostics"] if d["code"] in RULES)
    wanted = {"rules": rules, "recordTasks": [record["task"] for record in result.get("records", [])], **result}
    problems = []
    for key, value in computed.items():
        if key == "phases" and key in wanted and len(value) == len(wanted[key]):
            for got, want in zip(value, wanted[key], strict=True):
                problems += [f"段階 {got['id']} の {name}: 計算 {got[name]!r}、期待値 {want.get(name)!r}" for name in got if got[name] != want.get(name)]
        elif (key != "phases" or key in wanted) and value != wanted.get(key):
            problems.append(f"{key}: 計算 {value!r}、期待値 {wanted.get(key)!r}")
    return problems


def check_fixture(directory: Path, manifest: dict, expected: dict) -> list[str]:
    """fixture を一時ディレクトリに準備し、期待値を計算と突き合わせる。確かめない fixture なら空を返す。"""
    if not applies(expected):
        return []
    import run_fixtures

    tmp = Path(tempfile.mkdtemp(prefix="bitz-sdd-reference-"))
    try:
        work, manifest, expected = run_fixtures.prepare_expected(directory, manifest, expected, tmp)
        return compare(compute(work, manifest, expected), expected)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    import run_fixtures

    parser = argparse.ArgumentParser(description="plan status、plan next、plan pass、record verify --plan、lint の fixture の期待値を、独立の計算と突き合わせる（spec/03 §5.1）")
    parser.add_argument("--only", action="append", default=[], help="指定した fixture だけを確かめる（複数回指定できる）")
    options = parser.parse_args(argv)
    checked = failures = 0
    for fixture_id in options.only or run_fixtures.list_fixture_ids():
        directory = run_fixtures.FIXTURES / fixture_id
        manifest, expected = run_fixtures.load_fixture(directory)
        checked += applies(expected)
        problems = check_fixture(directory, manifest, expected)
        failures += bool(problems)
        for problem in problems:
            print(f"{fixture_id}: {problem}")
    print(f"{checked} 件を突き合わせ、{failures} 件が食い違った")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
