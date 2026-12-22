"""このリポジトリに置いたスキルの固定した複製を確かめる試験（REQ-006、TASK-011）。

標準ライブラリと git の読み取りだけを使う。ネットワークを使わず、ファイルを書かない。
正本との比較は、作業ツリーの今の plugins/ でなく、`.agents/skills-pin.json` に記録したコミットの内容を git で読んで行う。
"""

import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import tomllib
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
PIN = ROOT / ".agents/skills-pin.json"
AGENTS_MD = ROOT / "AGENTS.md"

EXPECTED_SKILLS = {
    "bitz-core",
    "sdd-plan",
    "sdd-implement",
    "sdd-track",
    "sdd-converge",
    "quality-plan",
    "quality-review",
}
EXPECTED_RESOURCES = {".agents/schemas", ".agents/examples"}
LINKED_NAMES = ("skills", "schemas", "examples")
LINK_DIRECTORIES = (".claude", ".codex")
LINK_STARTS = (".agents/skills", ".claude/skills", ".codex/skills")

MARKDOWN_LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
URI_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")


def load_pin():
    return json.loads(PIN.read_text(encoding="utf-8"))


def git(*args):
    """リポジトリの中で git の読み取りのコマンドを実行し、標準出力のバイト列を返す。"""
    return subprocess.run(
        ["git", "-C", str(ROOT), *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def commit_missing_reason(commit):
    """コミットを読めない場合はその理由を、読める場合は None を返す。"""
    result = subprocess.run(
        ["git", "-C", str(ROOT), "cat-file", "-e", f"{commit}^{{commit}}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode == 0:
        return None
    shallow = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--is-shallow-repository"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    ).stdout.strip()
    reason = f"固定の記録のコミット {commit} がこのリポジトリにない。"
    if shallow == "true":
        reason += "浅いクローンのため履歴が足りない可能性がある。`git fetch --unshallow` などで履歴を取得してから実行する。"
    else:
        reason += "固定の記録のコミットが誤っているか、履歴を取得していない。"
    return reason


def source_entries(commit, source):
    """記録したコミットの source の下の全項目を {相対パス: (mode, オブジェクトID)} で返す。"""
    output = git("ls-tree", "-r", "-z", commit, "--", source)
    prefix = source + "/"
    entries = {}
    for record in output.split(b"\0"):
        if not record:
            continue
        meta, raw_path = record.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        path = raw_path.decode("utf-8", "surrogateescape")
        if not path.startswith(prefix):
            continue
        entries[path[len(prefix):]] = (mode, kind, oid)
    return entries


def working_entries(directory):
    """作業ツリーの directory の下の全項目を {相対パス: 種類} で返す。シンボリックリンクはたどらない。"""
    entries = {}
    for current, dirnames, filenames in os.walk(directory, followlinks=False):
        current_path = Path(current)
        for name in dirnames:
            path = current_path / name
            if path.is_symlink():
                entries[path.relative_to(directory).as_posix()] = "symlink"
        for name in filenames:
            path = current_path / name
            kind = "symlink" if path.is_symlink() else "file"
            entries[path.relative_to(directory).as_posix()] = kind
    return entries


def copy_pairs(pin):
    """(複製の置き場, 正本のパス) の組を、スキルと資源の順に返す。"""
    pairs = [(f".agents/skills/{skill['name']}", skill["source"]) for skill in pin["skills"]]
    pairs += [(resource["path"], resource["source"]) for resource in pin.get("resources", [])]
    return pairs


def markdown_links(text):
    """Markdown の相対リンクの先（`#` 以降を外したもの）を返す。スキーム付きと `#` だけのものは除く。"""
    links = []
    for match in MARKDOWN_LINK.finditer(text):
        target = match.group(1)
        if target.startswith("#") or URI_SCHEME.match(target):
            continue
        path = unquote(target.split("#", 1)[0])
        if path:
            links.append(path)
    return links


def valid_skill_source(source, name):
    return re.fullmatch(r"plugins/[^/]+/skills/" + re.escape(name), source) is not None


def install_line_violations(text, commit, core_version):
    """導入先の URL 全体を照合する。継続行の行番号はコマンドの先頭を示す。"""
    repository = r"(?i:git\+https://github\.com/BitzLabs/BitzSkills)"
    refs = {"bitz-sdd": commit, "bitz-core": f"v{core_version}"}
    violations = []
    number = 1
    for command in re.split(r"(?<!\\)\n", text):
        start = number
        number += command.count("\n") + 1
        line = command.replace("\\\n", "").strip()
        install = re.search(r"\buv\s+tool\s+install\s+", line)
        if not install or line.startswith("#"):
            continue
        # URL 内の #subdirectory を残し、空白の後の注釈は照合しない。
        for arg in shlex.split(line[install.end():].split("`", 1)[0]):
            if arg.startswith("#"):
                break
            for plugin, ref in refs.items():
                if f"plugins/{plugin}" not in arg:
                    continue
                expected = repository + re.escape(f"@{ref}#subdirectory=plugins/{plugin}")
                if not re.fullmatch(expected, arg):
                    violations.append(f"{start} 行目（{plugin} の取得元または版が違う）: {arg}")
    return violations


class RepoSkillsPinTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(PIN.is_file(), f"固定の記録 {PIN.relative_to(ROOT)} がない")
        self.pin = load_pin()

    def require_commit(self):
        commit = self.pin["commit"]
        reason = commit_missing_reason(commit)
        if reason is not None:
            self.fail(reason)
        return commit

    def test_pin_shape(self):
        """REQ-006:AC-03 固定の記録に、40桁のコミットID、7つのスキルの名前と正本のパス、Coreの版がある。"""
        pin = self.pin
        self.assertEqual(pin.get("schemaVersion"), "1.0")
        commit = pin.get("commit")
        self.assertIsInstance(commit, str)
        self.assertRegex(commit, r"\A[0-9a-f]{40}\Z", "commit は40桁の小文字16進でなければならない")

        core = pin.get("core")
        self.assertIsInstance(core, dict, "core がない")
        version = core.get("version")
        self.assertIsInstance(version, str)
        self.assertTrue(version.strip(), "core.version が空")
        if "tag" in core:
            self.assertEqual(core["tag"], f"v{version}", "core.tag が core.version と食い違う")

        skills = pin.get("skills")
        self.assertIsInstance(skills, list)
        names = [skill.get("name") for skill in skills]
        self.assertEqual(len(names), len(set(names)), f"スキルの名前が重複している: {names}")
        self.assertEqual(set(names), EXPECTED_SKILLS)

        for skill in skills:
            with self.subTest(skill=skill["name"]):
                self.assertTrue(valid_skill_source(skill["source"], skill["name"]), skill)

        sources = [skill.get("source") for skill in skills]
        sources += [resource.get("source") for resource in pin.get("resources", [])]
        for source in sources:
            with self.subTest(source=source):
                self.assertIsInstance(source, str)
                pure = PurePosixPath(source)
                self.assertFalse(pure.is_absolute(), f"正本のパスが絶対パス: {source}")
                self.assertNotIn("..", pure.parts, f"正本のパスに .. がある: {source}")
                self.assertEqual(pure.as_posix(), source, f"正本のパスが正規の形でない: {source}")

        checked = self.require_commit()
        for source in sources:
            with self.subTest(source=source):
                kind = git("cat-file", "-t", f"{checked}:{source}").decode().strip()
                self.assertEqual(kind, "tree", f"正本のパス {source} が記録したコミットのディレクトリでない")

    def test_skill_source_shape(self):
        self.assertTrue(valid_skill_source("plugins/bitz-sdd/skills/sdd-plan", "sdd-plan"))
        for source in (
            "other/bitz-sdd/skills/sdd-plan",
            "plugins/bitz-sdd/extra/skills/sdd-plan",
            "plugins/bitz-sdd/sdd-plan",
            "plugins/bitz-sdd/skills/sdd-track",
        ):
            with self.subTest(source=source):
                self.assertFalse(valid_skill_source(source, "sdd-plan"))

    def test_copies_match_pinned_commit(self):
        """REQ-006:AC-01 .agents/skills/ の7つのスキルが、記録したコミットの正本と同じファイルの集まりと同じバイト列である。

        TASK-011 の Completion Criteria により、.agents/schemas と .agents/examples も同じ方法で確かめる。
        """
        commit = self.require_commit()
        resources = {resource.get("path") for resource in self.pin.get("resources", [])}
        self.assertEqual(resources, EXPECTED_RESOURCES, "固定の記録の resources が .agents/schemas と .agents/examples でない")

        skills_root = ROOT / ".agents/skills"
        self.assertTrue(skills_root.is_dir() and not skills_root.is_symlink(), ".agents/skills が実在のディレクトリでない")
        present = {entry.name for entry in skills_root.iterdir()}
        pinned = {skill["name"] for skill in self.pin["skills"]}
        self.assertEqual(pinned, EXPECTED_SKILLS, "固定の記録のスキルが7つのスキルでない")
        unexpected = sorted(present - pinned)
        self.assertEqual(unexpected, [], f".agents/skills/ の直下に固定の記録にない項目がある: {unexpected}")

        for destination, source in copy_pairs(self.pin):
            with self.subTest(destination=destination):
                directory = ROOT / destination
                self.assertTrue(
                    directory.is_dir() and not directory.is_symlink(),
                    f"{destination} が実在のディレクトリでない",
                )
                expected = source_entries(commit, source)
                self.assertTrue(expected, f"記録したコミットの {source} にファイルがない")
                actual = working_entries(directory)
                missing = sorted(set(expected) - set(actual))
                extra = sorted(set(actual) - set(expected))
                self.assertEqual(missing, [], f"{destination} に正本 {source} のファイルが足りない")
                self.assertEqual(extra, [], f"{destination} に正本 {source} にない項目がある")
                differences = []
                for relative, (mode, kind, oid) in sorted(expected.items()):
                    path = directory / relative
                    blob = git("cat-file", "blob", oid)
                    if mode == "120000":
                        if actual[relative] != "symlink":
                            differences.append(f"{destination}/{relative}: 正本はシンボリックリンクだが、複製はそうでない")
                        elif os.fsencode(os.readlink(path)) != blob:
                            differences.append(f"{destination}/{relative}: リンク先が正本と違う")
                        continue
                    if mode not in ("100644", "100755"):
                        differences.append(f"{source}/{relative}: 正本の種類 {mode} {kind} を扱えない")
                    elif actual[relative] != "file":
                        differences.append(f"{destination}/{relative}: 通常のファイルでない（{actual[relative]}）")
                    else:
                        data = path.read_bytes()
                        if data != blob:
                            differences.append(
                                f"{destination}/{relative}: バイト列が正本と違う（複製 {len(data)} バイト、正本 {len(blob)} バイト）"
                            )
                self.assertEqual(differences, [], "\n" + "\n".join(differences))

    def test_skill_links_are_relative_symlinks(self):
        """REQ-006:AC-02 .claude/skills と .codex/skills が、.agents/skills を指す相対パスのシンボリックリンクである。"""
        self.assert_relative_links(("skills",))

    def test_resource_links_are_relative_symlinks(self):
        """REQ-006 の句の外の追加の検査（TASK-011 の Objective、提案48 §3）。

        .claude と .codex の schemas と examples が、../.agents/<同名> を指す相対パスのシンボリックリンクである。
        """
        self.assert_relative_links(("schemas", "examples"))

    def assert_relative_links(self, names):
        for directory in LINK_DIRECTORIES:
            for name in names:
                with self.subTest(link=f"{directory}/{name}"):
                    link = ROOT / directory / name
                    self.assertTrue(link.is_symlink(), f"{directory}/{name} がシンボリックリンクでない")
                    target = os.readlink(link)
                    self.assertFalse(os.path.isabs(target), f"{directory}/{name} のリンク先が絶対パス: {target}")
                    self.assertEqual(target, f"../.agents/{name}", f"{directory}/{name} のリンク先が違う")
                    self.assertEqual(link.resolve(), (ROOT / ".agents" / name).resolve())
                    self.assertTrue(link.is_dir(), f"{directory}/{name} の先がディレクトリでない")

    def test_relative_links_resolve_in_both_ways(self):
        """REQ-006 の句の外の追加の検査（TASK-011 の Completion Criteria）。

        .agents/skills、.claude/skills、.codex/skills のそれぞれを起点に、7つのスキルの Markdown の相対リンクが、
        (a) 実際のディレクトリでたどる方式と (b) 字句の上で畳む方式の両方で、実在するファイルを指す。
        """
        failures = []
        for start in LINK_STARTS:
            checked = 0
            for skill in sorted(skill["name"] for skill in self.pin["skills"]):
                base = ROOT / start / skill
                if not base.is_dir():
                    failures.append(f"起点 {start}: スキル {skill} のディレクトリがない")
                    continue
                for current, _dirnames, filenames in os.walk(base):
                    for filename in sorted(filenames):
                        if not filename.endswith(".md"):
                            continue
                        file_path = Path(current) / filename
                        relative_dir = Path(current).relative_to(ROOT).as_posix()
                        text = file_path.read_text(encoding="utf-8")
                        for link in markdown_links(text):
                            checked += 1
                            where = f"起点 {start}、ファイル {file_path.relative_to(ROOT).as_posix()}、リンク {link}"
                            if link.startswith("/"):
                                failures.append(f"{where}: 絶対パスのリンク")
                                continue
                            if not (Path(current) / link).is_file():
                                failures.append(f"{where}、方式 (a) 実際のディレクトリでたどる: 実在するファイルを指さない")
                            folded = os.path.normpath(os.path.join(relative_dir, link))
                            if folded == ".." or folded.startswith("../") or os.path.isabs(folded):
                                failures.append(f"{where}、方式 (b) 字句の上で畳む: リポジトリの外 {folded} を指す")
                            elif not (ROOT / folded).is_file():
                                failures.append(f"{where}、方式 (b) 字句の上で畳む: {folded} が実在するファイルでない")
            if checked == 0:
                failures.append(f"起点 {start}: 相対リンクが1つも見つからない")
        self.assertEqual(failures, [], "\n" + "\n".join(failures))

    def test_install_commands_point_to_pinned_versions(self):
        """REQ-006:AC-04 AGENTS.md の実行体の導入のコマンドが、固定の記録のコミットと Core の版を指す。

        AGENTS.md に導入のコマンドを書いていない場合は、[WHEN] の条件に当たらないので合格とする。
        """
        commit = self.pin["commit"]
        version = self.pin["core"]["version"]
        text = AGENTS_MD.read_text(encoding="utf-8")
        violations = install_line_violations(text, commit, version)
        self.assertEqual(violations, [], "\n" + "\n".join(violations))

    def test_version_examples_match_pin(self):
        """導入後の表示例を Core の固定版と固定コミットの bitz-sdd の版に照らす。"""
        project = git("show", f"{self.require_commit()}:plugins/bitz-sdd/pyproject.toml")
        sdd_version = tomllib.loads(project.decode("utf-8"))["project"]["version"]
        text = AGENTS_MD.read_text(encoding="utf-8")
        for cli, version in (("bitz", self.pin["core"]["version"]), ("bitz-sdd", sdd_version)):
            with self.subTest(cli=cli):
                examples = re.findall(rf"`{cli} --version`が`{cli} ([^`]+)`", text)
                self.assertEqual(examples, [version])

    def test_install_command_check_detects_mismatch(self):
        """REQ-006:AC-04 の検査が、違う版を指す導入のコマンドを見落とさないことを、合成した行で確かめる。"""
        commit = self.pin["commit"]
        version = self.pin["core"]["version"]
        other_commit = "0" * 40 if commit != "0" * 40 else "1" * 40
        repository = "git+https://github.com/bitzlabs/BitzSkills"
        sdd = f"{repository}@{commit}#subdirectory=plugins/bitz-sdd"
        core = f"{repository}@v{version}#subdirectory=plugins/bitz-core"
        wrong = sdd.replace(commit, other_commit)
        for line in (
            f'uv tool install "{sdd}"',
            f'uv tool install "{core}"',
            f"uv tool install \\\n  '{sdd}' # 導入",
            f"uv tool install {core} # 注釈",
        ):
            with self.subTest(good=line):
                self.assertEqual(install_line_violations(line, commit, version), [])
        for line in (
            f'uv tool install "{wrong}"',
            f'- `uv tool install "{wrong}"`',
            f'uv tool install "{core.replace(version, version + "9")}"',
            f'uv tool install "{repository}@main#subdirectory=plugins/bitz-core"',
            f'uv tool install "{sdd.replace("BitzSkills", "other")}"',
            f'uv tool install "{core.replace("bitzlabs", "other")}"',
            f'uv tool install "{wrong}" # {commit}',
            f'uv tool install \\\n  "{wrong}"',
            f'uv tool install "{repository}@main\\\n#subdirectory=plugins/bitz-core"',
        ):
            with self.subTest(bad=line):
                self.assertEqual(len(install_line_violations(line, commit, version)), 1)


if __name__ == "__main__":
    unittest.main()
