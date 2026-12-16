"""`bitz check` 操作（`03_操作仕様/02_check.md`）。

Step 2のフェーズBで`scope: full`（文書の一覧全体の、軽量なフロントマターの索引・EARS-AIの検査・スタイルの検査）、
Step 2のフェーズCで関係・パス・カバレッジの検査と、明示対象（`scope: selected`）、およびTASKを明示した場合のTASK境界の検査を
実装した。Step 3のフェーズ3Aで残りを実装した。

- `scope: changed`（引数なしの、Gitの変更を出発点とする検査、`check.md §6`）
- 状態遷移と管理済み文書の削除の検出（`02_文書・フロントマター・状態仕様.md §6・§9`）
- 承認済み要求の保護（同 §8）
- 影響候補（`check.md §8`）
- Git不在のときの全体検査の縮退（`SPEC-GIT-DEGRADED-001`）
- `--report`を明示したときのレポートの保存（`00_共通契約/02_安全な入出力・互換性.md §8`）

状態遷移・管理済み文書の削除・承認済み要求の保護・影響候補は`basecompare.py`、レポートの保存は
`reportio.py`に切り出す。
"""

from __future__ import annotations

import json
import os
import stat
import time
from collections.abc import Callable

from . import activews
from . import approvedhistory
from . import basecompare
from . import config as config_mod
from . import document as document_mod
from . import dupclosure
from . import gitutil
from . import limits as limits_mod
from . import messages
from . import multirelate
from . import multiws
from . import pathown
from . import relations as relations_mod
from . import reportio
from . import targetexpand
from .cliargs import ParsedArgs
from .config import Diagnostic
from .document import DocEntry
from .errors import CliArgError
from .resultmodel import EXIT_CODE_BY_STATUS, sort_diagnostics, status_from_diagnostics, worst_status
from .workspace import WorkspaceLocation, locate_workspace


def _resolve_target(
    target: str,
    id_index: dict[str, DocEntry],
    statement_index: dict[str, dict],
    path_index: dict[str, str],
    *,
    active_ws_id: str | None = None,
) -> str | None:
    """構文を検査済みの明示対象の文字列を、所有する文書のIDへ正規化する（`check.md §2`）。

    文書ID、規範文ID、仕様文書のMarkdownのパスのいずれかで解決を試みる。文書の一覧に存在しなければ
    ``None``を返す（呼び出し側が`CTX-ROOT-MISSING-001`を返す）。

    ``active_ws_id``を渡すと、``target``が作業ワークスペース自身を指す修飾ID
    （``"<active_ws_id>::localId"``）の場合だけ修飾子を外し、作業ワークスペース自身の非修飾の索引
    （``id_index``）で解決する（複合ワークスペース仕様 §3「修飾IDを起点にする場合は、その所有ワークスペースを
    選択する」。選択後は作業ワークスペース自身の文書IDとして通常どおり解決する）。別のワークスペースだけに
    ある修飾ID（例: ``api::REQ-009``で作業ワークスペースがapiでも該当IDが無い場合）は、修飾子を外した後の
    ローカルIDで``id_index``を引いても見つからず、解決の失敗として扱う（`CTX-ROOT-MISSING-001`）。
    """

    lookup = target
    if active_ws_id is not None:
        q = multirelate.parse_qualified(target)
        if q is not None and q[0] == active_ws_id:
            lookup = q[1]

    if lookup in id_index:
        return lookup
    stmt = statement_index.get(lookup)
    if stmt is not None:
        return stmt["documentId"]
    # 仕様文書のパスは、NFCで完全一致するものだけを解決する（NFCで2つ以上の仕様文書に一致するパスは索引にない＝一致しない。安全な入出力・互換性 §6.1）。
    return path_index.get(pathown.nfc(lookup))


def _task_own_path_allows(path: str, allowed: list) -> bool:
    """Gitのパス``path``が、TASKの`changes`の許可に一致するか（安全な入出力・互換性 §6.4）。

    許可はNFCにした字句のパスで判定する。ファイルは完全一致、末尾が`/`のディレクトリはパスのセグメント単位の子孫一致とする
    （許可の末尾が`/`なので、文字列の前方一致がセグメントの境界で成り立つ）。ファイルシステムは読まず、シンボリックリンクの解決先へ許可を広げない。
    """

    path_nfc = pathown.nfc(path)
    for a in allowed:
        if not isinstance(a, str):
            continue
        allowed_nfc = pathown.nfc(a)
        if allowed_nfc.endswith("/"):
            if path_nfc.startswith(allowed_nfc):
                return True
        else:
            if path_nfc == allowed_nfc:
                return True
    return False


#: TASK境界の比較から、エントリ自身とその配下の変更を除く、作業ワークスペースの予約したディレクトリ
#: （`check.md §7`、ADR-074。ワークスペース・設定仕様 §3）。経過の記録と計画は、どのTASKの作業の中でも書き換えられる。
_TASK_BOUNDARY_RESERVED_DIRS = (".spec/journal", ".spec/plans")


def _task_boundary_reserved(path: str) -> bool:
    """ワークスペース相対の``path``が、予約した`.spec/journal`・`.spec/plans`のエントリ自身かその配下か（`check.md §7`）。

    パスのセグメント単位で比べ、名前が似た別のエントリ（`.spec/journals`、`.spec/plans.md`など）は含めない。
    エントリの種別（ディレクトリ、ファイル、シンボリックリンク）は問わず、ファイルシステムは読まない。
    """

    path_nfc = pathown.nfc(path)
    return any(path_nfc == d or path_nfc.startswith(d + "/") for d in _TASK_BOUNDARY_RESERVED_DIRS)


def _task_boundary_diagnostics(
    entry: DocEntry,
    git: gitutil.GitInfo,
    cwd: str,
    env: dict[str, str],
    base_commit: str | None,
    workspace_id: str,
    workspace_root: str,
    *,
    qualified_ids: bool = False,
    exclude_nested: bool = False,
) -> list[Diagnostic]:
    """TASKを明示した場合のTASK境界の検査（`check.md §7`）。TASKのIDまたはパスを明示した場合だけ呼び出す。

    許可の判定は、Gitのパスと`changes`をNFCにした字句のパスで比べるだけで、ファイルシステムは読まない
    （安全な入出力・互換性 §6.4）。差分に現れたシンボリックリンクのエントリも、そのエントリ自身の字句のパスだけで判定し、
    リンク先は使わない（基準版のツリーオブジェクトのリンク先も、現在版の`lstat`も読まない）。
    ``qualified_ids``（複合ワークスペース内での、TASKを明示した`check`）が真なら、`summary`に埋め込むTASKのIDを
    複合ワークスペースの正規形式（`ws::local`）にする（複合ワークスペース仕様 §4）。
    TASK自身のファイル、明示して生成したレポート、作業ワークスペースの予約した`.spec/journal`・`.spec/plans`
    （:func:`_task_boundary_reserved`）の変更は、単一ワークスペースでも複合ワークスペースでも比較から除く。
    ``exclude_nested``（単一ワークスペース）が真なら、入れ子のワークスペースのルートとその配下の変更を比較から除く
    （`check.md §7`、ADR-074。:func:`_nested_workspace_roots`）。除いた変更があれば、ルートごとに`SPEC-TASK-BOUNDARY-003`を
    返す。複合ワークスペースでは偽にし、規則を変えない。
    """

    display_doc_id = f"{workspace_id}::{entry.doc_id}" if qualified_ids else entry.doc_id

    if not git.available or git.executable is None or base_commit is None:
        return [
            Diagnostic(
                code="SPEC-TASK-BOUNDARY-002",
                severity="error",
                resultStatus="blocked",
                summary=messages.task_boundary_no_git(display_doc_id),
                source={"kind": "environment", "component": "git", "identifier": "git"},
            )
        ]

    changed = gitutil.collect_changed_paths(git.executable, cwd, env, base_commit, workspace_root)
    allowed = (entry.frontmatter or {}).get("changes") or []

    # 比較の対象の候補（TASK自身、明示して生成したレポート、予約したディレクトリを除いたパス）。重複は除く。
    compared: list[str] = []
    seen: set[str] = set()
    for c in changed:
        if c.invalid:
            # 名前をUTF-8として読めないパスは一覧から除く（診断は変更集合の側で1回だけ返す。安全な入出力・互換性 §6）。
            continue
        # リネームは移動元と移動先の2つのパスを検査する（安全な入出力・互換性 §6、check.md §7）。
        candidates = [c.old_path, c.path] if c.status == "R" else [c.path]
        for p in candidates:
            if (
                p is None
                or pathown.nfc(p) == pathown.nfc(entry.path)
                or p.startswith(".spec/reports/")
                or _task_boundary_reserved(p)
                or p in seen
            ):
                continue
            seen.add(p)
            compared.append(p)

    nested: dict[str, str] = {}
    if exclude_nested and compared:
        # 入れ子のワークスペースの判定は、比較の候補がある場合だけ、その候補の祖先のディレクトリだけで行う。
        # `changes`が許可する変更も、入れ子のワークスペースの配下なら比較から除いた変更として数える（`check.md §7`
        # 「その宣言が許可する変更は比較の対象にならない（除かれる）」）。
        nested = _nested_workspace_roots(
            compared, git.executable, cwd, env, base_commit, workspace_root, _changed_parent_dirs(changed)
        )
    violations = [p for p in compared if p not in nested and not _task_own_path_allows(p, allowed)]
    nested_roots = sorted(set(nested.values()))

    diags = [
        Diagnostic(
            code="SPEC-TASK-BOUNDARY-001",
            severity="error",
            resultStatus="failed",
            summary=messages.task_boundary_violation(p, display_doc_id),
            source={"kind": "file", "workspaceId": workspace_id, "path": p},
        )
        for p in violations
    ]
    # 入れ子のワークスペースとして比較から除いた変更があれば、そのルートごとに1件知らせる（`check.md §7`）。
    # 予約した`.spec/journal`・`.spec/plans`の除外は上の候補の段階で済んでいるので、ここには現れない。
    diags.extend(
        Diagnostic(
            code="SPEC-TASK-BOUNDARY-003",
            severity="warning",
            resultStatus="passed_with_warnings",
            summary=messages.task_boundary_nested_excluded(r, display_doc_id),
            source={"kind": "file", "workspaceId": workspace_id, "path": r},
        )
        for r in nested_roots
    )
    # 入れ子の判定に使う設定のパスの一覧の、名前をUTF-8として読めないパスは、診断せずに除いている（判定の結果を変えない。
    # 安全な入出力・互換性 §6、ADR-087の決定1）。変更集合のUTF-8でないパスは、変更集合の側でパスごとに診断する。
    return diags


def _unique_path_diagnostics(diagnostics: list[dict]) -> list[dict]:
    """名前をUTF-8として読めないパスの診断（`SPEC-PATH-INVALID-001`で`source.key`のないもの）の重複を1件にする。

    重複は、診断の全体をキーの順にそろえたJSONの文字列（正規化したキー）の集合で除く。最初に現れたものを残し、順序は変えない。
    """

    seen: set[str] = set()
    out: list[dict] = []
    for d in diagnostics:
        if d.get("code") == "SPEC-PATH-INVALID-001" and "key" not in d.get("source", {}):
            key = json.dumps(d, sort_keys=True, ensure_ascii=False)
            if key in seen:
                continue
            seen.add(key)
        out.append(d)
    return out


def path_not_utf8_diagnostics(raws: list[bytes], workspace_id: str | None) -> list[Diagnostic]:
    """名前をUTF-8として読めないパスごとの`SPEC-PATH-INVALID-001`（`CHECK-PATH-NOT-UTF8`。安全な入出力・互換性 §6、ADR-084の決定1）。

    ``raws``はワークスペースのルートからの相対のバイト列。同じパスは1件にし、表記（``\\xNN``）の順に並べる。
    """

    out: dict[str, Diagnostic] = {}
    for raw in raws:
        text = gitutil.display_path(raw)
        out.setdefault(
            text,
            Diagnostic(
                code="SPEC-PATH-INVALID-001", severity="error", resultStatus="failed",
                summary=messages.path_not_utf8(text), source={"kind": "file", "workspaceId": workspace_id, "path": text},
            ),
        )
    return [out[k] for k in sorted(out)]


def _changed_parent_dirs(changed: list[gitutil.ChangedPath]) -> set[str]:
    """変更集合のパス（リネームは移動元と移動先）の、真の祖先のディレクトリの集合を返す（ワークスペース相対）。"""

    parents: set[str] = set()
    for c in changed:
        if c.invalid:
            continue
        for p in (c.path, c.old_path):
            if not p:
                continue
            parts = [seg for seg in p.split("/") if seg]
            for i in range(1, len(parts)):
                parents.add("/".join(parts[:i]))
    return parents


def _path_dirs(path: str) -> list[str]:
    """ワークスペース相対の``path``から、入れ子のワークスペースのルートの候補のディレクトリを浅い順に返す。

    ``path``の祖先のディレクトリと``path``自身（`gitlink`や、`git ls-files --others`が返す`dir/`のような
    ディレクトリの変更を、ルートとして判定するため）を返す。作業ワークスペース自身のルート（空のパス）は含めない。
    名前が``.spec``のセグメントを含むディレクトリ（作業ワークスペース自身の`.spec/`とその配下、`x/.spec/y`など）は、
    入れ子のワークスペースのルートにしないので含めない（`check.md §7`）。最初の``.spec``のセグメントより深い
    ディレクトリはすべてそのセグメントを含むので、そこで打ち切る。
    """

    parts = [seg for seg in path.split("/") if seg]
    dirs: list[str] = []
    for i, seg in enumerate(parts):
        if seg == ".spec":
            break
        dirs.append("/".join(parts[: i + 1]))
    return dirs


def _is_real_dir(abs_path: str) -> bool:
    try:
        return stat.S_ISDIR(os.lstat(abs_path).st_mode)
    except OSError:
        return False


def _nested_workspace_roots(
    paths: list[str],
    executable: str,
    cwd: str,
    env: dict[str, str],
    base_commit: str,
    workspace_root: str,
    changed_parents: set[str] | None = None,
) -> dict[str, str]:
    """``paths``（ワークスペース相対の変更のパス）のうち、入れ子のワークスペースのルートまたはその配下にあるものを、
    報告に使う入れ子のワークスペースのルートへの対応で返す（`check.md §7`、ADR-074）。

    入れ子のワークスペースのルートは、作業ワークスペースのルートの下位で、作業ツリーまたは基準版に通常のファイルの
    ``.spec/bitz.yaml``を持つディレクトリとする。名前が``.spec``のセグメントを含むディレクトリはルートにしない
    （:func:`_path_dirs`）。候補は``paths``の祖先のディレクトリ（と``paths``自身）だけで、リポジトリ全体は走査しない。
    入れ子の入れ子では、最も内側のルートを選ぶ（`check.md §7`「最も内側のルートの変更として数える」）。

    - 作業ツリー: 候補のディレクトリの各セグメント、``.spec``、``bitz.yaml``を作業ワークスペースのルートから順に``lstat``し、
      途中がシンボリックリンクなら入れ子にしない（たどらない）。``bitz.yaml``は通常のファイルだけを数え、
      ディレクトリとシンボリックリンクは数えない。Gitの追跡・未追跡・無視によらない。設定の内容は読まない。
    - 基準版: 作業ツリーだけでは報告するルートが決まらない候補（内側を選ぶなら、作業ツリーで見つけたルートより深い候補）
      だけを、1回（候補が多ければ分割）の`git ls-tree`で調べる（:func:`gitutil.list_base_config_dirs`）。
      変更のパス自身は、``changed_parents``（変更集合のパスの真の祖先のディレクトリ）に含まれる場合だけ基準版で調べる。
      基準版でディレクトリだった``path``に設定があれば、その設定の削除（または移動元）も変更集合に現れるためである
      （作業ツリーのディレクトリ、`gitlink`のチェックアウト、未追跡の`dir/`は、作業ツリーの``lstat``で判定する）。
      ``changed_parents``がNoneなら、変更のパス自身も常に調べる。
    """

    root_abs = os.path.abspath(workspace_root)
    real_dir_cache: dict[str, bool] = {}

    def _real_dir(rel: str) -> bool:
        cached = real_dir_cache.get(rel)
        if cached is None:
            parent, _, _ = rel.rpartition("/")
            cached = (not parent or _real_dir(parent)) and _is_real_dir(os.path.join(root_abs, *rel.split("/")))
            real_dir_cache[rel] = cached
        return cached

    worktree_cache: dict[str, bool] = {}

    def _worktree_has_config(rel: str) -> bool:
        cached = worktree_cache.get(rel)
        if cached is None:
            cached = False
            if _real_dir(rel):
                spec_abs = os.path.join(root_abs, *rel.split("/"), ".spec")
                if _is_real_dir(spec_abs):
                    try:
                        cached = stat.S_ISREG(os.lstat(os.path.join(spec_abs, "bitz.yaml")).st_mode)
                    except OSError:
                        cached = False
            worktree_cache[rel] = cached
        return cached

    # 報告に使うルートを選ぶ向き。``ordered``の先頭に近いほど優先する（内側なら深い順）。
    def _ordered(dirs: list[str]) -> list[str]:
        return list(reversed(dirs))

    roots: dict[str, str] = {}
    # 作業ツリーで見つけたルート（なければNone）と、それより優先する基準版の候補。
    pending: dict[str, tuple[str | None, list[str]]] = {}
    for p in paths:
        dirs = _ordered(_path_dirs(p))
        wt_root = next((d for d in dirs if _worktree_has_config(d)), None)
        preferred = dirs if wt_root is None else dirs[: dirs.index(wt_root)]
        if changed_parents is not None:
            self_dir = "/".join(seg for seg in p.split("/") if seg)
            preferred = [d for d in preferred if d != self_dir or d in changed_parents]
        if preferred:
            pending[p] = (wt_root, preferred)
        elif wt_root is not None:
            roots[p] = wt_root
    if pending:
        base_dirs = gitutil.list_base_config_dirs(
            executable, cwd, env, base_commit, workspace_root,
            sorted({d for _, preferred in pending.values() for d in preferred}),
        )
        for p, (wt_root, preferred) in pending.items():
            chosen = next((d for d in preferred if d in base_dirs), wt_root)
            if chosen is not None:
                roots[p] = chosen
    return roots


def _alias_normalizer(active_ws_id: str) -> Callable[[str], str]:
    """作業ワークスペース自身を指す修飾ID（``<作業>::<ID>``）を、修飾のない``<ID>``へ戻す関数を返す。

    複合ワークスペースの統合索引は、作業ワークスペースの文書にも``<作業>::<ID>``の別名を登録する
    （他のワークスペースの文書が作業ワークスペースを修飾して参照するため）。完全検査の対象の集合では、
    作業ワークスペースの文書を常に修飾のないIDで持ち、他のメンバーの文書だけを``ws::ID``で持つ。
    """

    prefix = f"{active_ws_id}::"

    def _normalize(doc_id: str) -> str:
        return doc_id[len(prefix):] if doc_id.startswith(prefix) else doc_id

    return _normalize


def _count_checked(check_ids: set[str], id_index: dict[str, DocEntry]) -> tuple[int, int]:
    """完全検査の対象の文書の数と規範文の数を返す（`check.md §9`。数えない文書は含めない）。"""

    documents = 0
    statements = 0
    for doc_id in check_ids:
        entry = id_index.get(doc_id)
        if entry is not None and entry.counted:
            documents += 1
            statements += entry.statement_count
    return documents, statements


def _exclude_member_paths(
    changed: list[gitutil.ChangedPath], member_paths: list[str]
) -> list[gitutil.ChangedPath]:
    """ルートワークスペースの変更集合から、登録したメンバーの配下のパスを除く（複合ワークスペース仕様 §5）。

    リネームの片側だけがメンバーの配下にある場合は、ルートワークスペースの側から見て削除または追加に読み替える
    （`gitutil.collect_changed_paths`がワークスペースの外との間のリネームを扱うのと同じ）。
    """

    # メンバーのパスとGitのパスは、どちらもNFCにしたセグメントで比べる（安全な入出力・互換性 §6.1）。末尾が`/`の接頭辞なので、
    # 文字列の前方一致がセグメントの境界で成り立つ。
    prefixes = tuple(pathown.nfc(p.rstrip("/")) + "/" for p in member_paths)

    def _inside(path: str | None) -> bool:
        return path is not None and pathown.nfc(path).startswith(prefixes)

    member_parts = [tuple(gitutil.path_segments(os.fsencode(p.rstrip("/")))) for p in member_paths]

    def _raw_inside(raw: bytes) -> bool:
        # 名前をUTF-8として読めないセグメントは、どのメンバーのパスのセグメントとも一致しない（複合ワークスペース仕様 §5、ADR-086の決定1）。
        parts = tuple(gitutil.path_segments(raw))
        return any(len(parts) > len(m) and parts[: len(m)] == m for m in member_parts)

    out: list[gitutil.ChangedPath] = []
    for c in changed:
        if c.raw is not None:
            if not _raw_inside(c.raw):
                out.append(c)
            continue
        if c.status == "R" and c.old_path is not None:
            new_in, old_in = _inside(c.path), _inside(c.old_path)
            if new_in and old_in:
                continue
            if new_in:
                out.append(gitutil.ChangedPath(status="D", path=c.old_path))
            elif old_in:
                out.append(gitutil.ChangedPath(status="A", path=c.path))
            else:
                out.append(c)
            continue
        if _inside(c.path):
            continue
        out.append(c)
    return out


def _direct_reverse_references(
    context_ids: set[str],
    id_index: dict[str, DocEntry],
    statement_index: dict[str, dict],
    *,
    source_index: dict[str, DocEntry] | None = None,
    normalize: Callable[[str], str] | None = None,
) -> set[str]:
    """``context_ids``内のいずれかを直接参照する文書IDの集合を返す（`check.md §3`「直接逆参照」）。

    参照は`relations`のすべての関係（`requires`/`refines`/`addresses`/`supersedes`/`related`）を
    対象とする。参照先の解決は関係型が妥当かを問わない（存在するIDへの直接参照であれば、明示対象の
    完全検査の対象へ含める。型の不適合そのものは`relations.check_relations`が別途診断にする）。

    ``source_index``を渡すと、逆参照の走査元（＝完全検査の対象へ加える候補）をその索引だけへ絞る。複合ワークスペース内の
    単独操作では、作業ワークスペースの文書の別名（``<作業>::<ID>``）を除いた、各文書を1回だけ含む索引を渡す
    （作業ワークスペースと、ワークスペースをまたいで参照する他のメンバーの文書が候補になる。無関係なメンバーの文書は、
    ``context_ids``のいずれも参照しないため含まれない。複合ワークスペース仕様 §7）。

    ``normalize``を渡す複合ワークスペース内の単独操作では、採用する逆参照の文書を所有者で分ける。作業ワークスペースの
    文書（修飾のないID）は、``context_ids``のどの文書を参照していても採用する。他のメンバーの文書（``ws::ID``）は、
    ``context_ids``のうち作業ワークスペースの文書（修飾のないID）を参照するものだけを採用し、強い関係の閉包で到達した
    他のメンバーの文書を参照するだけの文書へは広げない（check §6「別のワークスペースの無関係な変更を対象へ混ぜない」）。

    ``normalize``は、文書IDを``context_ids``と同じ表現へそろえる（作業ワークスペース自身を指す修飾IDを
    修飾のないIDへ戻す）。返す集合の要素も正規化後の表現である。
    """

    def _norm(doc_id: str) -> str:
        return normalize(doc_id) if normalize is not None else doc_id

    # 他のメンバーの文書を採用する根拠にできる参照先（作業ワークスペースの文書）。
    working_ids = {i for i in context_ids if "::" not in i} if normalize is not None else context_ids

    result: set[str] = set()
    for doc_id, entry in (source_index if source_index is not None else id_index).items():
        source_id = _norm(doc_id)
        if source_id in context_ids:
            continue
        targets = working_ids if normalize is not None and "::" in source_id else context_ids
        relations = (entry.frontmatter or {}).get("relations") or {}
        for relation_name in ("requires", "refines", "addresses", "supersedes", "related"):
            hit = False
            for ref in relations.get(relation_name) or []:
                _target_entry, target_doc_id = relations_mod.resolve_ref(ref, id_index, statement_index)
                if target_doc_id is not None and _norm(target_doc_id) in targets:
                    result.add(source_id)
                    hit = True
                    break
            if hit:
                break
    return result


def _reverse_references_to_ids(
    target_ids: set[str],
    id_index: dict[str, DocEntry],
    *,
    source_index: dict[str, DocEntry] | None = None,
    normalize: Callable[[str], str] | None = None,
) -> set[str]:
    """``target_ids``の文書を、`relations`の5種のどれかで直接参照する文書IDの集合を返す（`check.md §3`の直接の逆参照）。

    ``target_ids``は索引に入らない文書（現在版でIDを読めないファイルしかない文書）のIDで、参照先を索引で解決できないため、参照の文書ID部分の文字列で照合する。
    ``normalize``と``source_index``の意味は:func:`_direct_reverse_references`と同じ。
    """

    if not target_ids:
        return set()

    def _norm(doc_id: str) -> str:
        return normalize(doc_id) if normalize is not None else doc_id

    result: set[str] = set()
    for doc_id, entry in (source_index if source_index is not None else id_index).items():
        source_id = _norm(doc_id)
        if source_id in target_ids:
            continue
        relations = (entry.frontmatter or {}).get("relations") or {}
        for relation_name in ("requires", "refines", "addresses", "supersedes", "related"):
            if any(
                isinstance(ref, str) and _norm(basecompare.ref_document_id(ref)) in target_ids
                for ref in relations.get(relation_name) or []
            ):
                result.add(source_id)
                break
    return result


def _resolve_selected_roots(
    parsed: ParsedArgs,
    id_index: dict[str, DocEntry],
    statement_index: dict[str, dict],
    *,
    active_ws_id: str | None = None,
    local_entries: list[DocEntry] | None = None,
    all_entries: list[DocEntry] | None = None,
    closure_index: dict[str, DocEntry] | None = None,
) -> tuple[list[Diagnostic], set[str], list[DocEntry]]:
    """明示対象を解決し、`TargetExpansion(root, interpret)`の和集合を求める。

    戻り値は``(起点の解決の診断, contextDocumentsの和集合, 起点のTASKの一覧)``。``local_entries``を
    渡すと、明示パスの対象の解決を作業ワークスペース自身の文書だけへ限定する（複合ワークスペース仕様 §7
    「明示のパスは、作業ワークスペースのルート相対で解決する」。省略時は``id_index``全体から作る＝単一ワークスペース
    のときの既存の挙動）。``closure_index``は閉包を作る索引で、複合ワークスペースでは向きに反するエッジ（`skip-edge`）を
    除いたビュー（複合ワークスペース仕様 §4.2。:func:`bitz.multirelate.direction_filtered_index`）。省略時は``id_index``。
    """

    # 明示のパスは、索引に入る文書（重複でも`skip-document`でもない）のものだけを解決する。索引にない文書のパスは起点の不在として扱う
    # （文書IDの重複した文書のパスで`id_index`を引いて失敗しない）。
    path_source = relations_mod.valid_entries(local_entries) if local_entries is not None else list(id_index.values())
    # 曖昧さは、`skip-document`の文書を含むすべての仕様ファイルのパスで数える（check §2）。解決できるのは索引に入る文書だけである。
    path_index = pathown.build_nfc_path_index(
        ((e.path, e.doc_id) for e in path_source if e.doc_id is not None),
        all_paths=(e.path for e in all_entries) if all_entries is not None else None,
    )

    diags: list[Diagnostic] = []
    context_ids: set[str] = set()
    task_roots: list[DocEntry] = []

    for target in parsed.positionals:
        root_id = _resolve_target(target, id_index, statement_index, path_index, active_ws_id=active_ws_id)
        if root_id is None:
            diags.append(
                Diagnostic(
                    code="CTX-ROOT-MISSING-001",
                    severity="error",
                    resultStatus="failed",
                    summary=messages.root_missing_explicit(target),
                    source={"kind": "invocation", "argument": target},
                )
            )
            continue
        expansion = targetexpand.target_expansion(
            root_id, "interpret", closure_index if closure_index is not None else id_index, statement_index
        )
        if expansion is not None:
            context_ids.update(expansion.context_documents)
        entry = id_index[root_id]
        if entry.kind == "TASK":
            task_roots.append(entry)

    return diags, context_ids, task_roots


_ALWAYS_KEEP_CATALOG_CODES = {"SPEC-WORKSPACE-UNKNOWN-001", "SPEC-ID-DUPLICATE-001"}


def _filter_catalog_diagnostics_for_scope(
    diags: list[Diagnostic], entries: list[DocEntry], checked_paths: set[str]
) -> list[Diagnostic]:
    """`scope: selected`向けに、文書の一覧全体の診断を完全検査の対象文書だけへ絞る（`check.md §3`）。

    ワークスペース単位の診断（設定・`.spec/`内の未知のエントリ・仕様文書のファイル数の上限）と、ID重複のように
    軽量な索引の構築自体に関わる診断は、対象文書に関わらず常に残す（
    :data:`_ALWAYS_KEEP_CATALOG_CODES`）。それ以外の`source.kind == "file"`かつパスが文書の一覧内の
    いずれかの文書に一致する診断（フロントマター・EARS-AI・スタイルなど、文書ごとの完全検査の結果）は、
    そのパスが``checked_paths``（完全検査の対象文書のパスの集合）に含まれる場合だけ残す。
    文書の一覧内のどの文書のパスにも一致しないファイルの診断（`.spec`の仕様文書の数の上限、
    `.spec/<kind>/`直下の未知のエントリなど、文書として解析されなかったもの）は常に残す。
    """

    doc_paths_all = {e.path for e in entries}
    out: list[Diagnostic] = []
    for d in diags:
        if d.code in _ALWAYS_KEEP_CATALOG_CODES:
            out.append(d)
            continue
        src = d.source
        if src.get("kind") != "file":
            out.append(d)
            continue
        path = src.get("path")
        if path not in doc_paths_all:
            out.append(d)
            continue
        if path in checked_paths:
            out.append(d)
    return out


def _other_member_duplicate_diagnostics(
    scope: str,
    parsed: ParsedArgs,
    workspace_id: str,
    catalog: document_mod.CatalogResult,
    member_catalogs: dict[str, document_mod.CatalogResult],
    normalize: Callable[[str], str] | None,
    *,
    start_ids: set[str],
    owning_ids: set[str] | None,
    direction: multirelate.DirectionScope | None = None,
) -> list[dict]:
    """複合ワークスペース内の単独操作で、閉包を作るときに辿る他のメンバーの文書IDの重複を返す（関係・トレースモデル §5.1、確認事項C96）。

    作業ワークスペース自身の重複は、完全検査の文書の一覧の診断（``catalog_diags``）が返すので、ここでは扱わない。他のメンバーの文書は
    その一覧の診断を返さない（到達した文書だけを検査する）ため、重複した文書は索引に入らず、閉包から黙って外れていた。辿るIDは、
    スコープごとの閉包を作る規則に問う。`selected`は明示対象の`TargetExpansion(root, interpret)`、`changed`は変更から選んだ所有文書の強い関係の閉包、
    `full`は作業ワークスペースのすべての文書の強い関係の閉包（`check` §3）。`related`の参照先と、閉包と無関係な重複は返さない。
    向きに反すると判定したエッジの参照先は辿らない（複合ワークスペース仕様 §4.2の2026-12-05の追記。``direction``は`check`の範囲の向きの検査）。
    """

    tracker = dupclosure.tracker_for(
        {workspace_id: catalog.entries, **{wid: cat.entries for wid, cat in member_catalogs.items()}}, workspace_id, True,
        direction=direction,
    )
    if tracker is None:
        return []

    if scope == "selected":
        path_index = pathown.build_nfc_path_index(
            ((e.path, e.doc_id) for e in relations_mod.valid_entries(catalog.entries) if e.doc_id is not None),
            all_paths=(e.path for e in catalog.entries),
        )
        roots = [path_index.get(pathown.nfc(target), target) for target in parsed.positionals]

        def closure_ids(idx: dict[str, DocEntry], stmt: dict[str, dict], variant_direction=None) -> set[str]:
            ids: set[str] = set()
            closure = variant_direction.closure_index(idx) if variant_direction is not None else idx
            for target in parsed.positionals:
                root_id = _resolve_target(target, idx, stmt, path_index, active_ws_id=workspace_id)
                if root_id is None:
                    continue
                expansion = targetexpand.target_expansion(root_id, "interpret", closure, stmt)
                if expansion is not None:
                    ids.update(expansion.traversed_documents)
            return ids

    else:
        starts = owning_ids if owning_ids is not None else start_ids
        roots = list(starts)

        def closure_ids(idx: dict[str, DocEntry], stmt: dict[str, dict], variant_direction=None) -> set[str]:
            closure = variant_direction.closure_index(idx) if variant_direction is not None else idx
            return starts | basecompare.strong_dependency_closure(starts, closure, normalize=normalize)

    groups = [g for g in tracker.traversed(closure_ids, roots) if g.workspace_id != workspace_id]
    return tracker.diagnostics(groups)


def _base_root_for_git(repo_root: str, base_path: str) -> str:
    """基準版のワークスペースの対応表の``path``（リポジトリのルートからの相対、``.``を含む）から絶対パスを組み立てる。

    ``base_path``のディレクトリが現在の作業ツリーに存在しなくてもよい（リネームや削除の後でもGitの
    ツリーオブジェクトの参照は、経路の文字列演算だけで完結する。`gitutil._repo_root_relative_offset`参照）。
    """

    if base_path == ".":
        return repo_root
    return os.path.join(repo_root, *base_path.split("/"))


def _base_unreadable_diag() -> Diagnostic:
    """単一ワークスペースで、基準版の仕様文書の一覧または内容をGitから読めない（`CHECK-BASE-UNREADABLE`。`check` §5、ADR-082の決定2）。"""

    return Diagnostic(
        code="SPEC-GIT-BASE-001",
        severity="error",
        resultStatus="blocked",
        summary=messages.GIT_BASE_UNREADABLE,
        source={"kind": "environment", "component": "git"},
    )


def _changes_unreadable_diag() -> Diagnostic:
    """単一ワークスペースで、変更集合または入れ子の判定に使う設定のパスの一覧をGitから求められない（`CHECK-GIT-CHANGES-UNREADABLE`。
    `check` §5、ADR-083の決定3）。"""

    return Diagnostic(
        code="SPEC-GIT-CHANGES-001",
        severity="error",
        resultStatus="blocked",
        summary=messages.GIT_CHANGES_UNREADABLE,
        source={"kind": "environment", "component": "git"},
    )


def _protection_enabled(
    current_config: dict | None,
    git: gitutil.GitInfo,
    cwd: str,
    env: dict[str, str],
    base_commit: str,
    base_workspace_root: str,
    *,
    validate_limits: bool = True,
) -> bool:
    """承認済み要求の保護が有効か（文書・フロントマター・状態仕様 §8、ADR-082の決定4）。

    基準版と現在版の作業ワークスペースの設定のどちらかで有効なら有効とし、どちらの設定でも`false`と明示した場合だけ無効とする。
    現在版の設定で有効なら、基準版の設定を読まない。基準版に設定がない場合、基準版の設定を読めない場合、スキーマに適合しない場合
    （停止する設定）は、基準版の側を有効とみなし、基準版の設定の不適合は診断しない。``validate_limits``は、複合ワークスペースの
    メンバーの設定（`limits`を持てない。全体事前検査と同じく値を検査しない）だけ偽にする。
    """

    if basecompare.protection_enabled(current_config):
        return True
    if not git.available or git.executable is None:
        return True
    raw = gitutil.show_base_file(git.executable, cwd, env, base_commit, base_workspace_root, config_mod.CONFIG_PATH)
    if raw is None:
        return True
    base_outcome = config_mod.load_config(raw, validate_limits=validate_limits)
    if base_outcome.stop or base_outcome.config is None:
        return True
    return basecompare.protection_enabled(base_outcome.config)


def _new_history(
    git: gitutil.GitInfo, cwd: str, env: dict[str, str], base_commit: str | None, limits: limits_mod.Limits
) -> approvedhistory.History | None:
    """承認済み要求の保護の途中のコミットの読取り（文書・フロントマター・状態仕様 §8.1）。作るだけではGitを呼ばない。"""

    if base_commit is None or not git.available or git.executable is None:
        return None
    return approvedhistory.History(git.executable, cwd, env, base_commit, limits.historyCommitCount)


def _history_judge(
    history: approvedhistory.History | None, workspace_root: str, workspace_id: str, limits: limits_mod.Limits
) -> basecompare.HistoryJudge | None:
    """違反の候補から途中のコミットの判定を返す関数。途中のコミットは現在版の作業ワークスペースのルートの配下を読む（§8.1）。"""

    if history is None:
        return None
    return lambda candidate_ids: history.evaluate(workspace_root, workspace_id, limits, candidate_ids)


def _member_check_diagnostics(
    entries: list[DocEntry],
    ws_id: str,
    ws_root_abs: str,
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
    area_roots: dict[str, str],
    root_ws_id: str,
) -> list[Diagnostic]:
    diags: list[Diagnostic] = []
    for entry in relations_mod.valid_entries(entries):
        diags.extend(
            multirelate.field_diagnostics(
                entry, ws_id, local_id_indices, local_stmt_indices, known_ws_ids, root_ws_id=root_ws_id
            )
        )
    diags.extend(multirelate.path_diagnostics(entries, ws_id, ws_root_abs, area_roots))
    diags.extend(
        multirelate.coverage_diagnostics(
            entries, ws_id, local_id_indices, local_stmt_indices, known_ws_ids, root_ws_id=root_ws_id
        )
    )
    return diags


def _member_base_diagnostics(
    git: gitutil.GitInfo,
    cwd: str,
    env: dict[str, str],
    base_commit: str,
    repo_root: str,
    base_path: str,
    ws_id: str,
    ws_root_abs: str,
    entries: list[DocEntry],
    current_by_id: dict[str, DocEntry],
    limits: limits_mod.Limits = limits_mod.ABSOLUTE,
    *,
    current_config: dict | None = None,
    validate_base_limits: bool = True,
    history: approvedhistory.History | None = None,
    changed_paths: list[gitutil.ChangedPath] | None = None,
) -> list[Diagnostic]:
    base_root = _base_root_for_git(repo_root, base_path)
    try:
        base_by_id = basecompare.load_base_catalog(git, cwd, env, base_commit, base_root, ws_id, limits)
    except gitutil.GitReadError:
        # 複合ワークスペースでは、基準版の内容を読めない場合を`SPEC-MULTI-GIT-001`とする（安全な入出力・互換性 §4.1）。
        # 通常は全体事前検査が先に返すので、ここへは来ない。基準版との比較は行わない。
        return [multiws.git_unreadable_diag()]
    current_ids_present = {e.doc_id for e in entries if e.doc_id is not None}
    # 基準版と同じパスに、現在版でIDを読めないファイルがある文書は、削除にも比較にもしない（確認事項C105）。
    unreadable_paths = basecompare.unreadable_id_paths(entries)
    base_by_id = basecompare.exclude_unreadable_paths(base_by_id, unreadable_paths, current_ids_present)
    diags: list[Diagnostic] = []
    diags.extend(
        basecompare.state_transition_diagnostics(
            base_by_id, current_by_id, ws_id, current_ids_present=current_ids_present
        )
    )
    # 保護の有無は、このワークスペース自身の基準版と現在版の設定で決める（ADR-082の決定5）。
    if _protection_enabled(current_config, git, cwd, env, base_commit, base_root, validate_limits=validate_base_limits):
        diags.extend(
            basecompare.approved_protection_diagnostics(
                base_by_id, current_by_id, ws_id, history=_history_judge(history, ws_root_abs, ws_id, limits)
            )
        )
    current_by_path = basecompare.by_path(relations_mod.valid_entries(entries))
    base_by_path = basecompare.by_path(base_by_id.values())
    changed_paths_ws: list[gitutil.ChangedPath] = list(changed_paths or [])
    changed_doc_ids = basecompare.changed_spec_document_ids(changed_paths_ws, current_by_path, base_by_path)
    # 自ワークスペースを修飾した参照（``ws::DOC``）も変更された文書へ照合する（単独の操作と同じ。確認事項C80）。
    diags.extend(
        basecompare.impact_candidate_diagnostics(
            changed_doc_ids, current_by_id, ws_id, normalize=_alias_normalizer(ws_id), qualify_summary_ids=True,
        )
    )
    return diags


def _run_all_workspaces_members(
    parsed: ParsedArgs,
    cwd: str,
    env: dict[str, str],
    git: gitutil.GitInfo,
    pre: multiws.PrecheckResult,
    revision: dict | None,
    resolved_base: str | None,
    started: int,
) -> tuple[dict, int]:
    """事前検査を通過した`--all-workspaces`のメンバーの処理（`複合ワークスペース仕様 §6・§8・§9`）。"""

    workspaces = multiws.ordered_workspaces(pre)
    known_ws_ids = {wid for wid, _, _ in workspaces}
    area_roots = {wid: os.path.abspath(root) for wid, root, _ in workspaces}
    # 複合ワークスペースでは、ルートワークスペースの設定の`limits`をすべてのワークスペースのファイル単位の上限へ使う（安全な入出力・互換性 §4.1）。
    limits = limits_mod.from_config(pre.root_config)

    per_ws_entries: dict[str, list[DocEntry]] = {}
    per_ws_catalog_diags: dict[str, list[Diagnostic]] = {}
    per_ws_stmt_count: dict[str, int] = {}
    local_id_indices: dict[str, dict[str, DocEntry]] = {}
    local_stmt_indices: dict[str, dict[str, dict]] = {}

    for wid, root, _relpath in workspaces:
        catalog = multirelate.member_catalog(root, wid, limits)
        for e in catalog.entries:
            e.body = None
        per_ws_entries[wid] = catalog.entries
        # `SPEC-FILE-NAME-001`は`--all-workspaces`のメンバーの結果では`source`に`key`を持たない
        # （fixture MULTI-011。ファイル名の不一致はフロントマターの特定のフィールドではなくファイル全体の性質のため、
        # 複合ワークスペースの全体結果ではキーを省く。単一ワークスペースの`scope: full`（SINGLE-014）は既存どおり
        # `key: "id"`を保つ。`document.py`の生成規則は変えず、ここで複合ワークスペースの結果だけ調整する）。
        for d in catalog.diagnostics:
            if d.code == "SPEC-FILE-NAME-001" and "key" in d.source:
                d.source = {k: v for k, v in d.source.items() if k != "key"}
        per_ws_catalog_diags[wid] = catalog.diagnostics
        per_ws_stmt_count[wid] = catalog.checked_statement_count
        local_id_indices[wid] = relations_mod.build_id_index(catalog.entries)
        local_stmt_indices[wid] = relations_mod.build_statement_index(catalog.entries)

    # 横断エッジ（修飾IDで解決したエッジ）を含めた循環検査は、複合ワークスペース全体を1つのグラフとして
    # 1回だけ計算し、循環に参加するエッジの宣言元のワークスペースへ結果を配る（関係・トレースモデル §4）。
    cycle_diags_by_ws: dict[str, list[Diagnostic]] = {wid: [] for wid, _root, _rel in workspaces}
    # 向きに反するエッジ（複合ワークスペース仕様 §4.2）は`skip-edge`で、循環の検査に含めない。`check`はすべてのエッジの向きを検査する。
    for d in multirelate.global_cycle_diagnostics(per_ws_entries, root_ws_id=pre.root_id):
        cycle_diags_by_ws.setdefault(d.source.get("workspaceId"), []).append(d)

    base_map: dict[str, str] = {}
    if resolved_base is not None:
        base_map = multiws.base_workspace_map(
            git, cwd, env, resolved_base, pre.repo_root, current_root_id=pre.root_id
        )
    current_map = {wid: relpath for wid, _root, relpath in workspaces}

    # 途中のコミットは、1回の起動の中で各ワークスペースが共有する（違反の候補がある場合だけ読む。`check` §5）。
    # 上限`historyCommitCount`はルートの設定の値を使う（安全な入出力・互換性 §4.1）。
    history = _new_history(git, cwd, env, resolved_base, limits)
    # 保護の有無は、各ワークスペース自身の基準版と現在版の設定で決める（`safety.protectApprovedRequirements`。ADR-082の決定5）。
    configs_by_ws: dict[str, dict | None] = {pre.root_id: pre.root_config, **{m.id: m.config for m in pre.members}}

    top_level_diags: list[Diagnostic] = []
    for deleted_id in sorted(set(base_map) - set(current_map)):
        base_root = _base_root_for_git(pre.repo_root, base_map[deleted_id])
        try:
            base_by_id = basecompare.load_base_catalog(git, cwd, env, resolved_base, base_root, deleted_id, limits)
        except gitutil.GitReadError:
            # 通常は全体事前検査が先に`SPEC-MULTI-GIT-001`を返す（安全な入出力・互換性 §4.1）。削除の検出を黙って省かない。
            if all(d.code != "SPEC-MULTI-GIT-001" for d in top_level_diags):
                top_level_diags.append(multiws.git_unreadable_diag())
            continue
        top_level_diags.extend(
            basecompare.state_transition_diagnostics(base_by_id, {}, deleted_id, current_ids_present=set())
        )

    ws_results: list[dict] = []
    for wid, root, relpath in workspaces:
        entries = per_ws_entries[wid]
        diags: list[Diagnostic] = multiws.config_warnings(root) + list(per_ws_catalog_diags[wid])
        diags.extend(
            _member_check_diagnostics(
                entries, wid, root, local_id_indices, local_stmt_indices, known_ws_ids, area_roots, pre.root_id
            )
        )
        diags.extend(cycle_diags_by_ws.get(wid, []))
        ws_changes: list[gitutil.ChangedPath] = []
        if resolved_base is not None and git.available and git.executable:
            # 各ワークスペースの変更集合。ルートワークスペースは、登録したメンバーの配下を所有しない（複合ワークスペース仕様 §5）。
            ws_changes = gitutil.collect_changed_paths(git.executable, cwd, env, resolved_base, root)
            if relpath == ".":
                ws_changes = _exclude_member_paths(ws_changes, [m.path for m in pre.members])
            # 名前をUTF-8として読めないパスは、所有するワークスペースの結果に、そのルートからの相対のパスで置く（ADR-086の決定1）。
            diags.extend(path_not_utf8_diagnostics([c.raw for c in ws_changes if c.raw is not None], wid))
        if resolved_base is not None and wid in base_map:
            diags.extend(
                _member_base_diagnostics(
                    git, cwd, env, resolved_base, pre.repo_root, base_map[wid], wid, root, entries,
                    local_id_indices[wid], limits,
                    current_config=configs_by_ws.get(wid), validate_base_limits=(wid == pre.root_id), history=history,
                    changed_paths=ws_changes,
                )
            )

        diag_dicts = sort_diagnostics([d.to_dict() for d in diags])
        ws_status = status_from_diagnostics(diag_dicts)
        ws_results.append(
            {
                "id": wid,
                "path": relpath,
                "status": ws_status,
                # 単一ワークスペースと同じく、`skip-document`（フロントマター・ファイル名・EARS構文の`hard`、ID重複）の
                # 文書は数えない（`check`仕様 §9「すべての仕様文書を完全検査した文書数」、SINGLE-014・MULTI-011）。
                "checkedDocumentCount": sum(
                    1 for e in entries if e.counted and e.hard is None and not e.duplicate
                ),
                "checkedStatementCount": per_ws_stmt_count[wid],
                "durationMs": 0,
                "diagnostics": diag_dicts,
            }
        )

    top_level_dicts = sort_diagnostics([d.to_dict() for d in top_level_diags])
    overall_status = worst_status([w["status"] for w in ws_results] + [status_from_diagnostics(top_level_dicts)])

    result: dict = {
        "schemaVersion": "1.0",
        "operation": "check",
        "status": overall_status,
        "scope": "all-workspaces",
        "multiWorkspace": {"id": pre.root_id, "path": "."},
        "workspaces": ws_results,
        "revision": revision,
        "durationMs": max(0, time.monotonic_ns() // 1_000_000 - started),
        "diagnostics": top_level_dicts,
    }

    if "--report" in parsed.flags:
        failure = reportio.write_report(pre.repo_root, pre.root_id, "check", result)
        if failure is not None:
            # レポートの書き込みの失敗も、ほかの診断と同じく結果・診断・終了コード §7の順に並べる（`verify`と同じ）。
            diags_top = sort_diagnostics(list(result["diagnostics"]) + [failure.to_dict()])
            result["diagnostics"] = diags_top
            overall_status = worst_status([w["status"] for w in ws_results] + [status_from_diagnostics(diags_top)])
            result["status"] = overall_status

    return result, EXIT_CODE_BY_STATUS[overall_status]


def _run_all_workspaces(parsed: ParsedArgs, cwd: str, env: dict[str, str]) -> tuple[dict, int]:
    """`check --all-workspaces`（`複合ワークスペース仕様 §8`）。"""

    started = time.monotonic_ns() // 1_000_000
    git = gitutil.detect_git(cwd, env)
    base_arg = parsed.single.get("--base", "HEAD")

    revision: dict | None = None
    resolved_base: str | None = None
    revision_unreadable = False
    if git.available and git.executable:
        try:
            head_commit, resolved_base, dirty = gitutil.check_revision(
                git.executable, cwd, env, base_arg if "--base" in parsed.single else None
            )
        except gitutil.GitChangesError:
            # リポジトリのルート、`HEAD`の参照、作業ツリーの状態を読めない（`check` §5）。全体事前検査の後に止める。
            revision_unreadable = True
            head_commit, resolved_base, dirty = None, None, False
        if "--base" in parsed.single and resolved_base is None and not revision_unreadable:
            raise CliArgError("check", f"--baseを解決できません: {base_arg}")
        if head_commit is not None:
            revision = {"base": resolved_base, "commit": head_commit, "dirty": dirty}
    else:
        if "--base" in parsed.single:
            raise CliArgError("check", f"--baseを解決できません: {base_arg}")

    extra_revs = [resolved_base] if resolved_base is not None else []
    pre = multiws.precheck(
        cwd, git, env, extra_config_revs=extra_revs, require_declaration=True, limit_base_rev=resolved_base
    )
    if pre.discovery_failed:
        raise CliArgError("check", "複合ワークスペースのルートワークスペースの設定を発見できません")

    stop_diags = list(pre.diagnostics)
    if pre.ok and revision_unreadable:
        stop_diags = [multiws.git_unreadable_diag()]
    elif pre.ok:
        try:
            return _run_all_workspaces_members(parsed, cwd, env, git, pre, revision, resolved_base, started)
        except multirelate.CatalogStopped as stop:
            stop_diags = stop.diagnostics
        except (gitutil.GitChangesError, gitutil.GitReadError):
            # ワークスペースの変更集合、または基準版のカタログ（ルートの設定）をGitから読めない場合は、空の結果として扱わず、全体事前検査で
            # Gitの境界を確定できない場合と同じく`SPEC-MULTI-GIT-001`で止める（ADR-083の決定4）。
            stop_diags = [multiws.git_unreadable_diag()]

    diagnostics = sort_diagnostics([d.to_dict() for d in stop_diags])
    status = status_from_diagnostics(diagnostics)
    result: dict = {
        "schemaVersion": "1.0",
        "operation": "check",
        "status": status,
        "scope": "all-workspaces",
        "multiWorkspace": {"id": pre.root_id, "path": "."},
        "workspaces": [],
        "revision": revision,
        "durationMs": max(0, time.monotonic_ns() // 1_000_000 - started),
        "diagnostics": diagnostics,
    }
    if "--report" in parsed.flags:
        activews.save_all_workspaces_report(pre, "check", result)
    return result, EXIT_CODE_BY_STATUS[result["status"]]


def _stopped_result(
    stop: activews.StoppedSelection, scope: str, revision: dict | None, want_report: bool, started: int
) -> tuple[dict, int]:
    """複合ワークスペースの単独の`check`が全体事前検査で停止した結果（複合ワークスペース仕様 §7、ADR-063）。

    作業ワークスペースの処理を始めていないため、件数はすべて0にする。Gitの境界を確定できずに停止したときは
    `revision`を`null`にし、`scope: changed`は基準版を必要とするため`full`にする（結果・診断・終了コード §2）。
    """

    if stop.git_boundary_unknown:
        revision = None
        if scope == "changed":
            scope = "full"
    diagnostics = sort_diagnostics(stop.diagnostics)
    status = status_from_diagnostics(diagnostics)
    result: dict = {
        "schemaVersion": "1.0",
        "operation": "check",
        "status": status,
        "scope": scope,
        "workspace": {"id": stop.workspace_id, "path": stop.rel_path},
        "revision": revision,
    }
    if scope == "changed":
        result["selection"] = {"changedPathCount": 0, "targetDocumentCount": 0, "excludedCodeTestPathCount": 0}
    else:
        result["checkedDocumentCount"] = 0
        result["checkedStatementCount"] = 0
    result["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
    result["diagnostics"] = diagnostics
    if want_report:
        activews.save_stop_report(stop, "check", result)
    return result, EXIT_CODE_BY_STATUS[result["status"]]


# 基準版と HEAD が異なるとき、差戻し確認が必要な編集だけ HEAD の一覧を読む。
HeadCatalog = Callable[[], dict[str, DocEntry]]
PrepareWrite = Callable[[document_mod.CatalogResult, dict[str, DocEntry], HeadCatalog], tuple[str, bytes] | None]


def run(
    parsed: ParsedArgs, cwd: str, env: dict[str, str], *,
    prepare_write: PrepareWrite | None = None,
    initial_config: bytes | None = None,
) -> tuple[dict, int]:
    """書込み時は基準版と現在版を確定した後、変更案を含む一覧で通常の全体検査を行う。"""
    if "--all-workspaces" in parsed.flags:
        return _run_all_workspaces(parsed, cwd, env)

    scope_requested: str
    if parsed.positionals:
        scope_requested = "selected"
    elif "--full" in parsed.flags:
        scope_requested = "full"
    else:
        scope_requested = "changed"
    want_report = "--report" in parsed.flags

    started = time.monotonic_ns() // 1_000_000
    git = gitutil.detect_git(cwd, env)
    base_arg = parsed.single.get("--base", "HEAD")

    revision: dict | None = None
    # リポジトリのルート、`HEAD`の参照、作業ツリーの状態をGitから読めない場合は、`revision: null`へ縮退せず、作業ワークスペースを
    # 決めた後に操作を止める（単一ワークスペースで`SPEC-GIT-CHANGES-001`、複合ワークスペースで`SPEC-MULTI-GIT-001`。`check` §5）。
    revision_unreadable = False
    if git.available and git.executable:
        # 終了コード4になるのは、明示した`--base`を解決できない場合だけである（結果・診断・終了コード §2）。
        # `--base`を省略したときの`HEAD`が解決できない、コミットのないリポジトリは`revision: null`へ縮退する。
        try:
            head_commit, base_commit, dirty = gitutil.check_revision(
                git.executable, cwd, env, base_arg if "--base" in parsed.single else None
            )
        except gitutil.GitChangesError:
            revision_unreadable = True
            head_commit, base_commit, dirty = None, None, False
        if "--base" in parsed.single and base_commit is None and not revision_unreadable:
            raise CliArgError("check", f"--baseを解決できません: {base_arg}")
        if head_commit is None:
            # コミットのないリポジトリ: `revision`を`null`へ縮退する（安全な入出力・互換性 §8）。
            revision = None
        else:
            revision = {"base": base_commit, "commit": head_commit, "dirty": dirty}
    else:
        if "--base" in parsed.single:
            raise CliArgError("check", f"--baseを解決できません: {base_arg}")
        revision = None

    # `scope: changed`（引数なし）はGitの基準版を解決できない場合、`scope: full`へ縮退する
    # （check.md §10、安全な入出力・互換性 §8）。Git不在の縮退だけ`SPEC-GIT-DEGRADED-001`（重大度`warning`）で
    # 示す。コミットのないリポジトリ（Gitは利用できるがHEADがない）は、黙って全体検査へ縮退する。
    scope = scope_requested
    git_degraded = False
    if scope_requested == "changed" and revision is None and not revision_unreadable:
        scope = "full"
        if not git.available:
            git_degraded = True

    # 書込みでは初回コミット前のブランチでも、明示した別の基準版が解決できれば比較する。
    # 従来の check は HEAD のない場合、revision とともに基準版も省略する。
    if prepare_write is None or "--base" not in parsed.single:
        base_commit = revision["base"] if revision is not None else None

    loc = locate_workspace(cwd, git, env)
    if initial_config is not None:
        loc = WorkspaceLocation(cwd, os.path.join(cwd, ".spec", "bitz.yaml"))

    requested_workspace = parsed.single.get("--workspace")

    # --- 作業ワークスペースの決定（複合ワークスペース仕様 §3）。--------------------------------------------
    # リポジトリのルートが複合ワークスペースを宣言している場合は、修飾IDの起点の有無によらず事前検査を行い、
    # 作業ワークスペースを (a) 修飾IDの起点の所有ワークスペース、(b) `--workspace`、(c) 現在のディレクトリの
    # 最寄りの設定のワークスペース、の順で決める（`activews.select_active`。(a)と(b)が食い違えば引数不正＝終了コード4）。
    # 単一ワークスペースは軽量な従来の経路のまま、事前検査を行わない。`--all-workspaces`は別の経路
    # （`_run_all_workspaces`）が処理するためここには来ない。
    sel = activews.select_active(
        "check", parsed.positionals, requested_workspace, cwd, git, env, loc, limit_base_rev=base_commit
    )
    if sel.stop is not None:
        return _stopped_result(sel.stop, scope, revision, want_report, started)
    multi_pre = sel.pre
    loc = sel.loc
    workspace_rel_path = sel.rel_path

    outcome: config_mod.ConfigOutcome | None = None
    if loc.config_path is not None:
        outcome = (config_mod.load_config(initial_config) if initial_config is not None
                   else config_mod.read_config(loc.config_path))

    activews.check_requested_workspace("check", requested_workspace, outcome)

    diagnostics: list[dict] = []
    workspace_id: str | None
    checked_document_count = 0
    checked_statement_count = 0
    selection: dict | None = None

    if git_degraded:
        diagnostics.append(
            {
                "code": "SPEC-GIT-DEGRADED-001",
                "severity": "warning",
                "resultStatus": "passed_with_warnings",
                "summary": messages.GIT_DEGRADED_FULL_FALLBACK,
                "source": {"kind": "environment", "component": "git", "identifier": "git"},
            }
        )

    catalog_stopped = False
    preloaded_base: dict[str, DocEntry] = {}
    if loc.config_path is None:
        workspace_id = None
        diagnostics.append(
            {
                "code": "SPEC-WORKSPACE-MISSING-001",
                "severity": "error",
                "resultStatus": "blocked",
                "summary": ".spec/bitz.yamlがありません",
                "source": {"kind": "environment", "component": "workspace", "identifier": "."},
            }
        )
    else:
        assert outcome is not None
        workspace_id = outcome.workspace_id
        # 停止の有無にかかわらず、BOM／未知のキー／`profiles`の警告（`continue`継続単位）を残す。
        diagnostics.extend(d.to_dict() for d in outcome.diagnostics)
        diagnostics.extend(d.to_dict() for d in outcome.warnings)
        # 全体事前検査（設定）が非成功なら文書の検査を開始しない（check.md §4「1」）。
        if not outcome.stop:
            assert loc.root is not None
            # 複合ワークスペースの統合索引は、作業ワークスペースがカタログ（ルートまたはメンバー）に登録されている
            # ときだけ使う（カタログ外の入れ子のワークスペースは、従来どおり単一ワークスペースとして扱う）。
            ws_roots: dict[str, str] = {}
            if multi_pre is not None and multi_pre.ok:
                ws_roots = {wid: root for wid, root, _rel in multiws.ordered_workspaces(multi_pre)}
            multi_active = multi_pre is not None and multi_pre.ok and workspace_id in ws_roots
            # 上限は、単一ワークスペースでは作業ワークスペースの設定、複合ワークスペースではルートの設定から決める（安全な入出力・互換性 §4.1）。
            limits = limits_mod.for_workspace(
                outcome.config, multi_pre.root_config if multi_pre is not None else None, multi_active=multi_active
            )
            if initial_config is not None:
                catalog = document_mod.CatalogResult()  # init は .spec が存在しない場合に限る
            else:
                catalog = document_mod.build_catalog(
                    loc.root, workspace_id, limits=limits, qualify_summary_ids=multi_active
                )
            # 仕様文書の探索失敗や件数上限の超過は`stop-operation`なので、その診断だけを返し、
            # 関係・パス・基準版との比較などの後続の検査へ進まない（診断レジストリ、安全な入出力・互換性 §4.1）。
            catalog_stopped = catalog.stopped
            if catalog_stopped:
                diagnostics.extend(d.to_dict() for d in catalog.diagnostics)
            elif base_commit is not None:
                # 基準版の仕様文書の一覧または内容をGitから読めない場合は、基準版との比較（状態遷移、削除の検出、承認済み要求の保護、
                # 影響候補）を始めず、操作を止める（`stop-operation`。`check` §5、ADR-082の決定2）。複合ワークスペースでは
                # `SPEC-MULTI-GIT-001`とする（安全な入出力・互換性 §4.1。通常は全体事前検査が先に返す）。
                try:
                    preloaded_base = basecompare.load_base_catalog(
                        git, cwd, env, base_commit, loc.root, workspace_id, limits
                    )
                except gitutil.GitToplevelError:
                    # リポジトリのルートを読めない（基準版の読取りの途中でも`SPEC-GIT-BASE-001`にしない。`check` §5）。
                    catalog_stopped = True
                    diagnostics.append(
                        (multiws.git_unreadable_diag() if multi_active else _changes_unreadable_diag()).to_dict()
                    )
                except gitutil.GitReadError:
                    catalog_stopped = True
                    diagnostics.append(
                        (multiws.git_unreadable_diag() if multi_active else _base_unreadable_diag()).to_dict()
                    )
        # 変更集合、または入れ子のワークスペースの判定に使う設定のパスの一覧をGitから求められない場合は、空の結果として扱わず、
        # それまでの文書の検査の結果を捨てて操作を止める（`stop-operation`。`check` §5、ADR-083の決定3）。複合ワークスペースでは
        # `SPEC-MULTI-GIT-001`とする（ADR-083の決定4）。
        stop_mark = len(diagnostics)
        try:
            if not outcome.stop and not catalog_stopped:
                if revision_unreadable:
                    raise gitutil.GitChangesError("リポジトリのルート、HEADの参照、または作業ツリーの状態を読めません")
                assert loc.root is not None
                overlay = None
                if prepare_write is not None:
                    if multi_pre is not None or loc.root != cwd:
                        raise CliArgError("check", "単一ワークスペースを確定できません")

                    def head_catalog() -> dict[str, DocEntry]:
                        if revision is None:
                            return {}
                        if revision["commit"] == base_commit:
                            return preloaded_base
                        return basecompare.load_base_catalog(
                            git, cwd, env, revision["commit"], cwd, workspace_id, limits
                        )

                    overlay = prepare_write(catalog, preloaded_base, head_catalog)
                    if overlay is not None:
                        catalog = document_mod.build_catalog(loc.root, workspace_id, limits=limits, overlay=overlay)
                        if catalog.stopped:
                            raise multirelate.CatalogStopped(catalog.diagnostics)
                catalog_diags = catalog.diagnostics
                member_catalogs: dict[str, document_mod.CatalogResult] = {}
                if multi_active:
                    assert multi_pre is not None
                    (
                        id_index,
                        statement_index,
                        local_id_indices,
                        local_stmt_indices,
                        known_ws_ids,
                    ) = multirelate.build_multi_context(
                        workspace_id, catalog.entries, multi_pre, catalogs_out=member_catalogs
                    )
                    area_roots = {wid: os.path.abspath(root) for wid, root in ws_roots.items()}
                    # 強い関係の閉包は、向きに反するエッジ（`skip-edge`）の先を辿らない（複合ワークスペース仕様 §4.2）。`check`は
                    # 完全検査するすべての文書のすべてのエッジの向きを検査する。直接の逆参照は元の索引で求める。
                    root_ws_id: str | None = multi_pre.root_id
                    direction: multirelate.DirectionScope | None = multirelate.DirectionScope(
                        workspace_id, multi_pre.root_id, local_id_indices, local_stmt_indices, known_ws_ids,
                        check_all=True,
                    )
                    closure_index = direction.closure_index(id_index)
                else:
                    id_index = relations_mod.build_id_index(catalog.entries)
                    statement_index = relations_mod.build_statement_index(catalog.entries)
                    local_id_indices = {workspace_id: id_index}
                    local_stmt_indices = {workspace_id: statement_index}
                    known_ws_ids = {workspace_id}
                    area_roots = {}
                    root_ws_id = None
                    direction = None
                    closure_index = id_index
                # 作業ワークスペース自身の文書の索引（修飾の別名と他のメンバーの文書を含まない）。
                # 基準版との比較・所有文書の逆索引は、作業ワークスペースの文書だけを対象にする。
                active_index = local_id_indices[workspace_id]
                # 統合索引は作業ワークスペースの文書にも`<作業>::<ID>`の別名を持つ。閉包と逆参照で別名に入った
                # 作業ワークスペースの文書は、修飾のないIDへ正規化する（他のメンバーの文書は`ws::ID`のまま）。
                normalize = _alias_normalizer(workspace_id) if multi_active else None
                # 逆参照の走査元（各文書を1回だけ。作業ワークスペースの別名は除く）。
                reverse_source_index = (
                    {k: v for k, v in id_index.items() if normalize is not None and normalize(k) == k}
                    if multi_active
                    else None
                )
                current_by_path = basecompare.by_path(relations_mod.valid_entries(catalog.entries))

                # --- Gitの基準版を解決できた場合だけの横断検査（`check.md §5・§6・§8`）の下ごしらえ。
                # 実際の診断の生成は、`scope`ごとの完全検査の対象（`full_check_ids`）を確定した後に行う
                # （`scope: selected`は完全検査の対象だけへ絞る。`check.md §5`「同じ基準版を対象選択、
                # 状態遷移、削除の検出、承認済み要求の保護、TASK境界へ使用」）。
                base_by_id: dict[str, DocEntry] = {}
                changed_paths: list[gitutil.ChangedPath] = []
                change_set_path_diags: list[Diagnostic] = []
                if base_commit is not None:
                    base_by_id = preloaded_base
                    if git.available and git.executable:
                        changed_paths = gitutil.collect_changed_paths(
                            git.executable, cwd, env, base_commit, loc.root
                        )
                        if multi_active and workspace_rel_path == ".":
                            # ルートワークスペースは、登録したメンバーの配下を所有しない（複合ワークスペース仕様 §5）。
                            assert multi_pre is not None
                            changed_paths = _exclude_member_paths(changed_paths, [m.path for m in multi_pre.members])
                # 変更集合の名前をUTF-8として読めないパスは、作業ワークスペースが所有するものだけを診断する（ほかのワークスペースの
                # パスは、上のワークスペースのルートへの写しとメンバーの配下の除外で除かれている。安全な入出力・互換性 §6、ADR-086）。
                change_set_path_diags = path_not_utf8_diagnostics(
                    [c.raw for c in changed_paths if c.raw is not None], workspace_id
                )
                base_by_path = basecompare.by_path(base_by_id.values())

                current_ids_present = {e.doc_id for e in catalog.entries if e.doc_id is not None}
                # 基準版と同じパスに、現在版でIDを読めないファイルがある文書は、削除にせず、状態遷移・承認済み要求の保護・影響候補の比較もしない
                # （`check` §5、確認事項C105）。対象の選択（`changed_selection`）は基準版の全体で行い、そのファイル自身の診断は下で返す。
                unreadable_paths = basecompare.unreadable_id_paths(catalog.entries)
                base_by_id_cmp = basecompare.exclude_unreadable_paths(base_by_id, unreadable_paths, current_ids_present)
                # 現在版でIDを読めないファイルが基準版のIDの唯一の対応先である文書（比較しない）。引数なしの`check`は、その文書への直接の逆参照も完全検査の対象に加える。
                unreadable_owner_ids = set(base_by_id) - set(base_by_id_cmp)
                base_by_path_cmp = basecompare.by_path(base_by_id_cmp.values())

                # 完全検査の対象のうち、作業ワークスペースの文書（`active_check_ids`。`None`は全件）と、
                # 強い関係の閉包・直接の逆参照で到達した他のメンバーの文書（`other_check_ids`。修飾ID）。
                active_check_ids: set[str] | None = None
                other_check_ids: set[str] = set()
                changed_owning_ids: set[str] | None = None

                if scope == "full":
                    # `--full`は作業ワークスペースの文書の一覧全体が完全検査の対象（check.md §3）。
                    # `source_ids`で絞らない（`None`）。
                    source_ids: set[str] | None = None
                    checked_document_count = catalog.checked_document_count
                    checked_statement_count = catalog.checked_statement_count
                    extra_diags: list[Diagnostic] = []
                    if multi_active:
                        # 複合ワークスペースでは、作業ワークスペースの文書から強い関係の閉包で到達した他のメンバーの文書と、
                        # 作業ワークスペースの文書を直接参照する他のメンバーの文書も完全検査の対象に含める。閉包で到達した
                        # 他のメンバーの文書を参照するだけの他のメンバーの文書へは広げない（仕様 §7）。
                        start_ids = set(active_index)
                        reached = basecompare.strong_dependency_closure(start_ids, closure_index, normalize=normalize)
                        reached |= _direct_reverse_references(
                            start_ids | reached, id_index, statement_index,
                            source_index=reverse_source_index, normalize=normalize,
                        )
                        other_check_ids = reached - start_ids
                        extra_documents, extra_statements = _count_checked(other_check_ids, id_index)
                        checked_document_count += extra_documents
                        checked_statement_count += extra_statements
                elif scope == "selected":
                    # `scope: selected`の完全検査の対象は`TargetExpansion(root, interpret).contextDocuments`と
                    # それらへの直接逆参照の和集合だけに限る（check.md §3）。
                    root_diags, context_ids, task_roots = _resolve_selected_roots(
                        parsed,
                        id_index,
                        statement_index,
                        active_ws_id=workspace_id if multi_active else None,
                        local_entries=catalog.entries if multi_active else None,
                        all_entries=catalog.entries,
                        closure_index=closure_index,
                    )
                    if normalize is not None:
                        context_ids = {normalize(i) for i in context_ids}
                    full_check_ids = context_ids | _direct_reverse_references(
                        context_ids, id_index, statement_index,
                        source_index=reverse_source_index, normalize=normalize,
                    )
                    other_check_ids = {i for i in full_check_ids if "::" in i}
                    active_check_ids = full_check_ids - other_check_ids
                    source_ids = active_check_ids
                    checked_paths = {e.path for e in catalog.entries if e.doc_id in active_check_ids}

                    checked_document_count, checked_statement_count = _count_checked(full_check_ids, id_index)

                    task_diags: list[Diagnostic] = []
                    for task_entry in task_roots:
                        task_diags.extend(
                            _task_boundary_diagnostics(
                                task_entry, git, cwd, env, base_commit, workspace_id, loc.root,
                                qualified_ids=multi_active, exclude_nested=not multi_active,
                            )
                        )
                    extra_diags = root_diags + task_diags
                    catalog_diags = _filter_catalog_diagnostics_for_scope(catalog_diags, catalog.entries, checked_paths)
                else:
                    # `scope: changed`: Gitの変更集合から選んだ所有文書、強い関係の閉包、直接逆参照が
                    # 完全検査の対象（check.md §3・§6）。複合ワークスペースでは、出発点は作業ワークスペースが所有する
                    # 変更されたパスだけで、閉包と直接の逆参照はワークスペースをまたいで辿る。
                    implements_index = basecompare.build_reverse_index(active_index, "implements")
                    tests_index = basecompare.build_reverse_index(active_index, "tests")
                    owning_ids, changed_path_count, excluded_count = basecompare.changed_selection(
                        changed_paths, current_by_path, base_by_path, implements_index, tests_index
                    )
                    changed_owning_ids = owning_ids
                    strong_closure = basecompare.strong_dependency_closure(
                        owning_ids, closure_index, normalize=normalize
                    )
                    full_check_ids = owning_ids | strong_closure
                    full_check_ids |= _direct_reverse_references(
                        full_check_ids, id_index, statement_index,
                        source_index=reverse_source_index, normalize=normalize,
                    )
                    # 現在版でIDを読めないファイルしかない文書（索引に入らない）への直接の逆参照も、完全検査の対象に加える（`check` §5）。
                    full_check_ids |= _reverse_references_to_ids(
                        unreadable_owner_ids & owning_ids, id_index, source_index=reverse_source_index, normalize=normalize,
                    )
                    other_check_ids = {i for i in full_check_ids if "::" in i}
                    active_check_ids = full_check_ids - other_check_ids
                    source_ids = active_check_ids
                    checked_paths = {e.path for e in catalog.entries if e.doc_id in active_check_ids}
                    # 変更されたパスのファイルでIDを読めないもの（基準版の文書と同じパスに壊れて残るものを含む）は、所有する文書を持たないので、
                    # そのファイル自身の診断（`SPEC-FM-SCHEMA-001`など）を、変更されたパスの診断として返す（`check` §5、確認事項C105）。
                    checked_paths |= {c.path for c in changed_paths if pathown.nfc(c.path) in unreadable_paths}
                    catalog_diags = _filter_catalog_diagnostics_for_scope(catalog_diags, catalog.entries, checked_paths)
                    extra_diags = []
                    selection = {
                        "changedPathCount": changed_path_count,
                        "targetDocumentCount": len(owning_ids),
                        "excludedCodeTestPathCount": excluded_count,
                    }

                if multi_active:
                    # 複合ワークスペース内の単独操作の`check`: 修飾IDの解決の優先順位（関係・トレースモデル §5.1）と
                    # 所有境界（複合ワークスペース仕様 §5.1）を適用する。診断は完全検査の対象文書だけへ生成する
                    # （`relations.py`の``_source_entries``と同じ絞り込みを`entries`側で行う）。作業ワークスペースの
                    # 文書は``source_ids``、他のメンバーの文書は到達したものだけを、所有ワークスペースのIDと
                    # そのルート相対のパスで返す。
                    scoped_entries = (
                        catalog.entries if source_ids is None
                        else [e for e in catalog.entries if e.doc_id in source_ids]
                    )
                    relation_diags = []
                    for e in relations_mod.valid_entries(scoped_entries):
                        relation_diags.extend(
                            multirelate.field_diagnostics(
                                e, workspace_id, local_id_indices, local_stmt_indices, known_ws_ids, root_ws_id=root_ws_id
                            )
                        )
                    path_diags = multirelate.path_diagnostics(scoped_entries, workspace_id, loc.root, area_roots)
                    coverage_diags = multirelate.coverage_diagnostics(
                        scoped_entries, workspace_id, local_id_indices, local_stmt_indices, known_ws_ids,
                        root_ws_id=root_ws_id,
                    )

                    # 到達した他のメンバーの文書（修飾する前の元のエントリ）。
                    other_ids_by_ws: dict[str, set[str]] = {}
                    for qualified_id in other_check_ids:
                        q = multirelate.parse_qualified(qualified_id)
                        if q is not None:
                            other_ids_by_ws.setdefault(q[0], set()).add(q[1])
                    other_entries_by_ws: dict[str, list[DocEntry]] = {}
                    for other_ws in sorted(other_ids_by_ws):
                        member_catalog = member_catalogs.get(other_ws)
                        if member_catalog is None:
                            continue
                        other_entries_by_ws[other_ws] = [
                            e
                            for e in relations_mod.valid_entries(member_catalog.entries)
                            if e.doc_id in other_ids_by_ws[other_ws]
                        ]
                    for other_ws, other_entries in other_entries_by_ws.items():
                        for e in other_entries:
                            relation_diags.extend(
                                multirelate.field_diagnostics(
                                    e, other_ws, local_id_indices, local_stmt_indices, known_ws_ids, root_ws_id=root_ws_id
                                )
                            )
                        path_diags.extend(
                            multirelate.path_diagnostics(other_entries, other_ws, ws_roots[other_ws], area_roots)
                        )
                        coverage_diags.extend(
                            multirelate.coverage_diagnostics(
                                other_entries, other_ws, local_id_indices, local_stmt_indices, known_ws_ids,
                                root_ws_id=root_ws_id,
                            )
                        )
                        # 到達した文書のファイル単位の構文の診断（フロントマター・EARS-AI・スタイル）。
                        other_paths = {e.path for e in other_entries}
                        catalog_diags = list(catalog_diags) + [
                            d
                            for d in member_catalogs[other_ws].diagnostics
                            if d.source.get("kind") == "file" and d.source.get("path") in other_paths
                        ]

                    # 横断エッジを含めたグラフで循環を検査する（関係・トレースモデル §4）。読み込み済みの
                    # すべてのワークスペース（作業ワークスペースと、修飾参照で読み込んだ他のワークスペース）を1つのグラフとして
                    # 計算し、完全検査の対象の文書へ帰属するエッジだけをこの結果へ残す。
                    checked_cycle_paths: dict[str, set[str]] = {
                        workspace_id: {e.path for e in scoped_entries},
                        **{other_ws: {e.path for e in ents} for other_ws, ents in other_entries_by_ws.items()},
                    }
                    cycle_entries_by_ws = {wid: list(idx.values()) for wid, idx in local_id_indices.items()}
                    relation_diags.extend(
                        d
                        for d in multirelate.global_cycle_diagnostics(cycle_entries_by_ws, root_ws_id=root_ws_id)
                        if d.source.get("path") in checked_cycle_paths.get(d.source.get("workspaceId"), set())
                    )
                else:
                    relation_diags = relations_mod.check_relations(catalog.entries, workspace_id, source_ids=source_ids)
                    path_diags = relations_mod.check_paths(catalog.entries, loc.root, workspace_id, source_ids=source_ids)
                    coverage_diags = relations_mod.check_coverage(catalog.entries, workspace_id, source_ids=source_ids)

                # `scope: selected`は完全検査の対象（`active_check_ids`）だけへ、状態遷移・
                # 承認済み要求の保護・影響候補を絞る（検収指摘: `check.md §5`は`scope`を限定しない）。
                # `scope: full`・`changed`は従来どおり絞らない（未変更の文書は基準版と現在版が同一の内容の
                # ため、これらの検査は自然に何もせず安全）。基準版との比較は作業ワークスペースの文書だけが対象
                # （他のメンバーの文書は、そのメンバーの基準版を読まない）。
                base_source_ids = active_check_ids if scope == "selected" else None
                base_diags: list[Diagnostic] = []
                if base_commit is not None:
                    base_diags.extend(
                        basecompare.state_transition_diagnostics(
                            base_by_id_cmp,
                            active_index,
                            workspace_id,
                            current_ids_present=current_ids_present,
                            source_ids=base_source_ids,
                        )
                    )
                    # 承認済み要求の保護は、基準版と現在版の作業ワークスペースの設定の両方で`false`と明示した場合だけ無効とする
                    # （`safety.protectApprovedRequirements`。ADR-082の決定4）。無効のときは端点も履歴も比べない。途中のコミットは、違反の候補がある場合だけ読む（`check` §5）。
                    if _protection_enabled(
                        outcome.config, git, cwd, env, base_commit, loc.root,
                        validate_limits=not (multi_active and workspace_rel_path != "."),
                    ):
                        base_diags.extend(
                            basecompare.approved_protection_diagnostics(
                                base_by_id_cmp, active_index, workspace_id, source_ids=base_source_ids,
                                history=_history_judge(
                                    _new_history(git, cwd, env, base_commit, limits), loc.root, workspace_id, limits
                                ),
                            )
                        )
                    # 保存前の変更案は Git の作業ツリーに現れない。影響候補の起点に含める。
                    if overlay is not None:
                        changed_paths.append(gitutil.ChangedPath("M", overlay[0]))
                    changed_doc_ids = basecompare.changed_spec_document_ids(
                        changed_paths, current_by_path, base_by_path_cmp
                    )
                    base_diags.extend(
                        basecompare.impact_candidate_diagnostics(
                            changed_doc_ids, active_index, workspace_id,
                            source_ids=base_source_ids, normalize=normalize, qualify_summary_ids=multi_active,
                        )
                    )

                diagnostics.extend(d.to_dict() for d in catalog_diags)
                if multi_active:
                    diagnostics.extend(
                        _other_member_duplicate_diagnostics(
                            scope, parsed, workspace_id, catalog, member_catalogs, normalize,
                            start_ids=set(active_index), owning_ids=changed_owning_ids, direction=direction,
                        )
                    )
                diagnostics.extend(d.to_dict() for d in relation_diags)
                diagnostics.extend(d.to_dict() for d in path_diags)
                diagnostics.extend(d.to_dict() for d in coverage_diags)
                diagnostics.extend(d.to_dict() for d in extra_diags)
                diagnostics.extend(d.to_dict() for d in base_diags)
                diagnostics.extend(d.to_dict() for d in change_set_path_diags)
        except multirelate.CatalogStopped as stop:
            diagnostics.extend(d.to_dict() for d in stop.diagnostics)
        except gitutil.GitChangesError:
            del diagnostics[stop_mark:]
            diagnostics.append(
                (multiws.git_unreadable_diag() if multi_active else _changes_unreadable_diag()).to_dict()
            )
            checked_document_count = 0
            checked_statement_count = 0
            selection = None

    diagnostics = sort_diagnostics(_unique_path_diagnostics(diagnostics))
    status = status_from_diagnostics(diagnostics)
    result: dict = {
        "schemaVersion": "1.0",
        "operation": "check",
        "status": status,
        "scope": scope,
        "workspace": {"id": workspace_id, "path": workspace_rel_path},
        "revision": revision,
    }
    if scope == "changed":
        result["selection"] = selection if selection is not None else {
            "changedPathCount": 0,
            "targetDocumentCount": 0,
            "excludedCodeTestPathCount": 0,
        }
    else:
        result["checkedDocumentCount"] = checked_document_count
        result["checkedStatementCount"] = checked_statement_count
    result["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
    result["diagnostics"] = diagnostics

    if want_report:
        write_workspace_root = loc.root if loc.root is not None else cwd
        failure = reportio.write_report(write_workspace_root, workspace_id, "check", result)
        if failure is not None:
            # レポートの書き込みの失敗も、ほかの診断と同じく結果・診断・終了コード §7の順に並べる（`verify`と同じ）。
            diagnostics = sort_diagnostics(list(result["diagnostics"]) + [failure.to_dict()])
            result["diagnostics"] = diagnostics
            status = status_from_diagnostics(diagnostics)
            result["status"] = status

    return result, EXIT_CODE_BY_STATUS[status]
