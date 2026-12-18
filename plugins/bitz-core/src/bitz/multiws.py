"""複合ワークスペースの全体事前検査（複合ワークスペース仕様）。

Step 5Aの範囲: §2（カタログ）、§3（ワークスペースの決定・`--workspace`の終了コード4）、§5.1（メンバーのパスの
正規の判定のうち、セグメントの境界・シンボリックリンク・サブモジュール・別のワークツリー／リポジトリ）、§8（全体操作の発見と
Gitの既知の設定の事前検査）、§10（スナップショット全体のリソースの上限と早期停止）を実装する。
あわせて、除外（`multiWorkspace.exclude`）の検証と、除外した範囲の中の単一ワークスペース・入れ子の複合ワークスペースの決定
（§2・§2.1、ADR-064）を実装する。入れ子の複合ワークスペースでは、`PrecheckResult.repo_root`が入れ子のルートになる。

事前検査が非成功なら :func:`precheck` は ``ok=False`` を返し、呼び出し側（`check.py`／`doctor.py`）は
メンバーの処理（横断する関係の解決、メンバー単位の`check`/`verify`/`context`）を一切開始せず、`workspaces: []`の
全体結果を返す（複合ワークスペース仕様 §8「非成功ならメンバーの処理、コンテキストの解決、テストコマンドの実行を開始せず、
`workspaces: []`で結果を返す」）。事前検査を通過した場合は、呼び出し側がメンバーの処理へ進む。
"""

from __future__ import annotations

import dataclasses
import os
import unicodedata
from dataclasses import dataclass, field

from . import config as config_mod
from . import discovery
from . import gitutil
from . import index_inputs
from . import lex
from . import limits as limits_mod
from . import messages
from . import pathown
from .config import Diagnostic
from .earsai.scanner import scan_candidates
from .resultmodel import worst_status
from .yamlsafe import YamlForbiddenError, YamlSyntaxError, parse_yaml_subset

# 優先順位（診断レジストリ §7・複合ワークスペース仕様 §11）。同じメンバー／同じ元の原因に複数の
# 候補のコードが成立する場合、最小の`priority`の1件だけを残す（`_PRIORITY.get`の未知のコードは0＝最優先として
# 扱う。メンバー配下から返る一般的な`SPEC-CONFIG-*`系は`SPEC-MULTI-*`系のコードより常に優先する）。
_PRIORITY = {
    "SPEC-MULTI-CONFIG-001": 900,
    "SPEC-MULTI-MEMBER-001": 910,
    "SPEC-MULTI-ID-001": 920,
    "SPEC-MULTI-PATH-001": 930,
    "SPEC-MULTI-GIT-001": 940,
    "SPEC-MULTI-VERSION-001": 950,
    "SPEC-MULTI-UNREGISTERED-001": 960,
    "SPEC-MULTI-LIMIT-001": 970,
}

ROOT_CONFIG_PATH = config_mod.CONFIG_PATH  # ".spec/bitz.yaml"

_SPEC_KIND_DIRS = discovery.KIND_DIRS

#: メンバー数の絶対上限（複合ワークスペース仕様 §10）。実効の上限は`multiWorkspace.maxMembers`で決め、`limits`では扱わない。
MEMBER_COUNT_HARD_LIMIT = 100

# スナップショット全体のほかの次元（`specFileCount`、`inputBytes`、`statementCount`、`relationEdgeCount`、`traceEntryCount`、
# `commandDefinitionCount`、`verifyBindingCount`）の上限は、ルートワークスペースの設定の`limits`で決める
# （:mod:`bitz.limits`。複合ワークスペース仕様 §10、安全な入出力・互換性 §4.1）。`verifyBindingCount`は事前検査
# （カタログ全体のスナップショットの走査）では計数しない。1回の`verify`の実行計画のテスト割当ての数だけに適用するため、
# `verify.py`が自分で数える。

# 早期停止のときにどの次元を優先して報告するか（§10「複数の次元が同時に超過する場合は…」の
# 一般化。`verifyBindingCount`は事前検査で計数しないため対象外とする）。
_LIMIT_DIMENSION_ORDER = (
    "specFileCount",
    "inputBytes",
    "statementCount",
    "relationEdgeCount",
    "traceEntryCount",
    "commandDefinitionCount",
)


@dataclass
class MemberRecord:
    id: str
    path: str  # 複合ワークスペースのルートからの相対パス（"/"区切り、正規化済み）
    root: str  # 絶対パス
    config: dict


@dataclass
class PrecheckResult:
    discovery_failed: bool = False
    ok: bool = False
    root_id: str | None = None
    diagnostics: list[Diagnostic] = field(default_factory=list)
    git_status: str = "blocked"  # `doctor`の`checks[]`用（"passed"／"blocked"）
    catalog_status: str | None = None  # `doctor`の`checks[]`用（Noneならカタログの検査項目を出力しない）
    members: list[MemberRecord] = field(default_factory=list)
    #: 複合ワークスペースのルート（絶対パス）。Gitのリポジトリのルート、または入れ子の複合ワークスペースのルート（§2.1）。
    repo_root: str | None = None
    #: Gitでリポジトリの境界を確定できたか（``False``なら``SPEC-MULTI-GIT-001``か、それより前のルートの設定の停止）。
    git_confirmed: bool = False
    #: ルートの設定をYAMLとして読めた値（版の非対応で停止したときも含む）。読めなければ``None``。
    #: 単独操作の停止結果が、選択した設定のカタログへの登録を判定する（:func:`selected_is_registered`）ために使う。
    root_config: dict | None = None
    #: ルートの設定がスキーマの検査（型と値の範囲）を通過したか。`doctor`が結果の`limits`を返すかを決める（`doctor` §7）。
    root_config_valid: bool = False


def _has_explicit_workspace_id(config: dict) -> bool:
    """設定が有効な`workspace.id`を明示しているか。

    版の非対応で止まった設定は`workspace`の型と字句をまだ検査していないため、ここで字句も確かめる。
    """

    workspace_block = config.get("workspace")
    wid = workspace_block.get("id") if isinstance(workspace_block, dict) else None
    return isinstance(wid, str) and lex.WORKSPACE_ID_RE.match(wid) is not None


def _diag(code: str, status: str, summary: str, source: dict, evidence: object = None) -> Diagnostic:
    return Diagnostic(code=code, severity="error", resultStatus=status, summary=summary, source=source, evidence=evidence)


def _root_source(root_id: str | None, key: str | None = None) -> dict:
    src: dict = {"kind": "file", "workspaceId": root_id, "path": ROOT_CONFIG_PATH}
    if key:
        src["key"] = key
    return src


@dataclass
class ScopeDecision:
    """探索の開始位置から決まる複合ワークスペースの範囲（複合ワークスペース仕様 §2.1）。"""

    #: ``outer``＝Gitのリポジトリのルート（除外した範囲の外、または除外を決めない）、
    #: ``nested``＝除外した範囲の中の入れ子の複合ワークスペース、``single``＝除外した範囲の中の単一ワークスペース。
    kind: str
    #: ``nested``のときだけ、入れ子の複合ワークスペースのルート（絶対パス）。
    root: str | None = None


def _config_file_in(directory: str) -> str | None:
    """``directory``の``.spec/bitz.yaml``のパス。なければ（``.spec``がシンボリックリンクのときも）``None``。"""

    candidate = os.path.join(directory, ".spec", "bitz.yaml")
    if os.path.isfile(candidate) and not os.path.islink(os.path.join(directory, ".spec")):
        return candidate
    return None


def resolve_scope(top: str, start: str) -> ScopeDecision:
    """探索の開始位置``start``が除外した範囲にあるとき、入れ子の複合ワークスペースか単一ワークスペースかを決める（§2.1、ADR-064の3・4）。

    ``top``はGitのリポジトリのルート（絶対パス）で、その``.spec/bitz.yaml``が存在する前提。除外を決めるのは、
    設定が読めて``multiWorkspace``を宣言し、除外が妥当なときだけである（読めない設定は単一の探索、版の非対応や
    除外の不正は外側の規則で停止するため、``outer``を返す）。入れ子の複合ワークスペースの中の除外にも同じ規則を再帰的に適用する。
    """

    top_real = os.path.realpath(top)
    start_real = os.path.realpath(start)
    rel = os.path.relpath(start_real, top_real)
    if rel == os.pardir or rel.startswith(os.pardir + os.sep):
        return ScopeDecision("outer")
    segments = [] if rel == "." else rel.split(os.sep)
    nfc_segments = tuple(unicodedata.normalize("NFC", seg) for seg in segments)

    root = os.path.abspath(top)
    depth = 0  # ``root``の、``segments``の中での深さ（外側のルートは0）
    nested = False
    while True:
        cfg = _config_file_in(root)
        if cfg is None:
            break
        outcome = config_mod.read_config(cfg)
        if outcome.config is None or "multiWorkspace" not in outcome.config:
            break
        excludes = valid_exclude_parts(outcome.config)
        if not excludes:
            break
        relative = nfc_segments[depth:]
        matched = next((e for e in excludes if _is_prefix_or_equal(e, relative)), None)
        if matched is None:
            break
        # 除外のディレクトリ自身から開始位置までの経路の上の設定を、浅い方から見る。
        path_dirs = [
            (depth + k, os.path.join(root, *segments[depth : depth + k]))
            for k in range(len(matched), len(relative) + 1)
        ]
        with_config = [(d, dirpath) for d, dirpath in path_dirs if _config_file_in(dirpath) is not None]
        if not with_config:
            break  # 経路の上に設定がなければ、外側の規則のまま（3.）
        declaring = next(
            (
                (d, dirpath)
                for d, dirpath in with_config
                if _declares_multiworkspace(config_mod.read_config(_config_file_in(dirpath)))  # type: ignore[arg-type]
            ),
            None,
        )
        if declaring is None:
            return ScopeDecision("single")  # 開始位置に最も近い設定を単一ワークスペースとして使う（2.）
        depth, root = declaring
        nested = True
    return ScopeDecision("nested", root) if nested else ScopeDecision("outer")


def _locate_root(
    cwd: str, git: gitutil.GitInfo, env: dict[str, str], nearest_config_path: str | None = None
) -> tuple[str | None, str | None, bool, str | None]:
    """複合ワークスペースの全体操作の候補のルート（絶対パス）と`.spec/bitz.yaml`を発見する（複合ワークスペース仕様 §8）。

    戻り値は``(repo_root, config_path, git_boundary_confirmed, git_top)``。候補を発見できなければ
    ``(None, None, False, None)``（呼び出し側は引数不正・終了コード4）。``git_top``はGitのリポジトリのルート（絶対パス）で、
    Gitの境界を確定できたときだけ返す。以降のGitの列挙で、ルートを求める呼び出しを繰り返さないために使う。

    ``nearest_config_path``は、Gitでリポジトリのルートを確定できないときだけ使う候補で、単独操作が通常の探索
    （:func:`bitz.workspace.locate_workspace`）で見つけた最も近い設定の絶対パス。``None``（全体操作）なら現在のディレクトリ自身だけを見る。
    """

    if git.available and git.executable:
        top = gitutil.show_toplevel(git.executable, cwd, env)
        if top:
            root = os.path.abspath(top)
            cfg = os.path.join(root, ".spec", "bitz.yaml")
            if os.path.isfile(cfg) and not os.path.islink(os.path.join(root, ".spec")):
                scope = resolve_scope(root, cwd)
                if scope.kind == "single":
                    # 除外した範囲の中の単一ワークスペース: 複合ワークスペースを発見できない（§2.1の2.）。
                    return None, None, False, None
                if scope.kind == "nested":
                    assert scope.root is not None
                    return scope.root, os.path.join(scope.root, ".spec", "bitz.yaml"), True, root
                return root, cfg, True, root
            return None, None, False, None

    # Gitがない、またはGitの最上位のディレクトリを解決できない場合のフォールバック: 現在のディレクトリ自身を候補にする
    # （メンバー配下からの広域の探索はGitに依存するため提供できないが、現在のディレクトリ自身に候補があれば
    # `SPEC-MULTI-GIT-001`／`blocked`として境界を確定できないことを報告できる。複合ワークスペース仕様 §10）。
    # 単独操作は、最も近い設定のディレクトリを候補にする（ルートの下のサブディレクトリからでも止まる。複合ワークスペース仕様 §3）。
    if nearest_config_path is not None:
        root = os.path.dirname(os.path.dirname(os.path.abspath(nearest_config_path)))
    else:
        root = os.path.abspath(cwd)
    cfg = os.path.join(root, ".spec", "bitz.yaml")
    if os.path.isfile(cfg) and not os.path.islink(os.path.join(root, ".spec")):
        return root, cfg, False, None
    return None, None, False, None


def _path_lexically_valid(path: str) -> bool:
    if not isinstance(path, str) or path == "" or path == ".":
        return False
    if os.path.isabs(path) or path.startswith("/"):
        return False
    if lex.has_control_character(path):
        return False
    segments = path.split("/")
    for seg in segments:
        if seg in ("", ".", ".."):
            return False
        if any(ch in seg for ch in "*?[]"):
            return False
    return True


def _is_ancestor(a: tuple[str, ...], b: tuple[str, ...]) -> bool:
    return len(a) < len(b) and b[: len(a)] == a


# --- 除外（`multiWorkspace.exclude`。ADR-064、複合ワークスペース仕様 §2・§2.1） ---------------------------------

def _nfc_parts(path: str) -> tuple[str, ...]:
    """パスをUnicode NFCへ正規化し、セグメントへ分ける（大文字と小文字は区別する。複合ワークスペース仕様 §2.1）。"""

    return tuple(unicodedata.normalize("NFC", seg) for seg in path.split("/"))


def _is_prefix_or_equal(prefix: tuple[str, ...], parts: tuple[str, ...]) -> bool:
    """``prefix``が``parts``と同じ、またはその祖先か（ディレクトリの単位の前方一致）。"""

    return parts[: len(prefix)] == prefix


def _in_excluded_area(parts: tuple[str, ...], exclude_parts: list[tuple[str, ...]]) -> bool:
    """``parts``のディレクトリが、いずれかの除外のディレクトリと同じかその配下にあるか。"""

    return any(_is_prefix_or_equal(e, parts) for e in exclude_parts)


def _exclude_shape_diag(mw: dict, root_id: str | None, exclude_limit: int) -> Diagnostic | None:
    """``exclude``の型（文字列の配列）と件数（0〜``exclude_limit``）を検査する。キーがなければ``None``（既定は空）。

    ``exclude_limit``は`limits.excludeCount`の実効の値（既定100。ワークスペース・設定仕様 §5、安全な入出力・互換性 §4.1）。
    """

    if "exclude" not in mw:
        return None
    raw = mw["exclude"]
    if not isinstance(raw, list) or any(not isinstance(item, str) for item in raw):
        return _diag(
            "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_CONFIG_EXCLUDE_TYPE,
            _root_source(root_id, "multiWorkspace.exclude"),
        )
    if len(raw) > exclude_limit:
        return _diag(
            "SPEC-MULTI-CONFIG-001", "failed", messages.multi_config_exclude_count(exclude_limit),
            _root_source(root_id, "multiWorkspace.exclude"),
        )
    return None


def _evaluate_excludes(root_id: str | None, raw: list[str]) -> tuple[list[Diagnostic], list[tuple[str, ...]]]:
    """型と件数が妥当な``exclude``の要素を検査する。``(診断, 字句が妥当な除外のNFCのセグメント)``を返す。

    要素ごとの原因（形式の不正、`.spec`を含む）は要素につき1件、2つの要素の間の原因（重複、入れ子）は組につき1件にする
    （メンバーのパスの検査と同じ作り方。診断レジストリ §2）。
    """

    source = _root_source(root_id, "multiWorkspace.exclude")
    diags: list[Diagnostic] = []
    clean: list[tuple[int, tuple[str, ...]]] = []
    valid_parts: list[tuple[str, ...]] = []
    for index, path in enumerate(raw):
        if not _path_lexically_valid(path):
            diags.append(_diag("SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_EXCLUDE_INVALID, source))
            continue
        parts = _nfc_parts(path)
        valid_parts.append(parts)
        if ".spec" in parts:
            diags.append(_diag("SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_EXCLUDE_SPEC, source))
            continue
        clean.append((index, parts))

    consumed: set[int] = set()
    for pos_i, (i, a) in enumerate(clean):
        if i in consumed:
            continue
        for j, b in clean[pos_i + 1 :]:
            if j in consumed:
                continue
            if a == b:
                message = messages.MULTI_EXCLUDE_DUPLICATE
            elif _is_ancestor(a, b) or _is_ancestor(b, a):
                message = messages.MULTI_EXCLUDE_NESTED
            else:
                continue
            diags.append(_diag("SPEC-MULTI-CONFIG-001", "failed", message, source))
            consumed.update((i, j))
            break
    return diags, valid_parts


def _member_paths_overlapping(members_raw: object, exclude_parts: list[tuple[str, ...]]) -> bool:
    """字句が妥当なメンバーのパスのうち、除外と同じまたは除外の配下にあるものがあるか（メンバーの配下の除外は重ならない）。"""

    if not isinstance(members_raw, list):
        return False
    for raw in members_raw:
        path = raw.get("path") if isinstance(raw, dict) else None
        if isinstance(path, str) and _path_lexically_valid(path) and _in_excluded_area(_nfc_parts(path), exclude_parts):
            return True
    return False


def valid_exclude_parts(root_config: dict, exclude_limit: int | None = None) -> list[tuple[str, ...]] | None:
    """ルートの設定の``multiWorkspace.exclude``を信用できるなら、そのNFCのセグメントの一覧を返す。信用できなければ``None``。

    信用できるのは、``multiWorkspace``が設定不適合（``SPEC-MULTI-CONFIG-001``。members の不在・型・件数、maxMembers、
    exclude の型・件数・字句・重複・入れ子・`.spec`を含む）を持たず、メンバーのパスと重ならないときだけである
    （複合ワークスペース仕様 §2・§2.1、ADR-064の3）。members が不在または配列でなければ、重なりを判定できないため信用しない。
    メンバーのパスの字句の不正など``SPEC-MULTI-PATH-001``は、ほかの不備として除外の信用に影響しない。
    除外がなければ空の一覧を返す。``exclude_limit``は除外の件数の上限で、省略すると``root_config``自身の`limits.excludeCount`を使う。
    """

    mw = root_config.get("multiWorkspace")
    if not isinstance(mw, dict) or "exclude" not in mw:
        return []
    shape_diag, _members = _validate_multiworkspace_shape(root_config, None, exclude_limit)
    if shape_diag is not None:
        return None
    diags, parts = _evaluate_excludes(None, mw["exclude"])
    if diags or _member_paths_overlapping(mw.get("members"), parts):
        return None
    return parts


def _validate_multiworkspace_shape(
    root_config: dict, root_id: str | None, exclude_limit: int | None = None
) -> tuple[Diagnostic | None, list[tuple[str, str]] | None]:
    """``multiWorkspace``の型と件数を検査する。``exclude_limit``を省略すると、``root_config``自身の`limits.excludeCount`を使う。"""

    if exclude_limit is None:
        exclude_limit = limits_mod.from_config(root_config).excludeCount
    if "multiWorkspace" not in root_config:
        return None, []
    mw = root_config["multiWorkspace"]
    if mw is None:
        # 宣言はキーの有無で判定する（複合ワークスペース仕様 §2.1）。値が空の宣言はメンバーが0件で、設定不適合とする（§2。確認事項C58）。
        return _diag(
            "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_CONFIG_MEMBERS_REQUIRED,
            _root_source(root_id, "multiWorkspace.members"),
        ), None
    if not isinstance(mw, dict):
        return _diag(
            "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_CONFIG_NOT_MAP,
            _root_source(root_id, "multiWorkspace"),
        ), None

    max_members = mw.get("maxMembers", 20)
    if not isinstance(max_members, int) or isinstance(max_members, bool) or not (1 <= max_members <= 100):
        return _diag(
            "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_CONFIG_MAX_MEMBERS_RANGE,
            _root_source(root_id, "multiWorkspace.maxMembers"),
        ), None

    members_raw = mw.get("members", [])
    if not isinstance(members_raw, list):
        return _diag(
            "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_CONFIG_MEMBERS_TYPE,
            _root_source(root_id, "multiWorkspace.members"),
        ), None
    if len(members_raw) == 0:
        return _diag(
            "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_CONFIG_MEMBERS_REQUIRED,
            _root_source(root_id, "multiWorkspace.members"),
        ), None

    members: list[tuple[str, str]] = []
    for raw in members_raw:
        if (
            not isinstance(raw, dict)
            or not isinstance(raw.get("id"), str)
            or not isinstance(raw.get("path"), str)
        ):
            return _diag(
                "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_CONFIG_MEMBER_ENTRY_TYPE,
                _root_source(root_id, "multiWorkspace.members"),
            ), None
        members.append((raw["id"], raw["path"]))

    shape_diag = _exclude_shape_diag(mw, root_id, exclude_limit)
    if shape_diag is not None:
        return shape_diag, None
    return None, members


def _member_config_check(
    root_id: str, root: str, mid: str, mpath: str, member_root: str | None, *, check_id_match: bool = True
) -> tuple[Diagnostic | None, dict | None]:
    """メンバー自身の`.spec/bitz.yaml`を検証する（MEMBER段階、910）。``mpath``は字句として有効な前提。

    ``member_root``は、メンバーのパスの存在の検査（安全な入出力・互換性 §6.2）が確かめた、ファイルシステム上の綴りのメンバーのルート。
    メンバーのパスがディレクトリとして存在しなければ（不在、別の綴り）``None``で、メンバーの設定がない（`SPEC-MULTI-MEMBER-001`）ものとして扱う
    （大文字と小文字を区別しないファイルシステムが別の綴りのパスを開けても、存在するとはみなさない）。

    ``check_id_match``は呼び出し側が``mid``自体の構文をすでに不正と判定済みのとき``False``にする
    （カタログのid形式の不正はID段階、920が単独の主診断になれるよう、無意味な不一致の比較を
    しない。`priority`どおりMEMBER(910)をID(920)より優先するのは、両者が独立に成立する場合だけに限る）。
    """

    member_cfg = os.path.join(member_root, ".spec", "bitz.yaml") if member_root is not None else None
    if (
        member_root is None
        or member_cfg is None
        or not os.path.isfile(member_cfg)
        or os.path.islink(os.path.join(member_root, ".spec"))
    ):
        return _diag(
            "SPEC-MULTI-MEMBER-001", "failed", messages.MEMBER_CONFIG_MISSING,
            _root_source(root_id, "multiWorkspace.members"),
        ), None

    # メンバーの設定の`limits`は値を検査しない（`limits`を持つこと自体を下で`SPEC-MULTI-MEMBER-001`とする。複合ワークスペース仕様 §10）。
    m_outcome = config_mod.read_config(member_cfg, validate_limits=False)
    if m_outcome.stop:
        if m_outcome.stop_stage in ("schema-major", "ears-major"):
            code = "SPEC-MULTI-VERSION-001"
            msg = (
                messages.MULTI_VERSION_SCHEMA_MAJOR
                if m_outcome.stop_stage == "schema-major"
                else messages.MULTI_VERSION_EARS_MAJOR
            )
            return _diag(code, "blocked", msg, _root_source(root_id, "multiWorkspace.members")), None
        # 一般的な設定の不適合（YAML構文・型・必須のフィールド・I/O）はメンバー自身の診断を返す。同一性を構成できないので
        # `workspaceId`は`null`のまま、`path`はどのメンバーの設定かが分かるよう複合ワークスペースのルートからの相対パスにする
        # （結果・診断・終了コード §5、未登録の設定の`SPEC-MULTI-UNREGISTERED-001`と同じ形。確認事項C72）。
        all_diags = m_outcome.diagnostics + m_outcome.warnings
        if not all_diags:
            return _diag(
                "SPEC-CONFIG-SCHEMA-001", "error", "メンバーの設定が不正です", _root_source(root_id, "multiWorkspace.members")
            ), None
        first = all_diags[0]
        source = {**first.source, "workspaceId": None, "path": f"{mpath}/{config_mod.CONFIG_PATH}"}
        return dataclasses.replace(first, source=source), None

    assert m_outcome.config is not None
    # 省略時の既定値`root`は明示のIDではないため、カタログのIDが`root`でも一致とみなさない（複合ワークスペース仕様 §2）。
    if check_id_match and (not _has_explicit_workspace_id(m_outcome.config) or m_outcome.workspace_id != mid):
        return _diag(
            "SPEC-MULTI-MEMBER-001", "failed", messages.MEMBER_ID_MISMATCH,
            _root_source(root_id, "multiWorkspace.members"),
        ), None
    # 宣言はキーの有無で判定する（複合ワークスペース仕様 §2.1）。値が空でもメンバーは宣言できない（確認事項C63）。
    if "multiWorkspace" in m_outcome.config:
        return _diag(
            "SPEC-MULTI-MEMBER-001", "failed", messages.MEMBER_NESTED_MULTIWORKSPACE,
            _root_source(root_id, "multiWorkspace.members"),
        ), None
    # メンバーの設定は`limits`を持てない。値の型と範囲によらず、`multiWorkspace`を宣言したメンバーと同じ発生元で返す
    # （複合ワークスペース仕様 §10、ADR-076）。宣言はキーの有無で判定する（値のない`limits:`も含む）。
    if "limits" in m_outcome.config:
        return _diag(
            "SPEC-MULTI-MEMBER-001", "failed", messages.MEMBER_LIMITS_DECLARED,
            _root_source(root_id, "multiWorkspace.members"),
        ), None
    return None, m_outcome.config


@dataclass
class _LocalMember:
    id: str
    path: str
    #: メンバーのパスの、NFCにしたセグメント（重複・入れ子の判定に使う。安全な入出力・互換性 §6.1）。
    parts: tuple[str, ...]
    config: dict
    #: 存在の検査が確かめた、ファイルシステム上の綴りのメンバーのルート（絶対パス）。
    root: str


def _evaluate_member_local(
    root: str,
    root_id: str,
    mid: str,
    mpath: str,
    exclude_parts: list[tuple[str, ...]] | None = None,
    resolver: pathown.PathResolver | None = None,
) -> tuple[Diagnostic | None, _LocalMember | None]:
    """1つのメンバーについて、他のメンバーとの比較を伴わない候補を集め、最小の`priority`の1件を選ぶ。

    同じメンバーに複数の条件が成立しても、返す診断は1件だけにする
    （診断レジストリ §2「1つの元の原因から、同義の診断を複数生成しない」の運用として、
    「1つのメンバー」を単位に適用する）。
    """

    candidates: list[Diagnostic] = []

    id_valid = isinstance(mid, str) and bool(lex.WORKSPACE_ID_RE.match(mid))
    if not id_valid:
        candidates.append(_diag(
            "SPEC-MULTI-ID-001", "failed", messages.MULTI_ID_INVALID,
            _root_source(root_id, "multiWorkspace.members"),
        ))
    elif mid == root_id:
        candidates.append(_diag(
            "SPEC-MULTI-ID-001", "failed", messages.MULTI_ID_DUPLICATE,
            _root_source(root_id, "multiWorkspace.members"),
        ))

    path_valid = _path_lexically_valid(mpath)
    parts = _nfc_parts(mpath) if path_valid else ()
    if not path_valid:
        candidates.append(_diag(
            "SPEC-MULTI-PATH-001", "failed", messages.MULTI_PATH_INVALID,
            _root_source(root_id, "multiWorkspace.members"),
        ))

    if path_valid and exclude_parts and _in_excluded_area(_nfc_parts(mpath), exclude_parts):
        candidates.append(_diag(
            "SPEC-MULTI-PATH-001", "failed", messages.MULTI_PATH_EXCLUDED,
            _root_source(root_id, "multiWorkspace.members"),
        ))

    config: dict | None = None
    member_root: str | None = None
    if path_valid:
        # メンバーのパスの存在の検査（安全な入出力・互換性 §6.2）。途中または末端のシンボリックリンクと、NFCで同じ名前になる項目が
        # 複数あるパスは、`SPEC-MULTI-PATH-001`として拒否し、メンバーの設定は読まない。
        if resolver is None:
            resolver = pathown.PathResolver(root)
        found = resolver.resolve(mpath, pathown.DIRECTORY)
        if found.status == pathown.LINK:
            candidates.append(_diag(
                "SPEC-MULTI-PATH-001", "failed", messages.MULTI_PATH_SYMLINK,
                _root_source(root_id, "multiWorkspace.members"),
            ))
        elif found.status == pathown.COLLISION:
            candidates.append(_diag(
                "SPEC-MULTI-PATH-001", "failed", messages.MULTI_PATH_NFC_COLLISION,
                _root_source(root_id, "multiWorkspace.members"),
            ))
        else:
            member_root = os.path.join(root, *found.actual) if found.exists else None
            d, config = _member_config_check(root_id, root, mid, mpath, member_root, check_id_match=id_valid)
            if d is not None:
                candidates.append(d)

    if candidates:
        candidates.sort(key=lambda d: _PRIORITY.get(d.code, 0))
        return candidates[0], None

    assert config is not None and member_root is not None
    return None, _LocalMember(id=mid, path=mpath, parts=parts, config=config, root=member_root)


def _deep_path_check(
    root: str,
    root_id: str,
    rec: _LocalMember,
    submodule_paths: set[str],
    worktree_paths: set[str],
) -> Diagnostic | None:
    """サブモジュール・別のワークツリー・別のリポジトリを検証する（PATH段階、930・Git依存。Gitの境界の照合は存在の検査と独立に行う。
    シンボリックリンクとNFCの衝突は、メンバーのパスの存在の検査が済ませている）。"""

    if rec.path in submodule_paths:
        return _diag(
            "SPEC-MULTI-PATH-001", "failed", messages.MULTI_PATH_SUBMODULE,
            _root_source(root_id, "multiWorkspace.members"),
        )
    member_root = rec.root
    if os.path.abspath(member_root) in worktree_paths:
        return _diag(
            "SPEC-MULTI-PATH-001", "failed", messages.MULTI_PATH_WORKTREE,
            _root_source(root_id, "multiWorkspace.members"),
        )
    if os.path.isdir(os.path.join(member_root, ".git")):
        return _diag(
            "SPEC-MULTI-PATH-001", "failed", messages.MULTI_PATH_SEPARATE_REPO,
            _root_source(root_id, "multiWorkspace.members"),
        )
    return None


def _git_config_paths_outside_catalog(
    git: gitutil.GitInfo,
    cwd: str,
    env: dict[str, str],
    root: str,
    members: list[MemberRecord],
    exclude_parts: list[tuple[str, ...]],
    extra_config_revs: list[str],
    git_top: str | None,
) -> set[str]:
    """Gitが認識する設定のうち、各スナップショット自身のカタログにないもののパスを返す（UNREGISTERED段階。複合ワークスペース仕様 §8）。

    Gitが認識する設定のパスの一覧の読取りが失敗した場合は、:class:`gitutil.GitReadError`を送出する（空の一覧として扱わない。
    複合ワークスペース仕様 §2、ADR-083の`Notes`）。
    """

    assert git.executable is not None
    catalog_paths = {".spec/bitz.yaml"} | {f"{rec.path}/.spec/bitz.yaml" for rec in members}
    extra_set: set[str] = set()
    for rev in extra_config_revs:
        if rev == "HEAD" and gitutil.head_is_unborn(git.executable, cwd, env):
            # コミットのないリポジトリでは、現在のスナップショットだけを照合する（`doctor` §3、複合ワークスペース仕様 §8）。
            # 不在はGitの出力で判定し、Gitの読取りの失敗は不在としない（複合ワークスペース仕様 §2）。
            continue
        # 基準版のルートの設定は1回だけ読み、カタログの対応表と除外の両方を求める。パスが存在するのに、通常のファイルでない場合と
        # YAMLのマッピングとして読めない場合は、:class:`RevisionRootConfigInvalid`を送出する（複合ワークスペース仕様 §2、ADR-084の決定2）。
        rev_config = _read_base_root_config(git, cwd, env, rev, root, git_top, strict=True)
        rev_map = _workspace_map(rev_config) if rev_config is not None else {}
        if not rev_map:
            # このリビジョンは`multiWorkspace`を宣言していない（単一ワークスペースから複合ワークスペース化する前の
            # スナップショット）。リポジトリ全体の不存在保証をさかのぼって適用しない（複合ワークスペース仕様 §8）。
            continue
        rev_catalog_paths = {
            ".spec/bitz.yaml" if p == "." else f"{p}/.spec/bitz.yaml" for p in rev_map.values()
        }
        # 各スナップショットは、そのスナップショット自身のルートの設定の除外を使う（§2.1）。
        # `limits.excludeCount`は現在版のルートの設定の除外にだけ当て、基準版の設定の除外の件数は、現在版と基準版の
        # どちらの`limits`にもよらず絶対上限で検査する（安全な入出力・互換性 §4.1）。
        rev_exclude = (
            valid_exclude_parts(rev_config, limits_mod.ABSOLUTE.excludeCount)
            if rev_config is not None else None
        ) or []
        rev_invalid: list[bytes] = []
        rev_known = {
            p for p in gitutil.list_tree_config_paths(git.executable, cwd, env, rev, root, git_top, invalid_out=rev_invalid)
            if not _config_in_excluded_area(p, rev_exclude)
        }
        extra_set |= _without_nfc(rev_known, rev_catalog_paths)
        extra_set |= _invalid_config_candidates(rev_invalid, rev_exclude)
    current_invalid: list[bytes] = []
    current_known = {
        p for p in gitutil.list_working_config_paths(git.executable, cwd, env, root, git_top, invalid_out=current_invalid)
        if not _config_in_excluded_area(p, exclude_parts)
    }
    extra_set |= _without_nfc(current_known, catalog_paths)
    extra_set |= _invalid_config_candidates(current_invalid, exclude_parts)
    return extra_set


def _invalid_config_candidates(raws: list[bytes], exclude_parts: list[tuple[str, ...]]) -> set[str]:
    """名前をUTF-8として復号できない設定の候補のうち、除外した範囲の外にあるものを、``\\xNN``で表したパスで返す。

    カタログのパスはUTF-8なので、どれも未登録の設定になる（複合ワークスペース仕様 §8、ADR-086の決定2）。除外した範囲との照合は
    セグメント単位で行い、復号できないセグメントはどの除外のセグメントとも一致しない（§5、ADR-086の決定1）。
    """

    out: set[str] = set()
    for raw in raws:
        parts = tuple(gitutil.path_segments(raw))[:-2]
        if parts and _in_excluded_area(parts, exclude_parts):  # type: ignore[arg-type]
            continue
        out.add(gitutil.display_path(raw))
    return out


def _validate_catalog(
    root: str,
    root_id: str,
    root_config: dict,
    git: gitutil.GitInfo,
    cwd: str,
    env: dict[str, str],
    extra_config_revs: list[str],
    *,
    skip_limit_dimensions: frozenset[str] = frozenset(),
    compare_git_configs: bool = True,
    selected_dir: str | None = None,
    git_top: str | None = None,
    limit_base_rev: str | None = None,
) -> tuple[list[Diagnostic], list[MemberRecord] | None]:
    """カタログ・ID・パス・バージョン・未登録の設定を検証する（優先順位900〜960。`GIT`は呼び出し側で解決済み）。

    独立した元の原因はそれぞれ1件の診断を持つ（診断レジストリ §2）。同じメンバーに
    複数の条件が成立する場合や、2つのメンバーの間の同一の元の原因（重複ID・重複／入れ子のパス）は1件に絞る。
    カタログ自体が構成できない場合（`multiWorkspace`の形状不正）だけ、単独の打ち切りとして
    1件の診断を返す。問題がなければ ``([], member_records)`` を返す。

    未登録の設定の照合（UNREGISTERED段階）は、``compare_git_configs``が真ならGitが認識する設定の列挙と比較し
    （全体操作と単独の`doctor`）、``selected_dir``があれば単独操作が選んだ最も近い設定のディレクトリがルートか
    カタログのメンバーのルートかを照合する（複合ワークスペース仕様 §3の4・§7）。両方が同じパスを見つけたときはGit側の1件にする。
    """

    shape_diag, members_raw = _validate_multiworkspace_shape(root_config, root_id)
    if shape_diag is not None:
        return [shape_diag], None
    assert members_raw is not None

    # --- PASS A: メンバーごとの独立検証（IDの構文・パスの字句・メンバーの設定） -----------------
    mw = root_config.get("multiWorkspace") or {}
    exclude_diags, exclude_parts = _evaluate_excludes(root_id, mw.get("exclude", []))

    local_diags: list[Diagnostic] = []
    locals_: list[_LocalMember | None] = []
    member_resolver = pathown.PathResolver(root)
    for mid, mpath in members_raw:
        d, rec = _evaluate_member_local(root, root_id, mid, mpath, exclude_parts, member_resolver)
        if d is not None:
            local_diags.append(d)
        locals_.append(rec)

    clean_indices = [i for i, rec in enumerate(locals_) if rec is not None]

    # --- PASS B: 2つのメンバーの間の組ごとの元の原因（重複ID・重複／入れ子のパス）を1件ずつに絞る -------
    consumed: set[int] = set()
    pairwise_diags: list[Diagnostic] = []
    for pos_i in range(len(clean_indices)):
        i = clean_indices[pos_i]
        if i in consumed:
            continue
        a = locals_[i]
        assert a is not None
        for pos_j in range(pos_i + 1, len(clean_indices)):
            j = clean_indices[pos_j]
            if j in consumed:
                continue
            b = locals_[j]
            assert b is not None
            if a.id == b.id:
                pairwise_diags.append(_diag(
                    "SPEC-MULTI-ID-001", "failed", messages.MULTI_ID_DUPLICATE,
                    _root_source(root_id, "multiWorkspace.members"),
                ))
                consumed.add(i)
                consumed.add(j)
                break
            if a.parts == b.parts:
                pairwise_diags.append(_diag(
                    "SPEC-MULTI-PATH-001", "failed", messages.MULTI_PATH_DUPLICATE,
                    _root_source(root_id, "multiWorkspace.members"),
                ))
                consumed.add(i)
                consumed.add(j)
                break
            if _is_ancestor(a.parts, b.parts) or _is_ancestor(b.parts, a.parts):
                pairwise_diags.append(_diag(
                    "SPEC-MULTI-PATH-001", "failed", messages.MULTI_PATH_NESTED,
                    _root_source(root_id, "multiWorkspace.members"),
                ))
                consumed.add(i)
                consumed.add(j)
                break

    # --- PASS C: 残ったメンバーだけGit依存の深い判定（シンボリックリンク／サブモジュール／ワークツリー／別のリポジトリ） ---
    deep_diags: list[Diagnostic] = []
    members: list[MemberRecord] = []
    remaining = [i for i in clean_indices if i not in consumed]
    if git.available and git.executable:
        try:
            submodule_paths = gitutil.list_submodule_paths(git.executable, cwd, env, root, git_top)
            worktree_paths = gitutil.list_worktree_paths(git.executable, cwd, env)
        except gitutil.GitReadError:
            # メンバーのパスの検査に使うsubmoduleとworktreeの一覧を読めない場合は、空の一覧として扱わず止める
            # （複合ワークスペース仕様 §2、ADR-083の`Notes`）。
            return [git_unreadable_diag()], None
        for i in remaining:
            rec = locals_[i]
            assert rec is not None
            d = _deep_path_check(root, root_id, rec, submodule_paths, worktree_paths)
            if d is not None:
                deep_diags.append(d)
            else:
                members.append(MemberRecord(
                    id=rec.id, path=rec.path, root=rec.root, config=rec.config
                ))
    else:
        for i in remaining:
            rec = locals_[i]
            assert rec is not None
            members.append(MemberRecord(
                id=rec.id, path=rec.path, root=rec.root, config=rec.config
            ))

    all_diags = local_diags + exclude_diags + pairwise_diags + deep_diags
    if all_diags:
        return all_diags, None

    # --- UNREGISTERED段階（960） --------------------------------------------------
    # 各スナップショットは自身のカタログとだけ比較する（複合ワークスペース仕様 §8「各スナップショット自身のルートの
    # 設定が`multiWorkspace`を宣言する場合だけ、そのスナップショット自身のカタログとの差分を検査する」）。基準版の
    # スナップショットが現在版と異なるメンバー構成（例: メンバーのパスのリネーム）を持つ場合、基準版の
    # スナップショットの既知の設定は基準版自身のカタログへ照合し、現在版側の既知の設定は現在版のカタログへ照合する
    # （どちらか一方の集合だけで比較すると、IDを保ったメンバーの移動を誤って未登録にする）。
    unregistered: dict[str, str] = {}  # パス -> summary
    if selected_dir is not None:
        selected_real = os.path.realpath(selected_dir)
        registered_real = {os.path.realpath(root)} | {os.path.realpath(rec.root) for rec in members}
        if selected_real not in registered_real:
            rel_dir = os.path.relpath(selected_real, os.path.realpath(root)).replace(os.sep, "/")
            # 除外した範囲の中の設定は照合の対象にしない（§2.1。通常は除外した範囲の操作はここへ来ない）。
            if not _in_excluded_area(_nfc_parts(rel_dir), exclude_parts):
                unregistered[f"{rel_dir}/.spec/bitz.yaml"] = messages.MULTI_UNREGISTERED_SELECTED
    if compare_git_configs and git.available and git.executable:
        try:
            extra_set = _git_config_paths_outside_catalog(
                git, cwd, env, root, members, exclude_parts, extra_config_revs, git_top
            )
        except gitutil.GitReadError:
            # Gitが認識する設定のパスの一覧を読めない場合は、空の一覧として扱わず止める（複合ワークスペース仕様 §2、ADR-083の`Notes`）。
            return [git_unreadable_diag()], None
        except RevisionRootConfigInvalid:
            # 比べるリビジョンのルートの設定が不正（`MULTI-REVISION-ROOT-CONFIG-INVALID`。ADR-084の決定2、ADR-085の決定3）。
            return [_diag(
                "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_REVISION_ROOT_CONFIG_INVALID,
                {"kind": "file", "workspaceId": root_id, "path": ROOT_CONFIG_PATH},
            )], None
        for p in extra_set:
            unregistered[p] = messages.MULTI_UNREGISTERED
    if unregistered:
        return [
            _diag(
                "SPEC-MULTI-UNREGISTERED-001", "blocked", unregistered[p],
                {"kind": "file", "workspaceId": None, "path": p},
            )
            for p in sorted(unregistered)
        ], None

    # --- LIMIT段階（970） -------------------------------------------------------
    # 上限の超過は複合ワークスペース全体を停止する単一の元の原因であり、複合ワークスペース仕様 §10のとおり
    # 最初に検出した次元で早期停止する（複数のメンバーに個別の独立した元の原因とは扱いが異なる）。
    limits = limits_mod.from_config(root_config)
    limit_diag = _check_resource_limits(
        root, root_id, root_config, members, limits, skip_dimensions=skip_limit_dimensions
    )
    if limit_diag is None and limit_base_rev is not None and git.available and git.executable:
        # `check --base`は基準版のスナップショットにも、現在版のルートの設定から決めた同じ上限を個別に適用する（§10）。
        limit_diag = _check_base_snapshot_limits(
            git, cwd, env, limit_base_rev, root, root_id, root_config, limits,
            skip_dimensions=skip_limit_dimensions, git_top=git_top,
        )
    if limit_diag is not None:
        return [limit_diag], None

    return [], members


def _without_nfc(known: set[str], declared: set[str]) -> set[str]:
    """``known``（Gitから得たパス）のうち、``declared``（宣言したパス）にNFCで一致しないもの。Gitのパスは元の綴りで返す（安全な入出力・互換性 §6.1）。"""

    declared_nfc = {pathown.nfc(p) for p in declared}
    return {p for p in known if pathown.nfc(p) not in declared_nfc}


def _config_in_excluded_area(config_path: str, exclude_parts: list[tuple[str, ...]]) -> bool:
    """``<dir>/.spec/bitz.yaml``の``<dir>``が除外した範囲にあるか。``config_path``は複合ワークスペースのルートからの相対。"""

    parts = _nfc_parts(config_path)[:-2]
    return bool(parts) and _in_excluded_area(parts, exclude_parts)


def _iter_spec_md_files(workspace_root: str):
    spec_dir = os.path.join(workspace_root, ".spec")
    directories: set[str] = set()
    discovery.top_level(spec_dir, directories=directories)
    for kind_dir in _SPEC_KIND_DIRS:
        if kind_dir in directories:
            for path, is_md in discovery.walk(spec_dir, kind_dir):
                if is_md:
                    yield os.path.join(workspace_root, path)


def _extract_frontmatter_dict(text: str) -> dict:
    if not text.startswith("---\n"):
        return {}
    closing = text.find("\n---\n", 4)
    if closing < 0 and text.endswith("\n---"):
        closing = len(text) - 4
    if closing < 0:
        return {}
    try:
        value = parse_yaml_subset(text[4:closing])
    except (YamlSyntaxError, YamlForbiddenError):
        return {}
    return value if isinstance(value, dict) else {}


def _scan_document_counts(text: str) -> tuple[int, int, int]:
    """``(statementCount, relationEdgeCount, traceEntryCount)``をこの1文書分だけ返す。

    本文全体を保持せず、この関数の呼出しが終われば``text``は解放できる（複合ワークスペース仕様
    §10.1「全ファイルの本文を索引として同時に保持しない」）。
    """

    candidates = scan_candidates(text)
    fm = _extract_frontmatter_dict(text)

    rel_count = 0
    relations = fm.get("relations")
    if isinstance(relations, dict):
        for v in relations.values():
            if isinstance(v, list):
                rel_count += len(v)

    trace_count = 0
    implements = fm.get("implements")
    if isinstance(implements, list):
        trace_count += len(implements)
    tests = fm.get("tests")
    if isinstance(tests, list):
        for t in tests:
            trace_count += 1
            if isinstance(t, dict) and isinstance(t.get("covers"), list):
                trace_count += len(t["covers"])
    changes = fm.get("changes")
    if isinstance(changes, list):
        trace_count += len(changes)

    return len(candidates), rel_count, trace_count


def _first_exceeded(
    totals: dict[str, int], limits: limits_mod.Limits, skip_dimensions: frozenset[str] = frozenset()
) -> str | None:
    for dim in _LIMIT_DIMENSION_ORDER:
        if dim in skip_dimensions:
            continue
        if totals[dim] > limits.value(dim):
            return dim
    return None


def _limit_diag(root_id: str, dimension: str, limit: int, observed: int) -> Diagnostic:
    return _diag(
        "SPEC-MULTI-LIMIT-001", "blocked", messages.multi_limit_exceeded(dimension, limit),
        _root_source(root_id),
        evidence={"dimension": dimension, "limit": limit, "observedAtLeast": observed},
    )


def _member_limit(root_config: dict) -> int:
    # `memberCount`は`multiWorkspace.maxMembers`（既定20、範囲1〜100）の実効上限で判定し、Coreの絶対上限
    # 100を超えない（複合ワークスペース仕様 §2・§10）。値域は_validate_catalogで検査済み。`limits`では扱わない。
    max_members = (root_config.get("multiWorkspace") or {}).get("maxMembers", 20)
    return min(max_members, MEMBER_COUNT_HARD_LIMIT)


def _commands_count(config: object) -> int:
    if not isinstance(config, dict):
        return 0
    verify_cfg = config.get("verify")
    commands = verify_cfg.get("commands") if isinstance(verify_cfg, dict) else None
    return len(commands) if isinstance(commands, dict) else 0


class _SnapshotCounter:
    """1つのスナップショットのリソースの次元を数え、最初に上限を超えた次元で止める（複合ワークスペース仕様 §10・§10.1）。

    現在版（作業ツリー）と基準版（Gitのツリーオブジェクト）で同じ数え方と同じ判定順を使う。
    """

    def __init__(self, root_id: str, limits: limits_mod.Limits, skip_dimensions: frozenset[str]) -> None:
        self.root_id = root_id
        self.limits = limits
        self.skip_dimensions = skip_dimensions
        self.totals = {k: 0 for k in _LIMIT_DIMENSION_ORDER}

    def _exceeded(self) -> Diagnostic | None:
        dim = _first_exceeded(self.totals, self.limits, self.skip_dimensions)
        if dim:
            return _limit_diag(self.root_id, dim, self.limits.value(dim), self.totals[dim])
        return None

    def add_config(self, size: int | None, config: object) -> Diagnostic | None:
        if size is not None:
            self.totals["inputBytes"] += size
        self.totals["commandDefinitionCount"] += _commands_count(config)
        return self._exceeded()

    def add_spec_file(self, size: int) -> Diagnostic | None:
        self.totals["specFileCount"] += 1
        self.totals["inputBytes"] += size
        return self._exceeded()

    def add_spec_text(self, raw: bytes) -> Diagnostic | None:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            return None
        stmt_count, rel_count, trace_count = _scan_document_counts(text)
        del text
        self.totals["statementCount"] += stmt_count
        self.totals["relationEdgeCount"] += rel_count
        self.totals["traceEntryCount"] += trace_count
        return self._exceeded()

    def finish(self) -> Diagnostic | None:
        return self._exceeded()


def _check_resource_limits(
    root: str,
    root_id: str,
    root_config: dict,
    members: list[MemberRecord],
    limits: limits_mod.Limits = limits_mod.ABSOLUTE,
    *,
    skip_dimensions: frozenset[str] = frozenset(),
) -> Diagnostic | None:
    """現在版（作業ツリー）のスナップショットのリソースの上限を判定する。``limits``はルートの設定から決めた上限。"""

    member_count = len(members)
    member_limit = _member_limit(root_config)
    if member_count > member_limit:
        return _limit_diag(root_id, "memberCount", member_limit, member_count)

    counter = _SnapshotCounter(root_id, limits, skip_dimensions)
    workspaces = [(root_id, root, root_config)] + [(rec.id, rec.root, rec.config) for rec in members]
    for wid, wroot, wconfig in workspaces:
        cfg_path = os.path.join(wroot, ".spec", "bitz.yaml")
        try:
            cfg_size: int | None = os.path.getsize(cfg_path)
        except OSError:
            cfg_size = None
        diag = counter.add_config(cfg_size, wconfig)
        if diag is not None:
            return diag

        try:
            index_inputs.watch_workspace(wroot, wid)
            for md_path in _iter_spec_md_files(wroot):
                try:
                    size = os.path.getsize(md_path)
                except OSError:
                    continue
                diag = counter.add_spec_file(size)
                if diag is not None:
                    return diag

                try:
                    with index_inputs.open_input(md_path) as f:
                        raw = f.read()
                except OSError:
                    continue
                diag = counter.add_spec_text(raw)
                del raw
                if diag is not None:
                    return diag
        except discovery.DiscoveryError as exc:
            return exc.diagnostic(wid)

    return counter.finish()


def git_unreadable_diag() -> Diagnostic:
    """基準版の内容をGitから読めないときの診断。Gitを利用できない場合と同じ`SPEC-MULTI-GIT-001`（`blocked`）とする（安全な入出力・互換性 §4.1）。"""

    return _diag(
        "SPEC-MULTI-GIT-001", "blocked", messages.MULTI_GIT_BOUNDARY_UNKNOWN,
        {"kind": "environment", "component": "git"},
    )


def _list_base_blobs(
    executable: str, toplevel: str, env: dict[str, str], base_rev: str, prefix: str
) -> dict[str, gitutil.TreeBlob]:
    blobs = gitutil.list_tree_blobs(executable, toplevel, env, base_rev, prefix)
    if blobs is None:
        raise gitutil.GitReadError(f"git ls-tree {prefix}")
    return blobs


def _parse_base_root_config(raw: bytes) -> dict | None:
    try:
        value = parse_yaml_subset(raw.decode("utf-8"))
    except (UnicodeDecodeError, YamlSyntaxError, YamlForbiddenError):
        return None
    return value if isinstance(value, dict) else None


def _check_base_snapshot_limits(
    git: gitutil.GitInfo,
    cwd: str,
    env: dict[str, str],
    base_rev: str,
    root: str,
    root_id: str,
    root_config: dict,
    limits: limits_mod.Limits,
    *,
    skip_dimensions: frozenset[str] = frozenset(),
    git_top: str | None = None,
) -> Diagnostic | None:
    """基準版のスナップショットのリソースの上限を判定する（`check --base`。複合ワークスペース仕様 §10、安全な入出力・互換性 §4.1）。

    上限は現在版のルートの設定から決めた``limits``とし、基準版のルートの設定の`limits`は使わない。基準版のスナップショットの
    ワークスペースは、基準版のルートの設定のカタログ（ルートと`multiWorkspace.members`）とする。設定と仕様文書は、Gitの基準版の
    ツリーオブジェクトの通常のファイル（シンボリックリンクとサブモジュールを除く）を、現在版と同じ順と同じ数え方で数える。

    基準版は、作業ツリーとインデックスの状態によらず、常に基準版のコミットの内容で数える（作業ツリーとの差分から基準版の数を
    推し量らない。`git diff`はskip-worktreeやassume-unchangedのファイルの削除を報告しないため）。基準版の内容を読めない場合
    （`ls-tree`や`cat-file`の失敗、オブジェクトの欠落、タイムアウト）は、数えずに通過させず`SPEC-MULTI-GIT-001`を返す。
    """

    executable = git.executable
    assert executable is not None
    toplevel = git_top or gitutil.show_toplevel(executable, cwd, env)
    if toplevel is None:
        return git_unreadable_diag()
    offset = os.path.relpath(os.path.realpath(root), os.path.realpath(toplevel)).replace(os.sep, "/")

    def _repo_rel(ws_path: str) -> str:
        parts = [p for p in (offset, ws_path) if p not in (".", "")]
        return "/".join(parts)

    def _spec_prefix(ws_path: str) -> str:
        return _repo_rel(f"{ws_path}/.spec" if ws_path != "." else ".spec")

    try:
        with gitutil.BlobReader(executable, toplevel, env) as reader:
            root_prefix = _spec_prefix(".")
            root_blobs = _list_base_blobs(executable, toplevel, env, base_rev, root_prefix)
            root_cfg = root_blobs.get(f"{root_prefix}/bitz.yaml")
            base_config = _parse_base_root_config(reader.read(root_cfg.oid)) if root_cfg is not None else None
            base_map = _workspace_map(base_config) if base_config is not None else {}
            if not base_map:
                # 基準版が`multiWorkspace`を宣言しない（単一ワークスペースから複合ワークスペース化する前）、または設定がない、
                # 解釈できないときは、基準版のスナップショットはルートの`.spec`だけとする。
                base_map = {root_id: "."}
            ws_paths = list(dict.fromkeys(base_map.values()))
            # メンバー数（`multiWorkspace.maxMembers`で決める次元）も、現在版のルートの設定の値で判定する。
            base_member_count = len(ws_paths) - (1 if "." in ws_paths else 0)
            member_limit = _member_limit(root_config)
            if base_member_count > member_limit:
                return _limit_diag(root_id, "memberCount", member_limit, base_member_count)

            counter = _SnapshotCounter(root_id, limits, skip_dimensions)
            for ws_path in ws_paths:
                if ws_path != "." and not _path_lexically_valid(ws_path):
                    # 字句が不正なメンバーのパス（`..`や絶対パスなど）は、基準版のツリーの中の位置を指さないので、数える内容がない。
                    continue
                spec_prefix = _spec_prefix(ws_path)
                blobs = (
                    root_blobs if ws_path == "."
                    else _list_base_blobs(executable, toplevel, env, base_rev, spec_prefix)
                )
                cfg = blobs.get(f"{spec_prefix}/bitz.yaml")
                cfg_value: object = None
                if cfg is not None:
                    cfg_value = base_config if ws_path == "." else _parse_base_root_config(reader.read(cfg.oid))
                diag = counter.add_config(cfg.size if cfg is not None else None, cfg_value)
                if diag is not None:
                    return diag

                spec_files = [
                    (rel, blob) for rel, blob in blobs.items()
                    if (rel_in := rel[len(spec_prefix) + 1 :]).endswith(".md")
                    and rel_in.split("/", 1)[0] in _SPEC_KIND_DIRS
                    and "/" in rel_in
                ]
                spec_files.sort(key=lambda item: _walk_order_key(item[0][len(spec_prefix) + 1 :]))
                for _rel, blob in spec_files:
                    diag = counter.add_spec_file(blob.size)
                    if diag is not None:
                        return diag
                    raw = reader.read(blob.oid)
                    diag = counter.add_spec_text(raw)
                    del raw
                    if diag is not None:
                        return diag
            return counter.finish()
    except gitutil.GitReadError:
        return git_unreadable_diag()


def _walk_order_key(rel_in_spec: str) -> tuple:
    """``.spec``からの相対パスを、:func:`_iter_spec_md_files`（種別ディレクトリの順、各ディレクトリでファイルを先、
    続いてサブディレクトリを名前の順）と同じ順に並べるキー。"""

    segments = rel_in_spec.split("/")
    kind_index = _SPEC_KIND_DIRS.index(segments[0])
    rest = segments[1:]
    return (kind_index, tuple((0 if i == len(rest) - 1 else 1, seg) for i, seg in enumerate(rest)))


def config_warnings(root_abs: str) -> list[Diagnostic]:
    """ワークスペースの設定の警告（BOM、未知のキー、`profiles`など、`continue`継続単位）を返す。

    全体操作は、全体事前検査を通過した各ワークスペースの設定の警告を、そのワークスペースの結果の`diagnostics`へ置く
    （結果・診断・終了コード §2、診断レジストリの返しうる操作`all`。`doctor`と同じ形）。
    """

    return list(config_mod.read_config(os.path.join(root_abs, config_mod.CONFIG_PATH)).warnings)


def ordered_workspaces(pre: "PrecheckResult") -> list[tuple[str, str, str]]:
    """``(workspace_id, root_abs, 複合ワークスペースのルートからの相対パス)``をルートを先頭に、以降はIDの辞書順で返す(§8)。"""

    out: list[tuple[str, str, str]] = [(pre.root_id, pre.repo_root, ".")]
    for m in sorted(pre.members, key=lambda r: r.id):
        out.append((m.id, m.root, m.path))
    return out


def _declares_multiworkspace(outcome: config_mod.ConfigOutcome) -> bool:
    """設定の読込みの結果が複合ワークスペース（`multiWorkspace`キー）を宣言しているかを返す。

    設定が読めれば`multiWorkspace`の有無で判定する。スキーマまたはEARS-AIのメジャーバージョンが非対応で
    停止したときは、YAMLとして読めた値の`multiWorkspace`の有無で判定する。構文、型、必須フィールド、I/O、上限による
    停止（``stop_stage``が``"config"``）では複合ワークスペースと判定しない（複合ワークスペース仕様 §3、ADR-063）。
    """

    if outcome.config is not None:
        return "multiWorkspace" in outcome.config
    if outcome.stop_stage in ("schema-major", "ears-major") and outcome.parsed is not None:
        return "multiWorkspace" in outcome.parsed
    return False


def is_declared(
    cwd: str, git: gitutil.GitInfo, env: dict[str, str], nearest_config_path: str | None = None
) -> bool:
    """単独操作が複合ワークスペースを宣言しているリポジトリで動いているかを返す。

    Gitでリポジトリのルートを確定できるときは、ルートの`.spec/bitz.yaml`で判定する。確定できないとき
    （Gitがない、Gitのリポジトリでない）は、通常の探索で見つけた最も近い設定（``nearest_config_path``）で判定する。
    判定の規則は :func:`_declares_multiworkspace` のとおり。

    単独操作が非修飾の対象を受けた場合でも、メンバーを含むカタログを使う必要がある。
    一方、単一ワークスペースで :func:`precheck` を実行すると``multiWorkspace``の不在を設定不適合として
    扱うため、呼び出し側はこの軽量な判定を先に使う。
    """

    _root, config_path, _git_confirmed, _top = _locate_root(cwd, git, env, nearest_config_path)
    if config_path is None:
        return False
    return _declares_multiworkspace(config_mod.read_config(config_path))


def selected_is_registered(pre: "PrecheckResult", selected_rel: str) -> bool:
    """単独操作が選んだ最も近い設定が、カタログに登録されているかを返す（複合ワークスペース仕様 §3、ADR-063）。

    ``selected_rel``は選択した設定のディレクトリのリポジトリのルートからの相対パス（ルートは``.``）。
    ルート、またはルートの設定の`multiWorkspace.members`に載るメンバーのパスは登録済みとする。
    カタログの形が不正で構成できないとき（:func:`_validate_multiworkspace_shape`が診断を返すとき）は、ルートだけを登録済みとみなす。
    """

    if selected_rel == ".":
        return True
    if pre.root_config is None:
        return False
    shape_diag, members_raw = _validate_multiworkspace_shape(pre.root_config, None)
    if shape_diag is not None or members_raw is None:
        return False
    # メンバーのパスの照合は、宣言したパスとディレクトリの名前を、どちらもNFCにしたセグメントの完全一致で行う（安全な入出力・互換性 §6.1）。
    return any(pathown.nfc(path) == pathown.nfc(selected_rel) for _mid, path in members_raw)


def catalog_member_id(pre: "PrecheckResult", selected_rel: str) -> str | None:
    """``selected_rel``のメンバーのカタログのIDを返す。ルート、未登録、カタログの形が不正なときは``None``。"""

    if selected_rel == "." or pre.root_config is None:
        return None
    shape_diag, members_raw = _validate_multiworkspace_shape(pre.root_config, None)
    if shape_diag is not None or members_raw is None:
        return None
    return next((mid for mid, path in members_raw if pathown.nfc(path) == pathown.nfc(selected_rel)), None)


def declared_member_path(pre: "PrecheckResult", selected_rel: str) -> str | None:
    """``selected_rel``とNFCで一致するメンバーの、カタログに宣言した綴りのパスを返す。ルート、未登録、カタログの形が不正なときは``None``。

    出力（`workspace.path`）には宣言の綴りを使う（ディスク上の綴りがNFDでも変わらない）。
    """

    if selected_rel == "." or pre.root_config is None:
        return None
    shape_diag, members_raw = _validate_multiworkspace_shape(pre.root_config, None)
    if shape_diag is not None or members_raw is None:
        return None
    return next((path for _mid, path in members_raw if pathown.nfc(path) == pathown.nfc(selected_rel)), None)


class RevisionRootConfigInvalid(Exception):
    """比べるリビジョンのルートワークスペースの設定が、通常のファイルでないか、YAMLのマッピングとして読めない（ADR-084の決定2）。"""


def _read_base_root_config(
    git: gitutil.GitInfo, cwd: str, env: dict[str, str], base_rev: str | None, repo_root: str,
    git_top: str | None = None, *, strict: bool = False,
) -> dict | None:
    """``base_rev``の時点の複合ワークスペースのルート（``repo_root``。入れ子では入れ子のルート）の``.spec/bitz.yaml``をYAMLとして読む。

    ``ROOT_CONFIG_PATH``は``repo_root``からの相対で、入れ子の複合ワークスペースでは基準版でも同じディレクトリの設定を読む（§2.1）。
    Gitがそのパスの不在を示した場合（:func:`gitutil.read_tree_file`）は、設定がないとして``None``を返す。そのほかのGitの読取りの失敗は、
    :class:`gitutil.GitReadError`を送出する（複合ワークスペース仕様 §2、ADR-083の`Notes`）。

    パスが存在するのに、通常のファイルでない場合と、内容をYAMLのマッピングとして読めない場合は、``strict``（全体事前検査の照合）なら
    :class:`RevisionRootConfigInvalid`を送出し（`SPEC-MULTI-CONFIG-001`。ADR-084の決定2）、そうでなければ``None``を返す。
    """

    if base_rev is None or not git.available or git.executable is None:
        return None
    found, raw = gitutil.read_tree_file(git.executable, cwd, env, base_rev, repo_root, ROOT_CONFIG_PATH, git_top)
    if found == gitutil.TREE_FILE_ABSENT:
        return None
    value: object = None
    if found == gitutil.TREE_FILE_READ and raw is not None:
        try:
            value = parse_yaml_subset(raw.decode("utf-8"))
        except (UnicodeDecodeError, YamlSyntaxError, YamlForbiddenError):
            value = None
    if isinstance(value, dict):
        return value
    if strict:
        raise RevisionRootConfigInvalid(base_rev)
    return None


def base_exclude_parts(
    git: gitutil.GitInfo, cwd: str, env: dict[str, str], base_rev: str | None, repo_root: str
) -> list[tuple[str, ...]]:
    """``base_rev``のスナップショット自身のルートの設定の除外を返す。読めない、または妥当でない除外は何も除外しない（空）。

    除外の件数は、基準版の設定の`limits`によらず絶対上限で検査する（安全な入出力・互換性 §4.1）。
    """

    value = _read_base_root_config(git, cwd, env, base_rev, repo_root)
    if value is None:
        return []
    return valid_exclude_parts(value, limits_mod.ABSOLUTE.excludeCount) or []


def base_workspace_map(
    git: gitutil.GitInfo,
    cwd: str,
    env: dict[str, str],
    base_rev: str | None,
    repo_root: str,
    *,
    current_root_id: str | None = None,
) -> dict[str, str]:
    """``base_rev``の時点のルート／メンバーのカタログを``{workspace_id: リポジトリのルートからの相対パス}``で返す。

    ルートワークスペースのIDは基準版のフロントマターの``workspace.id``をそのまま使う。基準版のルートの設定が
    ``multiWorkspace``を宣言していない場合は、``current_root_id``が与えられ、かつ基準版が
    ``workspace.id``を省略しているときに限り、単一ワークスペースから初めて複合ワークスペース化するGitの比較の
    写像（複合ワークスペース仕様 §4.1後段）として、基準版の実効ID`root`を``current_root_id``へ
    一方向に写像した``{current_root_id: "."}``を返す（状態遷移・削除の検出・承認済み要求の保護の
    基準版／現在版の対応にだけ使う）。``current_root_id``を渡さない呼出し（全体事前検査のGitの既知の設定の
    比較。複合ワークスペース仕様 §8「初めて複合ワークスペース化する前の単一ワークスペースのスナップショットへ、
    リポジトリ全体の不存在保証をさかのぼって適用しない」）では、この写像を行わず、引き続き空の``dict``を返す。
    """

    value = _read_base_root_config(git, cwd, env, base_rev, repo_root)
    if value is None:
        return {}
    return _workspace_map(value, current_root_id)


def _workspace_map(value: dict, current_root_id: str | None = None) -> dict[str, str]:
    """基準版のルートの設定（YAMLとして読めた値）から :func:`base_workspace_map` の対応表を求める。"""

    mw = value.get("multiWorkspace")
    if "multiWorkspace" in value and mw is None:
        # 宣言はキーの有無で判定する（複合ワークスペース仕様 §2.1）。値が空の宣言は現在版と同じく`members: []`として扱い、
        # ルートだけのカタログにする（確認事項C58、ユーザーの決定）。§4.1の写像（`multiWorkspace`がない基準版）にも当たらない。
        mw = {"members": []}
    if not isinstance(mw, dict):
        if current_root_id is not None:
            ws_block = value.get("workspace")
            has_explicit_id = isinstance(ws_block, dict) and isinstance(ws_block.get("id"), str)
            if not has_explicit_id:
                return {current_root_id: "."}
        return {}
    members_raw = mw.get("members")
    if not isinstance(members_raw, list):
        return {}
    ws_block = value.get("workspace")
    root_id = ws_block.get("id") if isinstance(ws_block, dict) and isinstance(ws_block.get("id"), str) else "root"
    result: dict[str, str] = {root_id: "."}
    for raw_member in members_raw:
        if (
            isinstance(raw_member, dict)
            and isinstance(raw_member.get("id"), str)
            and isinstance(raw_member.get("path"), str)
        ):
            result[raw_member["id"]] = raw_member["path"]
    return result


def precheck(
    cwd: str,
    git: gitutil.GitInfo,
    env: dict[str, str],
    *,
    extra_config_revs: list[str] | None = None,
    skip_limit_dimensions: frozenset[str] = frozenset(),
    ears_version_code: str = "SPEC-EARS-VERSION-001",
    nearest_config_path: str | None = None,
    selected_dir: str | None = None,
    compare_git_configs: bool = True,
    report_git_with_config_stop: bool = False,
    require_declaration: bool = False,
    limit_base_rev: str | None = None,
    git_read_failed: bool = False,
) -> PrecheckResult:
    """`--all-workspaces`の全体事前検査（複合ワークスペース仕様 §8）。

    ``require_declaration``は全体操作（`--all-workspaces`）だけが真を渡す。読めたルートの設定が`multiWorkspace`を宣言しなければ、
    複合ワークスペースを発見できないとして``discovery_failed``を返す（終了コード4。確認事項C64）。

    ``extra_config_revs``は、現在のスナップショットに加えてGitの既知の設定を比較するリビジョンの一覧
    （`check`の`--base`、`doctor`の`HEAD`など。§8「`check`は指定した基準版のスナップショット、`doctor`は`HEAD`の
    スナップショットも対象にする」）。

    ``skip_limit_dimensions``は全体事前検査のリソースの上限の判定から除外する次元の名前の集合
    （空集合が既定＝従来どおり全次元を判定する）。`verifyBindingCount`は
    `commandDefinitionCount`の部分集合であり、両方が同時に超過し得るが、複数の次元が同時に
    超過する場合は`verify`の実行計画の次元を優先して報告する（複合ワークスペース仕様 §10）。
    `verify --all-workspaces`は自分のテスト割当ての計画から`verifyBindingCount`を直接数えるため、
    ここでは`commandDefinitionCount`を渡して一般の事前検査の早期停止を避け、`verify`側の判定を
    優先させる。`check`と`doctor`は空集合のまま呼び出し、この判定順を変えない。

    ``ears_version_code``は、ルートの設定のEARS-AIのメジャーバージョンが非互換のときの診断コードである。`doctor`は
    `SPEC-DOCTOR-EARS-001`を渡す（診断レジストリの`DOCTOR-EARS-VERSION`。ほかの操作は`EARS-SCHEMA-MAJOR`の`SPEC-EARS-VERSION-001`）。

    次の3つは単独操作（`context`・`check`・`verify`・`doctor`）の全体事前検査だけが渡す（複合ワークスペース仕様 §3・§7、ADR-063）。
    ``nearest_config_path``は、Gitでリポジトリのルートを確定できないときのルートの候補（通常の探索で見つけた最も近い設定）、
    ``selected_dir``は選択した最も近い設定のディレクトリ（カタログに登録されていなければ`SPEC-MULTI-UNREGISTERED-001`）、
    ``compare_git_configs``はGitが認識する設定の列挙と比較するか（単独の`context`・`check`・`verify`は偽）。

    ``report_git_with_config_stop``が真なら、ルートの設定で停止したときも、Gitの境界を確定できなければ`SPEC-MULTI-GIT-001`を加え、
    Gitの境界を確定できずに止まるときも、ルートの設定の本文だけで判定できるカタログの不適合（ルートの`workspace.id`の省略、
    `multiWorkspace`の型と件数、除外のパスの不正。`SPEC-MULTI-CONFIG-001`）を並べて返す（`doctor`だけが真を渡す。`04_doctor.md` §3、ADR-070）。

    ``limit_base_rev``は、スナップショット全体のリソースの上限を現在版に加えて適用する基準版のリビジョン（`check`だけが渡す。
    複合ワークスペース仕様 §10「`check --base`の基準版と現在版は、各スナップショットへ個別に同じ上限を適用する」）。

    ``git_read_failed``は、`doctor`が全体事前検査の前に確かめた`check`と同じGitの読取り（リポジトリのルート、`HEAD`の解決、作業ツリーの状態）が
    失敗したことを表す（`doctor`だけが渡す）。真なら、ルートの候補をGitで発見した後、Gitの境界を確定できない場合として扱い、
    Git不在と同じ形（検査項目`git`を`blocked`、`report_git_with_config_stop`の規則で`SPEC-MULTI-GIT-001`とルートの設定の本文だけで判定できる
    カタログの不適合）で止める（`doctor` §6、ADR-087の決定3）。
    """

    root, cfg_path, git_confirmed, git_top = _locate_root(cwd, git, env, nearest_config_path)
    if root is None:
        return PrecheckResult(discovery_failed=True)
    if git_read_failed:
        git_confirmed = False

    outcome = config_mod.read_config(cfg_path, ears_version_code=ears_version_code)
    # 型と値の範囲の検査を通過した設定（EARS-AIのメジャーバージョンの非対応で止まった設定を含む）。`doctor` §7の`limits`に使う。
    root_valid = outcome.stop_stage in (None, "ears-major")
    if require_declaration and not _declares_multiworkspace(outcome) and outcome.stop_stage != "config":
        # `--all-workspaces`は、ルートの設定が`multiWorkspace`を宣言するときだけ複合ワークスペースを発見できる（複合ワークスペース仕様 §8、
        # 確認事項C64）。宣言の有無は、構文、型、必須フィールド、IDの検査を通過した設定（版の非対応で止まった設定を含む）のキーで判定する。設定を読めない場合は、
        # 候補を発見した後の不適合として、停止の結果を返す（§8）。
        return PrecheckResult(discovery_failed=True)
    if outcome.stop:
        diags = outcome.diagnostics + outcome.warnings
        if report_git_with_config_stop and not git_confirmed:
            # `doctor`は設定の不適合とGitの不在を独立した2つの原因とし、設定で止まっても`SPEC-MULTI-GIT-001`を返す
            # （`04_doctor.md` §3、ユーザーの決定D5。ほかの操作は設定の停止の診断だけを返す）。
            diags = diags + [_diag(
                "SPEC-MULTI-GIT-001", "blocked", messages.MULTI_GIT_BOUNDARY_UNKNOWN,
                {"kind": "environment", "component": "git"},
            )]
        stop_root_id = outcome.workspace_id
        if (
            outcome.stop_stage in ("schema-major", "ears-major")
            and outcome.parsed is not None
            and "multiWorkspace" in outcome.parsed
            and not _has_explicit_workspace_id(outcome.parsed)
        ):
            # 版の非対応で止まっても、ルートが有効な`workspace.id`を明示しなければルートの同一性を構成しない
            # （結果・診断・終了コード §2・§5）。設定の読み込みが補った既定値`root`を発生元からも外す。
            stop_root_id = None
            for d in diags:
                if d.source.get("kind") == "file":
                    d.source["workspaceId"] = None
        return PrecheckResult(
            ok=False,
            root_id=stop_root_id,
            diagnostics=diags,
            git_status="passed" if git_confirmed else "blocked",
            # ルートの設定のスキーマまたはEARS-AIのメジャーバージョンが非互換なら、メンバーの非互換（`SPEC-MULTI-VERSION-001`）と
            # 同じく、カタログの検査項目を`blocked`で置く（`04_doctor.md` §3。ユーザーの決定）。そのほかの停止では置かない。
            catalog_status="blocked" if outcome.stop_stage in ("schema-major", "ears-major") else None,
            repo_root=root,
            git_confirmed=git_confirmed,
            root_config=outcome.parsed,
            root_config_valid=root_valid,
        )

    assert outcome.config is not None
    # 複合ワークスペースでは、ルートワークスペースも`workspace.id`を必須とする（複合ワークスペース仕様 §2）。省略時の既定値`root`は
    # 有効なIDではないため、ルートの同一性を構成せず（結果・診断・終了コード §2）、Gitの境界を確定した後に単独で止める。
    # `multiWorkspace`を宣言しない設定では、既定値`root`をそのまま使う（ワークスペース・設定仕様 §1）。宣言はキーの有無で判定する（§2.1）。
    root_id_explicit = "multiWorkspace" not in outcome.config or _has_explicit_workspace_id(outcome.config)
    root_id = outcome.workspace_id if root_id_explicit else None

    if not git_confirmed:
        diag = _diag(
            "SPEC-MULTI-GIT-001", "blocked", messages.MULTI_GIT_BOUNDARY_UNKNOWN,
            {"kind": "environment", "component": "git"},
        )
        # `doctor`はカタログの不適合とGitの不在を独立した2つの原因とし、ルートの設定の本文だけで判定できるルートの`workspace.id`の省略、
        # `multiWorkspace`の型と件数の不正、除外のパスの不正（`SPEC-MULTI-CONFIG-001`）も並べて返す（`04_doctor.md` §3、ADR-070、確認事項C50。
        # ほかの操作はGitの診断だけ）。ルートの候補の位置に依存するメンバーの検査は行わない。
        shape_diags: list[Diagnostic] = []
        if report_git_with_config_stop:
            if not root_id_explicit:
                shape_diags.append(_diag(
                    "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_CONFIG_ROOT_ID_REQUIRED,
                    _root_source(None, "workspace.id"),
                ))
            else:
                shape_diag, _members = _validate_multiworkspace_shape(outcome.config, root_id)
                if shape_diag is not None:
                    shape_diags.append(shape_diag)
                elif isinstance(outcome.config.get("multiWorkspace"), dict):
                    # 除外のパスの要素の字句・`.spec`・重複・入れ子の不正も、ルートの設定の本文だけで判定できるカタログの不適合である。
                    shape_diags.extend(_evaluate_excludes(root_id, outcome.config["multiWorkspace"].get("exclude", []))[0])
        return PrecheckResult(
            ok=False, root_id=root_id, diagnostics=shape_diags + [diag], git_status="blocked",
            catalog_status="failed" if shape_diags else None, repo_root=root,
            git_confirmed=False, root_config=outcome.config, root_config_valid=root_valid,
        )

    if not root_id_explicit:
        diag = _diag(
            "SPEC-MULTI-CONFIG-001", "failed", messages.MULTI_CONFIG_ROOT_ID_REQUIRED,
            _root_source(None, "workspace.id"),
        )
        return PrecheckResult(
            ok=False, root_id=None, diagnostics=[diag], git_status="passed", catalog_status="failed", repo_root=root,
            git_confirmed=True, root_config=outcome.config, root_config_valid=root_valid,
        )
    assert root_id is not None

    revs = list(extra_config_revs or [])
    catalog_diags, members = _validate_catalog(
        root, root_id, outcome.config, git, cwd, env, revs, skip_limit_dimensions=skip_limit_dimensions,
        compare_git_configs=compare_git_configs, selected_dir=selected_dir, git_top=git_top,
        limit_base_rev=limit_base_rev,
    )
    if catalog_diags:
        status = worst_status([d.resultStatus for d in catalog_diags])
        return PrecheckResult(
            ok=False,
            root_id=root_id,
            diagnostics=catalog_diags,
            git_status="passed",
            catalog_status=status,
            repo_root=root,
            git_confirmed=True,
            root_config=outcome.config,
            root_config_valid=root_valid,
        )

    assert members is not None
    return PrecheckResult(
        ok=True,
        root_id=root_id,
        diagnostics=[],
        git_status="passed",
        catalog_status="passed",
        members=members,
        repo_root=root,
        git_confirmed=True,
        root_config=outcome.config,
        root_config_valid=root_valid,
    )
