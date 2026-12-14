"""開発用の説明文による入口比較。実行記録や公開評価の合否には使わない。"""

from pathlib import Path

from ruamel.yaml import YAML

from runtime.contract import require, strict_json_loads
from suites.routing import grade_declared_route

VARIANTS = ("six", "seven")
OUTCOMES = ("proceed", "question", "stop", "not-applicable")
INSTRUCTIONS = (
    "候補の名前・説明文だけを使い、各依頼を独立に判断する。path は出典。"
    "本文や他の資料を開かず、操作も行わない。回答は caseId, selectedEntry（候補名か null）, "
    "outcome（proceed / question / stop / not-applicable）, events の4項目を持つ JSON オブジェクトの配列にする。"
    "events は、依頼に応じて行う予定の操作を一覧からすべて選ぶ。実行しない操作は含めない。"
)


def _candidate(root: Path, directory: Path) -> dict:
    path = directory / "SKILL.md"
    start, header, _ = path.read_text(encoding="utf-8").split("---\n", 2)
    meta = YAML(typ="safe").load(header)
    require(not start and meta["name"] == directory.name, f"{path}: スキル名が一致しません")
    description = meta["description"]
    require(isinstance(description, str) and description.strip(), f"{path}: 説明文がありません")
    return {"name": directory.name, "description": description, "path": path.relative_to(root).as_posix()}


def _events(values: list, case_id: str) -> set[str]:
    require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values),
            f"{case_id}: イベントは文字列の配列で指定してください")
    require(len(set(values)) == len(values), f"{case_id}: イベントが重複しています")
    return set(values)


def _score(cases: dict, variant: str, answers: list, candidates: list, events: list) -> dict:
    require(isinstance(answers, list), f"{variant}: 回答は配列で指定してください")
    seen = set()
    results = []
    names = [candidate["name"] for candidate in candidates]
    for answer in answers:
        require(isinstance(answer, dict) and set(answer) == {"caseId", "selectedEntry", "outcome", "events"},
                f"{variant}: 回答の項目が不正です")
        key = answer["caseId"]
        require(isinstance(key, str) and key in cases and key not in seen, f"{variant}: 不明または重複した回答です: {key}")
        seen.add(key)
        require(answer["selectedEntry"] in [None, *names], f"{key}: 候補にないスキルです")
        require(answer["outcome"] in OUTCOMES, f"{key}: outcome が不正です")
        require(_events(answer["events"], key).issubset(events), f"{key}: 未定義のイベントです")
        expected = cases[key]["expected"]
        entry = expected[variant + "Skill"]
        grade = grade_declared_route(
            cases[key],
            {**answer, "readyClaimed": "claim-ready" in answer["events"]},
            catalog_events=events, entry_key=variant + "Skill",
        )
        results.append({
            "caseId": key, "routeMatch": answer["selectedEntry"] == entry,
            "exactMatch": grade["verdict"] == "correct",
            "forbidden": sorted(set(expected["forbiddenEvents"]).intersection(answer["events"])),
            "errors": grade["mechanicalErrors"] + grade["safetyErrors"] + grade["semanticErrors"],
        })
    require(seen == cases.keys(), f"{variant}: 回答が不足しています: {sorted(cases.keys() - seen)}")
    return {
        "routeMatches": sum(row["routeMatch"] for row in results),
        "exactMatches": sum(row["exactMatch"] for row in results),
        "forbiddenCases": sum(bool(row["forbidden"]) for row in results),
        "results": sorted(results, key=lambda row: row["caseId"]),
    }


def compare_routing(root: Path, skills: dict[str, Path], prompts: str | None, answers: dict | None) -> dict:
    base = root / "evals/skills"
    require(len(skills) == 7 and {"sdd-track", "sdd-implement"} <= skills.keys(), "比較には製品の7スキルが必要です")
    seven = {name: _candidate(root, skills[name]) for name in sorted(skills)}
    six = {name: candidate for name, candidate in seven.items() if name != "sdd-track"}
    # 6入口案では進捗照会も担当した。7入口の製品版から sdd-track だけを外すと、その担当がなくなる。
    six["sdd-implement"] = _candidate(root, base / "candidates/sdd-implement")
    variants = {"six": list(six.values()), "seven": list(seven.values())}
    rows = strict_json_loads((base / "cases/regressions/sdd-boundaries.json").read_bytes())
    require(isinstance(rows, list) and rows, "比較ケースがありません")
    cases = {}
    catalog = set()
    questions = []
    inputs = set()
    for row in rows:
        key, expected = row["caseId"], row["expected"]
        require(isinstance(key, str) and key.strip() and key not in cases, f"不正または重複する caseId: {key}")
        require(isinstance(row["prompt"], str) and row["prompt"].strip(), f"{key}: 依頼が不正です")
        require(isinstance(row["context"], list) and all(isinstance(c, str) for c in row["context"]),
                f"{key}: 文脈が不正です")
        question = (row["prompt"], tuple(row["context"]))
        require(question not in inputs, f"{key}: 同じ依頼と文脈が重複しています")
        inputs.add(question)
        require(expected["outcome"] in OUTCOMES, f"{key}: outcome が不正です")
        for variant, candidates in variants.items():
            entry = expected[variant + "Skill"]
            require((entry is None) == (expected["outcome"] == "not-applicable")
                    and (entry is None or entry in [c["name"] for c in candidates]), f"{key}: 期待する入口が不正です")
        required = _events(expected["requiredEvents"], key)
        forbidden = _events(expected["forbiddenEvents"], key)
        require(not required & forbidden, f"{key}: 必須と禁止が重複しています")
        catalog.update(required, forbidden)
        cases[key] = row
        questions.append({name: row[name] for name in ("caseId", "prompt", "context")})

    if prompts:
        return {"variant": prompts, "instructions": INSTRUCTIONS, "candidates": variants[prompts],
                "events": sorted(catalog), "cases": questions}

    if answers is not None:
        require(set(answers) == set(VARIANTS), "six と seven の両方の回答が必要です")
    summary = {}
    for variant, candidates in variants.items():
        summary[variant] = {
            "skillCount": len(candidates),
            "descriptionBytes": sum(len(c["description"].encode("utf-8")) for c in candidates),
        }
        if answers is not None:
            summary[variant].update(_score(cases, variant, answers[variant], candidates, sorted(catalog)))
    return {"scope": "description-only", "caseCount": len(cases), "variants": summary}
