"""リポジトリ自身の章立てマニフェストと隔離コピー上の `doc build` 安全共存・鮮度試験（REQ-015 AC-01・AC-02）。

`.spec/extensions/bitz-doc.yaml` の構成・`bitz-sdd lint` の通過（AC-01）、および
`.git/`・ルートおよび各プラグイン配下の `.venv/`・`.worktrees/` を除外した隔離複製上で
`bitz-sdd doc build` → `bitz-sdd doc build --check` を実行し、共存対象の手書き資産 3 項目が
管理マニフェストに含まれず内容も無変更であること、ならびに構成 5 で物理削除済みの旧 3 項目が
不在であることを検証する（AC-02）。

子のプロセス（`bitz-sdd`・`bitz`）を起動するため、unit の層（`tests/unit/`）には置かない。
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from ruamel.yaml import YAML

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import ci_changes  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DOC_CONFIG_PATH = ROOT / ".spec/extensions/bitz-doc.yaml"
CHILD_TIMEOUT = 120

CHAPTER_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")

# REQ-015 の「対象時点の承認済み REQ 群」（REQ-001〜REQ-013 および REQ-015）
EXPECTED_APPROVED_REQS = frozenset(
    {*(f"REQ-{num:03d}" for num in range(1, 14)), "REQ-015"}
)

# REQ-015 AC-01 で `appendices` への登録を求める 5 ファイル（MS-001 構成 5 でスキーマ 4 件を schemas/core/ へ移設）
EXPECTED_APPENDIX_SOURCES = frozenset(
    {
        "docs/表記規則.md",
        "schemas/core/frontmatter.schema.json",
        "schemas/core/index.schema.json",
        "schemas/core/result.schema.json",
        "schemas/core/verify-aux.schema.json",
    }
)

# REQ-015 の「共存対象の手書き資産」残存 3 項目（MS-001 構成 5 で旧 3 項目は物理削除済み）
HANDWRITTEN_DIRS = (
    "docs/01.検討資料",
    "docs/04.提案資料",
)
HANDWRITTEN_FILES = ("docs/表記規則.md",)
REMOVED_LEGACY_PATHS = (
    "docs/02.設計書",
    "docs/03.詳細設計",
    "docs/用語集.md",
)


def _resolve_core_env() -> tuple[str, list[str]]:
    """グローバル導入に依存せずリポジトリ内の Core 実行体を解決する。"""
    core_bin = ROOT / "plugins/bitz-core/.venv/bin/bitz"
    if core_bin.is_file() and not any(ch.isspace() for ch in str(core_bin)):
        return str(core_bin), []
    if any(ch.isspace() for ch in sys.executable):
        raise AssertionError(
            f"sys.executable に空白が含まれるため BITZ_SDD_CORE を組めません: {sys.executable!r}"
        )
    extra_pythonpath: list[str] = []
    if importlib.util.find_spec("bitz") is None:
        extra_pythonpath.append(str(ROOT / "plugins/bitz-core/src"))
    return f"{sys.executable} -m bitz.cli", extra_pythonpath


def _run_bitz_sdd(args: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    """グローバル導入に依存せずリポジトリ内の `bitz-sdd` を実行する。"""
    core_cmd, extra_pythonpath = _resolve_core_env()
    env = dict(os.environ)
    env.pop("VIRTUAL_ENV", None)
    env["BITZ_SDD_CORE"] = core_cmd
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    sdd_bin = ROOT / "plugins/bitz-sdd/.venv/bin/bitz-sdd"
    if sdd_bin.is_file():
        command = [str(sdd_bin), *args]
    elif (
        importlib.util.find_spec("ruamel.yaml") is not None
        and importlib.util.find_spec("jsonschema") is not None
    ):
        command = [sys.executable, "-m", "bitz_sdd", *args]
        extra_pythonpath.insert(0, str(ROOT / "plugins/bitz-sdd/src"))
    else:
        uv_bin = shutil.which("uv")
        if uv_bin is None:
            raise AssertionError("`plugins/bitz-sdd/.venv/bin/bitz-sdd` も `uv` も見つかりません")
        command = [uv_bin, "run", "--project", str(ROOT / "plugins/bitz-sdd"), "bitz-sdd", *args]

    if extra_pythonpath:
        existing = env.get("PYTHONPATH")
        paths = [*extra_pythonpath, *([existing] if existing else [])]
        env["PYTHONPATH"] = os.pathsep.join(paths)

    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=CHILD_TIMEOUT,
        check=False,
    )


def _copy_isolated_workspace(destination: Path) -> Path:
    """`.git/`・ルートおよび各プラグイン配下の `.venv/`・`.worktrees/` を除外して作業ツリーを複製する。"""
    root_resolved = ROOT.resolve()

    def ignore_entries(dirpath: str, names: list[str]) -> set[str]:
        rel = Path(dirpath).resolve().relative_to(root_resolved)
        ignored: set[str] = set()
        if rel == Path("."):
            for entry in (".git", ".venv", ".worktrees"):
                if entry in names:
                    ignored.add(entry)
        elif len(rel.parts) == 2 and rel.parts[0] == "plugins" and ".venv" in names:
            ignored.add(".venv")
        return ignored

    shutil.copytree(ROOT, destination, symlinks=True, ignore=ignore_entries)
    return destination


def _snapshot_handwritten_assets(workspace: Path) -> dict[str, str]:
    """共存対象の手書き資産（残存 3 項目）の全通常ファイルの POSIX 相対パスと SHA-256 を採取する。"""
    snapshot: dict[str, str] = {}
    for rel_dir in HANDWRITTEN_DIRS:
        dir_path = workspace / rel_dir
        if not dir_path.is_dir():
            raise AssertionError(f"共存対象ディレクトリが存在しません: {rel_dir}")
        found = 0
        for file_path in sorted(dir_path.rglob("*")):
            if file_path.is_file() and not file_path.is_symlink():
                rel = file_path.relative_to(workspace).as_posix()
                snapshot[rel] = hashlib.sha256(file_path.read_bytes()).hexdigest()
                found += 1
        if found == 0:
            raise AssertionError(f"共存対象ディレクトリに通常ファイルがありません: {rel_dir}")
    for rel_file in HANDWRITTEN_FILES:
        file_path = workspace / rel_file
        if not (file_path.is_file() and not file_path.is_symlink()):
            raise AssertionError(f"共存対象ファイルが存在しません: {rel_file}")
        snapshot[rel_file] = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return snapshot


class SelfDocSpecTests(unittest.TestCase):
    """REQ-015 AC-01・AC-02: 章立てマニフェストと隔離環境上のドキュメント安全生成・鮮度検査。"""

    def test_bitz_doc_manifest_defines_output_chapters_and_appendices(self) -> None:
        """AC-01: `.spec/extensions/bitz-doc.yaml` が所定の出力先・章立て・付録を定義している。"""
        self.assertTrue(DOC_CONFIG_PATH.is_file() and not DOC_CONFIG_PATH.is_symlink())
        config = YAML(typ="safe", pure=True).load(DOC_CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertIsInstance(config, dict)
        self.assertEqual(config.get("schemaVersion"), "1.0")
        self.assertEqual(config.get("outputDir"), "docs")
        self.assertIsInstance(config.get("title"), str)
        self.assertTrue(config["title"].strip())
        self.assertIsInstance(config.get("summary"), str)
        self.assertTrue(config["summary"].strip())

        chapters = config.get("chapters")
        self.assertIsInstance(chapters, list)
        self.assertTrue(chapters, "chapters は 1 件以上定義する必要があります")

        seen_chapter_ids: set[str] = set()
        seen_docs: set[str] = set()
        for chapter in chapters:
            self.assertIsInstance(chapter, dict)
            chapter_id = chapter.get("id")
            self.assertIsInstance(chapter_id, str)
            self.assertRegex(chapter_id, CHAPTER_ID_RE)
            self.assertNotEqual(chapter_id, "unclassified")
            self.assertNotIn(chapter_id, seen_chapter_ids, f"章 ID が重複しています: {chapter_id}")
            seen_chapter_ids.add(chapter_id)

            docs = chapter.get("docs")
            self.assertIsInstance(docs, list)
            for doc_id in docs:
                self.assertIsInstance(doc_id, str)
                self.assertNotIn(doc_id, seen_docs, f"文書 ID が章間で重複しています: {doc_id}")
                seen_docs.add(doc_id)

        self.assertTrue(
            EXPECTED_APPROVED_REQS.issubset(seen_docs),
            f"未収録の承認済み REQ があります: {sorted(EXPECTED_APPROVED_REQS - seen_docs)}",
        )

        appendices = config.get("appendices")
        self.assertIsInstance(appendices, list)
        appendix_sources = set()
        for entry in appendices:
            self.assertIsInstance(entry, dict)
            source = entry.get("source")
            self.assertIsInstance(source, str)
            appendix_sources.add(source)
            resolved = ROOT / source
            self.assertTrue(
                resolved.is_file() and not resolved.is_symlink(),
                f"付録の参照先が存在しないかシンボリックリンクです: {source}",
            )
        self.assertTrue(
            EXPECTED_APPENDIX_SOURCES.issubset(appendix_sources),
            f"必須の付録が不足しています: {sorted(EXPECTED_APPENDIX_SOURCES - appendix_sources)}",
        )

    def test_bitz_sdd_lint_passes_without_core_or_doc_config_errors(self) -> None:
        """AC-01: `bitz-sdd lint --format json` が終了コード 0 かつ `EXT-CORE-*` / `DOC-CONFIG-*` error 0 件で通過する。"""
        completed = _run_bitz_sdd(["lint", "--format", "json"], cwd=ROOT)
        self.assertEqual(
            completed.returncode,
            0,
            f"bitz-sdd lint failed ({completed.returncode})\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}",
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload.get("operation"), "lint")
        self.assertIn(payload.get("status"), ("passed", "passed_with_warnings"))

        diagnostics = payload.get("diagnostics", [])
        ext_core_diags = [d for d in diagnostics if str(d.get("code", "")).startswith("EXT-CORE-")]
        doc_config_errors = [
            d
            for d in diagnostics
            if str(d.get("code", "")).startswith("DOC-CONFIG-") and d.get("severity") == "error"
        ]
        self.assertEqual(ext_core_diags, [], f"EXT-CORE-* 診断が出ています: {ext_core_diags}")
        self.assertEqual(doc_config_errors, [], f"DOC-CONFIG-* error 診断が出ています: {doc_config_errors}")

    def test_isolated_doc_build_and_check_preserves_handwritten_assets(self) -> None:
        """AC-02: 隔離コピーで `doc build` と `doc build --check` が通過し、共存対象手書き資産 3 項目が無変更・管理外かつ旧 3 項目が不在である。"""
        for rel in REMOVED_LEGACY_PATHS:
            target = ROOT / rel
            self.assertFalse(
                target.exists() or target.is_symlink(),
                f"構成 5 で物理削除済みの旧手書き資産が残存しています: {rel}",
            )

        manifest_in_root_existed = (ROOT / "docs/.bitz-doc-manifest.json").exists()

        with tempfile.TemporaryDirectory(prefix="bitz-self-doc-") as temporary:
            isolated = _copy_isolated_workspace(Path(temporary) / "repo")
            self.assertFalse((isolated / ".git").exists())
            self.assertFalse((isolated / ".venv").exists())
            self.assertFalse((isolated / ".worktrees").exists())
            self.assertFalse((isolated / "plugins/bitz-core/.venv").exists())
            self.assertFalse((isolated / "plugins/bitz-sdd/.venv").exists())

            before_snapshot = _snapshot_handwritten_assets(isolated)

            build_res = _run_bitz_sdd(["doc", "build", "--format", "json"], cwd=isolated)
            self.assertEqual(
                build_res.returncode,
                0,
                f"doc build failed ({build_res.returncode})\nstdout:\n{build_res.stdout}\nstderr:\n{build_res.stderr}",
            )
            build_payload = json.loads(build_res.stdout)
            self.assertEqual(build_payload.get("operation"), "doc-build")
            self.assertIn(build_payload.get("status"), ("passed", "passed_with_warnings"))
            self.assertFalse(build_payload.get("checkOnly"))
            self.assertEqual(build_payload.get("outputDir"), "docs")
            self.assertTrue(
                build_payload.get("written") or build_payload.get("unchanged"),
                "doc build で 1 件以上の生成対象（written または unchanged）があるはずです",
            )

            check_res = _run_bitz_sdd(["doc", "build", "--check", "--format", "json"], cwd=isolated)
            self.assertEqual(
                check_res.returncode,
                0,
                f"doc build --check failed ({check_res.returncode})\n"
                f"stdout:\n{check_res.stdout}\nstderr:\n{check_res.stderr}",
            )
            check_payload = json.loads(check_res.stdout)
            self.assertEqual(check_payload.get("operation"), "doc-build")
            self.assertIn(check_payload.get("status"), ("passed", "passed_with_warnings"))
            self.assertTrue(check_payload.get("checkOnly"))
            self.assertEqual(check_payload.get("outputDir"), "docs")
            self.assertEqual(check_payload.get("written"), [])
            self.assertEqual(check_payload.get("deleted"), [])

            manifest_path = isolated / "docs/.bitz-doc-manifest.json"
            self.assertTrue(manifest_path.is_file() and not manifest_path.is_symlink())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest_files = manifest.get("files")
            self.assertIsInstance(manifest_files, list)
            self.assertTrue(manifest_files)

            handwritten_docs_prefixes = tuple(
                f"{Path(item).relative_to('docs').as_posix()}/" for item in HANDWRITTEN_DIRS
            )
            handwritten_docs_files = frozenset(
                Path(item).relative_to("docs").as_posix() for item in HANDWRITTEN_FILES
            )
            for rel in manifest_files:
                self.assertIsInstance(rel, str)
                self.assertNotIn(rel, handwritten_docs_files)
                self.assertFalse(
                    rel.startswith(handwritten_docs_prefixes),
                    f"管理マニフェストに共存対象の手書き資産が含まれています: {rel}",
                )
                # ADR-109 の管理対象パス 9 種と 100% 整合することを確認
                workspace_rel = f"docs/{rel}"
                self.assertTrue(
                    ci_changes.is_doc_build_managed_path(workspace_rel),
                    f"doc build 生成物が ci_changes.py の管理対象パス 9 種に一致しません: {workspace_rel}",
                )

            after_snapshot = _snapshot_handwritten_assets(isolated)
            self.assertEqual(
                set(after_snapshot),
                set(before_snapshot),
                "共存対象の手書き資産のファイル集合が変化しています",
            )
            for rel, before_hash in before_snapshot.items():
                self.assertEqual(
                    after_snapshot[rel],
                    before_hash,
                    f"共存対象の手書き資産が変更されています: {rel}",
                )

        # リポジトリ本体の docs/ へ誤って書き込んでいないことを確認
        self.assertEqual(
            (ROOT / "docs/.bitz-doc-manifest.json").exists(),
            manifest_in_root_existed,
            "隔離試験がリポジトリ本体の docs/ へ書き込んでいます",
        )


if __name__ == "__main__":
    unittest.main()
