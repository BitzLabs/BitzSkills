"""4つのプラグインを、このリポジトリの外に導入して使える形か（REQ-037 の AC-03〜AC-05、AC-07、AC-08、ADR-116）の試験。

どの判定も、ファイルの一覧と中身を受け取って問題の一覧を返す関数とし、違反を1つ入れた写しで失敗することを確かめる。
導入先で実際に開けるかは、見本のプロジェクトで人が確かめる。CLI とネットワークを使わない。
"""

import ast
from functools import lru_cache
import json
from pathlib import Path
import posixpath
import re
import subprocess
import unittest
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[2]
PLUGINS = ("bitz-core", "bitz-github", "bitz-quality", "bitz-sdd")
HOME = "https://github.com/BitzLabs/BitzSkills"
README_URL = f"{HOME}#readme"
DEFINITION = ".claude-plugin/marketplace.json"
TECH = ".spec/technical/TECH-005.md"

# このリポジトリの最上位の置き場。導入先にはないので、読まれるファイルから指さない
REPOSITORY_PATH = re.compile(
    r"(?<![\w./<>~-])(?:\./|(?:\.\./)+)?(?:(?:docs|tests|fixtures|evals|agents|plugins|schemas/core)/[^\s`'\"()<>\[\]、。）」]*|"
    r"\.(?:agents|github/workflows)/[^\s`'\"()<>\[\]、。）」]*|\.spec/(?:technical|decisions)/[A-Z]+-\d+[^\s`'\"()<>\[\]、。）」]*)")
LINK = re.compile(r"\]\(([^)\s]+)\)")
URL = re.compile(r"https?://[^\s`'\")>]+")

# 説明のための例と、導入先のファイルを指すもの。理由を付けて挙げたものだけを除く
EXAMPLE = "導入先のファイルの例"
TARGET = "導入先のワークスペースの中のファイル"
DEVELOPMENT = "リポジトリの中で実行する時だけ使う"
KNOWN_PATHS = {
    ("plugins/bitz-core/README.md", "tests/save.py"): EXAMPLE,
    ("plugins/bitz-core/skills/bitz-core/references/operations.md", "tests/save.py"): EXAMPLE,
    ("plugins/bitz-github/examples/bitz-github.toml", "docs/"): "ブランチの名前の例",
    ("plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerules.py", ".github/workflows/"): TARGET,
    ("plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerules.py", "docs/CODEOWNERS"): TARGET,
    ("plugins/bitz-quality/skills/quality-review/references/agent-definitions.md", ".agents/agents/reviewer.md"): EXAMPLE,
    ("plugins/bitz-sdd/README.md", "docs/.bitz-doc-manifest.json"): TARGET,
    ("plugins/bitz-sdd/schemas/plan-status.schema.json", ".github/workflows/"): TARGET,
    ("plugins/bitz-sdd/skills/sdd-plan/examples/TASK-001.md", "tests/test_input.py"): EXAMPLE,
    ("plugins/bitz-sdd/skills/sdd-plan/examples/registered-tests/REQ-001.md", "tests/test_input.py"): EXAMPLE,
    ("plugins/bitz-sdd/skills/sdd-plan/references/planning.md", "tests/test_input.py"): EXAMPLE,
    ("plugins/bitz-sdd/src/bitz_sdd/schemas.py", "plugins/bitz-quality/schemas/"): DEVELOPMENT,
    ("plugins/bitz-sdd/src/bitz_sdd/schemas.py", "plugins/bitz-sdd/schemas/"): DEVELOPMENT,
}

# スキルごとに、CLI がない時の案内を持つ文書。`bitz-github` のスキルは、どちらの CLI も使わない
EXTENSION = "plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md"
MISSING_CLI_GUIDES = {
    "bitz-core": "plugins/bitz-core/skills/bitz-core/SKILL.md",
    "quality-plan": "plugins/bitz-quality/skills/quality-plan/SKILL.md",
    "quality-review": "plugins/bitz-quality/skills/quality-review/SKILL.md",
    "sdd-plan": "plugins/bitz-sdd/skills/sdd-plan/SKILL.md",
    "sdd-implement": "plugins/bitz-sdd/skills/sdd-implement/SKILL.md",
    "sdd-converge": "plugins/bitz-sdd/skills/sdd-converge/SKILL.md",
    "sdd-track": EXTENSION,
}
WITHOUT_CLI = {"github-pr", "github-setup", "github-issue"}


def tracked(*under):
    output = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *under], cwd=ROOT,
                            check=True, capture_output=True, timeout=60).stdout.decode("utf-8")
    return [path for path in output.split("\0") if path and (ROOT / path).is_file()]


def load():
    """プラグイン、ルートの README、導入の定義、TECH-005 の中身。"""
    files = {}
    for path in tracked("plugins", "README.md", "LICENSE", TECH, DEFINITION):
        try:
            files[path] = (ROOT / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            files[path] = ""
    return files


def manifest_problems(files):
    """AC-03: 2つの定義の、名前、版、説明が一致する。"""
    problems = []
    for name in PLUGINS:
        pair = []
        for path in (f"plugins/{name}/plugin.json", f"plugins/{name}/.claude-plugin/plugin.json"):
            if path not in files:
                problems.append(f"{path}: ない")
                continue
            data = json.loads(files[path])
            pair.append({key: data.get(key) for key in ("name", "version", "description")})
            if data.get("name") != name or not all(pair[-1].values()):
                problems.append(f"{path}: 名前、版、説明のどれかが足りない")
        if len(pair) == 2 and pair[0] != pair[1]:
            problems.append(f"{name}: 2つの定義が違う")
    return problems


@lru_cache(maxsize=None)
def python_strings(text):
    """注釈と説明の文字列を除いた、文字列の値。"""
    tree = ast.parse(text)
    described = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                described.add(id(first.value))
    return "\n".join(node.value for node in ast.walk(tree)
                     if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in described)


def read_at_run_time(path):
    """読まれるファイルか（REQ-037 の Intent）。作り手向けの規範と、ビルドだけで使うものを除く。"""
    parts = path.split("/")
    return parts[0] == "plugins" and parts[2] != "spec" and parts[-1] not in {"LICENSE", "uv.lock", "hatch_build.py", "pyproject.toml", ".gitignore"}


def outside_references(files):
    """AC-04: 読まれるファイルが指す、プラグインの外のファイル。"""
    found = []
    for path, text in files.items():
        if not read_at_run_time(path):
            continue
        root = "/".join(path.split("/")[:2])
        body = python_strings(text) if path.endswith(".py") else text
        if path.endswith(".md"):
            for target in LINK.findall(body):
                target = unquote(target.split("#")[0])
                if not target or re.match(r"[a-z]+:", target):
                    continue
                joined = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
                inside = joined == root or joined.startswith(root + "/")
                if not inside or not any(item == joined or item.startswith(joined + "/") for item in files):
                    found.append((path, target))
            body = LINK.sub("]()", body)
        found.extend((path, item) for item in repository_paths(body))
    return found


@lru_cache(maxsize=None)
def repository_paths(body):
    return tuple(match[0] for match in REPOSITORY_PATH.finditer(URL.sub("", body)))


def reference_problems(files, known=None):
    known = KNOWN_PATHS if known is None else known
    return sorted({item for item in outside_references(files) if item not in known})


def license_problems(files):
    """AC-05: 使用許諾の全文を持つ。"""
    return [name for name in PLUGINS if files.get(f"plugins/{name}/LICENSE") != files["LICENSE"]]


def missing_cli_problems(files):
    """AC-07: CLI がない場合と、開ける手順の場所と、手順を示すことが、1つの文にそろう。"""
    skills = {path.split("/")[3] for path in files if re.fullmatch(r"plugins/[^/]+/skills/[^/]+/SKILL\.md", path)}
    problems = [f"{name}: 案内の文書を決めていない" for name in sorted(skills ^ (set(MISSING_CLI_GUIDES) | WITHOUT_CLI))]
    for name, path in MISSING_CLI_GUIDES.items():
        sentences = re.split(r"(?<=。)", files.get(path, ""))
        if not any(re.search(r"Core不在なら|CLIがなければ|なければ、", sentence) and f"({README_URL})" in sentence
                   and re.search(r"導入の手順.*(?:示|返|案内)", sentence) for sentence in sentences):
            problems.append(f"{name}: CLI がない時に、開ける導入の手順を示していない")
    if "bitz-sdd --version" not in files.get(EXTENSION, ""):
        problems.append("bitz-sdd: 起動の確かめ方がない")
    if f"({EXTENSION.replace('plugins/bitz-sdd/skills/', '../')}" not in files.get("plugins/bitz-sdd/skills/sdd-track/SKILL.md", ""):
        problems.append("sdd-track: 案内の文書を指していない")
    return problems


INSTALL = re.compile(r"(?:uv tool install|uvx|pip install|pipx install|plugin marketplace add|plugin install|plugin add)[^\n`]*")
VERSIONED = re.compile(r"@v?\d|@skills-v|skills-v\d|bitz-sdd-v|releases/download/|@[0-9a-f]{7,40}\b|@main\b")
WARNING = re.compile(r"(?:pip install|uv tool install) bitz(?:`|$)")


def definition_ref(files):
    if DEFINITION not in files:
        return None
    return json.loads(files[DEFINITION])["plugins"][0]["source"]["ref"]


def supported_core(files):
    """スキルの本文に書いた、使える Core の CLI の範囲（1.1 など）。"""
    match = re.search(r"対応範囲はCore (\d+\.\d+)、", files["plugins/bitz-core/skills/bitz-core/SKILL.md"])
    return match and match[1]


def install_problems(files, tags):
    """AC-08: 導入の手順は、存在するタグだけを指し、版を書いた手順は、ルートの README だけにある。"""
    problems = []
    published = definition_ref(files)
    core = supported_core(files)
    if core is None:
        problems.append("使える Core の CLI の範囲を読めない")
    for path, text in sorted(files.items()):
        in_plugin = path.startswith("plugins/")
        if in_plugin and not read_at_run_time(path) or not path.endswith((".md", ".py", ".json", ".toml")) or path == DEFINITION:
            continue
        body = python_strings(text) if path.endswith(".py") else text
        for command in INSTALL.findall(body):
            if WARNING.search(command):  # PyPI の別のプロジェクトを入れさせない注意
                continue
            if path != "README.md":
                if VERSIONED.search(command) or re.search(r"install\s+[\"']?(?:\./plugins|git\+)", command):
                    problems.append(f"{path}: ルートの README のほかに、導入の手順がある: {command}")
                continue
            released = re.search(r"/releases/download/(v(\d+\.\d+)\.\d+)/bitz-(\S+?)-py3", command)
            source = re.search(r"git\+\S+?/BitzSkills(?:\.git)?(?:@([^#\"\s]+))?#subdirectory=plugins/(bitz-core|bitz-sdd)\b", command)
            if released:
                tag, name = released[1], "bitz-core"
                if released[1] != f"v{released[3]}":
                    problems.append(f"{path}: タグと wheel の版が違う: {command}")
            elif source:
                tag, name = source[1], source[2]
            elif "marketplace add" in command:
                if published is None or re.search(r"(?:#|--ref[ =])(?!%s\b)" % re.escape(published), command):
                    problems.append(f"{path}: 公開した定義を指していない: {command}")
                continue
            elif re.search(r"plugin (?:install|add) \S+@bitzskills\b", command) and published is not None:
                continue
            else:
                problems.append(f"{path}: 何を指すかを確かめられない: {command}")
                continue
            if tag not in tags:
                problems.append(f"{path}: 存在するタグを指していない: {command}")
            elif name == "bitz-core" and not re.fullmatch(r"v%s\.\d+" % re.escape(core or "-"), tag):
                problems.append(f"{path}: 使える範囲の Core の版を指していない: {command}")
            elif name == "bitz-sdd" and tag != published:
                problems.append(f"{path}: 定義と同じ組合せのタグを指していない: {command}")
    return problems


def tags_here():
    return set(subprocess.run(["git", "tag", "--list"], cwd=ROOT, check=True, capture_output=True, text=True, timeout=60).stdout.split())


class DistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = load()
        cls.tags = tags_here()

    def changed(self, path, old, new):
        self.assertIn(old, self.files[path], path)
        return {**self.files, path: self.files[path].replace(old, new, 1)}

    def appended(self, path, text):
        return {**self.files, path: self.files.get(path, "") + text}

    def without(self, path):
        return {key: value for key, value in self.files.items() if key != path}

    def test_ac03_manifests_match(self):
        self.assertEqual(manifest_problems(self.files), [])

    def test_ac03_detects_differences(self):
        for name in PLUGINS:
            path = f"plugins/{name}/.claude-plugin/plugin.json"
            data = json.loads(self.files[path])
            for key in ("name", "version", "description"):
                for value in ("9.9.9", ""):
                    with self.subTest(name=name, key=key, value=value):
                        self.assertTrue(manifest_problems({**self.files, path: json.dumps({**data, key: value})}))
            with self.subTest(name=name, missing=True):
                self.assertTrue(manifest_problems(self.without(path)))

    def test_ac04_no_outside_reference(self):
        self.assertEqual(reference_problems(self.files), [])

    def test_ac04_known_paths_are_still_used_and_have_a_reason(self):
        self.assertEqual(set(KNOWN_PATHS) - set(outside_references(self.files)), set())
        self.assertTrue(all(KNOWN_PATHS.values()))

    def test_ac04_detects_outside_reference(self):
        for path in ("plugins/bitz-core/README.md", "plugins/bitz-sdd/skills/sdd-plan/SKILL.md"):
            for text in ("[仕様](../../../../docs/README.md)", "[試験](../../tests/a.md#x)", "`docs/02.設計書/03_SDDフロー.md`", "evals/skills/a.json",
                         "`uv run --project plugins/bitz-core x`", "[壊れた](references/no-such.md)", "`.spec/decisions/ADR-016.md`", "`./plugins/bitz-sdd`",
                         "「agents/release.md」", "[別](../../../bitz-quality/README.md)"):
                with self.subTest(path=path, text=text):
                    self.assertTrue(reference_problems(self.appended(path, "\n" + text + "\n")))
        for path, text in (("plugins/bitz-sdd/schemas/a.json", '{"a": "docs/x.md"}'), ("plugins/bitz-sdd/src/bitz_sdd/a.py", 'X = "docs/x.md"\n')):
            with self.subTest(path=path):
                self.assertTrue(reference_problems({**self.files, path: text}))

    def test_ac04_allows_urls_comments_and_specs(self):
        for path, text in (("plugins/bitz-core/README.md", f"\n[仕様]({HOME}/blob/main/docs/README.md)\n"),
                           ("plugins/bitz-sdd/src/bitz_sdd/a.py", '"""docs/x.md"""\n# docs/x.md\n'),
                           ("plugins/bitz-sdd/spec/a.md", "docs/x.md"), ("plugins/bitz-sdd/README.md", "\n[規範](spec/README.md)\n")):
            with self.subTest(path=path):
                self.assertEqual(reference_problems(self.appended(path, text)), [])

    def test_ac05_license(self):
        self.assertEqual(license_problems(self.files), [])
        for name in PLUGINS:
            with self.subTest(name=name):
                path = f"plugins/{name}/LICENSE"
                self.assertEqual(license_problems(self.without(path)), [name])
                self.assertEqual(license_problems({**self.files, path: "MIT"}), [name])

    def test_ac07_skills_show_an_openable_guide(self):
        self.assertEqual(missing_cli_problems(self.files), [])

    def test_ac07_detects_missing_guide(self):
        for name, path in MISSING_CLI_GUIDES.items():
            for old, new in ((README_URL, "../../README.md"), (README_URL, HOME + "/issues")):
                with self.subTest(name=name, new=new):
                    broken = {**self.files, path: self.files[path].replace(old, new)}
                    self.assertTrue(any(problem.startswith(name) for problem in missing_cli_problems(broken)))
        self.assertTrue(missing_cli_problems({**self.files, "plugins/bitz-sdd/skills/new-skill/SKILL.md": "x"}))

    def test_ac08_install_commands_point_released_tags(self):
        self.assertEqual(install_problems(self.files, self.tags), [])
        self.assertGreaterEqual(len(INSTALL.findall(self.files["README.md"])), 2)

    def test_ac08_detects_bad_commands(self):
        git = "uv tool install \"git+https://github.com/BitzLabs/BitzSkills{}#subdirectory=plugins/{}\""
        tags = self.tags | {"skills-v0.1.0", "skills-v0.1.1", "v1.0.0"}
        bad = [git.format("", "bitz-core"), git.format("@main", "bitz-core"), git.format("@v1.1.99", "bitz-core"), git.format("@v1.0.0", "bitz-core"),
               git.format("@skills-v0.1.0", "bitz-core"), git.format("@skills-v0.1.0", "bitz-sdd"), git.format("@bitz-sdd-v0.22.0", "bitz-sdd"),
               "uv tool install ./plugins/bitz-sdd", "claude plugin marketplace add BitzLabs/BitzSkills", "claude plugin install bitz-sdd@bitzskills",
               f"uv tool install {HOME}/releases/download/v1.1.0/bitz-1.0.1-py3-none-any.whl"]
        for command in bad:
            with self.subTest(command=command):
                self.assertTrue(install_problems(self.appended("README.md", f"\n{command}\n"), tags))

    def test_ac08_with_a_definition(self):
        definition = json.dumps({"plugins": [{"source": {"ref": "skills-v0.1.0"}}]})
        tags = self.tags | {"skills-v0.1.0", "skills-v0.1.1"}
        git = "uv tool install \"git+https://github.com/BitzLabs/BitzSkills@{}#subdirectory=plugins/bitz-sdd\""
        cases = [(git.format("skills-v0.1.0"), True), (git.format("skills-v0.1.1"), False), ("claude plugin marketplace add BitzLabs/BitzSkills", True),
                 ("claude plugin marketplace add BitzLabs/BitzSkills#main", False), ("codex plugin marketplace add BitzLabs/BitzSkills --ref main", False),
                 ("claude plugin install bitz-sdd@bitzskills", True), ("claude plugin install bitz-sdd@other", False)]
        for command, good in cases:
            with self.subTest(command=command):
                files = {**self.appended("README.md", f"\n{command}\n"), DEFINITION: definition}
                self.assertEqual(install_problems(files, tags) == [], good)

    def test_ac08_versioned_commands_only_in_the_root_readme(self):
        command = self.files["README.md"].split("```text\n")[1].split("\n")[1]
        for path in ("plugins/bitz-core/README.md", "plugins/bitz-sdd/skills/sdd-plan/SKILL.md", TECH):
            with self.subTest(path=path):
                self.assertTrue(install_problems(self.appended(path, f"\n{command}\n"), self.tags))

    def test_handoff_schema_copy_is_identical(self):
        copy = ROOT / "plugins/bitz-sdd/skills/sdd-implement/references/handoff.schema.json"
        self.assertEqual(copy.read_bytes(), (ROOT / "evals/skills/schemas/handoff.schema.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
