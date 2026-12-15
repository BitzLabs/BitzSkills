"""複合ワークスペースの修飾ID解決と、関係・パス・カバレッジの診断（Step 5B）。

関係・トレースモデル §5・§5.1・§9、複合ワークスペース仕様
§4・§5・§5.1、診断レジストリ §7 を実装する。

`relations.py`は単一ワークスペース（またはワークスペース内の表現に限定した）索引を前提とするため、フェーズCの
関数（`check_relations`／`check_paths`／`check_coverage`）をそのまま複合ワークスペース全体へは使わない。
本モジュールは``(workspace_id, localId)``を索引のキーとする横断の解決を独立に実装し、`check.py`の
`--all-workspaces`（メンバー単位の全体検査）と、修飾IDで明示した対象を持つ単独操作の`check`の両方から使う。

循環検査（`CTX-CYCLE-001`）は、修飾IDをキーとする全体のグラフで、ワークスペースをまたぐ`requires`／`refines`の
エッジも含めて行い（:func:`global_cycle_diagnostics`）、診断はエッジを宣言したワークスペースへ帰属させる。
`context`と`verify`は、その結果を対象の閉包の文書へ絞って使う。
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import replace

from . import document as document_mod
from . import lex
from . import limits as limits_mod
from . import messages
from . import multiws
from . import pathown
from . import relations as relations_mod
from .config import Diagnostic
from .document import DocEntry

_STRONG_RELATIONS = ("requires", "refines", "addresses", "supersedes")
_ALL_RELATIONS = (*_STRONG_RELATIONS, "related")


def _qualify_local_ref(ref: str, owner_ws_id: str) -> str:
    """非修飾の``ref``を``owner_ws_id``で修飾する。すでに修飾済み（``"::"``を含む）ならそのまま返す。"""

    if not isinstance(ref, str) or "::" in ref:
        return ref
    return f"{owner_ws_id}::{ref}"


def _qualified_relations_view(entry: DocEntry, owner_ws_id: str) -> DocEntry:
    """``entry``の`relations`と`tests[].covers`にある非修飾の参照先を``owner_ws_id``で修飾したビューを返す。

    複合ワークスペース仕様 §4「`relations`と`tests[].covers`は同じワークスペースを参照するとき非修飾形式を
    許可し、別のワークスペースを参照するとき複合ワークスペースの正規形式を必須とする」に基づき、非修飾の参照先は
    **宣言元（＝``entry``自身）の所有ワークスペース**で解決しなければならない。

    `targetexpand.py`／`relations._resolve_ref`は、フラットな単一の`id_index`／`statement_index`を前提とし、
    宣言元のワークスペースの文脈を持たない。この統合索引を組み立てる段（本モジュールの
    :func:`build_multi_context`・:func:`merge_indices`）で、作業ワークスペース以外の各ワークスペースの
    エントリについてだけ、前もって非修飾の参照先を宣言元のワークスペースで修飾しておけば、既存の解決の経路
    （`relations._resolve_ref`が``"::"``を含む参照をそのまま索引のキーとして引く）がそのまま
    正しく機能する。

    `entry.frontmatter`の`id`・`doc_id`・`statements`など識別子そのものは変更しない
    （`build_id_index`／`build_statement_index`のキーは影響を受けない）。変更がなければ``entry``自身を
    そのまま返す（不要なコピーを作らない）。修飾は冪等（`_normalize_frontmatter`などが行うハッシュ値の材料の
    正規化と同じ``_canon``相当の規則）なので、コンテキスト一式の出力とハッシュ値の材料の正規化の結果は、
    この前処理の有無で変わらない。
    """

    fm = entry.frontmatter
    if not isinstance(fm, dict):
        return entry

    relations_raw = fm.get("relations")
    new_relations = None
    if isinstance(relations_raw, dict):
        rebuilt: dict = {}
        changed = False
        for key, vals in relations_raw.items():
            if isinstance(vals, list):
                new_vals = [_qualify_local_ref(v, owner_ws_id) for v in vals]
                if new_vals != vals:
                    changed = True
                rebuilt[key] = new_vals
            else:
                rebuilt[key] = vals
        if changed:
            new_relations = rebuilt

    tests_raw = fm.get("tests")
    new_tests = None
    if isinstance(tests_raw, list):
        rebuilt_tests = []
        changed_tests = False
        for t in tests_raw:
            if isinstance(t, dict) and isinstance(t.get("covers"), list):
                new_covers = [_qualify_local_ref(c, owner_ws_id) for c in t["covers"]]
                if new_covers != t["covers"]:
                    changed_tests = True
                    nt = dict(t)
                    nt["covers"] = new_covers
                    rebuilt_tests.append(nt)
                    continue
            rebuilt_tests.append(t)
        if changed_tests:
            new_tests = rebuilt_tests

    if new_relations is None and new_tests is None:
        return entry

    new_fm = dict(fm)
    declared_requires = entry.declared_requires
    if new_relations is not None:
        new_fm["relations"] = new_relations
        # 診断の`evidence`は宣言どおりの綴りで返す（結果・診断・終了コード §4）。修飾した後の参照からは、宣言が非修飾だったのか
        # 自ワークスペースの修飾だったのかを区別できないため、修飾する前の`requires`をビューに保持する。
        if isinstance(relations_raw.get("requires"), list):
            declared_requires = list(relations_raw["requires"])
    if new_tests is not None:
        new_fm["tests"] = new_tests
    return replace(entry, frontmatter=new_fm, declared_requires=declared_requires)


def _mk(code, severity, status, summary, path, workspace_id, *, key=None, evidence=None) -> Diagnostic:
    src: dict = {"kind": "file", "workspaceId": workspace_id, "path": path}
    if key is not None:
        src["key"] = key
    return Diagnostic(code=code, severity=severity, resultStatus=status, summary=summary, source=src, evidence=evidence)


def parse_qualified(ref: str) -> tuple[str, str] | None:
    """``ref``を``(workspace_id, local_ref)``へ分割する。非修飾なら``None``を返す。"""

    if "::" not in ref:
        return None
    ws, _, local = ref.partition("::")
    return ws, local


def _qualifier_lexically_valid(ws: str, local: str) -> bool:
    if not isinstance(ws, str) or not lex.WORKSPACE_ID_RE.match(ws):
        return False
    return local != ""


def _resolve_local(
    local_ref: str, id_index: dict[str, DocEntry], statement_index: dict[str, dict]
) -> tuple[DocEntry | None, str | None]:
    """1つのワークスペースの非修飾の索引だけを使って``local_ref``を解決する（`relations._resolve_ref`と同型）。"""

    if ":" in local_ref:
        stmt = statement_index.get(local_ref)
        if stmt is None:
            return None, None
        doc_id = stmt["documentId"]
        return id_index.get(doc_id), doc_id
    entry = id_index.get(local_ref)
    return entry, (local_ref if entry is not None else None)


def resolve_edge(
    ref: str,
    source_ws_id: str,
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
):
    """``ref``を関係・トレースモデル §5.1 の優先順位で解決する。

    戻り値は``("ok", target_entry, qualified_id)``または``("diag", reason, None)``。``reason``は
    ``"lexical"``（修飾IDの字句不正）、``"unqualified-elsewhere"``（別のワークスペースにだけ存在する
    非修飾の参照）、``"workspace-unknown"``（修飾したワークスペースがカタログにない）、``"missing"``
    （ワークスペースは存在するが参照先がない）のいずれか。
    """

    q = parse_qualified(ref)
    if q is None:
        entry, local_doc_id = _resolve_local(
            ref, local_id_indices.get(source_ws_id, {}), local_stmt_indices.get(source_ws_id, {})
        )
        if entry is not None:
            return "ok", entry, f"{source_ws_id}::{local_doc_id}"
        for ws in known_ws_ids:
            if ws == source_ws_id:
                continue
            other_entry, _ = _resolve_local(ref, local_id_indices.get(ws, {}), local_stmt_indices.get(ws, {}))
            if other_entry is not None:
                return "diag", "unqualified-elsewhere", None
        return "diag", "missing", None

    ws, local = q
    if not _qualifier_lexically_valid(ws, local):
        return "diag", "lexical", None
    if ws not in known_ws_ids:
        return "diag", "workspace-unknown", None
    entry, local_doc_id = _resolve_local(local, local_id_indices.get(ws, {}), local_stmt_indices.get(ws, {}))
    if entry is not None:
        return "ok", entry, f"{ws}::{local_doc_id}"
    return "diag", "missing", None


def _kind_ok(entry: DocEntry, relation: str, ref: str, target_entry: DocEntry) -> bool:
    allowed = relations_mod.RELATION_ALLOWED_TARGET_KINDS.get((entry.kind, relation), set())
    if target_entry.kind not in allowed:
        return False
    if relation == "requires" and target_entry.kind == "ADR" and target_entry.status != "accepted":
        return False
    if relation == "addresses":
        q = parse_qualified(ref)
        local_part = q[1] if q is not None else ref
        if ":" not in local_part:
            if target_entry.kind != "TECH" or target_entry.statement_count > 0:
                return False
    return True


def direction_violates(
    source_ws_id: str, source_kind: str, relation: str, target_ws_id: str, target_kind: str, root_ws_id: str
) -> bool:
    """ワークスペースをまたぐ強い関係のエッジが、複合ワークスペース仕様 §4.2の向きに反するか（ADR-073）。

    許可するのは、メンバーの文書からルートワークスペースの文書と規範文への参照と、ルートワークスペースのTASKの`requires`から
    メンバーのTASKへの参照だけである。同じワークスペースへの参照（自身のIDで修飾した参照を含む）と`related`は対象にしない。
    参照先の存在と型の組の適合は、呼び出し側が先に判定する（関係・トレースモデル §5.1の順位）。
    """

    if relation not in _STRONG_RELATIONS or source_ws_id == target_ws_id:
        return False
    if source_ws_id != root_ws_id:
        # メンバーから: ルートワークスペースへだけ許可する（別のメンバーへの参照は違反）。
        return target_ws_id != root_ws_id
    # ルートワークスペースからメンバーへ: TASKの`requires`がTASKを指す場合だけ許可する。
    return not (relation == "requires" and source_kind == "TASK" and target_kind == "TASK")


def covers_direction_violates(source_ws_id: str, target_ws_id: str, root_ws_id: str) -> bool:
    """`tests[].covers`の要素が指す別のワークスペースの規範文が、§4.2の向きに反するか（メンバーからルートワークスペースへだけ許可）。"""

    if source_ws_id == target_ws_id:
        return False
    return source_ws_id == root_ws_id or target_ws_id != root_ws_id


def _direction_diag(entry: DocEntry, ws_id: str, relation: str, ref: str, target_ws_id: str, root_ws_id: str) -> Diagnostic:
    diag = _mk(
        "SPEC-MULTI-DIRECTION-001", "error", "failed",
        messages.multi_direction_relation(ws_id == root_ws_id, target_ws_id, relation),
        entry.path, ws_id, key=f"relations.{relation}", evidence=ref,
    )
    diag.suggestedAction = messages.MULTI_DIRECTION_SUGGESTED_ACTION
    return diag


def _workspace_of(qualified_id: str) -> str:
    return qualified_id.partition("::")[0]


def field_diagnostics(
    entry: DocEntry,
    ws_id: str,
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
    *,
    root_ws_id: str,
) -> list[Diagnostic]:
    """1文書分の関係の診断を、修飾ID解決の優先順位（関係・トレースモデル §5.1）で生成する。

    参照先が存在し、型の組も適合する強い関係のエッジだけ、向き（複合ワークスペース仕様 §4.2、``root_ws_id``は
    ルートワークスペースのID）を検査する（同 §5.1の7.）。
    """

    diags: list[Diagnostic] = []
    relations = entry.frontmatter.get("relations") or {}
    for relation in _ALL_RELATIONS:
        refs = relations.get(relation) or []
        if not refs:
            continue
        is_related = relation == "related"
        for ref in refs:
            status, payload, _qid = resolve_edge(ref, ws_id, local_id_indices, local_stmt_indices, known_ws_ids)
            if status == "diag":
                if payload == "lexical":
                    diags.append(
                        _mk(
                            "SPEC-MULTI-REF-001", "error", "failed", messages.MULTI_REF_QUALIFIER_INVALID,
                            entry.path, ws_id, key=f"relations.{relation}", evidence=ref,
                        )
                    )
                elif payload == "unqualified-elsewhere":
                    diags.append(
                        _mk(
                            "SPEC-MULTI-REF-001", "error", "failed", messages.MULTI_REF_UNQUALIFIED,
                            entry.path, ws_id, key=f"relations.{relation}", evidence=ref,
                        )
                    )
                elif payload == "workspace-unknown":
                    diags.append(
                        _mk(
                            "SPEC-MULTI-REF-001", "error", "failed", messages.MULTI_REF_WORKSPACE_UNKNOWN,
                            entry.path, ws_id, key=f"relations.{relation}", evidence=ref,
                        )
                    )
                else:  # "missing"
                    if is_related:
                        diags.append(
                            _mk(
                                "SPEC-RELATION-ADVISORY-MISSING-001", "warning", "passed_with_warnings",
                                messages.RELATION_ADVISORY_MISSING, entry.path, ws_id, key=f"relations.{relation}",
                                evidence=ref,
                            )
                        )
                    else:
                        diags.append(
                            _mk(
                                "SPEC-RELATION-MISSING-001", "error", "failed",
                                messages.relation_missing_strong(entry.path), entry.path, ws_id,
                                key=f"relations.{relation}", evidence=ref,
                            )
                        )
                continue
            target_entry = payload
            if is_related:
                continue
            if not _kind_ok(entry, relation, ref, target_entry):
                diags.append(
                    _mk(
                        "CTX-RELATION-TYPE-001", "error", "failed",
                        relations_mod.type_mismatch_summary(entry, relation, target_entry),
                        entry.path, ws_id, key=f"relations.{relation}", evidence=ref,
                    )
                )
                continue
            target_ws_id = _workspace_of(_qid)
            if direction_violates(ws_id, entry.kind, relation, target_ws_id, target_entry.kind, root_ws_id):
                diags.append(_direction_diag(entry, ws_id, relation, ref, target_ws_id, root_ws_id))

    if "refs" in entry.frontmatter:
        diags.append(
            _mk("SPEC-RELATION-LEGACY-001", "error", "failed", messages.RELATION_LEGACY_REFS, entry.path, ws_id, key="refs")
        )
    return diags


def _cyclic_edge_diagnostics(
    adjacency: dict[str, list[tuple[str, str]]], owner: dict[str, tuple[str, DocEntry]]
) -> list[Diagnostic]:
    """``adjacency``（修飾IDをキーとする）の循環のエッジを診断へ変換する。

    ``owner``は``qualified_id -> (workspace_id, entry)``。単一ワークスペースの`_cycle_diagnostics`と同じ
    規則（循環に参加するエッジの参照元の文書）で1件を返すが、`source`の`workspaceId`はそのエッジを宣言した
    文書自身のワークスペースにする（複合ワークスペース仕様 §4「メンバーの単独操作を含め、複合ワークスペースの
    正規形式で返す」の運用として、横断するエッジの循環も宣言元のワークスペースへ帰属させる）。
    """

    cyclic_pairs = relations_mod._find_cyclic_edges(adjacency)
    diags: list[Diagnostic] = []
    for qid, relation in sorted(cyclic_pairs):
        ws_id, entry = owner[qid]
        diags.append(
            _mk(
                "CTX-CYCLE-001", "error", "failed", messages.relation_cycle(relation),
                entry.path, ws_id, key=f"relations.{relation}",
            )
        )
    return diags


def closure_paths_by_workspace(
    active_ws_id: str,
    active_entries,
    doc_ids,
    local_id_indices: dict[str, dict[str, DocEntry]],
) -> dict[str, set[str]]:
    """閉包の文書のパスをワークスペースID別に返す。循環の診断を、閉包の文書が宣言する辺に絞るために使う。

    ``active_entries``は作業ワークスペースの閉包の文書、``doc_ids``は閉包の文書のID（他のメンバーの文書は修飾ID）。
    他のメンバーの文書も含めるのは、`check`の完全検査と同じく、閉包に入ったどのワークスペースの文書が宣言する辺の循環も
    報告するためである（関係・トレースモデル §6.3、確認事項C44）。
    """

    paths: dict[str, set[str]] = {active_ws_id: {e.path for e in active_entries}}
    for did in doc_ids:
        q = parse_qualified(did)
        if q is not None and q[1] in local_id_indices.get(q[0], {}):
            paths.setdefault(q[0], set()).add(local_id_indices[q[0]][q[1]].path)
    return paths


def direction_checked_for(active_ws_id: str | None):
    """向きを検査するエッジを、宣言したワークスペースと関係型で判定する関数を返す（複合ワークスペース仕様 §4.2の範囲）。

    ``active_ws_id``が``None``なら`check`の範囲で、完全検査するすべての文書のすべてのエッジを検査する。``active_ws_id``を
    渡すと`context`と`verify`の範囲で、起点ワークスペースの文書のすべてのエッジと、閉包に入った他のワークスペースの文書の
    `requires`のエッジだけを検査する（型の組を検査するエッジと同じ。関係・トレースモデル §6.3）。`verify`の起点のTASKの`requires`で着き、
    コンテキストへ含めない文書は、起点ワークスペースの文書でも`requires`だけを検査する（§4.2の2026-12-05の追記）。この範囲は閉包ごとに決まるので、
    閉包を作るときは :class:`DirectionScope` の :meth:`DirectionScope.requires_only_index` で辿る。
    """

    if active_ws_id is None:
        return lambda ws_id, relation: True
    return lambda ws_id, relation: ws_id == active_ws_id or relation == "requires"


def global_cycle_diagnostics(
    entries_by_ws: dict[str, list[DocEntry]],
    *,
    root_ws_id: str,
    direction_checked=None,
    requires_only_docs: Iterable[str] = (),
) -> list[Diagnostic]:
    """複合ワークスペース全体で、横断するエッジ（修飾IDで解決したエッジ）も含めたグラフの循環を検出する。

    関係・トレースモデル §4「`requires`と`refines`を合わせた意味上の依存グラフの循環、`supersedes`の連鎖の
    循環…を禁止する」は複合ワークスペースでも変わらない（ワークスペースの境界でグラフが分断されるわけではない）。
    ノードは``"ws::localId"``で複合ワークスペース全体を通じて一意にする。``related``の循環は対象外
    （関係・トレースモデル §4「`related`の循環は許可し、探索しない」）。

    向きを検査して違反と判定したエッジ（``direction_checked(ws_id, relation)``が真で、§4.2の向きに反するもの）は`skip-edge`で、
    グラフに含めない（複合ワークスペース仕様 §4.2）。``direction_checked``の省略はすべてのエッジを検査する（`check`）。
    ``requires_only_docs``（``"ws::localId"``）の文書は、``direction_checked``によらず`requires`のエッジだけの向きを検査し、ほかのエッジは
    グラフに含める（`verify`の起点のTASKの`requires`で着き、コンテキストへ含めない文書。§4.2の2026-12-05の追記）。
    """

    if direction_checked is None:
        direction_checked = direction_checked_for(None)
    requires_only = set(requires_only_docs)

    local_id_indices: dict[str, dict[str, DocEntry]] = {}
    local_stmt_indices: dict[str, dict[str, dict]] = {}
    owner: dict[str, tuple[str, DocEntry]] = {}
    for ws_id, entries in entries_by_ws.items():
        lid = relations_mod.build_id_index(entries)
        lstmt = relations_mod.build_statement_index(entries)
        local_id_indices[ws_id] = lid
        local_stmt_indices[ws_id] = lstmt
        for local_id, entry in lid.items():
            owner[f"{ws_id}::{local_id}"] = (ws_id, entry)
    known_ws_ids = set(entries_by_ws)

    def _adjacency_for(relation_names: tuple[str, ...]) -> dict[str, list[tuple[str, str]]]:
        adjacency: dict[str, list[tuple[str, str]]] = {}
        for ws_id, entries in entries_by_ws.items():
            for entry in relations_mod.valid_entries(entries):
                qid = f"{ws_id}::{entry.doc_id}"
                edges: list[tuple[str, str]] = []
                relations = entry.frontmatter.get("relations") or {}
                for relation in relation_names:
                    for ref in relations.get(relation) or []:
                        status, payload, target_qid = resolve_edge(
                            ref, ws_id, local_id_indices, local_stmt_indices, known_ws_ids
                        )
                        if status != "ok" or target_qid is None:
                            continue
                        target_entry = payload
                        if not _kind_ok(entry, relation, ref, target_entry):
                            continue
                        checked = (
                            relation == "requires" if qid in requires_only else direction_checked(ws_id, relation)
                        )
                        if checked and direction_violates(
                            ws_id, entry.kind, relation, _workspace_of(target_qid), target_entry.kind, root_ws_id
                        ):
                            continue
                        edges.append((relation, target_qid))
                if edges:
                    adjacency[qid] = edges
        return adjacency

    diags = _cyclic_edge_diagnostics(_adjacency_for(("requires", "refines")), owner)
    diags += _cyclic_edge_diagnostics(_adjacency_for(("supersedes",)), owner)
    return diags


def _skip_path_and_coverage(entry: DocEntry) -> bool:
    return entry.status in ("rejected", "cancelled")


OWNERSHIP_VIOLATION = "ownership"


def _resolve_owned_path(resolver: pathown.PathResolver, rel_path: str, all_roots: Iterable[str] = ()) -> str:
    """宣言したパスの状態を、``EXISTS``・``ABSENT``・``COLLISION``・:data:`OWNERSHIP_VIOLATION`のいずれかで返す
    （複合ワークスペース仕様 §5.1の手順4・5、安全な入出力・互換性 §6）。

    所有の判定を先に、NFCにした字句のパスのセグメント単位の包含で行う。自ワークスペースの所有領域
    （ルートの配下から、``all_roots``のうち自ルートの配下にある別のワークスペースの配下を除いたもの）にない
    パスは、存在の有無によらず所有境界の違反とする。所有領域の中のパスは、シンボリックリンクを辿らずに
    通常のファイルとして存在するときだけ存在するパスとして扱う（途中または末端のリンクは不在、NFCの衝突は拒否）。
    """

    abs_path = os.path.join(resolver.root, rel_path)
    if not pathown.owns(abs_path, resolver.root, all_roots):
        return OWNERSHIP_VIOLATION
    return relations_mod.path_status(resolver, rel_path)


def path_diagnostics(
    entries: list[DocEntry],
    ws_id: str,
    ws_root_abs: str,
    roots: dict[str, str],
    *,
    resolver: pathown.PathResolver | None = None,
) -> list[Diagnostic]:
    """`implements`と`tests[].path`の存在と所有境界を検査する（関係・トレースモデル §9、複合ワークスペース仕様 §5.1）。

    ``roots``は複合ワークスペースの全ワークスペースのルート（ワークスペースID → 絶対パス）。``resolver``は、
    ``ws_root_abs``の :class:`bitz.pathown.PathResolver`で、ディレクトリの列挙のキャッシュを共有したいときに渡す。
    """

    if resolver is None:
        resolver = pathown.PathResolver(ws_root_abs)
    all_roots = list(roots.values())
    diags: list[Diagnostic] = []
    for entry in relations_mod.valid_entries(entries):
        if _skip_path_and_coverage(entry):
            continue
        is_draft = entry.status == "draft"
        severity = "warning" if is_draft else "error"
        status = "passed_with_warnings" if is_draft else "failed"

        implements = entry.frontmatter.get("implements") or []
        for p in implements:
            found = _resolve_owned_path(resolver, p, all_roots)
            if found == OWNERSHIP_VIOLATION:
                diags.append(
                    _mk(
                        "SPEC-MULTI-OWNERSHIP-001", "error", "failed",
                        messages.multi_ownership_resolved(p, ws_id), entry.path, ws_id, key="implements",
                    )
                )
                break
            if found != pathown.EXISTS:
                diags.append(
                    _mk(
                        "SPEC-PATH-INVALID-001", severity, status,
                        relations_mod.path_message("implements", found, is_draft),
                        entry.path, ws_id, key="implements",
                    )
                )
                break

        tests = entry.frontmatter.get("tests") or []
        for idx, t in enumerate(tests):
            p = t.get("path") if isinstance(t, dict) else None
            if not p:
                continue
            found = _resolve_owned_path(resolver, p, all_roots)
            if found == OWNERSHIP_VIOLATION:
                diags.append(
                    _mk(
                        "SPEC-MULTI-OWNERSHIP-001", "error", "failed",
                        messages.multi_ownership_resolved(p, ws_id), entry.path, ws_id, key=f"tests[{idx}].path",
                    )
                )
            elif found != pathown.EXISTS:
                diags.append(
                    _mk(
                        "SPEC-PATH-INVALID-001", severity, status,
                        relations_mod.path_message("tests", found, is_draft),
                        entry.path, ws_id, key=f"tests[{idx}].path",
                    )
                )
    return diags


def _covers_allowed_refs(
    entry: DocEntry,
    ws_id: str,
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
) -> tuple[set[str], set[str]]:
    allowed_statement_ids: set[str] = set()
    allowed_doc_ids: set[str] = set()

    for stmt in entry.statements:
        allowed_statement_ids.add(stmt["id"])
    if not entry.statements:
        allowed_doc_ids.add(entry.doc_id)

    refines_refs = (entry.frontmatter.get("relations") or {}).get("refines") or []
    for ref in refines_refs:
        status, payload, _qid = resolve_edge(ref, ws_id, local_id_indices, local_stmt_indices, known_ws_ids)
        if status != "ok":
            continue
        target_entry = payload
        q = parse_qualified(ref)
        local_part = q[1] if q is not None else ref
        target_ws = q[0] if q is not None else ws_id
        if ":" in local_part:
            # 自ワークスペースを自身のIDで修飾した参照は、非修飾の形（許可集合の自ワークスペースの表現）へそろえる（複合ワークスペース仕様 §4）。
            allowed_statement_ids.add(local_part if target_ws == ws_id else ref)
            continue
        for stmt in target_entry.statements:
            allowed_statement_ids.add(stmt["id"] if target_ws == ws_id else f"{target_ws}::{stmt['id']}")

    return allowed_statement_ids, allowed_doc_ids


def coverage_diagnostics(
    entries: list[DocEntry],
    ws_id: str,
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
    *,
    root_ws_id: str,
) -> list[Diagnostic]:
    """`tests[].covers`が妥当な規範文または文書IDを参照することを検査する（関係・トレースモデル §9）。

    要素の主診断は、参照先の不在（文書IDを指す場合を含む。`SPEC-TEST-COVERAGE-001`）→向き（`SPEC-MULTI-DIRECTION-001`。
    宣言する文書が直接`refines`しているかによらない）→直接の`refines`の要件（`SPEC-TEST-COVERAGE-001`）の順に選ぶ
    （複合ワークスペース仕様 §4.2、§5）。``root_ws_id``はルートワークスペースのID。
    """

    diags: list[Diagnostic] = []
    for entry in relations_mod.valid_entries(entries):
        if _skip_path_and_coverage(entry):
            continue
        allowed_statement_ids, allowed_doc_ids = _covers_allowed_refs(
            entry, ws_id, local_id_indices, local_stmt_indices, known_ws_ids
        )
        tests = entry.frontmatter.get("tests") or []
        for idx, t in enumerate(tests):
            if not isinstance(t, dict):
                continue
            covers = t.get("covers") or []
            # `covers`の要素を単位とする診断（結果・診断・終了コード §4）。独立した原因（配列の各要素）は
            # それぞれ主診断を持つため、最初の不正な参照で打ち切らず、すべての要素を検査する。
            for ref in covers:
                q = parse_qualified(ref)
                local_part = q[1] if q is not None else ref
                if (
                    q is not None
                    and q[0] != ws_id
                    and ":" in local_part
                    and local_part in local_stmt_indices.get(q[0], {})
                    and covers_direction_violates(ws_id, q[0], root_ws_id)
                ):
                    # 存在する別のワークスペースの規範文を、向きに反して指す要素（複合ワークスペース仕様 §4.2）。
                    diag = _mk(
                        "SPEC-MULTI-DIRECTION-001", "error", "failed",
                        messages.multi_direction_covers(ws_id == root_ws_id, q[0]),
                        entry.path, ws_id, key=f"tests[{idx}].covers", evidence=ref,
                    )
                    diag.suggestedAction = messages.MULTI_DIRECTION_SUGGESTED_ACTION
                    diags.append(diag)
                    continue
                # 自ワークスペースを自身のIDで修飾した参照は、非修飾形式と同じ対象を指す（複合ワークスペース仕様 §4）。
                # `evidence`は宣言どおりの表記を保つ。
                key = local_part if q is not None and q[0] == ws_id else ref
                if ":" in local_part:
                    valid = key in allowed_statement_ids
                else:
                    valid = key in allowed_doc_ids
                if not valid:
                    diags.append(
                        _mk(
                            "SPEC-TEST-COVERAGE-001", "error", "failed", messages.TEST_COVERAGE_INVALID,
                            entry.path, ws_id, key=f"tests[{idx}].covers", evidence=ref,
                        )
                    )
    return diags


class CatalogStopped(Exception):
    """全体事前検査の後でメンバーの一覧を作れなくなった場合の停止（ADR-098）。"""

    def __init__(self, diagnostics: list[Diagnostic]):
        super().__init__("メンバーの仕様文書の一覧を確定できません")
        self.diagnostics = diagnostics


def member_catalog(root: str, wid: str, limits: limits_mod.Limits) -> document_mod.CatalogResult:
    catalog = document_mod.build_catalog(root, wid, limits=limits, qualify_summary_ids=True)
    if catalog.stopped:
        raise CatalogStopped(catalog.diagnostics)
    return catalog


def build_multi_context(
    active_ws_id: str,
    active_entries: list[DocEntry],
    pre: "multiws.PrecheckResult",
    *,
    keep_body: bool = False,
    catalogs_out: "dict[str, document_mod.CatalogResult] | None" = None,
):
    """複合ワークスペース内の単独操作の`check`（修飾IDで明示した対象）向けに、横断の解決の材料を組み立てる。

    戻り値は``(merged_id_index, merged_statement_index, local_id_indices, local_statement_indices,
    known_ws_ids)``。``merged_*``は作業ワークスペース自身の非修飾の索引に、他のワークスペースの``"ws::local"``
    形式の修飾エイリアスを重ねたもの（`targetexpand.target_expansion`をそのまま再利用するための索引。
    `relations._resolve_ref`は``"::"``を含む参照を索引のキーとしてそのまま引くため、修飾エイリアスを
    用意すれば、横断する`refines`／`requires`の閉包が既存のTargetExpansionのコードのまま動く）。
    ``local_*``はワークスペース単位の非修飾の索引（``resolve_edge``が参照元の所有ワークスペースだけを対象に
    非修飾の参照を解決するために使う）。

    ``catalogs_out``を渡すと、読み込んだ他のワークスペースのカタログ（診断と、修飾する前の文書のエントリ）を
    ``{workspace_id: CatalogResult}``として書き込む（`check`が他のメンバーの文書を完全検査するときに使う）。
    """

    local_id_indices: dict[str, dict[str, DocEntry]] = {
        active_ws_id: relations_mod.build_id_index(active_entries)
    }
    local_stmt_indices: dict[str, dict[str, dict]] = {
        active_ws_id: relations_mod.build_statement_index(active_entries)
    }
    merged_id_index: dict[str, DocEntry] = dict(local_id_indices[active_ws_id])
    merged_stmt_index: dict[str, dict] = dict(local_stmt_indices[active_ws_id])
    known_ws_ids: set[str] = set()

    # 作業ワークスペース自身にも修飾エイリアスを重ねる（宣言する側は、読み手の作業ワークスペースを知らず、
    # 常に自身の実IDで他のワークスペースを修飾するため、他のワークスペースの文書が作業ワークスペースを
    # `"<active>::local"`形式で参照する場合も解決できる必要がある）。他のワークスペースのエイリアスと異なり、
    # ここでは辞書を複製せず、同じ値（修飾のない`id`／`documentId`のまま）を追加のキーとして重ねるだけにする。
    # `target_expansion`の逆参照の走査（`_refines_targets`／`_refines_target_statements`）は、解決結果の
    # `documentId`／`id`を正規の表現として使うため、作業ワークスペース自身の統一した表現（常に修飾なし）を保つ
    # 必要がある。
    for local_id, entry in local_id_indices[active_ws_id].items():
        merged_id_index[f"{active_ws_id}::{local_id}"] = entry
    for local_sid, stmt in local_stmt_indices[active_ws_id].items():
        merged_stmt_index[f"{active_ws_id}::{local_sid}"] = stmt

    # 他のワークスペースの文書にも、ルートワークスペースの設定の`limits`のファイル単位の上限を使う（安全な入出力・互換性 §4.1）。
    limits = limits_mod.from_config(pre.root_config)
    for wid, root, _relpath in multiws.ordered_workspaces(pre):
        known_ws_ids.add(wid)
        if wid == active_ws_id:
            continue
        catalog = member_catalog(root, wid, limits)
        if not keep_body:
            for e in catalog.entries:
                e.body = None
        if catalogs_out is not None:
            catalogs_out[wid] = catalog
        qualified_entries = [_qualified_relations_view(e, wid) for e in catalog.entries]
        lid = relations_mod.build_id_index(qualified_entries)
        lstmt = relations_mod.build_statement_index(qualified_entries)
        local_id_indices[wid] = lid
        local_stmt_indices[wid] = lstmt
        for local_id, entry in lid.items():
            merged_id_index[f"{wid}::{local_id}"] = entry
        for local_sid, stmt in lstmt.items():
            qid = f"{wid}::{local_sid}"
            new_stmt = dict(stmt)
            new_stmt["id"] = qid
            new_stmt["documentId"] = f"{wid}::{stmt['documentId']}"
            merged_stmt_index[qid] = new_stmt

    return merged_id_index, merged_stmt_index, local_id_indices, local_stmt_indices, known_ws_ids


def merge_indices(active_ws_id: str, entries_by_ws: dict[str, list[DocEntry]]):
    """:func:`build_multi_context`と同じ戻り値の形を、**すでに読み込み済みの**カタログのエントリから組み立てる。

    `verify --all-workspaces`はメンバーごとに別のワークスペースを作業ワークスペースとして`TargetExpansion`を
    呼ぶため、:func:`build_multi_context`をそのままメンバー数だけ呼ぶと、他のワークスペースのカタログを
    メンバー数（おおむね）の二乗の回数だけディスクから読み直すことになる（複合ワークスペース仕様 §10.1
    「全体`verify`の解決時間は`O(Σq(...))`を許容する」が、カタログ自体の再解析はファイルI/Oを伴うため
    避けられるなら避ける）。呼び出し側が1度だけ全ワークスペースのカタログを読み、``entries_by_ws``
    （``{workspace_id: entries}``）として渡せば、本関数は索引の構築（`build_id_index`／
    `build_statement_index`、いずれもO(そのワークスペースの文書・規範文の数)）だけをメンバーごとに
    やり直す。
    """

    local_id_indices: dict[str, dict[str, DocEntry]] = {}
    local_stmt_indices: dict[str, dict[str, dict]] = {}
    for wid, entries in entries_by_ws.items():
        # 作業ワークスペース自身は非修飾のまま（既存の統一した表現）。他のワークスペースだけ、非修飾の参照先
        # （同じワークスペースへの参照、複合ワークスペース仕様 §4）を宣言元のワークスペースで修飾したビューを使う。
        use_entries = entries if wid == active_ws_id else [_qualified_relations_view(e, wid) for e in entries]
        local_id_indices[wid] = relations_mod.build_id_index(use_entries)
        local_stmt_indices[wid] = relations_mod.build_statement_index(use_entries)
    merged_id_index: dict[str, DocEntry] = dict(local_id_indices[active_ws_id])
    merged_stmt_index: dict[str, dict] = dict(local_stmt_indices[active_ws_id])
    known_ws_ids: set[str] = set(entries_by_ws)

    for local_id, entry in local_id_indices[active_ws_id].items():
        merged_id_index[f"{active_ws_id}::{local_id}"] = entry
    for local_sid, stmt in local_stmt_indices[active_ws_id].items():
        merged_stmt_index[f"{active_ws_id}::{local_sid}"] = stmt

    for wid in entries_by_ws:
        if wid == active_ws_id:
            continue
        lid = local_id_indices[wid]
        lstmt = local_stmt_indices[wid]
        for local_id, entry in lid.items():
            merged_id_index[f"{wid}::{local_id}"] = entry
        for local_sid, stmt in lstmt.items():
            qid = f"{wid}::{local_sid}"
            new_stmt = dict(stmt)
            new_stmt["id"] = qid
            new_stmt["documentId"] = f"{wid}::{stmt['documentId']}"
            merged_stmt_index[qid] = new_stmt

    return merged_id_index, merged_stmt_index, local_id_indices, local_stmt_indices, known_ws_ids


def _source_workspace(key: str, active_ws_id: str) -> tuple[str, str]:
    """統合索引のキーを、宣言したワークスペースのIDとローカルIDへ分ける（作業ワークスペースの別名は作業ワークスペース）。"""

    q = parse_qualified(key)
    if q is None:
        return active_ws_id, key
    return q[0], q[1]


def _violating_refs(
    entry: DocEntry,
    ws_id: str,
    relation: str,
    refs: list,
    root_ws_id: str,
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
) -> list[tuple[int, str]]:
    """``refs``のうち、参照先が存在し型の組も適合し、§4.2の向きに反するものを``(添字, 参照先のワークスペースID)``で返す。"""

    out: list[tuple[int, str]] = []
    for idx, ref in enumerate(refs):
        if not isinstance(ref, str):
            continue
        status, payload, qid = resolve_edge(ref, ws_id, local_id_indices, local_stmt_indices, known_ws_ids)
        if status != "ok" or qid is None or not _kind_ok(entry, relation, ref, payload):
            continue
        target_ws_id = _workspace_of(qid)
        if direction_violates(ws_id, entry.kind, relation, target_ws_id, payload.kind, root_ws_id):
            out.append((idx, target_ws_id))
    return out


def direction_filtered_index(
    id_index: dict[str, DocEntry],
    active_ws_id: str,
    root_ws_id: str,
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
    *,
    direction_checked=None,
) -> dict[str, DocEntry]:
    """閉包を作るための統合索引。向きを検査して違反と判定したエッジ（`skip-edge`）を、宣言から除いた文書のビューにする。

    複合ワークスペース仕様 §4.2: 向きに反するエッジはその先を辿らず、閉包、循環の検査、`resolution.crossWorkspaceEdges`、
    コンテキストのハッシュ値の材料に含めない。向きを検査しないエッジ（``direction_checked``が偽。:func:`direction_checked_for`）は
    従来どおり辿る。キーと値の対応（作業ワークスペースの別名を含む）は保ち、別名と正規のキーは同じビューを指す
    （`targetexpand._canonical_items`は実体の同一性で別名を見分ける）。違反のエッジを持たない文書は元のエントリのままにする。

    除いたエッジの診断は、関係の検査（:func:`field_diagnostics`）と :func:`requires_direction_errors` が元の宣言から返す。
    このビューは閉包の計算だけに使い、診断の`evidence`には使わない。
    """

    if direction_checked is None:
        direction_checked = direction_checked_for(None)
    replaced: dict[int, DocEntry] = {}
    out: dict[str, DocEntry] = {}
    for key, entry in id_index.items():
        cached = replaced.get(id(entry))
        if cached is not None:
            out[key] = cached
            continue
        ws_id, _local = _source_workspace(key, active_ws_id)
        fm = entry.frontmatter
        relations_raw = fm.get("relations") if isinstance(fm, dict) else None
        new_relations = None
        new_declared = entry.declared_requires
        if isinstance(relations_raw, dict):
            for relation in _STRONG_RELATIONS:
                refs = relations_raw.get(relation)
                if not isinstance(refs, list) or not refs or not direction_checked(ws_id, relation):
                    continue
                drop = {
                    idx
                    for idx, _target in _violating_refs(
                        entry, ws_id, relation, refs, root_ws_id, local_id_indices, local_stmt_indices, known_ws_ids
                    )
                }
                if not drop:
                    continue
                if new_relations is None:
                    new_relations = dict(relations_raw)
                new_relations[relation] = [r for i, r in enumerate(refs) if i not in drop]
                if relation == "requires" and entry.declared_requires is not None:
                    new_declared = [r for i, r in enumerate(entry.declared_requires) if i not in drop]
        if new_relations is None:
            view = entry
        else:
            new_fm = dict(fm)
            new_fm["relations"] = new_relations
            view = replace(entry, frontmatter=new_fm, declared_requires=new_declared)
        replaced[id(entry)] = view
        out[key] = view
    return out


def requires_direction_errors(
    active_ws_id: str,
    root_ws_id: str,
    local_id_indices: dict[str, dict[str, DocEntry]],
    local_stmt_indices: dict[str, dict[str, dict]],
    known_ws_ids: set[str],
):
    """関係の検査が見ない閉包の文書（他のワークスペースの文書と、`verify`のTASK起点の`requires`の上方向の範囲）の
    `requires`のエッジの向きの違反を、`targetexpand`の展開の誤り（``errors``）の形で返す関数を返す。

    `context`と`verify`は、閉包に入った他のワークスペースの文書については、閉包を構成する`requires`のエッジの向きだけを検査する
    （複合ワークスペース仕様 §4.2。型の組を検査するエッジと同じ範囲。`targetexpand._adr_type_errors`）。引数は統合索引のキーで、
    元の宣言（他のワークスペースの文書は参照先を修飾したビュー）から判定し、``evidence``は宣言どおりの綴りにする。
    """

    def errors_for(doc_key: str) -> list[dict]:
        ws_id, local_id = _source_workspace(doc_key, active_ws_id)
        entry = local_id_indices.get(ws_id, {}).get(local_id)
        if entry is None or not isinstance(entry.frontmatter, dict):
            return []
        refs = (entry.frontmatter.get("relations") or {}).get("requires")
        if not isinstance(refs, list) or not refs:
            return []
        declared = entry.declared_requires if entry.declared_requires is not None else refs
        found: list[dict] = []
        for idx, target_ws_id in _violating_refs(
            entry, ws_id, "requires", refs, root_ws_id, local_id_indices, local_stmt_indices, known_ws_ids
        ):
            found.append(
                {
                    "code": "SPEC-MULTI-DIRECTION-001",
                    "severity": "error",
                    "resultStatus": "failed",
                    "summary": messages.multi_direction_relation(ws_id == root_ws_id, target_ws_id, "requires"),
                    "suggestedAction": messages.MULTI_DIRECTION_SUGGESTED_ACTION,
                    "doc_id": doc_key,
                    "key": "relations.requires",
                    "evidence": declared[idx] if idx < len(declared) else refs[idx],
                }
            )
        return found

    return errors_for


def _requires_only(_ws_id: str, relation: str) -> bool:
    return relation == "requires"


class DirectionScope:
    """1つの作業ワークスペースの、横断する参照の向き（複合ワークスペース仕様 §4.2）の検査の範囲と、閉包を作る索引のビュー。

    ``check_all``が真なら`check`の範囲（完全検査するすべての文書のすべてのエッジ）、偽なら`context`と`verify`の範囲
    （起点ワークスペースの文書のすべてのエッジと、閉包に入った他のワークスペースの文書の`requires`）。ビューは元の索引ごとに1度だけ作る。

    - :meth:`closure_index`: 向きを検査して違反と判定したエッジを除いた索引（:func:`direction_filtered_index`）。
    - :meth:`requires_only_index`: `requires`のエッジだけの向きを検査した索引。`verify`の起点のTASKの`requires`で着き、コンテキストへ
      含めない文書（関係・トレースモデル §6.3）は、起点ワークスペースの文書でも`requires`だけを検査し、ほかのエッジは辿る（§4.2の2026-12-05の追記）。
    - :meth:`blocked_refines`: 起点ワークスペースの文書の、向きに反する`refines`（下方向の具体化で辿らないエッジ。§4.2の2026-12-05の追記）。
    """

    def __init__(
        self,
        active_ws_id: str,
        root_ws_id: str,
        local_id_indices: dict[str, dict[str, DocEntry]],
        local_stmt_indices: dict[str, dict[str, dict]],
        known_ws_ids: set[str],
        *,
        check_all: bool = False,
    ) -> None:
        self.active_ws_id = active_ws_id
        self.root_ws_id = root_ws_id
        self.local_id_indices = local_id_indices
        self.local_stmt_indices = local_stmt_indices
        self.known_ws_ids = known_ws_ids
        self.check_all = check_all
        self.direction_checked = direction_checked_for(None if check_all else active_ws_id)
        self.requires_errors = requires_direction_errors(
            active_ws_id, root_ws_id, local_id_indices, local_stmt_indices, known_ws_ids
        )
        #: ``(ビューの名前, id(元の索引)) -> (元の索引, ビュー)``。元の索引への参照を持ち、``id``の再利用で取り違えない。
        self._views: dict[tuple[str, int], tuple[dict, object]] = {}

    def rebind(
        self,
        local_id_indices: dict[str, dict[str, DocEntry]],
        local_stmt_indices: dict[str, dict[str, dict]],
        known_ws_ids: set[str],
    ) -> "DirectionScope":
        """同じ範囲で、別の索引（:mod:`bitz.dupclosure`の仮の索引）に対する検査を返す。"""

        return DirectionScope(
            self.active_ws_id, self.root_ws_id, local_id_indices, local_stmt_indices, known_ws_ids,
            check_all=self.check_all,
        )

    def _cached(self, name: str, id_index: dict, build):
        key = (name, id(id_index))
        hit = self._views.get(key)
        if hit is not None and hit[0] is id_index:
            return hit[1]
        value = build()
        self._views[key] = (id_index, value)
        return value

    def closure_index(self, id_index: dict[str, DocEntry]) -> dict[str, DocEntry]:
        return self._cached(
            "closure",
            id_index,
            lambda: direction_filtered_index(
                id_index, self.active_ws_id, self.root_ws_id, self.local_id_indices, self.local_stmt_indices,
                self.known_ws_ids, direction_checked=self.direction_checked,
            ),
        )

    def requires_only_index(self, id_index: dict[str, DocEntry]) -> dict[str, DocEntry]:
        return self._cached(
            "requires",
            id_index,
            lambda: direction_filtered_index(
                id_index, self.active_ws_id, self.root_ws_id, self.local_id_indices, self.local_stmt_indices,
                self.known_ws_ids, direction_checked=_requires_only,
            ),
        )

    def blocked_refines(self, id_index: dict[str, DocEntry]) -> dict[str, tuple[DocEntry, list[tuple[str, str]]]]:
        """起点ワークスペースの文書（修飾のないキー）のうち、向きに反する`refines`を持つものを
        ``キー -> (向きに反する`refines`だけを宣言したビュー, [(宣言どおりの参照, 参照先のワークスペースID), ...])``で返す。"""

        return self._blocked(id_index, "refines")

    def blocked_supersedes(self, id_index: dict[str, DocEntry]) -> dict[str, tuple[DocEntry, list[tuple[str, str]]]]:
        """起点ワークスペースの文書のうち、向きに反する`supersedes`（置換の後継を逆向きに探す参照）を持つもの。形は :meth:`blocked_refines` と同じ。"""

        return self._blocked(id_index, "supersedes")

    def _blocked(self, id_index: dict[str, DocEntry], relation: str) -> dict[str, tuple[DocEntry, list[tuple[str, str]]]]:
        def build() -> dict[str, tuple[DocEntry, list[tuple[str, str]]]]:
            out: dict[str, tuple[DocEntry, list[tuple[str, str]]]] = {}
            for key, entry in id_index.items():
                if parse_qualified(key) is not None:
                    continue
                fm = entry.frontmatter
                relations_raw = fm.get("relations") if isinstance(fm, dict) else None
                if not isinstance(relations_raw, dict):
                    continue
                refs = relations_raw.get(relation)
                if not isinstance(refs, list) or not refs:
                    continue
                violating = _violating_refs(
                    entry, self.active_ws_id, relation, refs, self.root_ws_id,
                    self.local_id_indices, self.local_stmt_indices, self.known_ws_ids,
                )
                if not violating:
                    continue
                kept = [(refs[idx], target_ws_id) for idx, target_ws_id in violating]
                new_fm = dict(fm)
                new_fm["relations"] = {relation: [ref for ref, _ws in kept]}
                out[key] = (replace(entry, frontmatter=new_fm, declared_requires=None), kept)
            return out

        return self._cached(f"blocked-{relation}", id_index, build)

    def refines_error(self, doc_key: str, ref: str, target_ws_id: str, relation: str = "refines") -> dict:
        """閉包の外の起点ワークスペースの文書の、辿らない向きに反する`refines`（下方向の具体化）または`supersedes`（置換の後継を
        逆向きに探す参照）の誤り（`targetexpand`の展開の誤りの形）。"""

        return {
            "code": "SPEC-MULTI-DIRECTION-001",
            "severity": "error",
            "resultStatus": "failed",
            "summary": messages.multi_direction_relation(self.active_ws_id == self.root_ws_id, target_ws_id, relation),
            "suggestedAction": messages.MULTI_DIRECTION_SUGGESTED_ACTION,
            "doc_id": doc_key,
            "key": f"relations.{relation}",
            "evidence": ref,
        }


def requires_only_cycle_docs(check_only: Iterable[str], active_ws_id: str, id_index: dict[str, DocEntry]) -> frozenset:
    """循環の検査で`requires`だけの向きを検査する文書（``"ws::localId"``）。

    `verify`の起点のTASKの`requires`で着き、コンテキストへ含めない文書（``check_only``。統合索引のキー）のうち、作業ワークスペースの文書で、
    `requires`以外の強い関係を宣言するものだけを返す（他のワークスペースの文書は、もともと`requires`だけを検査する。複合ワークスペース仕様 §4.2の
    2026-12-05の追記）。
    """

    out: set[str] = set()
    for key in check_only:
        ws_id, local_id = _source_workspace(key, active_ws_id)
        entry = id_index.get(key)
        if ws_id != active_ws_id or entry is None or not isinstance(entry.frontmatter, dict):
            continue
        relations_raw = entry.frontmatter.get("relations")
        if isinstance(relations_raw, dict) and any(relations_raw.get(r) for r in _STRONG_RELATIONS if r != "requires"):
            out.add(f"{ws_id}::{local_id}")
    return frozenset(out)
