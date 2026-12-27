#!/usr/bin/env python3
"""組合せのタグの時から変わったプラグインの、版の上げ忘れを見つける（REQ-037 AC-06）。手順は `agents/release.md` にある。

比べる元は、`--tag` で指したタグか、基準版（`--base`）の導入の定義が指すタグとする。作業ツリーの定義は使わない。
定義を新しいタグに進める変更で作業ツリーの定義を使うと、新しいタグと比べて、いつも差がなくなるためである。

比べる先は次のどちらかとする。

- `--target`（既定は HEAD）のコミット。タグを付ける前に使う
- `--definition-change` では、HEAD の定義が指すタグの内容。基準版と定義が同じなら比べない。CI で使う

終了コードは、上げ忘れがないか、比べるものがなければ0、上げ忘れがあれば1、比べられなければ2である。Git を読むだけで、書き込まない。
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skills_release_rules import (  # noqa: E402
    SET_TAG,
    PluginVersions,
    ReleaseCheckError,
    definition_tag,
    missed_bumps,
)

DEFINITION = ".claude-plugin/marketplace.json"
GIT_TIMEOUT = 120


def git(root: Path, *args: str) -> str:
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment.update(LC_ALL="C", GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0")
    try:
        result = subprocess.run(["git", "--literal-pathspecs", *args], cwd=root, env=environment,
                                capture_output=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReleaseCheckError(f"git を実行できない: {type(error).__name__}") from error
    if result.returncode != 0:
        raise ReleaseCheckError(f"git {args[0]} が失敗した: {result.stderr.decode('utf-8', 'replace').strip()}")
    return result.stdout.decode("utf-8", "surrogateescape")


def commit_of(root: Path, revision: str) -> str:
    return git(root, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}").strip()


def tag_commit(root: Path, tag: str) -> str:
    if SET_TAG.fullmatch(tag) is None:
        raise ReleaseCheckError(f"組合せのタグの形でない: {tag}")
    try:
        return commit_of(root, f"refs/tags/{tag}")
    except ReleaseCheckError as error:
        raise ReleaseCheckError(f"タグ {tag} がない。`git fetch origin --tags` で取得してから、もう一度実行する") from error


def paths_at(root: Path, commit: str, *under: str) -> list[str]:
    return [path for path in git(root, "ls-tree", "-r", "-z", "--name-only", "--full-tree", commit, "--", *under).split("\0") if path]


def text_at(root: Path, commit: str, path: str) -> str | None:
    if path not in paths_at(root, commit, path):
        return None
    return git(root, "cat-file", "blob", f"{commit}:{path}")


def json_at(root: Path, commit: str, path: str) -> object:
    text = text_at(root, commit, path)
    if text is None:
        return None
    try:
        return json.loads(text)
    except ValueError as error:
        raise ReleaseCheckError(f"{path} を JSON として読めない") from error


def versions_at(root: Path, commit: str) -> dict[str, str]:
    versions = {}
    for path in paths_at(root, commit, "plugins/"):
        parts = path.split("/")
        if len(parts) == 3 and parts[2] == "plugin.json":
            manifest = json_at(root, commit, path)
            version = manifest.get("version") if isinstance(manifest, dict) else None
            if not isinstance(version, str):
                raise ReleaseCheckError(f"{path} に版がない")
            versions[parts[1]] = version
    missing = {path.split("/")[1] for path in paths_at(root, commit, "plugins/") if path.count("/") > 1} - set(versions)
    if missing or not versions:
        raise ReleaseCheckError(f"plugin.json がないプラグインがある: {', '.join(sorted(missing)) or 'plugins/'}")
    return versions


def check(root: Path, base: str, target: str = "HEAD", tag: str | None = None,
          definition_change: bool = False) -> dict[str, object]:
    base_commit = commit_of(root, base)
    before_definition = json_at(root, base_commit, DEFINITION)
    if definition_change:
        head = commit_of(root, "HEAD")
        if text_at(root, base_commit, DEFINITION) == text_at(root, head, DEFINITION):
            return {"status": "skipped", "reason": "導入の定義は、基準版と同じである"}
        after_definition = json_at(root, head, DEFINITION)
        if after_definition is None:
            raise ReleaseCheckError("導入の定義がなくなっている")
        target = definition_tag(after_definition)
        after = tag_commit(root, target)
    else:
        after = commit_of(root, target)
    if tag is None:
        if before_definition is None:
            return {"status": "skipped", "reason": "基準版に導入の定義がないので、比べない"}
        tag = definition_tag(before_definition)
    before = tag_commit(root, tag)
    changed = [path for path in git(root, "diff", "--name-only", "-z", "--no-renames", "--no-ext-diff",
                                    "--ignore-submodules=none", before, after, "--", "plugins/").split("\0") if path]
    old, new = versions_at(root, before), versions_at(root, after)
    missed = missed_bumps([PluginVersions(name, old.get(name), new[name]) for name in sorted(new)], changed)
    return {
        "status": "failed" if missed else "checked",
        "from": {"tag": tag, "commit": before},
        "to": {"revision": target, "commit": after},
        "missed": [{"plugin": item.name, "before": item.before, "after": item.after, "changed": list(item.changed)}
                   for item in missed],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="組合せのタグの時からの、プラグインの版の上げ忘れを見つける")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--base", required=True, help="導入の定義を読む基準版（origin/main など）")
    parser.add_argument("--tag", help="比べる元の組合せのタグ。省けば、基準版の定義が指すタグ")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--target", default="HEAD", help="比べる先のコミット（既定は HEAD）")
    where.add_argument("--definition-change", action="store_true", help="定義が変わった時だけ、新しい定義が指すタグの内容と比べる")
    options = parser.parse_args(argv)
    try:
        result = check(options.root, options.base, options.target, options.tag, options.definition_change)
    except ReleaseCheckError as error:
        result = {"status": "error", "reason": str(error)}
    print(json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8", "backslashreplace").decode("utf-8"))
    return {"skipped": 0, "checked": 0, "failed": 1}.get(str(result["status"]), 2)


if __name__ == "__main__":
    raise SystemExit(main())
