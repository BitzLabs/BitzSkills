"""`bitz verify`操作（`bitz verify`仕様）。

Step 4で単一ワークスペースを実装した。Step 5Cで複合ワークスペース（修飾した検証対象、`--all-workspaces`、
複合ワークスペース仕様 §10）を追加する。`TargetExpansion(root, verify)`
（`targetexpand.py`）を唯一の展開の契約として再利用し、検証対象ごとにコンテキストを解決してテスト対応を
確認し、`bitz.yaml`のコマンドをシェルを介さず実行する。

複合ワークスペースのテスト割当ての計画は``(workspace_id, commandName)``を単位に集約する（同じコマンド名でも
ワークスペースが異なれば別のテスト割当て。`bitz verify`仕様 §4「コマンド名が異なれば、引数列と作業ディレクトリが
同じでも別のテスト割当てとして実行する。…ワークスペースが異なれば、コマンド名と内容が同じでも別のテスト割当てとする」）。
カバレッジとテスト割当ての判定における検証対象・規範文・`covers`の参照は、起点ワークスペース（またはメンバー自身の
ワークスペース）を基準にした内部の表現（作業ワークスペース自身は修飾なし、他のワークスペースは`ws::local`の修飾）の
まま比較し、出力を組み立てる最終の段にだけ複合ワークスペースの正規形式へ修飾する（`context.py`と同じ設計。
`context_mod._canon`／`_owner_of`を再利用する）。
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

from . import activews
from . import config as config_mod
from . import context as context_mod
from . import digest as digest_mod
from . import document as document_mod
from . import dupclosure
from . import execfile
from . import gitutil
from . import limits as limits_mod
from . import messages
from . import multirelate
from . import multiws
from . import pathown
from . import procrun
from . import relations as relations_mod
from . import reportio
from . import targetexpand
from .cliargs import ParsedArgs
from .document import DocEntry
from .errors import CliArgError
from .resultmodel import EXIT_CODE_BY_STATUS, sort_diagnostics, status_from_diagnostics, worst_status
from .workspace import locate_workspace

# 展開した後の引数列の上限（`expandedArgvCount`、`expandedArgvElementBytes`、`expandedArgvBytes`）と、複合ワークスペースの
# 実行計画の上限（`verifyBindingCount`、`commandDefinitionCount`）は、設定の`limits`から決めた:class:`bitz.limits.Limits`で判定する
# （単一ワークスペースは作業ワークスペースの設定、複合ワークスペースはルートの設定。安全な入出力・互換性 §4.1）。


def _invocation_diag(code: str, severity: str, status: str, summary: str, argument: str | None = None) -> dict:
    src: dict = {"kind": "invocation"}
    if argument is not None:
        src["argument"] = argument
    return {"code": code, "severity": severity, "resultStatus": status, "summary": summary, "source": src}


def _file_diag(
    code: str, severity: str, status: str, summary: str, workspace_id, path: str, *, key: str | None = None
) -> dict:
    src: dict = {"kind": "file", "workspaceId": workspace_id, "path": path}
    if key is not None:
        src["key"] = key
    return {"code": code, "severity": severity, "resultStatus": status, "summary": summary, "source": src}


def _env_diag(code: str, severity: str, status: str, summary: str, component: str, identifier: str | None = None) -> dict:
    src: dict = {"kind": "environment", "component": component}
    if identifier is not None:
        src["identifier"] = identifier
    return {"code": code, "severity": severity, "resultStatus": status, "summary": summary, "source": src}


def _resolve_target(
    target: str,
    id_index: dict[str, DocEntry],
    statement_index: dict[str, dict],
    path_index: dict[str, str],
    *,
    active_ws_id: str | None = None,
) -> str | None:
    """明示した検証対象を正規IDへ解決する。規範文IDは規範文IDのまま返す（規範文の粒度を保つ）。

    ``active_ws_id``を渡すと、``target``が作業ワークスペース自身を指す修飾ID（``"<active_ws_id>::local"``）
    の場合だけ修飾子を外し、作業ワークスペース自身の索引で解決する（複合ワークスペース仕様 §3。`check.py`の
    `_resolve_target`と同じ規則）。
    """

    lookup = target
    if active_ws_id is not None:
        q = multirelate.parse_qualified(target)
        if q is not None and q[0] == active_ws_id:
            lookup = q[1]
    if lookup in id_index:
        return lookup
    if lookup in statement_index:
        return lookup
    # 仕様文書のパスは、NFCで完全一致するものだけを解決する（NFCで2つ以上の仕様文書に一致するパスは索引にない＝一致しない。安全な入出力・互換性 §6.1）。
    return path_index.get(pathown.nfc(lookup))


def _is_id_target(raw: str) -> bool:
    """``raw``が文書IDまたは規範文IDの字句であれば真（パスの入力は含まない）。複合ワークスペースでは存在しない対象も修飾IDで返すために使う。

    CLIの解析（``cliargs``の``lex.is_valid_target``）を通った入力は、文書ID、規範文ID、``.spec/``配下の``.md``のパスに限られるため、
    この文字列の判定はIDの字句規則と同じ結果になる。
    """

    return "/" not in raw and not raw.endswith(".md")


def _default_roots(id_index: dict[str, DocEntry]) -> list[str]:
    roots = []
    for doc_id, entry in id_index.items():
        if entry.kind == "REQ" and entry.status == "approved":
            roots.append(doc_id)
        elif entry.kind == "TECH" and entry.status == "approved":
            if entry.statements or (entry.frontmatter.get("tests") or []):
                roots.append(doc_id)
    return sorted(roots)


def _default_roots_all(catalog_entries: list[DocEntry], valid_id_index: dict[str, DocEntry]) -> list[str]:
    """`--all-workspaces`のメンバー単位の既定の対象（`bitz verify`仕様 §7）。カタログの検証で除外された（`hard`）
    文書も、フロントマターだけで同じ既定の対象の基準を満たせば候補へ含める。

    `--all-workspaces`は暗黙にメンバーを除外しない。フロントマターの`id`／`status`／`tests`自体はEARS-AI本文の
    構文検査（`entry.hard`）より前に読めているため、当該の文書自身のカタログの診断（例:
    `EAI-CORE-ID-002`）をその検証対象の結果として返せる（MULTI-012: 不正な文書へ強く依存する検証対象を
    遮断し、独立した検証対象を実行する）。
    """

    roots: set[str] = set()
    for doc_id, entry in valid_id_index.items():
        if entry.kind == "REQ" and entry.status == "approved":
            roots.add(doc_id)
        elif entry.kind == "TECH" and entry.status == "approved":
            if entry.statements or (entry.frontmatter.get("tests") or []):
                roots.add(doc_id)
    for e in catalog_entries:
        if e.hard is None or e.duplicate or e.doc_id is None or e.doc_id in valid_id_index:
            continue
        fm = e.frontmatter or {}
        if e.kind == "REQ" and fm.get("status") == "approved":
            roots.add(e.doc_id)
        elif e.kind == "TECH" and fm.get("status") == "approved":
            if fm.get("tests"):
                roots.add(e.doc_id)
    return sorted(roots)


def _total_command_definition_count(config_by_ws: dict[str, dict], workspaces) -> int:
    """全ワークスペースの`verify.commands`の定義数の単純和（複合ワークスペース仕様 §10「`commandDefinitionCount`」）。

    `multiws._check_resource_limits`と同じ数え方（`bitz.yaml`の設定だけを見る。仕様文書のMarkdownの本文の
    厳密な構文解析を要しないため、`--all-workspaces`の全体事前検査で`commandDefinitionCount`を
    `skip_limit_dimensions`により後回しにしても、ここで安価に再計算できる）。
    """

    total = 0
    for wid, _root, _rel in workspaces:
        wconfig = config_by_ws[wid]
        verify_cfg = wconfig.get("verify") if isinstance(wconfig.get("verify"), dict) else {}
        commands = (verify_cfg or {}).get("commands")
        if isinstance(commands, dict):
            total += len(commands)
    return total


def _plan_limit_diagnostic(
    binding_count: int, config_by_ws: dict[str, dict], workspaces, root_id: str | None,
    limits: limits_mod.Limits = limits_mod.ABSOLUTE,
) -> dict | None:
    """実行計画を確定した後の上限の判定（複合ワークスペース仕様 §10、ADR-066）。超過がなければ``None``。

    ``verifyBindingCount``（この実行計画のテスト割当ての数）、``commandDefinitionCount``（全ワークスペースのコマンド定義数）の順で判定し、
    両方が超過していれば``verifyBindingCount``だけを返す。`--all-workspaces`と複合ワークスペースの単独の`verify`が共有する。
    コマンドを1件も起動する前に呼び出す。
    """

    if binding_count > limits.verifyBindingCount:
        dimension, limit, observed = "verifyBindingCount", limits.verifyBindingCount, binding_count
    else:
        # `commandDefinitionCount`は全体事前検査から除外している（`skip_limit_dimensions`）ため、ここで自分で判定する。
        # `verifyBindingCount`が超過していなければ、`commandDefinitionCount`だけの超過をそのまま報告する。
        dimension, limit = "commandDefinitionCount", limits.commandDefinitionCount
        observed = _total_command_definition_count(config_by_ws, workspaces)
        if observed <= limit:
            return None
    diag = _file_diag(
        "SPEC-MULTI-LIMIT-001", "error", "blocked", messages.multi_limit_exceeded(dimension, limit),
        root_id, config_mod.CONFIG_PATH,
    )
    diag["evidence"] = {"dimension": dimension, "limit": limit, "observedAtLeast": observed}
    return diag


def _hard_entry_target_result(entry: DocEntry, key: str) -> dict:
    """カタログの検証で除外された（`entry.hard`）文書を、そのまま自身の診断を持つ検証対象の結果にする。"""

    diags = sort_diagnostics([d.to_dict() for d in (entry.hard or [])])
    status = worst_status([d["resultStatus"] for d in diags]) if diags else "failed"
    return {"target": key, "status": status, "contextDigest": None, "statements": [], "bindingRefs": [], "diagnostics": diags}


def _dependency_scan(
    context_documents, id_index: dict[str, DocEntry], invalid_by_ws: dict[str, set[str]]
) -> dict | None:
    """閉包内のいずれかの文書が、他のワークスペースの無効（`hard`）な文書を修飾した参照で参照していないか調べる。

    見つかれば``{"dependencyWorkspaces": [...], "dependencySpecRefs": [...]}``（重複なし、辞書順）を返す
    （複合ワークスペース仕様 §8。すでに具体的な診断がある単位自身への依存遮断は呼び出し側が避ける。ここは
    閉包に引き込まれた**他**のワークスペースの無効な文書だけを検出し、起点または`refines`する文書自身の構文・型の不正は
    別途`relations`側の診断が担う）。
    """

    dep_ws: set[str] = set()
    dep_refs: set[str] = set()
    for doc_id in context_documents:
        entry = id_index[doc_id]
        relations_raw = (entry.frontmatter or {}).get("relations") or {}
        refs: list[str] = []
        for rel in ("requires", "refines", "addresses", "supersedes"):
            refs.extend(relations_raw.get(rel) or [])
        for ref in refs:
            q = multirelate.parse_qualified(ref)
            if q is None:
                continue
            ws, local = q
            if ws not in invalid_by_ws:
                continue
            local_doc = local.split(":", 1)[0]
            if local_doc in invalid_by_ws[ws]:
                dep_ws.add(ws)
                dep_refs.add(f"{ws}::{local_doc}")
    if not dep_ws:
        return None
    return {"dependencyWorkspaces": sorted(dep_ws), "dependencySpecRefs": sorted(dep_refs)}


def _make_covering_tests(context_documents, id_index: dict[str, DocEntry], workspace_id: str, multi_active: bool):
    """``cover_id``（検証対象自身のワークスペースを基準にした内部の表現）を対象の規範文にするテストを検索する関数を返す。

    複合ワークスペースでは、``cover_id``と各テストの``covers``の宣言をどちらも複合ワークスペースの正規形式へ
    修飾してから比較する（宣言する側は自ワークスペースを基準に非修飾／修飾のどちらでも書けるため、
    素の文字列の比較では同じ対象を指す異なる表記を取りこぼす）。
    """

    def _covering_tests(cover_id: str) -> list[tuple[DocEntry, int, dict, str]]:
        target_canon = context_mod._canon(cover_id, workspace_id) if multi_active else cover_id
        out: list[tuple[DocEntry, int, dict, str]] = []
        for doc_id in context_documents:
            doc_entry = id_index[doc_id]
            owner = context_mod._owner_of(doc_id, workspace_id) if multi_active else workspace_id
            for idx, t in enumerate(doc_entry.frontmatter.get("tests") or []):
                for c in (t.get("covers") or []):
                    c_canon = context_mod._canon(c, owner) if multi_active else c
                    if c_canon == target_canon:
                        out.append((doc_entry, idx, t, owner))
                        break
        return out

    return _covering_tests


def _make_test_checker(
    *,
    multi_active: bool,
    ws_root_by_id: dict[str, str],
    entries_by_ws: dict[str, list[DocEntry]],
    id_index: dict[str, DocEntry],
    statement_index: dict[str, dict],
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
    originals: dict[str, dict[str, DocEntry]] | None = None,
    area_roots: dict[str, str] | None = None,
    resolvers: dict[str, pathown.PathResolver] | None = None,
    root_ws_id: str | None = None,
):
    """検証対象が使うテスト対応の検査（`bitz verify`仕様 §4の4.）を行う関数を返す。

    戻り値の関数``check(owner, doc_entry, index)``は、所有ワークスペース``owner``の仕様文書``doc_entry``の`tests[index]`が
    `check`と同じ規則（テストのパスの存在と所有境界、`covers`の妥当性）に違反するとき、`check`と同じ診断（コード、文言、
    発生元は宣言した仕様文書、`key`は`tests[index].path`または`tests[index].covers`、`covers`は`evidence`）を辞書で返す。
    違反がなければ空のリストを返す。検査は`check`が使う関数（単一ワークスペースは`relations.check_paths`・`check_coverage`、
    複合ワークスペースは`multirelate.path_diagnostics`・`coverage_diagnostics`）をそのまま呼ぶ。診断は宣言どおりの
    表記を保つため、修飾する前の元の文書（``entries_by_ws``）に対して呼ぶ。文書ごとの結果は1度だけ求めて再利用する。
    ``entries_by_ws``は``{ワークスペースID: カタログの文書}``で、単一ワークスペースでは所有ワークスペース1件だけを持つ。
    ``originals``（ワークスペースIDと文書IDで引く元の文書）、``area_roots``（ワークスペースのルートの絶対パス）、
    ``resolvers``（ワークスペースIDで引く、ルートの :class:`bitz.pathown.PathResolver`。ディレクトリの列挙のキャッシュ）は、
    索引の違う複数の検査関数（`--all-workspaces`の作業ワークスペースごと）で共有できる。
    ``root_ws_id``は複合ワークスペースのルートワークスペースのIDで、`covers`の向き（複合ワークスペース仕様 §4.2）の検査に使う。
    """

    by_doc: dict[tuple[str, str], list[dict]] = {}
    if originals is None:
        originals = {}
    if area_roots is None:
        area_roots = {}
    if resolvers is None:
        resolvers = {}

    def _resolver(owner: str) -> pathown.PathResolver:
        if owner not in resolvers:
            resolvers[owner] = pathown.PathResolver(ws_root_by_id[owner])
        return resolvers[owner]

    def _original(owner: str, doc_entry: DocEntry) -> DocEntry:
        if owner not in originals:
            originals[owner] = {
                e.doc_id: e for e in relations_mod.valid_entries(entries_by_ws.get(owner, [])) if e.doc_id is not None
            }
        return originals[owner].get(doc_entry.doc_id, doc_entry)

    def _document_diagnostics(owner: str, doc_entry: DocEntry) -> list[dict]:
        key = (owner, doc_entry.doc_id)
        if key in by_doc:
            return by_doc[key]
        entry = _original(owner, doc_entry)
        if multi_active:
            if not area_roots:
                area_roots.update({wid: os.path.abspath(root) for wid, root in ws_root_by_id.items()})
            found = multirelate.path_diagnostics(
                [entry], owner, ws_root_by_id[owner], area_roots, resolver=_resolver(owner)
            )
            found += multirelate.coverage_diagnostics(
                [entry], owner, local_id_indices, local_stmt_indices, known_ws_ids, root_ws_id=root_ws_id
            )
        else:
            found = relations_mod.check_paths(
                [entry], ws_root_by_id[owner], owner, source_ids={entry.doc_id}, resolver=_resolver(owner)
            )
            found += relations_mod.check_coverage(
                entries_by_ws[owner], owner, source_ids={entry.doc_id}, id_index=id_index, statement_index=statement_index
            )
        # 検証対象が使うのは`tests[]`のエントリだけで、`implements`は検査しない（`check`の責務）。`approved`でない文書の
        # `warning`は、状態の診断（`CTX-STATE-001`）が先に検証対象を止めるため、ここへは来ない。
        by_doc[key] = [d.to_dict() for d in found if d.severity == "error" and str(d.source.get("key", "")).startswith("tests[")]
        return by_doc[key]

    def check(owner: str, doc_entry: DocEntry, index: int) -> list[dict]:
        prefix = f"tests[{index}]."
        return [d for d in _document_diagnostics(owner, doc_entry) if str(d["source"].get("key", "")).startswith(prefix)]

    return check


def _cycle_diagnostics_provider(entries_by_ws: dict[str, list[DocEntry]], root_ws_id: str):
    """複合ワークスペース全体の循環の診断を、作業ワークスペースごとに1度だけ計算し、ワークスペースID別に返す関数を返す。

    循環は横断するエッジも含めたグラフ全体で判定する（関係・トレースモデル §4）。向きに反するエッジ（複合ワークスペース仕様 §4.2）は
    `skip-edge`でグラフに含めず、どのエッジの向きを検査するかは作業ワークスペースで決まる（起点ワークスペースの文書のすべてのエッジと、
    他のワークスペースの文書の`requires`）。グラフは検証対象に依らないため、検証対象ごとに計算し直さず、作業ワークスペースごとに
    最初に必要になったときに1度だけ計算する（`--all-workspaces`の同じ作業ワークスペースの対象で共有する）。
    戻り値の関数は、``workspace_ids``のワークスペースが宣言した辺の循環の診断を、ワークスペースIDの順に返す。

    ``requires_only_docs``（``"ws::localId"``）は、`verify`の起点のTASKの`requires`で着き、コンテキストへ含めない作業ワークスペースの文書のうち、
    `requires`以外の強い関係を宣言するもの。これらの文書は`requires`だけの向きを検査し、ほかのエッジはグラフに含める（§4.2の2026-12-05の追記）。
    グラフはこの集合ごとにも1度だけ計算する（ほとんどの検証対象では空）。
    """

    by_key: dict[tuple[str, frozenset], dict[str, list]] = {}

    def for_workspaces(workspace_ids, active_ws_id: str, requires_only_docs: frozenset = frozenset()) -> list:
        key = (active_ws_id, requires_only_docs)
        by_ws = by_key.get(key)
        if by_ws is None:
            by_ws = {}
            for d in multirelate.global_cycle_diagnostics(
                entries_by_ws, root_ws_id=root_ws_id, direction_checked=multirelate.direction_checked_for(active_ws_id),
                requires_only_docs=requires_only_docs,
            ):
                by_ws.setdefault(d.source.get("workspaceId"), []).append(d)
            by_key[key] = by_ws
        return [d for ws in sorted(workspace_ids) for d in by_ws.get(ws, [])]

    return for_workspaces


def _relation_check_diagnostics(
    context_documents,
    workspace_id: str,
    catalog_entries: list[DocEntry],
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
    multi_active: bool,
    cycle_diagnostics_for=None,
    root_ws_id: str | None = None,
    requires_only_docs: frozenset = frozenset(),
):
    """``context_documents``の関係の診断（起点ワークスペース自身が所有する文書の関係と、閉包の文書が宣言する辺の循環）を返す。

    コンテキストへ含めない閉包の文書と他のメンバーの文書の`requires`の型制約は、展開（`targetexpand`）が返す。
    複合ワークスペースでは、閉包の文書（``context_documents``。閉包に入った他のメンバーの文書を含む）が宣言する辺の
    循環も返す（`cycle_diagnostics_for`は指定したワークスペースが宣言した辺の循環の診断を返す関数。閉包の外の循環は返さない。
    他のメンバーの文書の辺を含めるのは`check`の完全検査と同じ範囲にするため。関係・トレースモデル §6.3、確認事項C44）。
    """

    if multi_active:
        scoped_entries = [e for e in relations_mod.valid_entries(catalog_entries) if e.doc_id in context_documents]
        diags = []
        for e in scoped_entries:
            diags.extend(
                multirelate.field_diagnostics(
                    e, workspace_id, local_id_indices, local_stmt_indices, known_ws_ids, root_ws_id=root_ws_id
                )
            )
        if cycle_diagnostics_for is not None:
            scoped_paths = multirelate.closure_paths_by_workspace(
                workspace_id, scoped_entries, context_documents, local_id_indices
            )
            diags.extend(
                d
                for d in cycle_diagnostics_for(scoped_paths, workspace_id, requires_only_docs)
                if d.source.get("path") in scoped_paths.get(d.source.get("workspaceId"), set())
            )
        return diags
    return relations_mod.check_relations(catalog_entries, workspace_id, source_ids=set(context_documents))


def _compute_verify_digest(
    root_id: str,
    expansion: targetexpand.TargetExpansionResult,
    id_index: dict[str, DocEntry],
    statement_index: dict[str, dict],
    workspace_id: str,
    workspace_path: str,
    config_raw: dict,
    resolved_commands: dict,
    *,
    multi_active: bool = False,
    config_for=None,
    ws_path_by_id: dict[str, str] | None = None,
) -> str:
    context_documents = expansion.context_documents
    body_texts = {
        doc_id: digest_mod.normalize_body_text(id_index[doc_id].body or "") for doc_id in context_documents
    }

    def _owner(d: str) -> str:
        return context_mod._owner_of(d, workspace_id) if multi_active else workspace_id

    norm_frontmatters = {
        doc_id: context_mod._normalize_frontmatter(
            id_index[doc_id], owner_ws_id=(_owner(doc_id) if multi_active else None)
        )
        for doc_id in context_documents
    }

    ctx_cfg = config_raw.get("context") or {}
    verify_cfg = config_raw.get("verify") or {}

    if multi_active:
        assert config_for is not None and ws_path_by_id is not None
        reached = sorted({_owner(d) for d in context_documents} - {workspace_id})
        # `context --purpose verify`と同じ関数で作る（収録したテスト割当てが参照するコマンドとタイムアウトだけ）。
        commands_settings, verify_timeouts = context_mod.digest_command_materials(
            context_documents,
            id_index,
            _owner,
            lambda wid, name: (config_for(wid).get("_resolvedCommands") or {}).get(name),
            lambda wid: (config_for(wid).get("verify") or {}).get("timeoutSeconds", context_mod.DEFAULT_VERIFY_TIMEOUT),
        )
        settings_ws_ids = sorted(set(reached) | {workspace_id})
        settings_workspaces = []
        for wid in settings_ws_ids:
            cfg = config_for(wid)
            settings_workspaces.append(
                {
                    "id": wid,
                    "schemaVersion": str(cfg.get("schemaVersion", "1.0")),
                    "earsAi": str(cfg.get("earsAi", "1.0")),
                    "language": str(cfg.get("language", "en")),
                }
            )
        top_workspaces = [{"id": workspace_id, "path": workspace_path}] + [
            {"id": w, "path": ws_path_by_id.get(w, ".")} for w in reached
        ]
    else:
        # `context --purpose verify`と同じ関数で作る（収録したテスト割当てが参照するコマンドとタイムアウトだけ）。
        commands_settings, verify_timeouts = context_mod.digest_command_materials(
            context_documents,
            id_index,
            lambda d: workspace_id,
            lambda wid, name: resolved_commands.get(name),
            lambda wid: verify_cfg.get("timeoutSeconds", context_mod.DEFAULT_VERIFY_TIMEOUT),
        )
        settings_workspaces = [
            {
                "id": workspace_id,
                "schemaVersion": str(config_raw.get("schemaVersion", "1.0")),
                "earsAi": str(config_raw.get("earsAi", "1.0")),
                "language": str(config_raw.get("language", "en")),
            }
        ]
        top_workspaces = [{"id": workspace_id, "path": "."}]

    cross_edges: list[dict] = []
    if multi_active:
        seen_edges: set[tuple[str, str, str]] = set()
        for doc_id in context_documents:
            owner = _owner(doc_id)
            entry = id_index[doc_id]
            for sr in context_mod._strong_relations(entry, id_index, statement_index, owner_ws_id=owner):
                rel, target_ref = sr["relation"], sr["target"]
                q = multirelate.parse_qualified(target_ref)
                target_owner = q[0] if q is not None else owner
                if target_owner == owner:
                    continue
                source_qid = context_mod._canon(doc_id, workspace_id)
                key = (source_qid, rel, target_ref)
                if key in seen_edges:
                    continue
                seen_edges.add(key)
                cross_edges.append({"relation": rel, "source": source_qid, "target": target_ref})
        cross_edges.sort(key=lambda e: (e["source"], e["relation"], e["target"]))

    if multi_active:
        canon_to_internal = {context_mod._canon(d, workspace_id): d for d in context_documents}
        doc_order = sorted(canon_to_internal)
    else:
        doc_order = sorted(context_documents)
        canon_to_internal = {d: d for d in context_documents}

    digest_documents = []
    for cid in doc_order:
        d = canon_to_internal[cid]
        entry = id_index[d]
        owner = _owner(d)
        digest_documents.append(
            {
                "id": cid,
                "workspaceId": owner,
                "kind": context_mod._KIND_LABEL[entry.kind],
                "status": entry.status,
                "applicability": "applicable",
                "frontmatter": norm_frontmatters[d],
                "bodyText": body_texts[d],
                # 材料の規範文は`id`のコードポイント辞書順にする（コンテキストのハッシュ値の正規化仕様 §3。`context`と同じ）。
                "statements": sorted(
                    (context_mod._digest_statement(s, owner_ws_id=(owner if multi_active else None)) for s in entry.statements),
                    key=lambda stmt: stmt["id"],
                ),
                "strongRelations": context_mod._strong_relations(
                    entry, id_index, statement_index, owner_ws_id=(owner if multi_active else None)
                ),
            }
        )

    roots_out = [context_mod._canon(root_id, workspace_id)] if multi_active else [root_id]

    digest_materials = {
        "digestVersion": digest_mod.DIGEST_VERSION,
        "specSchemaVersion": str(config_raw.get("schemaVersion", "1.0")),
        "earsAiVersion": str(config_raw.get("earsAi", "1.0")),
        "resolverVersion": digest_mod.RESOLVER_VERSION,
        "purpose": "verify",
        "requestWorkspaceId": workspace_id,
        "roots": roots_out,
        "workspaces": top_workspaces,
        "documents": digest_documents,
        "crossWorkspaceEdges": cross_edges,
        "settings": {
            "workspaces": settings_workspaces,
            "context": {
                "maxDocuments": ctx_cfg.get("maxDocuments", context_mod.DEFAULT_MAX_DOCUMENTS),
                "maxBytes": ctx_cfg.get("maxBytes", context_mod.DEFAULT_MAX_BYTES),
            },
            "verifyTimeouts": verify_timeouts,
            "commands": commands_settings,
        },
    }
    return digest_mod.compute_digest(digest_materials)


def _direction_for(
    workspace_id: str,
    root_ws_id: str,
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
) -> multirelate.DirectionScope:
    """作業ワークスペースの、横断する参照の向き（複合ワークスペース仕様 §4.2、ADR-073）の検査。"""

    return multirelate.DirectionScope(workspace_id, root_ws_id, local_id_indices, local_stmt_indices, known_ws_ids)


def _expand_argv(
    argv_template: list[str],
    tests_workspace_rel: list[str],
    cwd_abs: str,
    workspace_root: str,
    *,
    disk_tests: dict[str, tuple[str, ...]] | None = None,
    cwd_depth: int = 0,
) -> list[str]:
    """``{tests}``を、実効`cwd`相対のテストのパスへ展開する。相対化は字句のパス（NFCのセグメント）で行う（ワークスペース・設定仕様 §6）。

    呼び出し側は、すべてのテストのパスが実効`cwd`の配下にあることを検査済みである。``cwd_abs``は字句の実効`cwd`（NFCで比べるので、
    宣言の綴りの違いは影響しない）。既定では、相対パスをテストのパスを宣言したとおりの綴りで返す（公開結果の`argv`の綴り）。
    ``disk_tests``（宣言したテストのパス→存在の検査で一致した、ワークスペースのルートからのファイルシステム上の綴りのセグメントの列）を渡すと、
    そのテストは実在の綴りの先頭``cwd_depth``個（実効`cwd`の分）を除いたセグメントを使う（プロセスへ渡す引数の綴り）。
    """

    if "{tests}" not in argv_template:
        return list(argv_template)
    rel_tests = []
    for t in tests_workspace_rel:
        if disk_tests is not None and t in disk_tests and len(disk_tests[t]) > cwd_depth:
            rel_tests.append("/".join(disk_tests[t][cwd_depth:]))
            continue
        rel = pathown.relative_to(os.path.join(workspace_root, t), cwd_abs)
        rel_tests.append(rel if rel is not None else t)
    index = argv_template.index("{tests}")
    return list(argv_template[:index]) + rel_tests + list(argv_template[index + 1 :])


def _process_single_target(
    key: str,
    root_id: str | None,
    raw: str,
    *,
    id_index: dict[str, DocEntry],
    statement_index: dict[str, dict],
    workspace_id: str,
    known_ws_ids: set[str],
    catalog_entries: list[DocEntry],
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    multi_active: bool,
    invalid_by_ws: dict[str, set[str]] | None,
    digest_fn,
    resolved_commands_for,
    test_check,
    config_for,
    cycle_diagnostics_for=None,
    duplicates: dupclosure.DuplicateTracker | None = None,
    direction: multirelate.DirectionScope | None = None,
    referenced_owners: set[str] | None = None,
) -> tuple[dict, list[tuple[str, str, str, str, str, int]]]:
    """1つの検証対象を解決する。``(entry_out, needed_pairs)``を返す。

    ``needed_pairs``は``(コマンドを所有するワークスペースのID, コマンド名, ワークスペースからの相対パスで示したテストのパス,
    複合ワークスペースの正規形式の`covers`のタグ, テストのパスを宣言した仕様文書のパス, その文書の`tests`の添字)``。
    呼び出し側がこれを``needs``（テスト割当ての計画）へ集約する。
    ``entry_out``はテスト割当ての実行前の中間の形で、``bindingRefs``に必要なテスト割当てを列挙し、
    ``_needed``（``(ws, name)``の集合）を一時的なフィールドとして持つ（呼び出し側がテスト割当ての停止（`blocked`）や
    実行結果を反映した後に取り除く）。

    ``config_for``は、ワークスペースのIDから設定を返す関数で、完全な閉包の上限（`context.maxDocuments`・`context.maxBytes`）を
    起点を所有するワークスペースの設定で判定するために使う（`bitz verify`仕様 §4の1.）。

    ``direction``は、複合ワークスペースの横断する参照の向き（複合ワークスペース仕様 §4.2）の検査の材料（:func:`_direction_for`）。
    閉包は向きに反するエッジ（`skip-edge`）を除いた索引で作り、関係の検査の診断に向きの診断を加える。単一ワークスペースでは``None``。

    ``duplicates``は、文書IDの重複を持つときだけ渡す。閉包を作るときに辿るIDの重複（`SPEC-ID-DUPLICATE-001`）を、当該の検証対象の
    診断として返す（起点のIDが重複して索引にない場合は`CTX-ROOT-MISSING-001`へ併記する。関係・トレースモデル §5.1、確認事項C96）。
    """

    entry_out: dict = {
        "target": key,
        "status": "passed",
        "contextDigest": None,
        "statements": [],
        "bindingRefs": [],
        "diagnostics": [],
    }
    needed_pairs: list[tuple[str, str, str, str, str, int]] = []

    def _canon_id(x: str) -> str:
        return context_mod._canon(x, workspace_id) if multi_active else x

    def _root_missing() -> tuple[dict, list[tuple[str, str, str, str, str, int]]]:
        diags = [_invocation_diag("CTX-ROOT-MISSING-001", "error", "failed", messages.root_missing_explicit(raw), raw)]
        origin = duplicates.origin_group(raw) if duplicates is not None else None
        if origin is not None:
            diags = sort_diagnostics(diags + duplicates.diagnostics([origin]))
        entry_out["diagnostics"] = diags
        entry_out["status"] = "failed"
        return entry_out, needed_pairs

    if root_id is None:
        return _root_missing()

    closure_index = direction.closure_index(id_index) if direction is not None else id_index
    expansion = targetexpand.target_expansion(
        root_id, "verify", id_index, statement_index, active_ws_id=workspace_id if multi_active else None,
        direction=direction,
    )
    if expansion is None:
        return _root_missing()
    if referenced_owners is not None and multi_active:
        referenced_owners.update(context_mod._owner_of(doc_id, workspace_id) for doc_id in expansion.context_documents)

    duplicate_diags = (
        duplicates.diagnostics(duplicates.traversed_by_roots([root_id], "verify")) if duplicates is not None else []
    )

    # 強い関係（型制約）は展開が返した範囲（``relation_scope``）で、状態の診断の有無によらず検査し、独立した元の原因として
    # 両方を返す（診断レジストリ、関係・トレースモデル §4・§6.3）。
    relation_scope = expansion.relation_scope or expansion.context_documents

    relation_diags = [
        d.to_dict()
        for d in _relation_check_diagnostics(
            relation_scope, workspace_id, catalog_entries, local_id_indices, local_stmt_indices, known_ws_ids, multi_active,
            cycle_diagnostics_for, root_ws_id=direction.root_ws_id if direction is not None else None,
            requires_only_docs=multirelate.requires_only_cycle_docs(expansion.check_only, workspace_id, id_index)
            if multi_active else frozenset(),
        )
    ]
    # 閉包を作るときに辿るIDの重複も、関係の診断と同じく閉包を失敗にする（関係・トレースモデル §5.1）。
    relation_error_diags = [d for d in relation_diags if d["severity"] == "error"] + duplicate_diags
    # `related`の参照切れ（`SPEC-RELATION-ADVISORY-MISSING-001`、継続単位`skip-edge`）は、検証対象を失敗させず、
    # 展開した後のどの結果にも検証対象の`diagnostics`として加える（関係・トレースモデル §3、診断レジストリ。確認事項C78）。
    relation_warning_diags = [d for d in relation_diags if d["severity"] == "warning"]

    def _finish(diags: list[dict], status: str | None = None) -> None:
        merged = list(diags) + relation_warning_diags
        if merged:
            entry_out["diagnostics"] = sort_diagnostics(merged)
        entry_out["status"] = worst_status(([status] if status else []) + [d["resultStatus"] for d in merged])

    if expansion.errors:
        diags = list(relation_error_diags)
        for err in expansion.errors:
            if err.get("doc_id") is None:
                diags.append(
                    _invocation_diag(err["code"], err["severity"], err["resultStatus"], err["summary"], err.get("root_arg", raw))
                )
            else:
                doc_id = err["doc_id"]
                owner = context_mod._owner_of(doc_id, workspace_id) if multi_active else workspace_id
                doc_path = id_index[doc_id].path
                diag = _file_diag(err["code"], err["severity"], err["resultStatus"], err["summary"], owner, doc_path, key=err.get("key"))
                if err.get("evidence") is not None:
                    diag["evidence"] = err["evidence"]
                if err.get("suggestedAction") is not None:
                    diag["suggestedAction"] = err["suggestedAction"]
                diags.append(diag)
        _finish(diags)
        return entry_out, needed_pairs

    context_documents = expansion.context_documents

    if multi_active and invalid_by_ws:
        # 向きに反するエッジ（`skip-edge`）は辿らないので、その参照先の無効な文書への依存としない（複合ワークスペース仕様 §4.2）。
        dep_evidence = _dependency_scan(context_documents, closure_index, invalid_by_ws)
        if dep_evidence is not None:
            root_entry = id_index[root_id]
            diag = _file_diag(
                "SPEC-MULTI-DEPENDENCY-001", "error", "blocked", messages.MULTI_DEPENDENCY_CONTEXT, workspace_id, root_entry.path
            )
            diag["evidence"] = {"stage": "context", **dep_evidence}
            _finish([diag] + duplicate_diags, "blocked")
            return entry_out, needed_pairs

    if relation_error_diags:
        _finish(relation_error_diags)
        return entry_out, needed_pairs

    # 完全な閉包の上限（`bitz verify`仕様 §4の1.。`context` §8と同じ規則）。関係の診断の後、カバレッジの前に判定する。
    # 上限で止まる結果は、`related`の参照切れの警告を加えず（§9。`context` §10と同じ）、`contextDigest: null`、`bindingRefs: []`で、
    # テストを起動しない。
    root_owner = context_mod._owner_of(expansion.root_documents[0], workspace_id) if multi_active else workspace_id
    limit_summary = context_mod.closure_limit_summary(expansion, id_index, config_for(root_owner))
    if limit_summary is not None:
        limit_diag = _file_diag(
            "CTX-LIMIT-001", "error", "blocked", limit_summary, root_owner, id_index[expansion.root_documents[0]].path
        )
        entry_out["diagnostics"] = [limit_diag]
        entry_out["status"] = "blocked"
        return entry_out, needed_pairs

    target_statements = expansion.target_statements
    covering_tests = _make_covering_tests(context_documents, id_index, workspace_id, multi_active)

    must_untested = []
    should_untested = []
    for stmt_id in target_statements:
        modality = statement_index[stmt_id]["modality"]
        if covering_tests(stmt_id):
            continue
        if modality == "MUST":
            must_untested.append(stmt_id)
        elif modality == "SHOULD":
            should_untested.append(stmt_id)

    coverage_diags = []
    for stmt_id in must_untested:
        doc_id = statement_index[stmt_id]["documentId"]
        owner = context_mod._owner_of(doc_id, workspace_id) if multi_active else workspace_id
        coverage_diags.append(
            _file_diag("CTX-COVERAGE-TEST-001", "error", "blocked", messages.verify_coverage_untested("MUST", _canon_id(stmt_id)), owner, id_index[doc_id].path)
        )
    for stmt_id in should_untested:
        doc_id = statement_index[stmt_id]["documentId"]
        owner = context_mod._owner_of(doc_id, workspace_id) if multi_active else workspace_id
        coverage_diags.append(
            _file_diag("CTX-COVERAGE-TEST-001", "warning", "passed_with_warnings", messages.verify_coverage_untested("SHOULD", _canon_id(stmt_id)), owner, id_index[doc_id].path)
        )

    context_digest = digest_fn(expansion)
    entry_out["contextDigest"] = context_digest
    # 検証証跡の規範文は、出力するIDで重複なし辞書順にする（verify §8）。コンテキストの規範文の並び（文書順、行番号）とは別。
    entry_out["statements"] = sorted({_canon_id(s) for s in target_statements})

    if must_untested:
        _finish(coverage_diags, "blocked")
        return entry_out, needed_pairs

    # --- テスト割当て候補の決定（関係・トレースモデル §6.4「規範文のないTECHを起点にした場合は`targetStatements`を空とし、文書単位のテスト割当てを保持する」） ---
    # ``root_id``は規範文ID（例: "REQ-001:AC-01"）の場合があり、その場合``id_index``にはキーがないので、``root_id in id_index``で判定する。
    # 文書単位のテスト割当ての対象: 規範文のないTECHを起点にした場合はそのTECH、TASKを起点にした場合は`addresses`する規範文のないTECH
    # （ADR-026の`Decision`の7番目の項目、関係・トレースモデル §6.4の規則3、`verify` §3）。そのTECHの`tests[]`をすべて対象にし、
    # 規範文は増やさない（ユーザー決定: TECHを起点にした場合と同じ）。
    doc_unit_ids: list[str] = []
    if not target_statements and root_id in id_index:
        candidate = id_index[root_id]
        if candidate.kind == "TECH" and not candidate.statements:
            doc_unit_ids.append(root_id)
    if root_id in id_index and id_index[root_id].kind == "TASK":
        for ref in targetexpand._addresses_targets(id_index[root_id], id_index, statement_index):
            if ref in statement_index or ref not in id_index:
                continue
            addressed = id_index[ref]
            if addressed.kind == "TECH" and not addressed.statements and ref not in doc_unit_ids:
                doc_unit_ids.append(ref)

    # この検証対象が使うテスト対応: 文書単位のテスト対応（規範文のないTECHの`tests[]`すべて）と、対象規範文を`covers`するテスト対応。
    # 使わないテスト対応（対象規範文を`covers`しないもの）は検査しない（`bitz verify`仕様 §4の4.、`check`の責務）。
    used_tests: list[tuple[DocEntry, int, dict, str]] = []
    for doc_unit_id in doc_unit_ids:
        doc_entry = id_index[doc_unit_id]
        owner = context_mod._owner_of(doc_unit_id, workspace_id) if multi_active else workspace_id
        for idx, t in enumerate(doc_entry.frontmatter.get("tests") or []):
            used_tests.append((doc_entry, idx, t, owner))
    for cover_id in target_statements:
        used_tests.extend(covering_tests(cover_id))

    # 継続単位`skip-target`（`VERIFY-TEST-PATH-INVALID`・`VERIFY-TEST-COVERAGE-INVALID`、複合ワークスペースの所有領域の外は
    # `MULTI-OWNERSHIP`）: 使うテスト対応のテストのパスまたは`covers`が`check`と同じ規則に違反するとき、`check`と同じ診断を
    # 検証対象の`diagnostics`へ返し、検証対象を`failed`にする。同じエントリを複数の規範文が使っても1度だけ検査する。
    test_violation_diags: list[dict] = []
    invalid_tests: set[tuple[str, str, int]] = set()
    checked_tests: set[tuple[str, str, int]] = set()
    for doc_entry, idx, _t, owner in used_tests:
        test_key = (owner, doc_entry.path, idx)
        if test_key in checked_tests:
            continue
        checked_tests.add(test_key)
        found = test_check(owner, doc_entry, idx)
        if found:
            invalid_tests.add(test_key)
            test_violation_diags.extend(found)

    # 継続単位`skip-target`（`VERIFY-BINDING-MISSING`）: テストまたはコマンドの定義そのものが不足し、テスト割当てを
    # 構成できない条件。独立した原因（テストのエントリ単位）はそれぞれ診断を返す（同一のエントリを
    # 複数の規範文が指しても、同じ元の原因（同じ所有ワークスペースの`path`／`key`）へは1件に畳む）。
    # テスト対応の検査（上）に違反したエントリはテスト割当てを構成しない（その診断を返すので、ここでは数えない）。
    binding_missing_diags: list[dict] = []
    seen_missing_keys: set[tuple[str, str, str]] = set()

    def _add_binding_missing(owner: str, path: str, idx: int, name: str | None) -> None:
        seen_key = (owner, path, f"tests[{idx}].command")
        if seen_key in seen_missing_keys:
            return
        seen_missing_keys.add(seen_key)
        label = name if name else "(未指定)"
        binding_missing_diags.append(
            _file_diag(
                "SPEC-VERIFY-BLOCKED-001", "error", "blocked", messages.verify_command_undefined(label),
                owner, path, key=f"tests[{idx}].command",
            )
        )

    for doc_unit_id in doc_unit_ids:
        doc_entry = id_index[doc_unit_id]
        owner = context_mod._owner_of(doc_unit_id, workspace_id) if multi_active else workspace_id
        for idx, t in enumerate(doc_entry.frontmatter.get("tests") or []):
            if (owner, doc_entry.path, idx) in invalid_tests:
                continue
            name = t.get("command") or doc_entry.frontmatter.get("verify")
            cmds = resolved_commands_for(owner)
            if not name or name not in cmds:
                _add_binding_missing(owner, doc_entry.path, idx, name)
                continue
            for c in (t.get("covers") or []):
                needed_pairs.append((owner, name, t["path"], _canon_id(c), doc_entry.path, idx))
    if target_statements:
        cover_ids = list(target_statements)
        for cover_id in cover_ids:
            for doc_entry, idx, t, owner in covering_tests(cover_id):
                if (owner, doc_entry.path, idx) in invalid_tests:
                    continue
                name = t.get("command") or doc_entry.frontmatter.get("verify")
                cmds = resolved_commands_for(owner)
                if not name or name not in cmds:
                    _add_binding_missing(owner, doc_entry.path, idx, name)
                    continue
                needed_pairs.append((owner, name, t["path"], _canon_id(cover_id), doc_entry.path, idx))

    if test_violation_diags:
        # `failed`は`blocked`より重いので、同じ検証対象にテスト割当ての欠落があっても検証対象は`failed`になる。
        # 検証対象はテストを起動せず（`needed_pairs`を返さない）、`bindingRefs`は空である。
        _finish(test_violation_diags + binding_missing_diags, "failed")
        entry_out["bindingRefs"] = []
        entry_out["contextDigest"] = context_digest
        return entry_out, []

    if binding_missing_diags:
        _finish(binding_missing_diags, "blocked")
        entry_out["bindingRefs"] = []
        entry_out["contextDigest"] = context_digest
        return entry_out, []

    entry_out["bindingRefs"] = sorted({f"{ws}::{name}" for ws, name, *_rest in needed_pairs})
    entry_out["_needed"] = sorted({(ws, name) for ws, name, *_rest in needed_pairs})
    if should_untested or relation_warning_diags:
        _finish(coverage_diags if should_untested else [], "passed_with_warnings" if should_untested else None)
    return entry_out, needed_pairs


def _cwd_ownership_diag(
    ws_id: str, name: str, cwd_rel: str, cwd_lexical: str, ws_root_by_id: dict[str, str]
) -> dict | None:
    """複合ワークスペースで、存在する実効`cwd`の字句のパスが所有領域の外なら、起動を遮断する診断を返す（複合ワークスペース仕様 §5・§5.1）。

    所有領域は、テスト割当てを所有するワークスペースのルートの配下（境界を含む）とし、NFCにした字句のパスのセグメント境界の包含で判定する
    （:func:`bitz.pathown.owns`）。複合ワークスペースのルートワークスペースは、メンバーのルートの配下を所有しない。
    字句の検査は設定の検査（config._cwd_lexically_valid）が済ませ、存在は呼び出し側が存在の検査（安全な入出力・互換性 §6）で確かめている。
    単一ワークスペースでは、字句の検査を通った`cwd`は常にワークスペースのルートの配下にあるので、本関数を呼ばない（所有の違反は生じない）。
    """

    if pathown.owns(cwd_lexical, ws_root_by_id[ws_id], ws_root_by_id.values()):
        return None
    return _file_diag(
        "SPEC-MULTI-OWNERSHIP-001", "error", "failed", messages.multi_ownership_resolved(cwd_rel, ws_id),
        ws_id, config_mod.CONFIG_PATH, key=f"verify.commands.{name}.cwd",
    )


def _binding_order(ws_root_by_id: dict[str, str]):
    """テスト割当ての``(workspace_id, コマンド名)``の並びのキーを返す。ワークスペースの処理順（``ws_root_by_id``の挿入順。
    複合ワークスペースではルートを先頭、その後をワークスペースIDの辞書順）、コマンド名の辞書順とする（verify.md §4・§10）。
    """

    position = {ws_id: index for index, ws_id in enumerate(ws_root_by_id)}
    return lambda key: (position[key[0]], key[1])


@dataclass
class _Auxiliary:
    """通常の解決・起動前検査を共有し、その結果に対してだけ選択を適用する（ADR-101）。"""

    dry_run: bool
    names: set[str]
    owners: set[str] = field(default_factory=set)
    bindings: list[dict] = field(default_factory=list)

    def selected(self, name: str) -> bool:
        return not self.names or name in self.names

    def selection_diagnostics(self, resolved_commands_for) -> list[dict]:
        assigned = {b["id"].split("::", 1)[1] for b in self.bindings}
        missing = self.names - assigned
        if not missing:
            return []
        defined = {name for wid in sorted(self.owners) for name in resolved_commands_for(wid)}
        diagnostics = []
        for name in sorted(missing):
            if name in defined:
                code = "SPEC-VERIFY-UNASSIGNED-001"
                summary = f"コマンド {name} は定義されていますが、検証対象に割り当てられていません"
            else:
                code = "SPEC-VERIFY-UNKNOWN-001"
                summary = f"コマンド {name} は対象範囲に定義されていません"
            diagnostics.append(_invocation_diag(code, "error", "blocked", summary, "--command"))
        return diagnostics

    def result(self, resolved: dict, exit_code: int) -> tuple[dict, int]:
        # 単独・全体・全体事前検査での停止を同じ形式へ投影する。対象の通過状態は外へ出さない。
        diagnostics = list(resolved["diagnostics"])
        targets = []
        commands = []
        for owner in resolved.get("workspaces", [resolved]):
            if owner is not resolved:
                diagnostics.extend(owner["diagnostics"])
            commands.extend(owner["commands"])
            for target in owner["targetResults"]:
                diagnostics.extend(target["diagnostics"])
                targets.append({"target": target["target"], "bindingRefs": target["bindingRefs"]})
        executed = {c["bindingId"]: c["status"] for c in commands if c["termination"] != "spawn_error"}
        for binding in self.bindings:
            binding["execution"] = executed.get(binding["id"], "not_started")
        status = resolved["status"] if exit_code else ("planned" if self.dry_run else "selected_passed")
        return {
            "schemaVersion": "1.1",
            "operation": "verify-plan" if self.dry_run else "verify-selected",
            "scope": resolved["scope"],
            "status": status,
            "requestedCommands": sorted(self.names),
            "targetResults": targets,
            "bindings": self.bindings,
            "commands": commands,
            "diagnostics": sort_diagnostics(diagnostics),
        }, exit_code or 5


def _plan_and_run_bindings(
    needs: dict[tuple[str, str], dict],
    *,
    ws_root_by_id: dict[str, str],
    resolved_commands_for,
    git: gitutil.GitInfo,
    env: dict[str, str],
    effective_timeout_for,
    multi_root_id: str | None = None,
    limits: limits_mod.Limits = limits_mod.ABSOLUTE,
    aux: _Auxiliary | None = None,
):
    """``needs``（``(workspace_id, コマンド名) -> {"tests": set, "covers": set, "decls": set}``。``decls``は
    ``(宣言した仕様文書のパス, その文書の`tests`の添字, テストのパス)``の集合）からテスト割当ての実行計画を
    作り、ワークスペースの処理順（``ws_root_by_id``の挿入順）、コマンド名の辞書順で逐次実行する。

    ``multi_root_id``は複合ワークスペースのルートワークスペースのIDで、単一ワークスペースでは``None``とする。
    実効`cwd`がディレクトリとして存在しないテスト割当てと、複合ワークスペースで存在する実効`cwd`の字句のパスが所有領域の外にあるテスト割当ては起動しない（_cwd_ownership_diag）。
    ``limits``は展開した後の引数列の上限を決める（単一ワークスペースは作業ワークスペースの設定、複合ワークスペースはルートの設定。安全な入出力・互換性 §4.1）。

    戻り値は``(commands_by_key, status_by_key, blocked, launched, top_diagnostics)``。``blocked``は起動前に遮断したテスト割当ての
    ``(workspace_id, コマンド名) -> 診断``、``launched``は起動した後に検出した診断（タイムアウト・シグナル・起動失敗）の
    ``(workspace_id, コマンド名) -> 診断``で、どちらの診断も``top_diagnostics``にも含む。単一ワークスペースと複合ワークスペースの単独の操作は
    ``top_diagnostics``をそのまま最上位へ置き、``--all-workspaces``は両方をテスト割当てを所有するワークスペースへ置く（`verify` §6）。
    """

    plan: dict[tuple[str, str], dict] = {}
    blocked: dict[tuple[str, str], dict] = {}
    launched: dict[tuple[str, str], dict] = {}
    top_diagnostics: list[dict] = []
    config_untracked_cache: dict[str, bool] = {}
    resolvers: dict[str, pathown.PathResolver] = {}

    def _resolver(ws_id: str) -> pathown.PathResolver:
        if ws_id not in resolvers:
            resolvers[ws_id] = pathown.PathResolver(ws_root_by_id[ws_id])
        return resolvers[ws_id]

    def _config_untracked(ws_id: str) -> bool:
        if ws_id not in config_untracked_cache:
            root = ws_root_by_id[ws_id]
            if git.available and git.executable:
                config_untracked_cache[ws_id] = not gitutil.is_config_tracked(git.executable, root, env, config_mod.CONFIG_PATH)
            else:
                config_untracked_cache[ws_id] = False
        return config_untracked_cache[ws_id]

    order = _binding_order(ws_root_by_id)
    for ws_id, name in sorted(needs, key=order):
        bucket = needs[(ws_id, name)]
        tests_sorted = sorted(bucket["tests"])
        covers_sorted = sorted(bucket["covers"])
        cmd_def = resolved_commands_for(ws_id).get(name)
        workspace_root = ws_root_by_id[ws_id]
        if cmd_def is None:
            continue

        cmd_cwd_rel = cmd_def.get("cwd", ".")
        # 字句の実効`cwd`（包含と所有の判定、`{tests}`の相対化に使う）。プロセスを起動する`cwd_abs`は、存在の検査で確かめた
        # ファイルシステム上の綴りのパス（NFDで名前を返すファイルシステムでも、宣言の綴りと開ける綴りがずれない）にする。
        cwd_lexical = os.path.normpath(os.path.join(workspace_root, cmd_cwd_rel))
        cwd_abs = cwd_lexical

        diag: dict | None = None
        expanded: list[str] = []
        spawn_argv: list[str] = []
        cwd_found = _resolver(ws_id).resolve(cmd_cwd_rel, pathown.DIRECTORY)
        if _config_untracked(ws_id):
            diag = _file_diag("SPEC-VERIFY-BLOCKED-001", "error", "blocked", messages.VERIFY_CONFIG_UNTRACKED, ws_id, config_mod.CONFIG_PATH)
        elif not cwd_found.exists:
            # 不在、別の綴り、途中または末端のシンボリックリンク、NFCの衝突は、どれも作業ディレクトリが利用できない（安全な入出力・互換性 §6.2）。
            diag = _file_diag(
                "SPEC-VERIFY-BLOCKED-001", "error", "blocked", messages.verify_cwd_unavailable(),
                ws_id, config_mod.CONFIG_PATH, key=f"verify.commands.{name}.cwd",
            )
        elif multi_root_id is not None and (
            ownership := _cwd_ownership_diag(ws_id, name, cmd_cwd_rel, cwd_lexical, ws_root_by_id)
        ) is not None:
            diag = ownership
        else:
            cwd_abs = os.path.join(workspace_root, *cwd_found.actual)
            # テストのパスと実効`cwd`の包含は、字句のパス（NFCのセグメント）で判定する（ワークスペース・設定仕様 §6）。
            outside = {
                t for t in tests_sorted
                if not pathown.within(os.path.join(workspace_root, t), cwd_lexical)
            }
            if outside:
                # 発生元は、配下にないテストのパスを宣言した仕様文書のうち、パスの辞書順で最初の文書とし、`key`はその文書の
                # `tests[i].path`（iは最も小さい添字）とする（verify.md §5.1）。
                doc_path, test_index, _test_path = min(d for d in bucket["decls"] if d[2] in outside)
                diag = _file_diag(
                    "SPEC-VERIFY-BLOCKED-001", "error", "blocked", messages.VERIFY_TEST_OUTSIDE_CWD,
                    ws_id, doc_path, key=f"tests[{test_index}].path",
                )
            else:
                argv_template = cmd_def["argv"]
                # 公開結果の`argv`と上限の判定は宣言の綴り（環境によらず同じ値）、プロセスへ渡す引数は、存在の検査で一致した
                # ファイルシステム上の綴りで組み立てる（NFDで名前を返すファイルシステムでも、渡したパスで開ける。ワークスペース・設定仕様 §6）。
                expanded = _expand_argv(argv_template, tests_sorted, cwd_lexical, workspace_root)
                disk_tests = {}
                for t in tests_sorted:
                    test_found = _resolver(ws_id).resolve(t, pathown.FILE)
                    if test_found.exists:
                        disk_tests[t] = test_found.actual
                spawn_argv = _expand_argv(
                    argv_template, tests_sorted, cwd_lexical, workspace_root, disk_tests=disk_tests, cwd_depth=len(cwd_found.actual)
                )
                total_bytes = sum(len(a.encode("utf-8")) for a in expanded)
                if len(expanded) > limits.expandedArgvCount:
                    diag = _file_diag(
                        "SPEC-VERIFY-BLOCKED-001", "error", "blocked",
                        messages.verify_argv_expanded_count_limit(limits.expandedArgvCount),
                        ws_id, config_mod.CONFIG_PATH, key=f"verify.commands.{name}.argv",
                    )
                elif any(len(a.encode("utf-8")) > limits.expandedArgvElementBytes for a in expanded):
                    diag = _file_diag(
                        "SPEC-VERIFY-BLOCKED-001", "error", "blocked",
                        messages.verify_argv_expanded_element_limit(
                            limits_mod.format_bytes(limits, "expandedArgvElementBytes", "32 KiB")
                        ),
                        ws_id, config_mod.CONFIG_PATH, key=f"verify.commands.{name}.argv",
                    )
                elif total_bytes > limits.expandedArgvBytes:
                    diag = _file_diag(
                        "SPEC-VERIFY-BLOCKED-001", "error", "blocked",
                        messages.verify_argv_expanded_limit(limits_mod.format_bytes(limits, "expandedArgvBytes", "1 MiB")),
                        ws_id, config_mod.CONFIG_PATH, key=f"verify.commands.{name}.argv",
                    )
                else:
                    resolved_exec = execfile.resolve_executable(argv_template[0], cwd_abs, env)
                    if resolved_exec is None:
                        summary = (
                            messages.VERIFY_EXECUTABLE_UNAVAILABLE
                            if "/" not in argv_template[0]
                            else messages.verify_executable_unavailable_path()
                        )
                        diag = _env_diag("SPEC-VERIFY-BLOCKED-001", "error", "blocked", summary, "command", f"{ws_id}::{name}")

        if aux is not None:
            # 遮断した割当ても表示し、定義済みの指定が「割当てなし」になるのを防ぐ。
            public_argv = expanded
            if not expanded:
                template = cmd_def["argv"]
                if "{tests}" in template and any(
                    not pathown.within(os.path.join(workspace_root, t), cwd_lexical) for t in tests_sorted
                ):
                    public_argv = None
                else:
                    public_argv = _expand_argv(template, tests_sorted, cwd_lexical, workspace_root)
            aux.bindings.append({
                "id": f"{ws_id}::{name}", "selected": aux.selected(name),
                "argv": public_argv, "cwd": cmd_cwd_rel, "timeoutSeconds": effective_timeout_for(ws_id),
            })

        if diag is not None:
            blocked[(ws_id, name)] = diag
            top_diagnostics.append(diag)
            continue

        plan[(ws_id, name)] = {
            "argv": expanded, "spawn_argv": spawn_argv, "cwd_rel": cmd_cwd_rel, "cwd_abs": cwd_abs, "tests": tests_sorted, "covers": covers_sorted,
        }

    commands_by_key: dict[tuple[str, str], dict] = {}
    status_by_key: dict[tuple[str, str], str] = {}
    if aux is not None:
        selection_diags = aux.selection_diagnostics(resolved_commands_for)
        top_diagnostics.extend(selection_diags)
        if aux.dry_run or selection_diags:
            return commands_by_key, status_by_key, blocked, launched, top_diagnostics
    for ws_id, name in sorted(plan, key=order):
        if aux is not None and not aux.selected(name):
            continue
        info = plan[(ws_id, name)]
        effective_timeout = effective_timeout_for(ws_id)
        child_env = dict(env)
        child_env["PWD"] = info["cwd_abs"]
        outcome_run = procrun.run(info["spawn_argv"], info["cwd_abs"], child_env, effective_timeout)
        termination = outcome_run["termination"]
        exit_code = outcome_run["exit_code"]
        if termination == "exit":
            status = "passed" if exit_code == 0 else "failed"
        else:
            status = "error"
            if termination == "spawn_error":
                summary = messages.VERIFY_SPAWN_ERROR
                code = "SPEC-VERIFY-COMMAND-001"
            elif termination == "signal":
                summary = messages.VERIFY_SIGNAL
                code = "SPEC-VERIFY-COMMAND-001"
            else:
                summary = messages.verify_timeout(effective_timeout)
                code = "SPEC-VERIFY-TIMEOUT-001"
            launched_diag = _env_diag(code, "error", "error", summary, "command", f"{ws_id}::{name}")
            launched[(ws_id, name)] = launched_diag
            top_diagnostics.append(launched_diag)
        status_by_key[(ws_id, name)] = status
        commands_by_key[(ws_id, name)] = {
            "bindingId": f"{ws_id}::{name}",
            "workspaceId": ws_id,
            "name": name,
            "status": status,
            "termination": termination,
            "cwd": info["cwd_rel"],
            "argv": info["argv"],
            "tests": info["tests"],
            "covers": info["covers"],
            "exitCode": exit_code,
            "timeoutSeconds": effective_timeout,
            "stdoutExcerpt": outcome_run["stdout_excerpt"],
            "stderrExcerpt": outcome_run["stderr_excerpt"],
            "stdoutTruncated": outcome_run["stdout_truncated"],
            "stderrTruncated": outcome_run["stderr_truncated"],
            "durationMs": outcome_run["duration_ms"],
        }

    return commands_by_key, status_by_key, blocked, launched, top_diagnostics


def _apply_binding_results(target_entries: list[dict], blocked_keys: dict[tuple[str, str], dict], status_by_key: dict[tuple[str, str], str]) -> None:
    for entry_out in target_entries:
        needed = entry_out.pop("_needed", None)
        if not needed:
            continue
        blocked_here = {k for k in needed if k in blocked_keys}
        if blocked_here:
            entry_out["status"] = worst_status([entry_out["status"], "blocked"])
            entry_out["bindingRefs"] = sorted(
                ref for ref in entry_out["bindingRefs"] if tuple(ref.split("::", 1)) not in blocked_here
            )
    for entry_out in target_entries:
        statuses = [entry_out["status"]]
        for ref in entry_out["bindingRefs"]:
            ws_id, name = ref.split("::", 1)
            if (ws_id, name) in status_by_key:
                statuses.append(status_by_key[(ws_id, name)])
        entry_out["status"] = worst_status(statuses)


def run(parsed: ParsedArgs, cwd: str, env: dict[str, str]) -> tuple[dict, int]:
    names = set(parsed.repeat.get("--command", []))
    dry_run = "--dry-run" in parsed.flags
    aux = _Auxiliary(dry_run, names) if dry_run or names else None
    run_scope = _run_all_workspaces if "--all-workspaces" in parsed.flags else _run_single
    outcome = run_scope(parsed, cwd, env, aux)
    return aux.result(*outcome) if aux is not None else outcome


def _run_single(parsed: ParsedArgs, cwd: str, env: dict[str, str], aux: _Auxiliary | None) -> tuple[dict, int]:
    started = time.monotonic_ns() // 1_000_000
    want_report = "--report" in parsed.flags
    cli_timeout = parsed.single.get("--timeout")
    scope = "selected" if parsed.positionals else "all"

    git = gitutil.detect_git(cwd, env)
    loc = locate_workspace(cwd, git, env)
    requested_workspace = parsed.single.get("--workspace")

    # --- ワークスペースの決定（複合ワークスペース仕様 §3）。`activews.select_active`が、修飾した検証対象の所有ワークスペース、
    # `--workspace`、最寄りの設定の順で作業ワークスペースを決める（複合ワークスペースを宣言していれば、修飾IDのない対象や引数なしも同じ）。 ---
    # `commandDefinitionCount`は全体事前検査では判定せず、実行計画を確定した後に`verifyBindingCount`と合わせて判定する
    # （`--all-workspaces`と同じ。複合ワークスペース仕様 §7・§10、ADR-066）。ほかの次元は今どおり全体事前検査で判定する。
    sel = activews.select_active(
        "verify", parsed.positionals, requested_workspace, cwd, git, env, loc, subject="対象",
        skip_limit_dimensions=frozenset({"commandDefinitionCount"}),
    )
    if sel.stop is not None:
        # 全体事前検査が非成功なら、作業ワークスペースの処理もテストコマンドの実行も始めない（複合ワークスペース仕様 §7）。
        stop_diagnostics = sort_diagnostics(sel.stop.diagnostics)
        stop_status = status_from_diagnostics(stop_diagnostics)
        stop_result: dict = {
            "schemaVersion": "1.0",
            "operation": "verify",
            "status": stop_status,
            "scope": scope,
            "workspace": {"id": sel.stop.workspace_id, "path": sel.stop.rel_path},
            "targetResults": [],
            "revision": activews.current_revision(git, cwd, env, sel.stop),
            "commands": [],
            "durationMs": max(0, time.monotonic_ns() // 1_000_000 - started),
            "diagnostics": stop_diagnostics,
        }
        if want_report:
            activews.save_stop_report(sel.stop, "verify", stop_result)
        return stop_result, EXIT_CODE_BY_STATUS[stop_result["status"]]
    multi_pre = sel.pre
    loc = sel.loc
    workspace_path = sel.rel_path

    outcome: config_mod.ConfigOutcome | None = None
    if loc.config_path is not None:
        outcome = config_mod.read_config(loc.config_path)

    activews.check_requested_workspace("verify", requested_workspace, outcome)

    # 単一ワークスペースの`revision`は、Git不在とコミットのないリポジトリだけ`null`とする（結果・診断・終了コード §2）。
    # 早期に返す結果（設定がない、設定の停止、対象が0件）も同じ規則に従うため、最初に求める。
    # リポジトリのルート、`HEAD`、作業ツリーの状態を読めなければ`null`（ADR-084の決定3）。
    revision = gitutil.operation_revision(git, cwd, env)

    def _empty(workspace_id, status: str, diagnostics: list[dict]) -> tuple[dict, int]:
        result = {
            "schemaVersion": "1.0",
            "operation": "verify",
            "status": status,
            "scope": scope,
            "workspace": {"id": workspace_id, "path": workspace_path},
            "targetResults": [],
            "revision": revision,
            "commands": [],
            "durationMs": max(0, time.monotonic_ns() // 1_000_000 - started),
            "diagnostics": sort_diagnostics(diagnostics),
        }
        if want_report:
            # `--report`は状態にかかわらず保存する（結果・診断・終了コード §8）。`check`と同じく、設定がなければ現在のディレクトリへ試みる。
            failure = reportio.write_report(loc.root if loc.root is not None else cwd, workspace_id, "verify", result)
            if failure is not None:
                result["diagnostics"] = sort_diagnostics(list(result["diagnostics"]) + [failure.to_dict()])
                result["status"] = worst_status([status, failure.resultStatus])
        return result, EXIT_CODE_BY_STATUS[result["status"]]

    if loc.config_path is None:
        return _empty(
            None,
            "blocked",
            [
                _env_diag(
                    "SPEC-WORKSPACE-MISSING-001", "error", "blocked", ".spec/bitz.yamlがありません", "workspace", "."
                )
            ],
        )

    assert outcome is not None
    workspace_id = outcome.workspace_id
    if outcome.stop:
        diags = [d.to_dict() for d in outcome.diagnostics] + [d.to_dict() for d in outcome.warnings]
        status = worst_status([d["resultStatus"] for d in diags]) if diags else "error"
        return _empty(workspace_id, status, diags)
    # 設定の警告（診断レジストリで全操作の`continue`）は、どの結果にも最上位の診断として加える。
    config_warning_diags = [w.to_dict() for w in outcome.warnings]

    config_raw = outcome.config
    assert loc.root is not None
    workspace_root = loc.root

    multi_active = multi_pre is not None and multi_pre.ok
    # 上限は、単一ワークスペースでは作業ワークスペースの設定、複合ワークスペースではルートの設定から決める（安全な入出力・互換性 §4.1）。
    limits = limits_mod.for_workspace(
        config_raw, multi_pre.root_config if multi_pre is not None else None, multi_active=multi_active
    )

    catalog = document_mod.build_catalog(workspace_root, workspace_id, limits=limits, qualify_summary_ids=multi_active)

    def _catalog_stop(diagnostics: list[config_mod.Diagnostic]) -> tuple[dict, int]:
        diags = [d.to_dict() for d in diagnostics] + config_warning_diags
        return _empty(workspace_id, worst_status([d["resultStatus"] for d in diags]), diags)

    if catalog.stopped:
        return _catalog_stop(catalog.diagnostics)

    # 検証対象が使うテスト対応の検査（`_make_test_checker`）が、修飾する前の元の文書を使うための、ワークスペースごとのカタログの文書。
    member_catalogs: dict[str, document_mod.CatalogResult] = {}
    if multi_active:
        assert multi_pre is not None
        try:
            indices = multirelate.build_multi_context(
                workspace_id, catalog.entries, multi_pre, keep_body=True, catalogs_out=member_catalogs
            )
        except multirelate.CatalogStopped as stop:
            return _catalog_stop(stop.diagnostics)
        id_index, statement_index, local_id_indices, local_stmt_indices, known_ws_ids = indices
        ws_root_by_id = {wid: root for wid, root, _rel in multiws.ordered_workspaces(multi_pre)}
        ws_path_by_id = {wid: relpath for wid, _root, relpath in multiws.ordered_workspaces(multi_pre)}
    else:
        id_index = relations_mod.build_id_index(catalog.entries)
        statement_index = relations_mod.build_statement_index(catalog.entries)
        local_id_indices = {workspace_id: id_index}
        local_stmt_indices = {workspace_id: statement_index}
        known_ws_ids = {workspace_id}
        ws_root_by_id = {workspace_id: workspace_root}
        ws_path_by_id = {workspace_id: "."}

    def _config_for(wid: str) -> dict:
        if wid == workspace_id:
            return config_raw
        cache = _config_for.__dict__.setdefault("_cache", {})
        if wid in cache:
            return cache[wid]
        cfg: dict = {}
        if multi_pre is not None:
            for w, root, _rel in multiws.ordered_workspaces(multi_pre):
                if w == wid:
                    cfg_outcome = config_mod.read_config(os.path.join(root, ".spec", "bitz.yaml"))
                    cfg = cfg_outcome.config or {}
                    break
        cache[wid] = cfg
        return cfg

    # 曖昧さは、`skip-document`の文書を含むすべての仕様ファイルのパスで数える（check §2。`verify`も同じ）。
    path_index = pathown.build_nfc_path_index(
        ((e.path, e.doc_id) for e in (catalog.entries if multi_active else id_index.values()) if e.doc_id is not None),
        all_paths=(e.path for e in catalog.entries),
    )

    verify_cfg = config_raw.get("verify") or {}
    default_timeout = verify_cfg.get("timeoutSeconds", 300)
    effective_timeout = default_timeout
    if cli_timeout is not None:
        effective_timeout = min(int(cli_timeout), default_timeout)

    resolved_commands = config_raw.get("_resolvedCommands") or {}

    def _resolved_commands_for(wid: str) -> dict:
        if not multi_active or wid == workspace_id:
            return resolved_commands
        return _config_for(wid).get("_resolvedCommands") or {}

    def _effective_timeout_for(wid: str) -> int:
        if not multi_active or wid == workspace_id:
            return effective_timeout
        cfg = _config_for(wid).get("verify") or {}
        ws_default = cfg.get("timeoutSeconds", 300)
        return min(int(cli_timeout), ws_default) if cli_timeout is not None else ws_default

    # --- 検証対象の解決（`bitz verify`仕様 §3） ------------------------------------------
    if parsed.positionals:
        pending: list[tuple[str, str | None, str]] = []
        seen_keys: set[str] = set()
        for raw in parsed.positionals:
            root_id = _resolve_target(
                raw, id_index, statement_index, path_index, active_ws_id=(workspace_id if multi_active else None)
            )
            key = context_mod._canon(root_id if root_id is not None else raw, workspace_id) if multi_active and (
                root_id is not None or _is_id_target(raw)
            ) else (root_id if root_id is not None else raw)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            pending.append((key, root_id, raw))
        pending.sort(key=lambda item: item[0])
    else:
        if multi_active:
            # 統合索引は修飾の別名と他のワークスペースの文書を含むため、起点ワークスペースのローカル索引から列挙し、修飾IDで持つ。
            pending = [
                (context_mod._canon(doc_id, workspace_id), doc_id, doc_id)
                for doc_id in _default_roots(local_id_indices[workspace_id])
            ]
        else:
            pending = [(doc_id, doc_id, doc_id) for doc_id in _default_roots(id_index)]

    def _plan_limit_stop(binding_count: int) -> tuple[dict, int] | None:
        """複合ワークスペースの実行計画の上限（`verifyBindingCount`、`commandDefinitionCount`）を超過していれば停止結果を返す。"""

        if not multi_active:
            return None
        assert multi_pre is not None
        configs = {multi_pre.root_id: multi_pre.root_config or {}}
        configs.update({m.id: m.config for m in multi_pre.members})
        limit_diag = _plan_limit_diagnostic(
            binding_count, configs, multiws.ordered_workspaces(multi_pre), multi_pre.root_id, limits
        )
        if limit_diag is None:
            return None
        return _empty(workspace_id, "blocked", [limit_diag])

    if not pending:
        # 実行計画が空でも`commandDefinitionCount`は判定する（`--all-workspaces`が対象0件でも上限を先に判定するのと同じ）。
        limit_stop = _plan_limit_stop(0)
        if limit_stop is not None:
            return limit_stop
        diag = _invocation_diag("SPEC-VERIFY-BLOCKED-002", "error", "blocked", messages.VERIFY_TARGETS_EMPTY)
        return _empty(workspace_id, "blocked", [diag] + config_warning_diags)

    top_diagnostics: list[dict] = list(config_warning_diags)
    target_entries: list[dict] = []
    needs: dict[tuple[str, str], dict] = {}
    cycle_diagnostics_for = (
        _cycle_diagnostics_provider({wid: list(idx.values()) for wid, idx in local_id_indices.items()}, multi_pre.root_id)
        if multi_active and multi_pre is not None
        else None
    )
    direction = (
        _direction_for(workspace_id, multi_pre.root_id, local_id_indices, local_stmt_indices, known_ws_ids)
        if multi_active and multi_pre is not None
        else None
    )
    entries_by_ws_single = {workspace_id: catalog.entries, **{wid: cat.entries for wid, cat in member_catalogs.items()}}
    # 閉包を作るときに辿る文書IDの重複を、当該の検証対象へ返す（関係・トレースモデル §5.1、確認事項C96）。重複がなければ`None`。
    duplicates = dupclosure.tracker_for(entries_by_ws_single, workspace_id, multi_active, direction=direction)
    test_check = _make_test_checker(
        multi_active=multi_active, ws_root_by_id=ws_root_by_id,
        entries_by_ws=entries_by_ws_single,
        id_index=id_index, statement_index=statement_index,
        local_id_indices=local_id_indices, local_stmt_indices=local_stmt_indices, known_ws_ids=known_ws_ids,
        root_ws_id=multi_pre.root_id if multi_active and multi_pre is not None else None,
    )

    for key, root_id, raw in pending:
        def digest_fn(exp, _root_id=root_id):
            return _compute_verify_digest(
                _root_id, exp, id_index, statement_index, workspace_id, workspace_path, config_raw, resolved_commands,
                multi_active=multi_active, config_for=(_config_for if multi_active else None),
                ws_path_by_id=(ws_path_by_id if multi_active else None),
            )

        entry_out, needed_pairs = _process_single_target(
            key, root_id, raw,
            id_index=id_index, statement_index=statement_index, workspace_id=workspace_id,
            known_ws_ids=known_ws_ids, catalog_entries=catalog.entries,
            local_id_indices=local_id_indices, local_stmt_indices=local_stmt_indices,
            multi_active=multi_active, invalid_by_ws=None,
            digest_fn=digest_fn, resolved_commands_for=_resolved_commands_for, test_check=test_check,
            config_for=_config_for,
            cycle_diagnostics_for=cycle_diagnostics_for,
            duplicates=duplicates,
            direction=direction,
            referenced_owners=aux.owners if aux is not None else None,
        )
        target_entries.append(entry_out)
        for ws_id, name, path, cover, doc_path, test_index in needed_pairs:
            bucket = needs.setdefault((ws_id, name), {"tests": set(), "covers": set(), "decls": set()})
            bucket["tests"].add(path)
            bucket["covers"].add(cover)
            bucket["decls"].add((doc_path, test_index, path))

    # 対象展開とテスト割当ての重複排除が終わった実行計画を確定した後、コマンドを1件も起動する前に上限を判定する。
    limit_stop = _plan_limit_stop(len(needs))
    if limit_stop is not None:
        return limit_stop

    if aux is not None:
        aux.owners.add(workspace_id)
    commands_by_key, status_by_key, blocked_keys, _launched_keys, binding_top_diags = _plan_and_run_bindings(
        needs, ws_root_by_id=ws_root_by_id, resolved_commands_for=_resolved_commands_for,
        git=git, env=env, effective_timeout_for=_effective_timeout_for,
        multi_root_id=multi_pre.root_id if multi_active and multi_pre is not None else None,
        limits=limits, aux=aux,
    )
    top_diagnostics.extend(binding_top_diags)
    _apply_binding_results(target_entries, blocked_keys, status_by_key)

    commands_out = [commands_by_key[k] for k in sorted(commands_by_key, key=_binding_order(ws_root_by_id))]

    diagnostics = sort_diagnostics(top_diagnostics)
    all_statuses = [d["resultStatus"] for d in diagnostics] + [t["status"] for t in target_entries]
    status = worst_status(all_statuses)

    result = {
        "schemaVersion": "1.0",
        "operation": "verify",
        "status": status,
        "scope": scope,
        "workspace": {"id": workspace_id, "path": workspace_path},
        "targetResults": target_entries,
        "revision": revision,
        "commands": commands_out,
        "durationMs": max(0, time.monotonic_ns() // 1_000_000 - started),
        "diagnostics": diagnostics,
    }

    if want_report:
        failure = reportio.write_report(workspace_root, workspace_id, "verify", result)
        if failure is not None:
            new_diags = list(result["diagnostics"])
            new_diags.append(failure.to_dict())
            result["diagnostics"] = sort_diagnostics(new_diags)
            status = worst_status([d["resultStatus"] for d in result["diagnostics"]] + [t["status"] for t in target_entries])
            result["status"] = status

    return result, EXIT_CODE_BY_STATUS[status]


def _run_all_workspaces(parsed: ParsedArgs, cwd: str, env: dict[str, str], aux: _Auxiliary | None) -> tuple[dict, int]:
    """`verify --all-workspaces`（複合ワークスペース仕様 §8、`bitz verify`仕様 §10）。"""

    started = time.monotonic_ns() // 1_000_000
    git = gitutil.detect_git(cwd, env)

    # リポジトリのルート、`HEAD`、作業ツリーの状態を読めなければ`null`（ADR-084の決定3）。
    revision: dict | None = gitutil.operation_revision(git, cwd, env)

    # `commandDefinitionCount`は全体事前検査から除外し、`verifyBindingCount`を優先する判定を
    # `_run_all_workspaces_members`自身のテスト割当ての計画の集計に委ねる（複合ワークスペース仕様 §10）。
    pre = multiws.precheck(
        cwd, git, env, skip_limit_dimensions=frozenset({"commandDefinitionCount"}), require_declaration=True,
    )
    if pre.discovery_failed:
        raise CliArgError("verify", "複合ワークスペースのルートワークスペースの設定を発見できません")

    stop_diags = pre.diagnostics
    if pre.ok:
        try:
            return _run_all_workspaces_members(parsed, cwd, env, git, pre, revision, started, aux)
        except multirelate.CatalogStopped as stop:
            stop_diags = stop.diagnostics

    diagnostics = sort_diagnostics([d.to_dict() for d in stop_diags])
    status = status_from_diagnostics(diagnostics)
    result: dict = {
        "schemaVersion": "1.0",
        "operation": "verify",
        "status": status,
        "scope": "all-workspaces",
        "multiWorkspace": {"id": pre.root_id, "path": "."},
        "workspaces": [],
        "revision": revision,
        "durationMs": max(0, time.monotonic_ns() // 1_000_000 - started),
        "diagnostics": diagnostics,
    }
    if "--report" in parsed.flags:
        activews.save_all_workspaces_report(pre, "verify", result)
    return result, EXIT_CODE_BY_STATUS[result["status"]]


def _run_all_workspaces_members(
    parsed: ParsedArgs,
    cwd: str,
    env: dict[str, str],
    git: gitutil.GitInfo,
    pre: multiws.PrecheckResult,
    revision: dict | None,
    started: int,
    aux: _Auxiliary | None,
) -> tuple[dict, int]:
    want_report = "--report" in parsed.flags
    cli_timeout = parsed.single.get("--timeout")
    cli_cap = int(cli_timeout) if cli_timeout is not None else None

    workspaces = multiws.ordered_workspaces(pre)
    ws_root_by_id = {wid: root for wid, root, _rel in workspaces}
    ws_path_by_id = {wid: relpath for wid, _root, relpath in workspaces}

    config_by_ws: dict[str, dict] = {}
    for wid, root, _rel in workspaces:
        if wid == pre.root_id:
            root_outcome = config_mod.read_config(os.path.join(root, ".spec", "bitz.yaml"))
            config_by_ws[wid] = root_outcome.config or {}
        else:
            member = next(m for m in pre.members if m.id == wid)
            config_by_ws[wid] = member.config

    def _resolved_commands_for(wid: str) -> dict:
        return config_by_ws[wid].get("_resolvedCommands") or {}

    def _effective_timeout_for(wid: str) -> int:
        cfg = config_by_ws[wid].get("verify") or {}
        ws_default = cfg.get("timeoutSeconds", 300)
        return min(cli_cap, ws_default) if cli_cap is not None else ws_default

    # 複合ワークスペースでは、ルートワークスペースの設定の`limits`をすべてのワークスペースへ使う（安全な入出力・互換性 §4.1）。
    limits = limits_mod.from_config(config_by_ws[pre.root_id])

    per_ws_catalog: dict[str, document_mod.CatalogResult] = {}
    for wid, root, _rel in workspaces:
        per_ws_catalog[wid] = multirelate.member_catalog(root, wid, limits)

    entries_by_ws = {wid: cat.entries for wid, cat in per_ws_catalog.items()}
    invalid_by_ws = {
        wid: {e.doc_id for e in cat.entries if e.hard is not None and e.doc_id is not None}
        for wid, cat in per_ws_catalog.items()
    }

    top_diagnostics: list[dict] = []
    per_ws_target_entries: dict[str, list[dict]] = {wid: [] for wid, _, _ in workspaces}
    per_ws_extra_diags: dict[str, list[dict]] = {
        wid: [d.to_dict() for d in multiws.config_warnings(root)] for wid, root, _ in workspaces
    }
    needs: dict[tuple[str, str], dict] = {}
    any_targets = False
    cycle_diagnostics_for = _cycle_diagnostics_provider(entries_by_ws, pre.root_id)
    test_check_originals: dict[str, dict[str, DocEntry]] = {}
    test_check_area_roots: dict[str, str] = {}
    test_check_resolvers: dict[str, pathown.PathResolver] = {}

    for wid, root, _rel in workspaces:
        id_index, statement_index, local_id_indices, local_stmt_indices, known_ws_ids = multirelate.merge_indices(
            wid, entries_by_ws
        )
        catalog = per_ws_catalog[wid]
        # 検証対象が使うテスト対応の検査。索引は作業ワークスペースごとに違うので、ワークスペースごとに作る（検査自体は使うときまで走らない）。
        test_check = _make_test_checker(
            multi_active=True, ws_root_by_id=ws_root_by_id, entries_by_ws=entries_by_ws,
            id_index=id_index, statement_index=statement_index,
            local_id_indices=local_id_indices, local_stmt_indices=local_stmt_indices, known_ws_ids=known_ws_ids,
            originals=test_check_originals, area_roots=test_check_area_roots, resolvers=test_check_resolvers,
            root_ws_id=pre.root_id,
        )
        direction = _direction_for(wid, pre.root_id, local_id_indices, local_stmt_indices, known_ws_ids)
        # 閉包を作るときに辿る文書IDの重複（作業ワークスペースごとに到達し得る範囲が違う）。重複がなければ`None`。
        duplicates = dupclosure.tracker_for(entries_by_ws, wid, True, direction=direction)
        default_roots = _default_roots_all(catalog.entries, local_id_indices[wid])
        if not default_roots:
            per_ws_extra_diags[wid].append(
                _file_diag(
                    "SPEC-VERIFY-BLOCKED-002", "warning", "passed_with_warnings", messages.MULTI_VERIFY_TARGETS_EMPTY,
                    wid, config_mod.CONFIG_PATH,
                )
            )
            continue
        any_targets = True
        config_raw = config_by_ws[wid]
        resolved_commands = _resolved_commands_for(wid)

        for root_key in default_roots:
            local_entry = local_id_indices[wid].get(root_key)
            qualified_key = f"{wid}::{root_key}"
            if local_entry is None:
                hard_entry = next(e for e in catalog.entries if e.doc_id == root_key)
                per_ws_target_entries[wid].append(_hard_entry_target_result(hard_entry, qualified_key))
                continue

            def digest_fn(exp, _root_id=root_key, _wid=wid, _cfg=config_raw, _cmds=resolved_commands):
                return _compute_verify_digest(
                    _root_id, exp, id_index, statement_index, _wid, ws_path_by_id[_wid], _cfg, _cmds,
                    multi_active=True, config_for=lambda w: config_by_ws[w], ws_path_by_id=ws_path_by_id,
                )

            entry_out, needed_pairs = _process_single_target(
                qualified_key, root_key, qualified_key,
                id_index=id_index, statement_index=statement_index, workspace_id=wid,
                known_ws_ids=known_ws_ids, catalog_entries=catalog.entries,
                local_id_indices=local_id_indices, local_stmt_indices=local_stmt_indices,
                multi_active=True, invalid_by_ws=invalid_by_ws,
                digest_fn=digest_fn, resolved_commands_for=_resolved_commands_for, test_check=test_check,
                config_for=lambda w: config_by_ws[w],
                cycle_diagnostics_for=cycle_diagnostics_for,
                duplicates=duplicates,
                direction=direction,
            )
            per_ws_target_entries[wid].append(entry_out)
            for cws, name, path, cover, doc_path, test_index in needed_pairs:
                bucket = needs.setdefault((cws, name), {"tests": set(), "covers": set(), "decls": set()})
                bucket["tests"].add(path)
                bucket["covers"].add(cover)
                bucket["decls"].add((doc_path, test_index, path))

    # 実行計画（`needs`）を確定した後、コマンドを1件も起動する前（`_plan_and_run_bindings`より前）に上限を判定する。
    limit_diag = _plan_limit_diagnostic(len(needs), config_by_ws, workspaces, pre.root_id, limits)

    if limit_diag is not None:
        diagnostics = sort_diagnostics([limit_diag])
        status = status_from_diagnostics(diagnostics)
        result = {
            "schemaVersion": "1.0",
            "operation": "verify",
            "status": status,
            "scope": "all-workspaces",
            "multiWorkspace": {"id": pre.root_id, "path": "."},
            "workspaces": [],
            "revision": revision,
            "durationMs": max(0, time.monotonic_ns() // 1_000_000 - started),
            "diagnostics": diagnostics,
        }
        if want_report:
            activews.save_all_workspaces_report(pre, "verify", result)
        return result, EXIT_CODE_BY_STATUS[result["status"]]

    if not any_targets:
        top_diagnostics.append(
            _file_diag(
                "SPEC-VERIFY-BLOCKED-002", "error", "blocked", messages.MULTI_VERIFY_TARGETS_EMPTY,
                pre.root_id, config_mod.CONFIG_PATH,
            )
        )

    if aux is not None:
        aux.owners.update(ws_root_by_id)
    commands_by_key, status_by_key, blocked_keys, launched_keys, binding_top_diags = _plan_and_run_bindings(
        needs, ws_root_by_id=ws_root_by_id, resolved_commands_for=_resolved_commands_for,
        git=git, env=env, effective_timeout_for=_effective_timeout_for, multi_root_id=pre.root_id,
        limits=limits, aux=aux if any_targets else None,
    )
    # 起動前に遮断した診断（skip-binding）と、起動した後に検出した診断（タイムアウト・シグナル・起動失敗）は、
    # テスト割当てを所有するワークスペースへ1件だけ置き、最上位へ複製しない（verify.md §6）。
    owned_diags = {**blocked_keys, **launched_keys}
    owned_diag_ids = {id(diag) for diag in owned_diags.values()}
    for (ws_id, _name), diag in owned_diags.items():
        per_ws_extra_diags[ws_id].append(diag)
    top_diagnostics.extend(d for d in binding_top_diags if id(d) not in owned_diag_ids)

    all_target_entries = [e for wid, _, _ in workspaces for e in per_ws_target_entries[wid]]
    _apply_binding_results(all_target_entries, blocked_keys, status_by_key)

    per_ws_commands: dict[str, list[dict]] = {wid: [] for wid, _, _ in workspaces}
    for (ws_id, name), cmd in commands_by_key.items():
        per_ws_commands[ws_id].append(cmd)
    for wid in per_ws_commands:
        per_ws_commands[wid].sort(key=lambda c: c["name"])

    ws_results = []
    for wid, root, relpath in workspaces:
        target_results = sorted(per_ws_target_entries[wid], key=lambda t: t["target"])
        commands_list = per_ws_commands[wid]
        diags = sort_diagnostics(per_ws_extra_diags[wid])
        ws_status = worst_status(
            [t["status"] for t in target_results] + [c["status"] for c in commands_list] + [d["resultStatus"] for d in diags]
        )
        ws_results.append(
            {
                "id": wid,
                "path": relpath,
                "status": ws_status,
                "targetResults": target_results,
                "commands": commands_list,
                "durationMs": 0,
                "diagnostics": diags,
            }
        )

    top_diagnostics_sorted = sort_diagnostics(top_diagnostics)
    overall_status = worst_status([w["status"] for w in ws_results] + [status_from_diagnostics(top_diagnostics_sorted)])

    result = {
        "schemaVersion": "1.0",
        "operation": "verify",
        "status": overall_status,
        "scope": "all-workspaces",
        "multiWorkspace": {"id": pre.root_id, "path": "."},
        "workspaces": ws_results,
        "revision": revision,
        "durationMs": max(0, time.monotonic_ns() // 1_000_000 - started),
        "diagnostics": top_diagnostics_sorted,
    }

    if want_report:
        failure = reportio.write_report(pre.repo_root, pre.root_id, "verify", result)
        if failure is not None:
            diags2 = list(result["diagnostics"])
            diags2.append(failure.to_dict())
            result["diagnostics"] = sort_diagnostics(diags2)
            overall_status = worst_status([w["status"] for w in ws_results] + [status_from_diagnostics(diags2)])
            result["status"] = overall_status

    return result, EXIT_CODE_BY_STATUS[overall_status]
