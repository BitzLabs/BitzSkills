"""`bitz context`操作（`03_操作仕様/01_context.md`）。

Step 3のフェーズ3Bで単一ワークスペースを実装した。Step 5Cで複合ワークスペース（`02_仕様文書モデル/05_複合ワークスペース仕様.md`
§3・§4・§6、`00_共通契約/03_コンテキストのハッシュ値の正規化仕様.md`）を追加する。`TargetExpansion(root, purpose)`
（`targetexpand.py`）を唯一の閉包契約として再利用し、コンテキスト一式（マニフェスト、制約台帳、
カバレッジ、コンテキストのハッシュ値、提示形式）を組み立てる。

複合ワークスペースでは、起点の修飾子（`ws::local`）で起点ワークスペースを決定し（§3）、
`multirelate.build_multi_context`が返す統合索引（起点ワークスペース自身は非修飾、他のワークスペースは
`ws::local`の修飾エイリアス）で`TargetExpansion`をそのまま再利用する。内部計算（`context_documents`、
`roles`、`projection`の割当て、上限検査）は、起点ワークスペースが非修飾、他のワークスペースが修飾の内部表現の
まま単一ワークスペースと同じ経路で行い、出力を組み立てる最終段でだけ複合ワークスペースの正規形式（`ws::local`）へ
修飾する（`_canon`）。これにより単一ワークスペースの経路（`multi_active is False`）を変更しない。

既知の未対応: 他のワークスペース自身が宣言する**非修飾**の、同じワークスペース内の関係は、起点ワークスペースから見た
統合索引（自ワークスペースだけ非修飾のキー、他のワークスペースは修飾のキーだけ）では解決できない（Step 5Bの
`multirelate.py`と同じ制約。逆参照の走査と`TargetExpansion`が単一のフラットな索引を前提とするため）。
fixtureが要求する範囲（宣言する側が複合ワークスペースの正規形式で参照する、横断する関係）では問題にならない。
"""

from __future__ import annotations

import os
import time

from . import activews
from . import config as config_mod
from . import digest as digest_mod
from . import document as document_mod
from . import dupclosure
from . import gitutil
from . import limits as limits_mod
from . import messages
from . import multirelate
from . import multiws
from . import relations as relations_mod
from . import targetexpand
from .cliargs import ParsedArgs
from .document import DocEntry
from .resultmodel import EXIT_CODE_BY_STATUS, sort_diagnostics, status_from_diagnostics, worst_status
from .workspace import locate_workspace

_KIND_RANK = {"REQ": 0, "TECH": 1, "ADR": 2, "TASK": 3}
_KIND_LABEL = {"REQ": "requirement", "TECH": "technical", "ADR": "decision", "TASK": "task"}

DEFAULT_MAX_DOCUMENTS = 20
DEFAULT_MAX_BYTES = 131072
HARD_MAX_DOCUMENTS = 100
HARD_MAX_BYTES = 1024 * 1024
PROJECTION_HARD_LIMIT_BYTES = 1024 * 1024
DEFAULT_VERIFY_TIMEOUT = 300


def _null_first(value):
    return (0, "") if value is None else (1, value)


def _owner_of(doc_id: str, active_ws_id: str) -> str:
    """``doc_id``（統合索引の内部表現。非修飾＝作業ワークスペース自身、修飾＝他のワークスペース）の所有ワークスペースのID。"""

    q = multirelate.parse_qualified(doc_id)
    return q[0] if q is not None else active_ws_id


def _canon(ref: str, owner_ws_id: str) -> str:
    """``ref``を複合ワークスペースの正規形式（`ws::local`）へ修飾する。既に修飾済みならそのまま返す。"""

    q = multirelate.parse_qualified(ref)
    return ref if q is not None else f"{owner_ws_id}::{ref}"


def _normalize_frontmatter(entry: DocEntry, *, owner_ws_id: str | None = None) -> dict:
    """§3.1.1: `frontmatter`の完全な正規化（既定値を付けた全8キー）。

    ハッシュ値の正規化仕様 §2「3.文字正規化を適用する → 4.重複排除と並べ替えを正規化後の値へ適用する」の
    順序を守る。NFC・パスの区切り文字の変換より前に`sorted(set(...))`を行うと、正規化により初めて同一に
    なる値（例: NFCで合成する前後で異なるバイト列の同じ文字）が別の要素のまま残ってしまう。

    ``owner_ws_id``（複合ワークスペースのエントリを所有するワークスペースのID）を渡すと、`relations`と`tests[].covers`の
    各参照先を複合ワークスペースの正規形式へ展開する（ハッシュ値の正規化仕様 §3.1.1「参照先は複合ワークスペースの
    正規形式へ展開」）。単一ワークスペース（``owner_ws_id is None``）は従来どおり展開しない。
    """

    nfc = digest_mod.nfc
    fm = entry.frontmatter or {}
    relations_raw = fm.get("relations") or {}
    relations: dict[str, list[str]] = {}
    for key in digest_mod.RELATION_KEY_ORDER:
        vals = [nfc(v) for v in (relations_raw.get(key) or [])]
        if owner_ws_id is not None:
            vals = [_canon(v, owner_ws_id) for v in vals]
        relations[key] = sorted(set(vals))

    implements = sorted({digest_mod.to_slash(nfc(p)) for p in (fm.get("implements") or [])})
    changes = sorted({digest_mod.to_slash(nfc(p)) for p in (fm.get("changes") or [])})

    tests_raw = fm.get("tests") or []
    tests: list[dict] = []
    for t in tests_raw:
        path = digest_mod.to_slash(nfc(t.get("path")))
        covers = [nfc(c) for c in (t.get("covers") or [])]
        if owner_ws_id is not None:
            covers = [_canon(c, owner_ws_id) for c in covers]
        covers = sorted(set(covers))
        command_raw = t.get("command")
        command = nfc(command_raw) if command_raw is not None else None
        tests.append({"path": path, "covers": covers, "command": command})
    tests.sort(key=lambda t: (t["path"], _null_first(t["command"]), tuple(t["covers"])))

    verify_raw = fm.get("verify")
    verify = nfc(verify_raw) if isinstance(verify_raw, str) else verify_raw
    title_raw = fm.get("title")
    title = nfc(title_raw) if isinstance(title_raw, str) else title_raw

    doc_id = nfc(entry.doc_id)
    if owner_ws_id is not None:
        doc_id = _canon(doc_id, owner_ws_id)

    return {
        "id": doc_id,
        "title": title,
        "status": entry.status,
        "relations": relations,
        "implements": implements,
        "tests": tests,
        "verify": verify,
        "changes": changes,
    }


def _bundle_frontmatter(norm: dict) -> dict:
    """§5: コンテキスト一式の`documents[].frontmatter`。既定値（空配列・`null`）は省略する。"""

    out: dict = {"id": norm["id"], "title": norm["title"], "status": norm["status"]}
    rel_pruned = {k: v for k, v in norm["relations"].items() if v}
    if rel_pruned:
        out["relations"] = rel_pruned
    if norm["implements"]:
        out["implements"] = norm["implements"]
    if norm["tests"]:
        pruned_tests = []
        for t in norm["tests"]:
            pt = {"path": t["path"], "covers": t["covers"]}
            if t["command"] is not None:
                pt["command"] = t["command"]
            pruned_tests.append(pt)
        out["tests"] = pruned_tests
    if norm["verify"] is not None:
        out["verify"] = norm["verify"]
    if norm["changes"]:
        out["changes"] = norm["changes"]
    return out


def _digest_activation(d: dict) -> dict:
    text = d.get("text")
    if isinstance(text, str):
        text = digest_mod.nfc(text)
    return {"kind": d["kind"], "text": text}


def _bundle_activation(d: dict) -> dict:
    out = {"kind": d["kind"]}
    if d.get("text") is not None:
        out["text"] = d["text"]
    return out


def _digest_extensions(exts: list[dict]) -> list[dict]:
    nfc = digest_mod.nfc
    out = []
    for e in exts:
        value = e.get("value")
        if isinstance(value, str):
            value = nfc(value)
        out.append({"namespace": nfc(e["namespace"]), "term": nfc(e["term"]), "value": value})
    out.sort(key=lambda e: (e["namespace"], e["term"], _null_first(e["value"])))
    return out


def _digest_statement(stmt: dict, *, owner_ws_id: str | None = None) -> dict:
    nfc = digest_mod.nfc
    reason = stmt.get("reason")
    stmt_id = nfc(stmt["id"])
    if owner_ws_id is not None:
        stmt_id = _canon(stmt_id, owner_ws_id)
    return {
        "id": stmt_id,
        "actor": nfc(stmt["actor"]),
        "activation": _digest_activation(stmt["activation"]),
        "modality": stmt["modality"],
        "reason": nfc(reason) if isinstance(reason, str) else reason,
        "operation": _digest_activation(stmt["operation"]),
        "extensions": _digest_extensions(stmt.get("extensions") or []),
    }


def _strong_relations(
    entry: DocEntry,
    id_index: dict[str, DocEntry],
    statement_index: dict[str, dict],
    *,
    owner_ws_id: str | None = None,
) -> list[dict]:
    nfc = digest_mod.nfc
    out: set[tuple[str, str]] = set()
    relations_raw = (entry.frontmatter or {}).get("relations") or {}
    for relation in ("requires", "refines", "addresses", "supersedes"):
        for ref in relations_raw.get(relation) or []:
            target_entry, _target_doc_id = relations_mod.resolve_ref(ref, id_index, statement_index)
            if target_entry is not None:
                r = nfc(ref)
                if owner_ws_id is not None:
                    r = _canon(r, owner_ws_id)
                out.add((relation, r))
    return [{"relation": r, "target": t} for r, t in sorted(out)]


def _invocation_diag(code: str, severity: str, status: str, summary: str, argument: str) -> dict:
    return {
        "code": code,
        "severity": severity,
        "resultStatus": status,
        "summary": summary,
        "source": {"kind": "invocation", "argument": argument},
    }


def _file_diag(code: str, severity: str, status: str, summary: str, workspace_id, path: str, *, key: str | None = None) -> dict:
    src: dict = {"kind": "file", "workspaceId": workspace_id, "path": path}
    if key is not None:
        src["key"] = key
    return {"code": code, "severity": severity, "resultStatus": status, "summary": summary, "source": src}


def _empty_bundle(
    purpose: str, detail: str, workspace_id, workspace_path: str, roots: list[str], revision: dict | None = None
) -> dict:
    """早期に返すコンテキスト一式。`revision`は呼出し側が求めた値で、単一ワークスペースではGit不在とコミットのない
    リポジトリだけ`null`とする（結果・診断・終了コード §2）。"""

    empty_bucket = {"total": [], "addressed": [], "tested": [], "unaddressed": [], "untested": []}
    return {
        "schemaVersion": "1.0",
        "operation": "context",
        "status": "passed",
        "purpose": purpose,
        "workspace": {"id": workspace_id, "path": workspace_path},
        "roots": roots,
        "contextDigest": None,
        "revision": revision,
        "resolution": {"complete": False, "documentCount": 0, "unresolvedStrongRelations": 0},
        "projection": {"detail": detail, "expanded": []},
        "documents": [],
        "constraintLedger": {"statements": []},
        "coverage": {
            "must": dict(empty_bucket),
            "should": dict(empty_bucket),
            "may": dict(empty_bucket),
            "adjacent": [],
        },
        "durationMs": 0,
        "diagnostics": [],
    }


def _multi_augment(bundle: dict, workspace_id: str, workspace_path: str, revision: dict | None = None) -> dict:
    """複合ワークスペース（`multi_active`）の、早期に`return`するコンテキスト一式へ、必須の複合ワークスペース固有のフィールドを足す。

    到達ワークスペースが起点ワークスペース自身だけであることが確定している、早期に`return`する段（起点の未解決、
    上限超過、`--expect-digest`の不一致など）向け。横断エッジがまだ確定していない段では空配列にする。
    複合ワークスペースは全体事前検査でGitの境界を確定済みのため、`revision`を`null`へ縮退しない
    （`00_共通契約/01_結果・…§2`の複合ワークスペースの`check`と`verify`と同じ扱いを`context`にも適用する）。
    """

    bundle["resolution"]["workspaces"] = [{"id": workspace_id, "path": workspace_path}]
    bundle["resolution"]["crossWorkspaceEdges"] = []
    if revision is not None:
        bundle["revision"] = revision
    return bundle


def _resolve_command(name: str | None, config_raw: dict) -> dict | None:
    if name is None:
        return None
    resolved = (config_raw.get("_resolvedCommands") or {}).get(name)
    return resolved


def _referenced_command_names(entry: DocEntry) -> list[str]:
    """文書のテスト対応が参照するコマンド名を返す。`tests[].command`、なければ文書の`verify`の順で解決する
    （文書・フロントマター・状態仕様 §6。`verify`のテスト割当ての解決と同じ規則）。"""

    default = entry.frontmatter.get("verify")
    names: set[str] = set()
    for t in entry.frontmatter.get("tests") or []:
        if not isinstance(t, dict):
            continue
        name = t.get("command") or default
        if isinstance(name, str) and name:
            names.add(name)
    return sorted(names)


def digest_command_materials(doc_ids, id_index: dict[str, DocEntry], owner_of, resolve, timeout_for) -> tuple[list, list]:
    """ハッシュ値の材料の``commands``と``verifyTimeouts``を作る（正規化仕様 §3、`context` §6、複合ワークスペース仕様 §6）。

    収録したテスト割当て（コマンド名を解決でき、そのワークスペースの設定に定義があるもの）が参照するコマンドだけを
    ``(workspaceId, name)``の順で並べ、``verifyTimeouts``はそのテスト割当てを1件以上持つワークスペースだけを置く。
    `context --purpose verify`と`verify`で同じ関数を使い、両者のハッシュ値を一致させる。
    """

    pairs = {(owner_of(d), name) for d in doc_ids for name in _referenced_command_names(id_index[d])}
    commands: list[dict] = []
    workspaces: set[str] = set()
    for wid, name in sorted(pairs):
        resolved = resolve(wid, name)
        if resolved is None:
            continue
        workspaces.add(wid)
        commands.append({"workspaceId": wid, "name": name, "argv": list(resolved["argv"]), "cwd": resolved.get("cwd", ".")})
    timeouts = [{"workspaceId": wid, "timeoutSeconds": timeout_for(wid)} for wid in sorted(workspaces)]
    return commands, timeouts


def _merge_expansions(
    expansions: list, id_index: dict[str, DocEntry], statement_index: dict[str, dict], active_ws_id: str | None = None
):
    """複数の起点の`TargetExpansionResult`を和集合へ統合する（関係・トレースモデル §6.4末尾）。

    重複排除した後の各結果を統合し、`targetStatements`／`adjacentStatements`は
    `contextDocuments`の順（距離・種別の順REQ/TECH/ADR/TASK・ID辞書順）、行番号、IDの順で
    同じ順序規則を再適用する。1つの起点だけの呼び出しでも同じ経路を通る。複合ワークスペース（``active_ws_id``あり）では、
    IDの辞書順を出力と同じ修飾IDで比べる（関係・トレースモデル §7、複合ワークスペース仕様 §6）。
    """

    root_documents: set[str] = set()
    context_documents: set[str] = set()
    document_edges: dict[str, list[tuple[str, str]]] = {}
    document_distance: dict[str, int] = {}
    draft_advisory: set[str] = set()
    target_statements_set: set[str] = set()
    target_statements: list[str] = []
    adjacent_statements_set: set[str] = set()
    adjacent_statements: list[str] = []
    superseded_origin = None

    for exp in expansions:
        root_documents.update(exp.root_documents)
        context_documents.update(exp.context_documents)
        for doc_id, edges in exp.document_edges.items():
            bucket = document_edges.setdefault(doc_id, [])
            for e in edges:
                if e not in bucket:
                    bucket.append(e)
        for doc_id, dist in exp.document_distance.items():
            if doc_id not in document_distance or dist < document_distance[doc_id]:
                document_distance[doc_id] = dist
        draft_advisory |= exp.draft_advisory
        for s in exp.target_statements:
            if s not in target_statements_set:
                target_statements_set.add(s)
                target_statements.append(s)
        if len(expansions) == 1 and exp.superseded_origin is not None:
            superseded_origin = exp.superseded_origin

    for exp in expansions:
        for s in exp.adjacent_statements:
            if s in target_statements_set or s in adjacent_statements_set:
                continue
            adjacent_statements_set.add(s)
            adjacent_statements.append(s)

    def _sort_key(stmt_id: str):
        stmt = statement_index[stmt_id]
        doc_id = stmt["documentId"]
        dist = document_distance.get(doc_id, 0)
        kind_rank = _KIND_RANK[id_index[doc_id].kind]
        line = stmt.get("source", {}).get("line", 0)
        if active_ws_id is not None:
            return (dist, kind_rank, _canon(doc_id, active_ws_id), line, _canon(stmt_id, active_ws_id))
        return (dist, kind_rank, doc_id, line, stmt_id)

    target_statements.sort(key=_sort_key)
    adjacent_statements.sort(key=_sort_key)

    merged = targetexpand.TargetExpansionResult(
        root_documents=sorted(root_documents),
        context_documents=sorted(context_documents),
        target_statements=target_statements,
        adjacent_statements=adjacent_statements,
        document_edges=document_edges,
        document_distance=document_distance,
        draft_advisory=draft_advisory,
        superseded_origin=superseded_origin,
    )
    return merged


def assign_roles(expansion: targetexpand.TargetExpansionResult, id_index: dict[str, DocEntry]) -> dict[str, str]:
    """閉包の各文書の役割（`bitz context`仕様 §7）を割り当てる。`context`と`verify`の上限検査が共有する。"""

    root_id_set = set(expansion.root_documents)
    superseded_origin_id, superseded_successor_id = (
        expansion.superseded_origin if expansion.superseded_origin is not None else (None, None)
    )
    roles: dict[str, str] = {}
    for doc_id in expansion.context_documents:
        entry = id_index[doc_id]
        if doc_id == superseded_origin_id:
            # §6.1「5.」: 置換済みの起点は、役割を`root`から`advisory`へ差し替える。
            roles[doc_id] = "advisory"
        elif doc_id == superseded_successor_id:
            roles[doc_id] = "replacement"
        elif doc_id in root_id_set:
            roles[doc_id] = "root"
        elif doc_id in expansion.draft_advisory:
            roles[doc_id] = "advisory"
        elif entry.kind == "TASK":
            roles[doc_id] = "work"
        else:
            edge_relations = {rel for rel, _src in expansion.document_edges.get(doc_id, [])}
            if "refines" in edge_relations:
                roles[doc_id] = "refinement"
            elif entry.kind == "REQ":
                roles[doc_id] = "requirement"
            else:
                roles[doc_id] = "constraint"
    return roles


def projection_for(
    doc_id: str,
    use_detail: str,
    roles: dict[str, str],
    expansion: targetexpand.TargetExpansionResult,
    id_index: dict[str, DocEntry],
) -> str:
    """文書の提示形式（`full`・`normative`・`reference`、`bitz context`仕様 §5）を返す。`context`と`verify`の上限検査が共有する。"""

    if use_detail == "full":
        return "full"
    if use_detail == "compact":
        return "reference"
    role = roles[doc_id]
    if role == "advisory":
        return "reference"
    # 提示形式`full`にするのは、起点・TASK（役割`work`）・役割`replacement`・役割`requirement`・役割`constraint`の文書と、
    # それら以外の距離1の文書（`bitz context`仕様 §5）。役割`requirement`・`constraint`の文書を距離で
    # 提示形式`normative`へ落とさないのは、`requires`・`addresses`で到達したそれらの規範文が
    # `targetStatements`へ昇格せず制約台帳へ収録されないため（ADR-014の`Decision` 4）。
    if role in ("root", "work", "replacement", "requirement", "constraint"):
        return "full"
    if expansion.document_distance.get(doc_id, 0) <= 1:
        return "full"
    # 提示形式`normative`は本文を省き、規範文を制約台帳だけに残す。所有する規範文が1件でも対象規範文（制約台帳）にない
    # 文書を`normative`にすると、その`MUST`の文面が提示からも制約台帳からも失われる（ADR-014の`Decision`の4番目の項目）。
    # そのため、`normative`にできるのは、所有する規範文がすべて対象規範文に含まれる具体化文書だけとする（`bitz context`仕様 §5）。
    # 他のワークスペースの文書の規範文は、対象規範文と同じ`ws::local`の表現にそろえて比べる。
    if role == "refinement" and _statements_in_ledger(doc_id, expansion, id_index):
        return "normative"
    return "full"


def _statements_in_ledger(
    doc_id: str, expansion: targetexpand.TargetExpansionResult, id_index: dict[str, DocEntry]
) -> bool:
    entry = id_index[doc_id]
    prefix = doc_id.partition("::")[0] if "::" in doc_id else None
    target_statement_set = set(expansion.target_statements)
    return all(
        (f"{prefix}::{stmt['id']}" if prefix is not None else stmt["id"]) in target_statement_set
        for stmt in entry.statements
    )


def closure_limit_summary(
    expansion: targetexpand.TargetExpansionResult,
    id_index: dict[str, DocEntry],
    config_raw: dict,
    *,
    body_texts: dict[str, str] | None = None,
) -> str | None:
    """完全な閉包が上限（`bitz context`仕様 §8）を超えていれば、診断`CTX-LIMIT-001`の`summary`を返し、超えていなければ``None``を返す。

    上限は起点を所有するワークスペースの設定（``config_raw``の`context.maxDocuments`・`context.maxBytes`、絶対上限で頭打ち）、
    バイト数は詳細度`standard`の提示で測る（既定・設定・`--detail`に依存しない基準）。`context`と`verify`が共有する
    （`bitz verify`仕様 §4の1.）。``body_texts``は正規化した本文（``doc_id``ごと）で、省略すると必要な文書だけを求める。
    """

    context_documents = expansion.context_documents
    ctx_cfg = config_raw.get("context") or {}
    max_documents = min(ctx_cfg.get("maxDocuments", DEFAULT_MAX_DOCUMENTS), HARD_MAX_DOCUMENTS)
    max_bytes = min(ctx_cfg.get("maxBytes", DEFAULT_MAX_BYTES), HARD_MAX_BYTES)
    if len(context_documents) > max_documents:
        return messages.CTX_LIMIT_DOCUMENTS

    roles = assign_roles(expansion, id_index)

    def _body(doc_id: str) -> str:
        if body_texts is not None:
            return body_texts[doc_id]
        return digest_mod.normalize_body_text(id_index[doc_id].body or "")

    standard_bytes = sum(
        len(_body(d).encode("utf-8"))
        for d in context_documents
        if projection_for(d, "standard", roles, expansion, id_index) == "full"
    )
    if standard_bytes > max_bytes:
        return messages.CTX_LIMIT_BYTES
    return None


def run(parsed: ParsedArgs, cwd: str, env: dict[str, str]) -> tuple[dict, int]:
    """`bitz context`を実行する。設定の警告（`SPEC-CONFIG-UNKNOWN-001`、`SPEC-INPUT-BOM-001`。診断レジストリで全操作の
    `continue`）は、どの結果にも加える（設定を解釈できず停止した結果は、停止の経路で警告も返す）。"""

    sink: dict = {}
    result, _exit_code = _run(parsed, cwd, env, sink)
    warnings = [w.to_dict() for w in sink.get("config_warnings", [])]
    if warnings:
        result["diagnostics"] = sort_diagnostics(list(result.get("diagnostics") or []) + warnings)
        result["status"] = worst_status([result["status"]] + [w["resultStatus"] for w in warnings])
    return result, EXIT_CODE_BY_STATUS[result["status"]]


def _run(parsed: ParsedArgs, cwd: str, env: dict[str, str], sink: dict) -> tuple[dict, int]:
    started = time.monotonic_ns() // 1_000_000
    purpose = parsed.single.get("--purpose", "interpret")
    detail = parsed.single.get("--detail", "standard")
    expand_ids = sorted({digest_mod.nfc(e) for e in parsed.repeat.get("--expand", [])})
    expect_digest = parsed.single.get("--expect-digest")
    roots_raw = sorted({digest_mod.nfc(p) for p in parsed.positionals})

    git = gitutil.detect_git(cwd, env)
    loc = locate_workspace(cwd, git, env)
    requested_workspace = parsed.single.get("--workspace")

    # --- ワークスペースの決定（複合ワークスペース仕様 §3）。 ---------------------------------
    # 複合ワークスペースでは作業ワークスペースの非修飾IDも受け付けるため、修飾IDの起点がある
    # 場合だけでなく、リポジトリのルートがカタログを宣言している場合は事前検査を行う（`activews.select_active`）。
    # 単一ワークスペースは従来の軽量な経路のままとする。
    sel = activews.select_active("context", roots_raw, requested_workspace, cwd, git, env, loc)
    if sel.stop is not None:
        # 全体事前検査が非成功なら、到達ワークスペースを確定せず、単独の形（複合ワークスペース固有のフィールドなし）で返す。
        diags = sort_diagnostics(sel.stop.diagnostics)
        bundle = _empty_bundle(purpose, detail, sel.stop.workspace_id, sel.stop.rel_path, roots_raw)
        bundle["status"] = status_from_diagnostics(diags)
        bundle["revision"] = activews.current_revision(git, cwd, env, sel.stop)
        bundle["diagnostics"] = diags
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS[bundle["status"]]
    multi_pre = sel.pre
    loc = sel.loc
    workspace_path = sel.rel_path

    outcome: config_mod.ConfigOutcome | None = None
    if loc.config_path is not None:
        outcome = config_mod.read_config(loc.config_path)

    activews.check_requested_workspace("context", requested_workspace, outcome)

    # 設定がない、または不適合で同一性が確定しない場合は null（結果・診断・終了コード §2。`check`、`verify`と同じ）。
    workspace_id = outcome.workspace_id if outcome is not None else None

    multi_active = multi_pre is not None and multi_pre.ok

    # リポジトリのルート、`HEAD`、作業ツリーの状態を読めなければ`null`（ADR-084の決定3）。
    revision: dict | None = gitutil.operation_revision(git, cwd, env)

    if loc.config_path is None or outcome is None:
        # 設定ファイルがない（診断レジストリ`WORKSPACE-CONFIG-MISSING`。発生元は`environment`）。
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_raw, revision=revision)
        bundle["status"] = "blocked"
        bundle["diagnostics"] = [
            {
                "code": "SPEC-WORKSPACE-MISSING-001",
                "severity": "error",
                "resultStatus": "blocked",
                "summary": ".spec/bitz.yamlがありません",
                "source": {"kind": "environment", "component": "workspace", "identifier": "."},
            }
        ]
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS["blocked"]
    if outcome.stop or outcome.config is None:
        # 設定の構文、型、値の範囲、必須キー、メジャーバージョンなどの不適合（ワークスペース・設定仕様、`context` §6）。
        # ハッシュ値を計算する前に停止し、設定の検査の診断と警告をそのまま返す。
        diags = [d.to_dict() for d in outcome.diagnostics] + [d.to_dict() for d in outcome.warnings]
        worst = status_from_diagnostics(diags) if diags else "error"
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_raw, revision=revision)
        bundle["status"] = worst
        bundle["diagnostics"] = sort_diagnostics(diags)
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS[worst]
    sink["config_warnings"] = list(outcome.warnings)

    config_raw = outcome.config
    assert loc.root is not None

    # 上限は、単一ワークスペースでは作業ワークスペースの設定、複合ワークスペースではルートの設定から決める（安全な入出力・互換性 §4.1）。
    # `limits`はコンテキストのハッシュ値の材料に含めない（コンテキストのハッシュ値の正規化仕様 §3）。
    limits = limits_mod.for_workspace(
        config_raw, multi_pre.root_config if multi_pre is not None else None, multi_active=multi_active
    )
    catalog = document_mod.build_catalog(loc.root, workspace_id, limits=limits, qualify_summary_ids=multi_active)

    def _catalog_stop(diagnostics: list[config_mod.Diagnostic]) -> tuple[dict, int]:
        diags = [d.to_dict() for d in diagnostics]
        worst = status_from_diagnostics(diags)
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_raw, revision=revision)
        bundle["status"] = worst
        bundle["diagnostics"] = sort_diagnostics(diags)
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS[worst]

    if catalog.stopped:
        return _catalog_stop(catalog.diagnostics)

    # 閉包を作るときに辿る文書IDの重複を求めるための、ワークスペースごとのカタログの文書（関係・トレースモデル §5.1、確認事項C96）。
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
    else:
        id_index = relations_mod.build_id_index(catalog.entries)
        statement_index = relations_mod.build_statement_index(catalog.entries)
        local_id_indices = {workspace_id: id_index}
        local_stmt_indices = {workspace_id: statement_index}
        known_ws_ids = {workspace_id}

    # 複合ワークスペースの横断する参照の向き（複合ワークスペース仕様 §4.2、ADR-073）。起点ワークスペースの文書のすべてのエッジと、
    # 閉包に入った他のワークスペースの文書の`requires`のエッジの向きを検査し、違反のエッジ（`skip-edge`）は閉包で辿らない。
    # 単一ワークスペースでは、閉包を作る索引も``id_index``そのもので、向きを検査しない。
    # 閉包の索引のビューは`targetexpand.target_expansion`が``direction``から作る（下方向の具体化の向き、`verify`のTASK起点の範囲を含む）。
    root_ws_id: str | None = None
    direction: multirelate.DirectionScope | None = None
    direction_checked = None
    if multi_active:
        assert multi_pre is not None and multi_pre.root_id is not None
        root_ws_id = multi_pre.root_id
        direction = multirelate.DirectionScope(
            workspace_id, root_ws_id, local_id_indices, local_stmt_indices, known_ws_ids
        )
        direction_checked = direction.direction_checked

    def _lookup_key(raw: str) -> str:
        if multi_active:
            q = multirelate.parse_qualified(raw)
            if q is not None and q[0] == workspace_id:
                return q[1]
        return raw

    def _config_for(wid: str) -> dict:
        if wid == workspace_id:
            return config_raw
        cache = _config_for.__dict__.setdefault("_cache", {})
        if wid in cache:
            return cache[wid]
        assert multi_pre is not None
        cfg: dict = {}
        for w, root, _rel in multiws.ordered_workspaces(multi_pre):
            if w == wid:
                cfg_outcome = config_mod.read_config(os.path.join(root, ".spec", "bitz.yaml"))
                cfg = cfg_outcome.config or {}
                break
        cache[wid] = cfg
        return cfg

    roots_out = (
        sorted({_canon(_lookup_key(r), workspace_id) for r in roots_raw}) if multi_active else roots_raw
    )

    # --- 起点の解決 ---------------------------------------------------------
    missing = [r for r in roots_raw if _lookup_key(r) not in id_index and _lookup_key(r) not in statement_index]

    # 文書IDの重複のうち、閉包を作るときに辿るIDを、どの失敗の結果にも加える（関係・トレースモデル §5.1、確認事項C96）。起点のIDが重複して
    # 索引にない起点は`CTX-ROOT-MISSING-001`へ併記し、索引で解決できた起点は`related`の参照先を除く閉包で辿るIDを調べる。
    duplicates = dupclosure.tracker_for(
        {workspace_id: catalog.entries, **{wid: cat.entries for wid, cat in member_catalogs.items()}},
        workspace_id,
        multi_active,
        direction=direction,
    )
    duplicate_diags: list[dict] = []
    if duplicates is not None:
        origin_groups = [g for g in (duplicates.origin_group(r) for r in missing) if g is not None]
        resolved_keys = sorted({_lookup_key(r) for r in roots_raw if r not in set(missing)})
        duplicate_diags = duplicates.diagnostics(origin_groups + duplicates.traversed_by_roots(resolved_keys, purpose))

    if missing:
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_out, revision=revision)
        bundle["status"] = "failed"
        bundle["diagnostics"] = [
            _invocation_diag(
                "CTX-ROOT-MISSING-001", "error", "failed", messages.root_missing_explicit(m), m
            )
            for m in missing
        ]
        if duplicate_diags:
            bundle["diagnostics"] = sort_diagnostics(bundle["diagnostics"] + duplicate_diags)
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS["failed"]

    # 複数の起点: 各起点で`TargetExpansion`を実行し、正規IDの重複排除をした後の和集合を同じ順序規則で
    # 再構成する（context.md §2「複数の起点は重複排除し、正規IDの辞書順に正規化する」、
    # 関係・トレースモデル §6.4末尾「起点を正規ID化して重複を排除した後に各結果の和集合を取り、
    # 同じ順序の規則を再適用する」）。
    expansions: list[targetexpand.TargetExpansionResult] = []
    all_errors: list[dict] = []
    for r in roots_raw:
        key = _lookup_key(r)
        exp = targetexpand.target_expansion(
            key, purpose, id_index, statement_index, active_ws_id=workspace_id if multi_active else None,
            direction=direction,
        )
        if exp is None:
            # `missing`で存在確認済みのため通常到達しないが、念のため同じ診断コードで扱う。
            all_errors.append(
                {
                    "code": "CTX-ROOT-MISSING-001",
                    "severity": "error",
                    "resultStatus": "failed",
                    "summary": messages.root_missing_explicit(r),
                    "doc_id": None,
                    "root_arg": r,
                }
            )
            continue
        expansions.append(exp)
        # 複数の起点が同じ向きに反するエッジを返しても、1件にする（同じ原因から同義の診断を複数生成しない）。
        all_errors.extend(
            e for e in exp.errors if e.get("code") != "SPEC-MULTI-DIRECTION-001" or e not in all_errors
        )

    # --- 強い関係の解決検査（context.md §3「ID、型、状態、強い関係、循環を検査する」）。
    # 閉包内の文書が宣言する強い関係のうち、解決できないものが1件でもあれば、一部が欠けたコンテキスト一式を
    # 成功の結果として返さない（同 §3末尾）。複合ワークスペースでは修飾IDの解決の優先順位（関係・
    # トレースモデル §5.1）に従う`multirelate.field_diagnostics`を使い、起点ワークスペース自身が
    # 所有する完全解決の対象文書だけへ診断を生成する（複合ワークスペース仕様 §7「無関係なメンバーを
    # 完全検査しない」）。検査する文書は展開が返した範囲（``relation_scope``）で、状態の診断の有無によらず検査し、
    # 独立した元の原因として両方を返す（診断レジストリ）。
    relation_scope_ids: set[str] = set()
    for exp in expansions:
        relation_scope_ids |= set(exp.relation_scope or exp.context_documents)

    def _relation_diagnostics(scope_ids: set[str]) -> tuple[list, list]:
        """閉包の文書が宣言する関係の診断を、エラーと警告に分けて返す。

        警告は`related`の参照切れ（`SPEC-RELATION-ADVISORY-MISSING-001`、継続単位`skip-edge`）だけで、閉包を増やさないので
        コンテキストを失敗させず、通過状態の結果と、関係・状態・依存の診断による非成功の結果に加える（関係・トレースモデル §3、診断レジストリ。確認事項C78）。
        """
        if multi_active:
            scoped_entries = [e for e in relations_mod.valid_entries(catalog.entries) if e.doc_id in scope_ids]
            raw: list = []
            for e in scoped_entries:
                raw.extend(
                    multirelate.field_diagnostics(
                        e, workspace_id, local_id_indices, local_stmt_indices, known_ws_ids, root_ws_id=root_ws_id
                    )
                )
            # 循環は横断するエッジも含めたグラフ全体で判定し（関係・トレースモデル §4）、返す診断は閉包の文書が宣言する辺に絞る
            # （`context` §3「対象展開で完全解決する文書について検査する」。閉包の外の循環でコンテキストを失敗させない）。
            # 閉包に入った他のメンバーの文書が宣言する辺も含める（§6.3、`check`の完全検査と同じ範囲。確認事項C44）。
            cycle_entries_by_ws = {wid: list(idx.values()) for wid, idx in local_id_indices.items()}
            scoped_paths = multirelate.closure_paths_by_workspace(workspace_id, scoped_entries, scope_ids, local_id_indices)
            raw.extend(
                d
                for d in multirelate.global_cycle_diagnostics(
                    cycle_entries_by_ws, root_ws_id=root_ws_id, direction_checked=direction_checked,
                    # `verify`の起点のTASKの`requires`で着き、コンテキストへ含めない文書は`requires`だけを検査する（§4.2の2026-12-05の追記）。
                    requires_only_docs=frozenset().union(
                        *(multirelate.requires_only_cycle_docs(exp.check_only, workspace_id, id_index) for exp in expansions)
                    ),
                )
                if d.source.get("path") in scoped_paths.get(d.source.get("workspaceId"), set())
            )
        else:
            raw = relations_mod.check_relations(catalog.entries, workspace_id, source_ids=scope_ids)
        return [d for d in raw if d.severity == "error"], [d for d in raw if d.severity == "warning"]

    def _unresolved_count(diag_dicts: list[dict]) -> int:
        # 向きに反するエッジ（`SPEC-MULTI-DIRECTION-001`）も、参照先が存在しても閉包へ辿らない`skip-edge`のエッジとして数える
        # （型の不適合と同じ。複合ワークスペース仕様 §4.2）。循環は数えない。
        return len(
            [
                d for d in diag_dicts
                if d["code"] in ("SPEC-RELATION-MISSING-001", "CTX-RELATION-TYPE-001", "SPEC-MULTI-DIRECTION-001")
            ]
        )

    if all_errors:
        relation_error_diags, relation_warning_diags = _relation_diagnostics(relation_scope_ids)
        diags = [d.to_dict() for d in relation_error_diags + relation_warning_diags]
        for err in all_errors:
            if err.get("doc_id") is None:
                diags.append(
                    _invocation_diag(
                        err["code"], err["severity"], err["resultStatus"], err["summary"], err.get("root_arg", "")
                    )
                )
            else:
                doc_id = err["doc_id"]
                owner = _owner_of(doc_id, workspace_id) if multi_active else workspace_id
                doc_path = id_index[doc_id].path
                diag = _file_diag(
                    err["code"], err["severity"], err["resultStatus"], err["summary"], owner, doc_path,
                    key=err.get("key"),
                )
                if err.get("evidence") is not None:
                    diag["evidence"] = err["evidence"]
                if err.get("suggestedAction") is not None:
                    diag["suggestedAction"] = err["suggestedAction"]
                diags.append(diag)
        diags.extend(duplicate_diags)
        worst = status_from_diagnostics(diags)
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_out, revision=revision)
        bundle["status"] = worst
        bundle["diagnostics"] = sort_diagnostics(diags)
        bundle["resolution"]["unresolvedStrongRelations"] = _unresolved_count(diags)
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS[worst]

    expansion = _merge_expansions(
        expansions, id_index, statement_index, active_ws_id=workspace_id if multi_active else None
    )
    context_documents = expansion.context_documents

    relation_error_diags, relation_warning_diags = _relation_diagnostics(relation_scope_ids | set(context_documents))
    if relation_error_diags or duplicate_diags:
        diags = [d.to_dict() for d in relation_error_diags + relation_warning_diags] + duplicate_diags
        worst = status_from_diagnostics(diags)
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_out, revision=revision)
        bundle["status"] = worst
        bundle["diagnostics"] = sort_diagnostics(diags)
        bundle["resolution"]["unresolvedStrongRelations"] = _unresolved_count(diags)
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS[worst]

    body_texts: dict[str, str] = {
        doc_id: digest_mod.normalize_body_text(id_index[doc_id].body or "") for doc_id in context_documents
    }

    # --- 役割の割当て（§7）、上限検査（§8） ----------------------------------------
    root_id_set = set(expansion.root_documents)
    roles = assign_roles(expansion, id_index)

    def _projection_for(doc_id: str, use_detail: str) -> str:
        return projection_for(doc_id, use_detail, roles, expansion, id_index)

    # 閉包の規模は、詳細度`standard`での提示量（既定・設定に依存しない基準）で測る。
    limit_summary = closure_limit_summary(expansion, id_index, config_raw, body_texts=body_texts)

    if limit_summary is not None:
        summary = limit_summary
        root_owner = _owner_of(expansion.root_documents[0], workspace_id) if multi_active else workspace_id
        root_path = id_index[expansion.root_documents[0]].path
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_out, revision=revision)
        bundle["status"] = "blocked"
        bundle["diagnostics"] = [
            _file_diag("CTX-LIMIT-001", "error", "blocked", summary, root_owner, root_path)
        ]
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS["blocked"]

    # --- 制約台帳、カバレッジ（§6.4、関係・トレースモデル §8）。内部計算は起点ワークスペースが
    # 非修飾、他のワークスペースが修飾の内部表現のまま行い、出力へ組み立てる直前でだけ修飾する。 ---
    ledger_statements = []
    for stmt_id in expansion.target_statements:
        stmt = statement_index[stmt_id]
        out_id = _canon(stmt["id"], workspace_id) if multi_active else stmt["id"]
        out_doc_id = _canon(stmt["documentId"], workspace_id) if multi_active else stmt["documentId"]
        ledger_statements.append(
            {
                "id": out_id,
                "documentId": out_doc_id,
                "documentRole": roles.get(stmt["documentId"], "root"),
                "modality": stmt["modality"],
                "reason": stmt.get("reason"),
                "actor": stmt["actor"],
                "activation": _bundle_activation(stmt["activation"]),
                "operation": _bundle_activation(stmt["operation"]),
            }
        )

    def _decanon(s: str) -> str:
        # `total`は起点ワークスペースの内部表現（作業ワークスペース自身は修飾なし、他のワークスペースは修飾）のまま
        # 保つ（`statement_index`を参照するため）。宣言する側の`ref`は必ず複合ワークスペースの正規形式（`cref`、
        # 作業ワークスペースを指す場合も`"<active>::local"`）になるため、比較の直前にだけ作業
        # ワークスペース自身の修飾を外して内部表現へ揃える。
        prefix = f"{workspace_id}::"
        return s[len(prefix):] if multi_active and s.startswith(prefix) else s

    def _bucket(modality: str) -> dict:
        total = [s for s in expansion.target_statements if statement_index[s]["modality"] == modality]
        addressed_set: set[str] = set()
        for doc_id in context_documents:
            entry = id_index[doc_id]
            if entry.kind != "TASK":
                continue
            owner = _owner_of(doc_id, workspace_id) if multi_active else workspace_id
            for ref in (entry.frontmatter.get("relations") or {}).get("addresses") or []:
                cref = _decanon(_canon(ref, owner)) if multi_active else ref
                if cref in total:
                    addressed_set.add(cref)
        tested_set: set[str] = set()
        for doc_id in context_documents:
            entry = id_index[doc_id]
            owner = _owner_of(doc_id, workspace_id) if multi_active else workspace_id
            for t in (entry.frontmatter.get("tests") or []):
                for c in (t.get("covers") or []):
                    cref = _decanon(_canon(c, owner)) if multi_active else c
                    if cref in total:
                        tested_set.add(cref)
        addressed = [s for s in total if s in addressed_set]
        tested = [s for s in total if s in tested_set]
        unaddressed = [s for s in total if s not in addressed_set]
        untested = [s for s in total if s not in tested_set]
        return {"total": total, "addressed": addressed, "tested": tested, "unaddressed": unaddressed, "untested": untested}

    coverage = {
        "must": _bucket("MUST"),
        "should": _bucket("SHOULD"),
        "may": _bucket("MAY"),
        "adjacent": list(expansion.adjacent_statements),
    }

    def _summary_stmt_id(stmt_id: str) -> str:
        """診断の`summary`に差し込む規範文ID。複合ワークスペースでは作業ワークスペースの規範文も修飾する（`coverage`の出力と同じ形）。"""

        return _canon(stmt_id, workspace_id) if multi_active else stmt_id

    def _stmt_source(stmt_id: str) -> dict:
        doc_id = statement_index[stmt_id]["documentId"]
        owner = _owner_of(doc_id, workspace_id) if multi_active else workspace_id
        return {"kind": "file", "workspaceId": owner, "path": id_index[doc_id].path}

    coverage_diags: list[dict] = []
    if purpose == "implement":
        for modality_key, modality_label in (("must", "MUST"), ("should", "SHOULD")):
            for stmt_id in coverage[modality_key]["unaddressed"]:
                coverage_diags.append(
                    {
                        "code": "CTX-COVERAGE-TASK-001",
                        "severity": "warning",
                        "resultStatus": "passed_with_warnings",
                        "summary": messages.coverage_task_unaddressed(modality_label, _summary_stmt_id(stmt_id)),
                        "source": _stmt_source(stmt_id),
                    }
                )
        for stmt_id in coverage["must"]["untested"]:
            coverage_diags.append(
                {
                    "code": "CTX-COVERAGE-TEST-001",
                    "severity": "warning",
                    "resultStatus": "passed_with_warnings",
                    "summary": messages.coverage_test_untested("MUST", _summary_stmt_id(stmt_id)),
                    "source": _stmt_source(stmt_id),
                }
            )
        for stmt_id in coverage["should"]["untested"]:
            coverage_diags.append(
                {
                    "code": "CTX-COVERAGE-TEST-001",
                    "severity": "warning",
                    "resultStatus": "passed_with_warnings",
                    "summary": messages.coverage_test_untested("SHOULD", _summary_stmt_id(stmt_id)),
                    "source": _stmt_source(stmt_id),
                }
            )
    elif purpose == "verify":
        for stmt_id in coverage["must"]["untested"]:
            coverage_diags.append(
                {
                    "code": "CTX-COVERAGE-TEST-001",
                    "severity": "error",
                    "resultStatus": "blocked",
                    "summary": messages.coverage_test_untested("MUST", _summary_stmt_id(stmt_id)),
                    "source": _stmt_source(stmt_id),
                }
            )
        for stmt_id in coverage["should"]["untested"]:
            coverage_diags.append(
                {
                    "code": "CTX-COVERAGE-TEST-001",
                    "severity": "warning",
                    "resultStatus": "passed_with_warnings",
                    "summary": messages.coverage_test_untested("SHOULD", _summary_stmt_id(stmt_id)),
                    "source": _stmt_source(stmt_id),
                }
            )

    # --- 文書の一覧の診断（EARS-AIなど）: コンテキスト文書のものだけを含める -----------------
    catalog_diags: list[dict] = [d.to_dict() for d in relation_warning_diags]
    for doc_id in context_documents:
        entry = id_index[doc_id]
        for w in entry.warnings:
            catalog_diags.append(w.to_dict())

    all_diags = sort_diagnostics(catalog_diags + coverage_diags)
    status = status_from_diagnostics(all_diags)

    # --- 複合ワークスペース: 到達ワークスペースと`crossWorkspaceEdges`（複合ワークスペース仕様 §6）。 -----------
    reached_other: list[str] = []
    ws_path_by_id: dict[str, str] = {}
    cross_edges: list[dict] = []
    if multi_active:
        assert multi_pre is not None
        ws_path_by_id = {wid: relpath for wid, _root, relpath in multiws.ordered_workspaces(multi_pre)}
        reached_other = sorted({_owner_of(d, workspace_id) for d in context_documents} - {workspace_id})
        seen_edges: set[tuple[str, str, str]] = set()
        for doc_id in context_documents:
            owner = _owner_of(doc_id, workspace_id)
            entry = id_index[doc_id]
            for sr in _strong_relations(entry, id_index, statement_index, owner_ws_id=owner):
                rel, target_ref = sr["relation"], sr["target"]
                target_owner = multirelate.parse_qualified(target_ref)
                target_owner_id = target_owner[0] if target_owner is not None else owner
                if target_owner_id == owner:
                    continue
                source_qid = _canon(doc_id, workspace_id)
                key = (source_qid, rel, target_ref)
                if key in seen_edges:
                    continue
                seen_edges.add(key)
                cross_edges.append({"relation": rel, "source": source_qid, "target": target_ref})
        cross_edges.sort(key=lambda e: (e["source"], e["relation"], e["target"]))

    # --- ハッシュ値の材料（§3） -----------------------------------------------
    norm_frontmatters = {
        doc_id: _normalize_frontmatter(
            id_index[doc_id], owner_ws_id=(_owner_of(doc_id, workspace_id) if multi_active else None)
        )
        for doc_id in context_documents
    }

    # `commands`／`verifyTimeouts`は目的`verify`のコンテキスト一式だけが参照する（実行に使う実効設定であり、
    # 目的`interpret`・`implement`ではテストを実行しないため含めない）。
    verify_cfg = config_raw.get("verify") or {}
    timeout_seconds = verify_cfg.get("timeoutSeconds", DEFAULT_VERIFY_TIMEOUT)

    if multi_active:
        if purpose == "verify":
            commands_settings, verify_timeouts = digest_command_materials(
                context_documents,
                id_index,
                lambda d: _owner_of(d, workspace_id),
                lambda wid, name: (_config_for(wid).get("_resolvedCommands") or {}).get(name),
                lambda wid: (_config_for(wid).get("verify") or {}).get("timeoutSeconds", DEFAULT_VERIFY_TIMEOUT),
            )
        else:
            commands_settings, verify_timeouts = [], []
        settings_ws_ids = sorted(set(reached_other) | {workspace_id})
        settings_workspaces = []
        for wid in settings_ws_ids:
            cfg = _config_for(wid)
            settings_workspaces.append(
                {
                    "id": wid,
                    "schemaVersion": str(cfg.get("schemaVersion", "1.0")),
                    "earsAi": str(cfg.get("earsAi", "1.0")),
                    "language": str(cfg.get("language", "en")),
                }
            )
        top_workspaces = [{"id": workspace_id, "path": workspace_path}] + [
            {"id": w, "path": ws_path_by_id.get(w, ".")} for w in reached_other
        ]
    else:
        if purpose == "verify":
            commands_settings, verify_timeouts = digest_command_materials(
                context_documents,
                id_index,
                lambda d: workspace_id,
                lambda wid, name: _resolve_command(name, config_raw),
                lambda wid: timeout_seconds,
            )
        else:
            commands_settings, verify_timeouts = [], []
        settings_workspaces = [
            {
                "id": workspace_id,
                "schemaVersion": str(config_raw.get("schemaVersion", "1.0")),
                "earsAi": str(config_raw.get("earsAi", "1.0")),
                "language": str(config_raw.get("language", "en")),
            }
        ]
        top_workspaces = [{"id": workspace_id, "path": "."}]

    if multi_active:
        canon_to_internal = {_canon(d, workspace_id): d for d in context_documents}
        digest_doc_order = sorted(canon_to_internal)
    else:
        digest_doc_order = sorted(context_documents)
        canon_to_internal = {d: d for d in context_documents}

    digest_documents = []
    for cid in digest_doc_order:
        d = canon_to_internal[cid]
        entry = id_index[d]
        owner = _owner_of(d, workspace_id) if multi_active else workspace_id
        digest_documents.append(
            {
                "id": cid,
                "workspaceId": owner,
                "kind": _KIND_LABEL[entry.kind],
                "status": entry.status,
                "applicability": roles.get(d) if roles.get(d) in ("advisory", "replacement") else "applicable",
                "frontmatter": norm_frontmatters[d],
                "bodyText": body_texts[d],
                # 材料の規範文は、文書に書いた順ではなく`id`のコードポイント辞書順にする（コンテキストのハッシュ値の正規化仕様 §3）。
                "statements": sorted(
                    (_digest_statement(s, owner_ws_id=(owner if multi_active else None)) for s in entry.statements),
                    key=lambda stmt: stmt["id"],
                ),
                "strongRelations": _strong_relations(
                    entry, id_index, statement_index, owner_ws_id=(owner if multi_active else None)
                ),
            }
        )

    ctx_cfg = config_raw.get("context") or {}
    digest_materials = {
        "digestVersion": digest_mod.DIGEST_VERSION,
        "specSchemaVersion": str(config_raw.get("schemaVersion", "1.0")),
        "earsAiVersion": str(config_raw.get("earsAi", "1.0")),
        "resolverVersion": digest_mod.RESOLVER_VERSION,
        "purpose": purpose,
        "requestWorkspaceId": workspace_id,
        "roots": roots_out,
        "workspaces": top_workspaces,
        "documents": digest_documents,
        "crossWorkspaceEdges": cross_edges,
        "settings": {
            "workspaces": settings_workspaces,
            "context": {"maxDocuments": ctx_cfg.get("maxDocuments", DEFAULT_MAX_DOCUMENTS), "maxBytes": ctx_cfg.get("maxBytes", DEFAULT_MAX_BYTES)},
            "verifyTimeouts": verify_timeouts,
            "commands": commands_settings,
        },
    }
    context_digest = digest_mod.compute_digest(digest_materials)

    documents_sorted = sorted(
        context_documents,
        # 複合ワークスペースでは、IDの辞書順を出力と同じ修飾IDで比べる（関係・トレースモデル §7、複合ワークスペース仕様 §6）。
        key=lambda d: (
            expansion.document_distance.get(d, 0), _KIND_RANK[id_index[d].kind], _canon(d, workspace_id) if multi_active else d,
        ),
    )

    # --- 提示形式（`projection`）の割当て（§5） ------------------------------------------------
    projections = {doc_id: _projection_for(doc_id, detail) for doc_id in context_documents}

    expand_lookup = {_lookup_key(e): e for e in expand_ids} if multi_active else {e: e for e in expand_ids}
    bad_expand = [expand_lookup[k] for k in expand_lookup if k not in set(context_documents)]
    if bad_expand:
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_out, revision=revision)
        bundle["status"] = "failed"
        bundle["contextDigest"] = context_digest
        bundle["resolution"] = {
            "complete": True,
            "documentCount": len(context_documents),
            "unresolvedStrongRelations": 0,
        }
        bundle["diagnostics"] = [
            _invocation_diag(
                "CTX-PROJECTION-001", "error", "failed", messages.projection_outside(e), e
            )
            for e in bad_expand
        ]
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS["failed"]

    for e in expand_ids:
        projections[_lookup_key(e)] = "full"

    presented_bytes = sum(
        len(body_texts[d].encode("utf-8")) for d in context_documents if projections[d] == "full"
    )
    if presented_bytes > PROJECTION_HARD_LIMIT_BYTES:
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_out, revision=revision)
        bundle["status"] = "failed"
        bundle["contextDigest"] = context_digest
        bundle["resolution"] = {
            "complete": True,
            "documentCount": len(context_documents),
            "unresolvedStrongRelations": 0,
        }
        bundle["diagnostics"] = [
            _invocation_diag(
                "CTX-PROJECTION-LIMIT-001", "error", "failed", messages.projection_limit_exceeded(detail), "--detail"
            )
        ]
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS["failed"]

    if expect_digest is not None and expect_digest != context_digest:
        bundle = _empty_bundle(purpose, detail, workspace_id, workspace_path, roots_out, revision=revision)
        bundle["status"] = "blocked"
        bundle["contextDigest"] = context_digest
        bundle["resolution"] = {
            "complete": True,
            "documentCount": len(context_documents),
            "unresolvedStrongRelations": 0,
        }
        bundle["diagnostics"] = [
            _invocation_diag(
                "CTX-STALE-001", "error", "blocked", messages.CTX_STALE_MISMATCH, "--expect-digest"
            )
        ]
        if multi_active:
            bundle = _multi_augment(bundle, workspace_id, workspace_path, revision)
        bundle["durationMs"] = max(0, time.monotonic_ns() // 1_000_000 - started)
        return bundle, EXIT_CODE_BY_STATUS["blocked"]

    # --- `documents[]`の組み立て -----------------------------------------------
    documents_out = []
    for doc_id in documents_sorted:
        entry = id_index[doc_id]
        owner = _owner_of(doc_id, workspace_id) if multi_active else workspace_id
        projection = projections[doc_id]
        if doc_id in root_id_set:
            reached_by = ["root"]
        else:
            edges = expansion.document_edges.get(doc_id, [])
            if multi_active:
                reached_by = sorted({f"{rel}:{_canon(src, workspace_id)}" for rel, src in edges})
            else:
                reached_by = sorted({f"{rel}:{src}" for rel, src in edges})
        out_id = _canon(doc_id, workspace_id) if multi_active else doc_id
        doc_out: dict = {
            "id": out_id,
            "kind": _KIND_LABEL[entry.kind],
            "status": entry.status,
            "role": roles[doc_id],
            "path": entry.path,
            "projection": projection,
            "reachedBy": reached_by,
        }
        if multi_active:
            doc_out["workspaceId"] = owner
        if projection in ("full", "normative"):
            if multi_active:
                doc_out["statementRefs"] = [_canon(s["id"], owner) for s in entry.statements]
            else:
                doc_out["statementRefs"] = [s["id"] for s in entry.statements]
        if projection == "full":
            doc_out["frontmatter"] = _bundle_frontmatter(norm_frontmatters[doc_id])
            doc_out["bodyText"] = body_texts[doc_id]
        if projection == "reference":
            doc_out["expandable"] = True
        doc_out["untrustedText"] = True
        documents_out.append(doc_out)

    if multi_active:
        coverage_out = {
            modality: {k: [_canon(s, workspace_id) for s in v] for k, v in coverage[modality].items()}
            for modality in ("must", "should", "may")
        }
        coverage_out["adjacent"] = [_canon(s, workspace_id) for s in coverage["adjacent"]]
        expanded_out = sorted({_canon(_lookup_key(e), workspace_id) for e in expand_ids})
    else:
        coverage_out = coverage
        expanded_out = expand_ids

    resolution: dict = {
        "complete": True,
        "documentCount": len(context_documents),
        "unresolvedStrongRelations": 0,
    }
    if multi_active:
        resolution["workspaces"] = [{"id": workspace_id, "path": workspace_path}] + [
            {"id": w, "path": ws_path_by_id.get(w, ".")} for w in reached_other
        ]
        resolution["crossWorkspaceEdges"] = cross_edges

    result: dict = {
        "schemaVersion": "1.0",
        "operation": "context",
        "status": status,
        "purpose": purpose,
        "workspace": {"id": workspace_id, "path": workspace_path},
        "roots": roots_out,
        "contextDigest": context_digest,
        "revision": revision,
        "resolution": resolution,
        "projection": {"detail": detail, "expanded": expanded_out},
        "documents": documents_out,
        "constraintLedger": {"statements": ledger_statements},
        "coverage": coverage_out,
        "durationMs": max(0, time.monotonic_ns() // 1_000_000 - started),
        "diagnostics": all_diags,
    }
    return result, EXIT_CODE_BY_STATUS[status]
