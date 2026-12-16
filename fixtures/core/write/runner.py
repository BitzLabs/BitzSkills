#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["ruamel.yaml==0.19.1"]
# ///
"""Core 1.1 の書込み試験を独立した Git リポジトリで実行する。"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from ruamel import yaml

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent))
    # 追加ケースが共有する比較関数を同じモジュールから取得する。
    sys.modules["write.runner"] = sys.modules[__name__]

from conformance.harness import git
from write import additional, audit


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, f"重複したキー {key}")
        result[key] = value
    return result


def _yaml(text):
    """試験対象の文字列・文字列配列と各値の位置を読む。"""
    loader = yaml.YAML(typ="safe", pure=True)
    for event in loader.parse(text):
        _require(not getattr(event, "anchor", None) and not getattr(event, "tag", None),
                 "アンカー、別名、明示タグを検出")
    node = loader.compose(text)
    _require(isinstance(node, yaml.MappingNode), "マッピングが必要")
    nodes = _unique((key.value, value)
                    for key, value in node.value if isinstance(key, yaml.ScalarNode))
    data = loader.load(text)
    _require(data.keys() == nodes.keys(), "キーの型が不正")
    return data, nodes


def _document(text, changed, original=None):
    match = re.fullmatch(r"---\r?\n(.*?)^---\r?\n(.*)", text, re.M | re.S)
    _require(match, "フロントマターの区切りが不正")
    header, body = match.groups()
    fields, nodes = _yaml(header)
    # --add-changes が追加する要素より前は、引用符とエスケープも保持する。
    retained = {}
    spans = []
    for key in changed:
        node = nodes[key]
        spans.append((node.start_mark.index, node.end_mark.index))
        if isinstance(node, yaml.SequenceNode):
            count = len((original if original is not None else fields)[key])
            retained[key] = [header[item.start_mark.index:item.end_mark.index]
                             for item in node.value[:count]]
    # 操作で指定した値だけを比較から外す。ブロック配列の末尾の改行は残す。
    for start, end in sorted(spans, reverse=True):
        end = len(header[:end].rstrip("\r\n"))
        header = header[:start] + "<value>" + header[end:]
    return fields, (match[0][:match.start(1)], header, match[0][match.end(1):], retained), body


def _check_content(case, before, after):
    expected = audit.expected_content(case) if "preview" in case["expect"] else case["expect"]
    if "config" in expected:
        _require(_yaml(after)[0] == expected["config"], "設定の不一致")
    elif before is not None:
        changed = expected["fields"]
        old, protected, _ = _document(before, changed)
        fields, actual, _ = _document(after, changed, old)
        _require(fields == old | changed, "更新後の値の不一致")
        _require(protected == actual, "指定外の記述または本文の変更")
    else:
        fields, _, body = _document(after, ())
        _require(fields == expected["fields"], "新規文書の値の不一致")
        parts = re.split(r"^## ([^\n]+)$", body.replace("\r\n", "\n"), flags=re.M)
        _require(parts[0].strip("\n") == "# " + expected["h1"], "H1 の不一致")
        sections = [[title, content.strip("\n")] for title, content in zip(parts[1::2], parts[2::2])]
        _require(sections == expected["sections"], "節の不一致")


def _snapshot(root):
    # 初回コミット前の小さなリポジトリ。Git の索引や参照も含めリンクはたどらない。
    result = {}
    for path in root.rglob("*"):
        _require(not path.is_symlink(), "シンボリックリンクを検出")
        _require(path.is_file() or path.is_dir(), "特殊ファイルを検出")
        result[path.relative_to(root).as_posix()] = (
            path.stat().st_mode, path.read_bytes() if path.is_file() else None)
    return result


def _invoke(case, executable, preview):
    args = case["invocation"]
    expected = case["expect"]
    target = expected.get("preview") or next(iter(expected["writtenPaths"]), None)
    written = [target] if target and not preview else []
    with TemporaryDirectory(prefix="bitz-write-") as tmp:
        root = Path(tmp) / "repo"
        root.mkdir()
        git(root, "init", "--initial-branch=fixture")
        for name, text in case["setup"].items():
            path = root / name
            _require(path.resolve().is_relative_to(root / ".spec"), "初期ファイルが範囲外")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode())
        before = _snapshot(root)
        env = dict(PATH=os.environ["PATH"], HOME=tmp, GIT_CONFIG_NOSYSTEM="1",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CEILING_DIRECTORIES=tmp, LC_ALL="C")
        argv = [arg for arg in args if preview or arg != "--dry-run"]
        proc = subprocess.run([executable, *argv, "--format", "json"], cwd=root, env=env,
                              capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
        _require(proc.returncode == expected["exitCode"], f"終了コード不一致 {proc.returncode}")
        after = _snapshot(root)
        allowed = set(written)
        for path in written:
            for parent in Path(path).parents:
                if parent.as_posix() not in before and parent != Path("."):
                    _require(after[parent.as_posix()][1] is None, "作成先がディレクトリでない")
                    allowed.add(parent.as_posix())
        modified = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
        _require(modified <= allowed, f"許可外の変更 {sorted(modified - allowed)}")
        if proc.returncode == 4:
            _require(not proc.stdout, "引数不正時に結果を出力")
            return None
        report = audit.loads(proc.stdout.decode())
        _require(report["operation"] == args[0] and report["dryRun"] is preview, "操作情報の不一致")
        _require(report["writtenPaths"] == written, "書込み先の不一致")
        if target is None:
            _require(report["diff"] == [], "拒否時の差分")
            return None
        diff = report["diff"]
        _require(isinstance(diff, list) and len(diff) == 1, "差分件数の不一致")
        original = case["setup"].get(target)
        _require(diff[0]["path"] == target and diff[0]["before"] == original, "変更前の差分の不一致")
        text = diff[0]["after"]
        _require(isinstance(text, str) and text != original, "変更後の差分がない")
        if not preview:
            _require(after[target][1] == text.encode(), "差分と保存内容の不一致")
        _check_content(case, original, text)
        return text


def run_case(case, executable):
    try:
        errors = audit.validate_case(case)
        if errors:
            return errors
        _require(Path(executable).is_absolute(), "bitz の絶対パスが必要")
        preview = "--dry-run" in case["invocation"]
        text = _invoke(case, executable, preview)
        if preview and case["expect"]["exitCode"] == 0:
            _require(text == _invoke(case, executable, False), "下見と本実行の差分が不一致")
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, yaml.YAMLError) as exc:
        return [str(exc)]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bitz", type=Path, required=True)
    args = parser.parse_args()
    if not args.bitz.is_absolute() or not args.bitz.is_file() or not os.access(args.bitz, os.X_OK):
        parser.error("実行できる bitz の絶対パスが必要")
    vectors = audit.loads((HERE / "vectors.json").read_text(encoding="utf-8"))
    errors = audit.validate(vectors) + additional.validate()
    if errors:
        print(json.dumps({"status": "Failed", "errors": errors}, ensure_ascii=False))
        return 1
    failures = {}
    for case in vectors:
        if errors := run_case(case, args.bitz):
            failures[case["fixtureId"]] = errors
    count = len(vectors)
    for identifier, execute in additional.cases():
        count += 1
        if errors := execute(identifier, args.bitz):
            failures[identifier] = errors
    print(json.dumps({"status": "Failed" if failures else "Passed", "count": count,
                      "failures": failures}, ensure_ascii=False, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
