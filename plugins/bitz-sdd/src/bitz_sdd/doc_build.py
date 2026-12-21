"""`bitz-sdd doc build` / `--check` の実行（spec/13_doc_build.md §1、§3、§6、§7）。"""

from __future__ import annotations

import json
import os
import stat
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import __version__, core, coreindex
from bitz_sdd.coredocs import read_core_text
from bitz_sdd.diagnostics import STATUS_EXIT, Collector, lint_status
from bitz_sdd.doc_config import DocConfig, load_doc_config, superseded_qualified_ids, validate_doc_config_refs
from bitz_sdd.doc_render import WorkspaceDocInput, build_doc_ir, build_multi_doc_ir, render_all, render_multi_all
from bitz_sdd.glossary_rules import scan_glossary
from bitz_sdd.notes import scan_notes
from bitz_sdd.plans import scan_plans
from bitz_sdd.records import RecordInvalid, RecordMissing, open_regular
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import Body, normalize_newlines
from bitz_sdd.workspace import resolve_doc_workspace

DOC_BUILD_OPERATION = "doc-build"
MANIFEST_SCHEMA_VERSION = "1.0"
GENERATOR_NAME = "bitz-sdd"
INDEX_REQUIRED = "doc build には Core 1.1 以上の文書索引（bitz index）が要る"


@dataclass
class DocBuildOutcome:
    result: dict[str, Any]
    exit_code: int


def _outcome(
    collector: Collector,
    status: str,
    check_only: bool,
    output_dir: str | None,
    written: list[str] | None = None,
    unchanged: list[str] | None = None,
    deleted: list[str] | None = None,
) -> DocBuildOutcome:
    result = {
        "schemaVersion": "1.0",
        "tool": "bitz-sdd",
        "toolVersion": __version__,
        "operation": DOC_BUILD_OPERATION,
        "status": status,
        "checkOnly": check_only,
        "outputDir": output_dir,
        "written": written if written is not None else [],
        "unchanged": unchanged if unchanged is not None else [],
        "deleted": deleted if deleted is not None else [],
        "diagnostics": collector.as_json(),
    }
    return DocBuildOutcome(result=result, exit_code=STATUS_EXIT[status])


def _read_core_document(
    schemas: Schemas,
    root: Path,
    item: coreindex.IndexDocument,
    collector: Collector,
    *,
    diag_path: str | None = None,
) -> tuple[Body, dict[str, Any]] | None:
    """Core 文書の本文を読む。読めないか id/status が索引と違えば EXT-INPUT-CHANGED（13_doc_build §1.2 の6・§7.2 の5）。"""
    parts = tuple(item.path.split("/"))
    read = None
    if all(part not in ("", ".", "..") for part in parts):
        try:
            with open_regular(root, parts) as stream:
                read = read_core_text(stream.read())
        except (RecordMissing, RecordInvalid, OSError):
            read = None
    if read is None or read.frontmatter.get("id") != item.id or read.frontmatter.get("status") != item.status:
        collector.add(
            "EXT-INPUT-CHANGED",
            diag_path if diag_path is not None else item.path,
            "Core の索引を読んだ後に文書が変わったか読めないため、ドキュメント生成を停止する",
        )
        return None
    return read.body(schemas), read.frontmatter


def _has_marker(data: bytes, marker: str) -> bool:
    """UTF-8 として読め、LF 正規化後の 1 行目が生成マーカーと一致するか。"""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    normalized = normalize_newlines(text)
    first_line = normalized.split("\n", 1)[0]
    return first_line == marker


def _check_output_dir_safety(root: Path, output_dir: str) -> tuple[bool, bool]:
    """出力先までのパスが安全か検査する。

    Returns:
        (safe, exists): safe が False ならシンボリックリンクまたは通常ファイルとの衝突。
        exists は出力先ディレクトリが既に存在するか。
    """
    parts = tuple(output_dir.split("/"))
    current = root
    for component in parts:
        current = current / component
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            return True, False
        except OSError:
            return False, False
        if not stat.S_ISDIR(info.st_mode):
            return False, False
    return True, True


def _inspect_rel_path(output_root: Path, rel_path: str) -> tuple[str, Path]:
    """`<outputDir>` 相対パスの現在の状態を lstat で検査する。

    Returns:
        ("missing" | "regular" | "conflict", target_path)
    """
    parts = tuple(rel_path.split("/"))
    current = output_root
    for component in parts[:-1]:
        current = current / component
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            return "missing", output_root.joinpath(*parts)
        except OSError:
            return "conflict", output_root.joinpath(*parts)
        if not stat.S_ISDIR(info.st_mode):
            return "conflict", output_root.joinpath(*parts)
    target = current / parts[-1]
    try:
        info = os.lstat(target)
    except FileNotFoundError:
        return "missing", target
    except OSError:
        return "conflict", target
    if stat.S_ISREG(info.st_mode):
        return "regular", target
    return "conflict", target


def _load_existing_manifest(
    output_root: Path,
    output_dir: str,
    schemas: Schemas,
    collector: Collector,
) -> set[str] | None:
    """既存の管理マニフェストを読む。存在しなければ空集合、不正なら診断を追加して None。"""
    manifest_name = schemas.doc_manifest_file_name
    manifest_rel = f"{output_dir}/{manifest_name}"
    manifest_path = output_root / manifest_name
    try:
        info = os.lstat(manifest_path)
    except FileNotFoundError:
        return set()
    except OSError as error:
        collector.add("DOC-MANIFEST-INVALID", manifest_rel, f"管理マニフェストを読めない: {error}")
        return None
    if not stat.S_ISREG(info.st_mode):
        collector.add("DOC-MANIFEST-INVALID", manifest_rel, "管理マニフェストが通常ファイルでない")
        return None
    try:
        text = manifest_path.read_bytes().decode("utf-8")
        data = json.loads(text)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        collector.add("DOC-MANIFEST-INVALID", manifest_rel, f"管理マニフェストを UTF-8 JSON として読めない: {error}")
        return None
    errors = sorted(
        schemas.doc_manifest_validator.iter_errors(data),
        key=lambda e: ([str(part) for part in e.absolute_path], e.message),
    )
    if errors:
        first = errors[0]
        where = "/".join(str(part) for part in first.absolute_path) or "(トップレベル)"
        collector.add("DOC-MANIFEST-INVALID", manifest_rel, f"管理マニフェストがスキーマに合わない: {where}: {first.message}")
        return None
    return set(data["files"])


def _manifest_exists(root: Path, output_dir: str, manifest_name: str) -> bool:
    """出力先に既存の管理マニフェスト（何らかのエントリ）が存在するか（DOC-BUILD-EMPTY 判定用）。"""
    safe, exists = _check_output_dir_safety(root, output_dir)
    if not safe or not exists:
        return False
    manifest_path = root.joinpath(*output_dir.split("/"), manifest_name)
    try:
        os.lstat(manifest_path)
        return True
    except OSError:
        return False


def _cleanup_empty_dirs(output_root: Path, deleted: list[str]) -> None:
    """削除されたファイルの親ディレクトリが空になっていれば `<outputDir>` より下の範囲で削除する。"""
    dirs: set[Path] = set()
    for rel_path in deleted:
        parent = (output_root.joinpath(*rel_path.split("/"))).parent
        while parent != output_root and output_root in parent.parents:
            dirs.add(parent)
            parent = parent.parent
    # 深いディレクトリから順に rmdir
    for directory in sorted(dirs, key=lambda p: len(p.parts), reverse=True):
        try:
            directory.rmdir()
        except OSError:
            pass


def _paths_overlap_nfc(path_a: str, path_b: str) -> bool:
    """Unicode NFC 正規化・`/` 区切りのセグメント単位で一致または双方向包含関係にあるか（13_doc_build §7.2 の7）。"""
    segs_a = tuple(unicodedata.normalize("NFC", part) for part in path_a.split("/"))
    segs_b = tuple(unicodedata.normalize("NFC", part) for part in path_b.split("/"))
    common = min(len(segs_a), len(segs_b))
    return segs_a[:common] == segs_b[:common]


def _apply_or_check_output(
    root: Path,
    output_dir: str,
    generated: dict[str, bytes],
    check_only: bool,
    schemas: Schemas,
    collector: Collector,
) -> DocBuildOutcome:
    """安全共存検査・差分判定・出力または --check を実行する（13_doc_build §1.2 の8〜9・§3・§7.2 の7〜8）。"""
    safe, output_exists = _check_output_dir_safety(root, output_dir)
    if not safe:
        collector.add(
            "DOC-BUILD-CONFLICT",
            output_dir,
            "出力先またはその途中のパスにシンボリックリンクまたは通常ファイルが存在する",
        )
        return _outcome(collector, "failed", check_only, output_dir)

    output_root = root.joinpath(*output_dir.split("/"))
    previous_files: set[str]
    if output_exists:
        loaded_manifest = _load_existing_manifest(output_root, output_dir, schemas, collector)
        if loaded_manifest is None:
            return _outcome(collector, "failed", check_only, output_dir)
        previous_files = loaded_manifest
    else:
        previous_files = set()

    written: list[str] = []
    unchanged: list[str] = []
    deleted: list[str] = []
    has_conflict = False
    marker = schemas.doc_generated_marker

    for rel_path in sorted(generated):
        new_bytes = generated[rel_path]
        if not output_exists:
            written.append(rel_path)
            continue
        state, target = _inspect_rel_path(output_root, rel_path)
        if state == "missing":
            written.append(rel_path)
        elif state == "conflict":
            has_conflict = True
            collector.add(
                "DOC-BUILD-CONFLICT",
                f"{output_dir}/{rel_path}",
                "出力先にディレクトリ・シンボリックリンク・途中の障害物があるため上書きできない",
            )
        else:
            try:
                existing_bytes = target.read_bytes()
            except OSError as error:
                has_conflict = True
                collector.add("DOC-BUILD-CONFLICT", f"{output_dir}/{rel_path}", f"既存ファイルを読めない: {error}")
                continue
            if rel_path in previous_files and _has_marker(existing_bytes, marker):
                if existing_bytes == new_bytes:
                    unchanged.append(rel_path)
                else:
                    written.append(rel_path)
            else:
                has_conflict = True
                collector.add(
                    "DOC-BUILD-CONFLICT",
                    f"{output_dir}/{rel_path}",
                    "管理マニフェスト未登録または先頭生成マーカーのない既存ファイルと衝突した",
                )

    for rel_path in sorted(previous_files - set(generated)):
        if not output_exists:
            continue
        state, target = _inspect_rel_path(output_root, rel_path)
        if state == "missing":
            continue
        if state == "conflict":
            has_conflict = True
            collector.add(
                "DOC-BUILD-CONFLICT",
                f"{output_dir}/{rel_path}",
                "削除対象パスがディレクトリ・シンボリックリンク等になっているため削除できない",
            )
            continue
        try:
            existing_bytes = target.read_bytes()
        except OSError as error:
            has_conflict = True
            collector.add("DOC-BUILD-CONFLICT", f"{output_dir}/{rel_path}", f"削除対象ファイルを読めない: {error}")
            continue
        if _has_marker(existing_bytes, marker):
            deleted.append(rel_path)
        else:
            has_conflict = True
            collector.add(
                "DOC-BUILD-CONFLICT",
                f"{output_dir}/{rel_path}",
                "削除対象ファイルから先頭生成マーカーが消されているため削除できない",
            )

    if has_conflict:
        return _outcome(collector, "failed", check_only, output_dir)

    if check_only:
        stale_paths = sorted(set(written) | set(deleted))
        if stale_paths:
            for rel_path in stale_paths:
                collector.add(
                    "DOC-BUILD-STALE",
                    f"{output_dir}/{rel_path}",
                    "生成物が最新でない（追加・変更・削除の差分がある）",
                )
            return _outcome(collector, "failed", True, output_dir, written, unchanged, deleted)
        return _outcome(collector, lint_status(collector), True, output_dir, written, unchanged, deleted)

    output_root.mkdir(parents=True, exist_ok=True)
    for rel_path in written:
        target = output_root.joinpath(*rel_path.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(generated[rel_path])
    for rel_path in deleted:
        target = output_root.joinpath(*rel_path.split("/"))
        target.unlink()
    if deleted:
        _cleanup_empty_dirs(output_root, deleted)

    manifest_data = {
        "schemaVersion": MANIFEST_SCHEMA_VERSION,
        "generator": GENERATOR_NAME,
        "files": sorted(generated),
    }
    manifest_bytes = (json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (output_root / schemas.doc_manifest_file_name).write_bytes(manifest_bytes)

    return _outcome(collector, lint_status(collector), False, output_dir, written, unchanged, deleted)


def _run_single_doc_build(
    root: Path,
    check_only: bool,
    schemas: Schemas,
    environment: Mapping[str, str],
    collector: Collector,
) -> DocBuildOutcome:
    """単一ワークスペースの `doc build` 手順 2〜9（13_doc_build §1.2）。"""
    # 2. Core 互換確認
    argv = core.compatible_core(environment, root, collector)
    if argv is None:
        return _outcome(collector, "error", check_only, None)

    # 3. Core 検査
    if not core.check_result(argv, root, None):
        collector.add("EXT-CORE-CHECK-FAILED", None, "Core の check --full が通過状態でない")
        return _outcome(collector, "failed", check_only, None)

    # 4. Core 文書索引
    index = coreindex.read_index(schemas, argv, root, detailed=True)
    if index.state == coreindex.UNAVAILABLE:
        collector.add("EXT-CORE-INDEX-UNAVAILABLE", None, f"{index.reason}。{INDEX_REQUIRED}")
        return _outcome(collector, "error", check_only, None)
    if index.state == coreindex.FAILED:
        collector.add("EXT-CORE-INDEX-FAILED", None, f"{index.reason}。Core の index が通過状態でない")
        return _outcome(collector, "failed", check_only, None)

    # 5. 章立てマニフェストの読込み・検査
    config, config_diags = load_doc_config(root, schemas)
    collector.extend(config_diags)
    if config.present and config.usable:
        validate_doc_config_refs(root, schemas, config, index.documents, collector)
    if collector.has_severity("error"):
        return _outcome(collector, "failed", check_only, None)

    output_dir = config.output_dir

    # 6. 拡張文書・用語集の読込みと入力変更検出
    core_entries: list[tuple[coreindex.IndexDocument, Body, dict[str, Any]]] = []
    input_changed = False
    for index_doc in index.documents:
        loaded = _read_core_document(schemas, root, index_doc, collector)
        if loaded is None:
            input_changed = True
        else:
            core_entries.append((index_doc, loaded[0], loaded[1]))
    if input_changed:
        return _outcome(collector, "failed", check_only, output_dir)

    notes_scan = scan_notes(root, schemas)
    usable_notes = [note for note in notes_scan.notes if note.usable and note.document is not None]
    plans_scan = scan_plans(root, schemas)
    usable_plans = [plan for plan in plans_scan.documents if plan.usable and plan.readable]
    glossary_scan = scan_glossary(root, schemas)
    usable_glossary = list(glossary_scan.files)

    # 空ワークスペース保護（DOC-BUILD-EMPTY）
    if (
        not index.documents
        and not usable_notes
        and not usable_plans
        and not usable_glossary
        and _manifest_exists(root, output_dir, schemas.doc_manifest_file_name)
    ):
        collector.add(
            "DOC-BUILD-EMPTY",
            f"{output_dir}/{schemas.doc_manifest_file_name}",
            "対象文書・用語集がいずれも 0 件であり既存の管理マニフェストが存在するため、全削除を防ぐため停止する",
        )
        return _outcome(collector, "failed", check_only, output_dir)

    # 7. Doc IR 構築と GFM 生成（メモリ上）
    ir = build_doc_ir(schemas, config, index.workspace_id, core_entries, usable_notes, usable_plans, usable_glossary)
    generated = render_all(ir)

    # 8〜9. 安全共存検査・差分判定・出力または鮮度検査
    return _apply_or_check_output(root, output_dir, generated, check_only, schemas, collector)


def _run_multi_doc_build(
    multi_root: Path,
    check_only: bool,
    schemas: Schemas,
    environment: Mapping[str, str],
    collector: Collector,
) -> DocBuildOutcome:
    """複合ワークスペースの `doc build` 手順 1〜8（13_doc_build §7.2）。"""
    # 1. Core 互換確認
    argv = core.compatible_core(environment, multi_root, collector)
    if argv is None:
        return _outcome(collector, "error", check_only, None)

    # 2. Core 全体検査
    if not core.check_all_workspaces_result(argv, multi_root):
        collector.add("EXT-CORE-CHECK-FAILED", None, "Core の check --all-workspaces が通過状態でない")
        return _outcome(collector, "failed", check_only, None)

    # 3. Core 全体文書索引
    index = coreindex.read_all_workspaces_index(schemas, argv, multi_root)
    if index.state == coreindex.UNAVAILABLE:
        collector.add("EXT-CORE-INDEX-UNAVAILABLE", None, f"{index.reason}。{INDEX_REQUIRED}")
        return _outcome(collector, "error", check_only, None)
    if index.state == coreindex.FAILED:
        collector.add("EXT-CORE-INDEX-FAILED", None, f"{index.reason}。Core の index --all-workspaces が通過状態でない")
        return _outcome(collector, "failed", check_only, None)

    # 4. 各ワークスペースの章立てマニフェストの読込み・検査（全ワークスペースを検査してから判定）
    docs_by_ws: dict[str, list[coreindex.IndexDocument]] = {ws.id: [] for ws in index.workspaces}
    for doc in index.documents:
        docs_by_ws[doc.workspace_id].append(doc)
    superseded_keys = superseded_qualified_ids(schemas.doc_active_book_statuses, index.documents)

    configs_by_ws: dict[str, DocConfig] = {}
    for ws in index.workspaces:
        ws_root = multi_root if ws.path == "." else multi_root.joinpath(*ws.path.split("/"))
        config_diag_path = schemas.doc_config_path if ws.path == "." else f"{ws.path}/{schemas.doc_config_path}"
        ws_config, config_diags = load_doc_config(ws_root, schemas, config_diag_path=config_diag_path)
        collector.extend(config_diags)
        configs_by_ws[ws.id] = ws_config
        if ws_config.present and ws_config.usable:
            ws_superseded = {doc_id for w_id, doc_id in superseded_keys if w_id == ws.id}
            validate_doc_config_refs(
                ws_root,
                schemas,
                ws_config,
                docs_by_ws[ws.id],
                collector,
                config_diag_path=config_diag_path,
                superseded_override=ws_superseded,
            )
    if collector.has_severity("error"):
        return _outcome(collector, "failed", check_only, None)

    root_ws = index.workspaces[0]
    root_config = configs_by_ws[root_ws.id]
    output_dir = root_config.output_dir

    # 5. 各ワークスペースの拡張文書・用語集の読込みと入力変更検出
    ws_inputs: list[WorkspaceDocInput] = []
    input_changed = False
    total_items = 0
    for ws in index.workspaces:
        ws_root = multi_root if ws.path == "." else multi_root.joinpath(*ws.path.split("/"))
        ws_docs = docs_by_ws[ws.id]
        core_entries: list[tuple[coreindex.IndexDocument, Body, dict[str, Any]]] = []
        for index_doc in ws_docs:
            diag_path = index_doc.path if ws.path == "." else f"{ws.path}/{index_doc.path}"
            loaded = _read_core_document(schemas, ws_root, index_doc, collector, diag_path=diag_path)
            if loaded is None:
                input_changed = True
            else:
                core_entries.append((index_doc, loaded[0], loaded[1]))
        notes_scan = scan_notes(ws_root, schemas)
        usable_notes = [note for note in notes_scan.notes if note.usable and note.document is not None]
        plans_scan = scan_plans(ws_root, schemas)
        usable_plans = [plan for plan in plans_scan.documents if plan.usable and plan.readable]
        glossary_scan = scan_glossary(ws_root, schemas)
        usable_glossary = list(glossary_scan.files)
        total_items += len(ws_docs) + len(usable_notes) + len(usable_plans) + len(usable_glossary)
        ws_inputs.append(
            WorkspaceDocInput(
                workspace_id=ws.id,
                workspace_path=ws.path,
                config=configs_by_ws[ws.id],
                core_entries=core_entries,
                notes=usable_notes,
                plans=usable_plans,
                glossary_files=usable_glossary,
            )
        )
    if input_changed:
        return _outcome(collector, "failed", check_only, output_dir)

    if total_items == 0 and _manifest_exists(multi_root, output_dir, schemas.doc_manifest_file_name):
        collector.add(
            "DOC-BUILD-EMPTY",
            f"{output_dir}/{schemas.doc_manifest_file_name}",
            "全ワークスペースの対象文書・用語集がいずれも 0 件であり既存の管理マニフェストが存在するため、全削除を防ぐため停止する",
        )
        return _outcome(collector, "failed", check_only, output_dir)

    # 6. 複合 Doc IR 構築と GFM 生成（メモリ上）
    multi_ir = build_multi_doc_ir(schemas, output_dir, root_config, ws_inputs)
    generated = render_multi_all(multi_ir)

    # 7. 既存管理マニフェスト読込みより前に、ルート outputDir とメンバー path の重なりを検査
    for ws in index.workspaces[1:]:
        if _paths_overlap_nfc(output_dir, ws.path):
            collector.add(
                "DOC-BUILD-CONFLICT",
                output_dir,
                f"出力先 {output_dir} がメンバーワークスペース {ws.id}（{ws.path}）と重なっている",
            )
            return _outcome(collector, "failed", check_only, output_dir)

    # 7後半〜8. 安全共存検査・差分判定・出力または鮮度検査
    return _apply_or_check_output(multi_root, output_dir, generated, check_only, schemas, collector)


def run_doc_build(
    start: Path,
    check_only: bool,
    schemas: Schemas,
    environment: Mapping[str, str],
) -> DocBuildOutcome:
    """`bitz-sdd doc build` / `--check` を実行する（13_doc_build §1.2・§7.1〜§7.2）。"""
    collector = Collector(schemas)

    # 1. ワークスペース決定（単一・複合・入れ子・除外範囲）
    workspace = resolve_doc_workspace(start, schemas, collector)
    if workspace is None:
        return _outcome(collector, "error", check_only, None)
    if workspace.is_multi:
        return _run_multi_doc_build(workspace.root, check_only, schemas, environment, collector)
    return _run_single_doc_build(workspace.root, check_only, schemas, environment, collector)


def doc_build_text(result: dict[str, Any]) -> str:
    """`bitz-sdd doc build` の text 形式の出力（契約外）。"""
    mode = " --check" if result["checkOnly"] else ""
    lines = [f"bitz-sdd doc build{mode}: {result['status']}"]
    if result["outputDir"] is not None:
        lines.append(f"出力先: {result['outputDir']}")
        lines.append(
            f"結果: 更新 {len(result['written'])} 件、変更なし {len(result['unchanged'])} 件、削除 {len(result['deleted'])} 件"
        )
    if result["diagnostics"]:
        lines.append("診断:")
        for item in result["diagnostics"]:
            where = item["path"] if item["path"] is not None else "(パスなし)"
            if item["line"] is not None:
                where = f"{where}:{item['line']}"
            lines.append(f"  {item['severity']} {item['code']} {where}: {item['message']}")
    return "\n".join(lines) + "\n"
