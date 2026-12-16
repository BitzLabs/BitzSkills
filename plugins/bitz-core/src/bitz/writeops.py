"""単一ワークスペースの書込み操作。検査と保存に同一の変更案を使う。"""
from __future__ import annotations

from argparse import Namespace
from dataclasses import dataclass
from difflib import unified_diff
from pathlib import Path
import stat

from . import basecompare, check, cliargs, config, document, gitutil, lex, multiws, writecontent
from .errors import CliArgError
from .textutil import sanitize_control_chars
from .writestore import Store, StoreError, locked


def _mode(path: Path) -> int:
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return 0


def _root(cwd: Path, env: dict[str, str], initializing: bool) -> Path:
    """Git 境界内で最寄りの設定を探す。読取り不能を未作成として扱わない。"""
    git = gitutil.detect_git(str(cwd), env)
    top = None
    if git.available and git.executable:
        top = gitutil.repository_toplevel(git.executable, str(cwd), env)
    if top is None and any(_mode(parent / ".git") for parent in (cwd, *cwd.parents)):
        raise StoreError("Git の管理状態を確認できません", code=2)
    for parent in (cwd, *cwd.parents):
        mode = _mode(parent / ".spec")
        if initializing and parent == cwd and mode:
            raise StoreError("既に .spec が存在します", code=2)
        if mode and not stat.S_ISDIR(mode):
            raise StoreError(".spec が実ディレクトリではありません", code=2)
        path = parent / ".spec/bitz.yaml"
        cfg = _mode(path)
        if cfg:
            if initializing:
                raise StoreError("上位にワークスペースがあります", code=2)
            if not stat.S_ISREG(cfg):
                raise StoreError("設定が通常ファイルではありません", code=2)
            if (multiws.is_declared(str(parent), git, env, str(path))
                    or multiws._declares_multiworkspace(config.read_config(str(path)))):
                raise StoreError("複合ワークスペースへの書込みには対応していません", code=2)
            return parent
        if top and parent == Path(top):
            break
    if initializing:
        return cwd
    raise StoreError(".spec/bitz.yaml がありません", code=2)


def _next_id(kind: str, identifiers: set[str]) -> str:
    numbers = (key.split("-", 1)[1].lstrip("0") or "0" for key in identifiers if key.startswith(kind + "-"))
    largest = max(numbers, key=cliargs.decimal_key, default="0")
    return kind + "-" + cliargs._increment_decimal(largest).zfill(3)


@dataclass
class _Plan:
    args: Namespace
    store: Store
    path: str = ""
    before: bytes | None = None
    after: bytes | None = None

    def _check_rollback(self, entry: document.DocEntry, base: dict, head_catalog: check.HeadCatalog) -> None:
        if self.args.operation != "edit" or entry.kind not in ("REQ", "TECH"):
            return
        if not set(basecompare.STRONG_RELATIONS).intersection(self.args.additions.keys() | self.args.removals.keys()):
            return
        head = head_catalog().get(entry.doc_id)
        original = base.get(entry.doc_id)
        if (entry.status == "approved" or (head and head.status == "approved")
                or (original and original.status == "approved" and not head)):
            raise ValueError("承認済み文書の強い関係を変更する前に、draft または outdated への差戻しをコミットしてください")

    def prepare(self, catalog: document.CatalogResult, base: dict[str, document.DocEntry],
                head_catalog: check.HeadCatalog) -> tuple[str, bytes] | None:
        """一意に決められない場合は元の一覧で全体検査を続け、原因の診断を返す。"""
        if any(d.resultStatus == "error" for d in catalog.diagnostics):
            return None
        if self.args.operation == "new":
            current = {entry.doc_id for entry in catalog.entries if entry.doc_id is not None}
            if base.keys() - current or any(entry.hard or entry.duplicate for entry in catalog.entries):
                return None
            kind = self.args.kind.upper()
            identifier = _next_id(kind, current | base.keys())
            self.path = f".spec/{lex.DOC_KIND_DIR[kind]}/{identifier}.md"
            self.after = writecontent.create(self.args, identifier)
        else:
            matches = [entry for entry in catalog.entries if entry.doc_id == self.args.identifier]
            if len(matches) != 1:
                return None
            self._check_rollback(matches[0], base, head_catalog)
            self.path = matches[0].path
            self.before = self.store.read(self.path)
            self.after = writecontent.update(self.args, self.before)
        return self.path, self.after

    def diff(self) -> dict:
        assert self.after is not None
        return {"path": self.path, "before": self.before.decode() if self.before is not None else None,
                "after": self.after.decode()}


def run(args: Namespace, cwd: str, env: dict[str, str]) -> tuple[dict, int]:
    env = {**env, "GIT_OPTIONAL_LOCKS": "0"}
    result = {"operation": args.operation, "dryRun": args.dry_run, "writtenPaths": [], "diff": [], "diagnostics": []}
    initializing = args.operation == "init"
    plan = None
    try:
        root = _root(Path(cwd), env, initializing)
        with locked(root, args.dry_run) as store:
            plan = _Plan(args, store)
            if initializing:
                plan.path = ".spec/bitz.yaml"
                plan.after = writecontent.config(args)
            parsed = cliargs.ParsedArgs("check", flags={"--full"})
            if args.base is not None:
                parsed.single["--base"] = args.base
            report, code = check.run(
                parsed, str(root), env, prepare_write=None if initializing else plan.prepare,
                initial_config=plan.after if initializing else None,
            )
            result["diagnostics"] = report["diagnostics"]
            if code:
                result["status"] = report["status"]
                return result, code
            if plan.after is None:
                raise ValueError("対象文書を一意に特定できません")
            store.save(plan.path, plan.before, plan.after)
            result["status"] = report["status"]
            result["diff"] = [plan.diff()]
            if not args.dry_run:
                result["writtenPaths"] = [plan.path]
            return result, 0
    except StoreError as exc:
        code, result["message"] = exc.code, str(exc)
        if exc.committed and plan is not None:
            result["writtenPaths"] = [plan.path]
            result["diff"] = [plan.diff()]
    except CliArgError as exc:
        code, result["message"] = 2, exc.reason
    except (OSError, gitutil.GitReadError, gitutil.GitChangesError):
        code, result["message"] = 3, "作業場所または Git の情報を読み取れません"
    except ValueError as exc:
        code, result["message"] = 1, str(exc)
    result["status"] = {1: "failed", 2: "blocked", 3: "error"}[code]
    return result, code


def render_text(result: dict) -> str:
    mode = " --dry-run" if result["dryRun"] else ""
    lines = [f"{result['operation']}{mode} {result['status']}"]
    if "message" in result:
        lines.append(result["message"])
    for diagnostic in result["diagnostics"]:
        lines.append(f"{diagnostic['code']} {diagnostic['summary']}")
    for change in result["diff"]:
        path = change["path"]
        lines.extend(unified_diff(
            (change["before"] or "").splitlines(), change["after"].splitlines(),
            fromfile=path if change["before"] is not None else "/dev/null", tofile=path, lineterm="",
        ))
    for path in result["writtenPaths"]:
        lines.append(f"保存先 {path}")
    return "\n".join(map(sanitize_control_chars, lines)) + "\n"
