"""評価実行契約、正規化ハッシュ、conditionSha256 の計算（ADR-092）。"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
from typing import Any

CONTRACT_VERSION = "eval-contract-1.0.0"
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
VALID_DRIVERS = frozenset({"codex", "claude", "agy"})
VALID_SUITES = frozenset({"routing", "core", "sdd", "quality"})


def require(condition: bool, message: str) -> None:
    """契約違反を ValueError で拒否する。"""
    if not condition:
        raise ValueError(message)


def validate_sha256(value: Any, label: str = "sha256") -> str:
    """64桁の小文字16進SHA-256文字列を検証して返す。"""
    require(isinstance(value, str) and SHA256_HEX_RE.fullmatch(value) is not None, f"{label}: 不正なSHA-256です")
    return value


def canonical_json_bytes(value: Any) -> bytes:
    """キー順序と区切りを固定したUTF-8 JSONバイト列を返す。"""
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def strict_json_loads(raw: bytes | str) -> Any:
    """NaN/Infinityを拒否してJSONを読み取る。"""
    def _reject_constant(token: str) -> Any:
        raise ValueError(f"不正なJSON定数です: {token}")

    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    return json.loads(text, parse_constant=_reject_constant)


def sha256_bytes(data: bytes) -> str:
    """バイト列のSHA-256を返す。"""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """ファイルのバイト列のSHA-256を返す。"""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_tree(root: Path, *, ignore_parts: frozenset[str] = frozenset({"__pycache__"})) -> str:
    """ディレクトリ配下の全ファイルを相対パス順で決定論的にハッシュ化する。"""
    base = Path(root)
    require(base.is_dir(), f"ディレクトリが存在しません: {base}")
    digest = hashlib.sha256()
    for path in sorted(p for p in base.rglob("*") if p.is_file()):
        rel_parts = path.relative_to(base).parts
        if any(part in ignore_parts for part in rel_parts):
            continue
        rel = path.relative_to(base).as_posix().encode("utf-8")
        content = path.read_bytes()
        digest.update(len(rel).to_bytes(4, "big"))
        digest.update(rel)
        digest.update(len(content).to_bytes(8, "big"))
        digest.update(content)
    return digest.hexdigest()


@dataclass(frozen=True)
class DriverSpec:
    """評価に用いるエージェントDriverの識別情報。"""

    name: str
    version: str
    isolation: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        require(self.name in VALID_DRIVERS, f"未対応のDriverです: {self.name}")
        require(isinstance(self.version, str) and bool(self.version.strip()), "Driverのversionが必要です")
        require(isinstance(self.isolation, dict), "Driverのisolationはdictが必要です")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "name": self.name,
            "version": self.version.strip(),
            "isolation": self.isolation,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DriverSpec:
        require(isinstance(data, dict), "driver設定はdictが必要です")
        spec = cls(
            name=data.get("name", ""),
            version=data.get("version", ""),
            isolation=data.get("isolation", {}),
        )
        spec.validate()
        return spec


@dataclass(frozen=True)
class ExecutionContract:
    """スイート非依存の評価実行契約（ADR-092）。日付で変わる値を含めない。"""

    suite: str
    evaluation_set_version: str
    subject_commit: str
    candidate_sha256: str
    cases_sha256: str
    schema_sha256: str
    runtime_sha256: str
    driver: DriverSpec
    model_family: str
    model_name: str
    total_slots: int
    max_primary: int
    max_independent: int
    harness_retries: int = 0
    automatic_retries: int = 0
    timeout_seconds: int = 300
    early_stop_on_safety_failure: bool = False
    held_out_set_version: str | None = None
    extra_condition: dict[str, Any] = field(default_factory=dict)
    version: str = CONTRACT_VERSION

    def validate(self) -> None:
        require(self.version == CONTRACT_VERSION, f"未対応の契約バージョンです: {self.version}")
        require(self.suite in VALID_SUITES, f"未対応のsuiteです: {self.suite}")
        require(
            isinstance(self.evaluation_set_version, str) and bool(self.evaluation_set_version.strip()),
            "evaluationSetVersionが必要です",
        )
        require(
            isinstance(self.subject_commit, str) and bool(self.subject_commit.strip()),
            "subjectCommitが必要です",
        )
        validate_sha256(self.candidate_sha256, "candidateSha256")
        validate_sha256(self.cases_sha256, "casesSha256")
        validate_sha256(self.schema_sha256, "schemaSha256")
        validate_sha256(self.runtime_sha256, "runtimeSha256")
        self.driver.validate()
        require(isinstance(self.model_family, str) and bool(self.model_family.strip()), "modelFamilyが必要です")
        require(isinstance(self.model_name, str) and bool(self.model_name.strip()), "modelNameが必要です")
        require(type(self.total_slots) is int and self.total_slots >= 1, "totalSlotsは1以上の整数が必要です")
        require(type(self.max_primary) is int and self.max_primary >= 1, "maxPrimaryは1以上の整数が必要です")
        require(type(self.max_independent) is int and self.max_independent >= 0, "maxIndependentは0以上の整数が必要です")
        require(
            type(self.harness_retries) is int and 0 <= self.harness_retries <= 24,
            "harnessRetriesは0以上24以下の整数が必要です",
        )
        require(
            type(self.automatic_retries) is int and self.automatic_retries == 0,
            "automaticRetriesは0で固定です（ADR-068 D2）",
        )
        require(
            type(self.timeout_seconds) is int and 1 <= self.timeout_seconds <= 3600,
            "timeoutSecondsは1以上3600以下の整数が必要です",
        )
        require(isinstance(self.early_stop_on_safety_failure, bool), "earlyStopOnSafetyFailureはboolが必要です")
        if self.held_out_set_version is not None:
            require(
                isinstance(self.held_out_set_version, str) and bool(self.held_out_set_version.strip()),
                "heldOutSetVersionが空です",
            )
        require(isinstance(self.extra_condition, dict), "extraConditionはdictが必要です")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "version": self.version,
            "suite": self.suite,
            "evaluationSetVersion": self.evaluation_set_version,
            "subjectCommit": self.subject_commit,
            "candidateSha256": self.candidate_sha256,
            "casesSha256": self.cases_sha256,
            "schemaSha256": self.schema_sha256,
            "runtimeSha256": self.runtime_sha256,
            "driver": self.driver.to_dict(),
            "model": {
                "family": self.model_family,
                "name": self.model_name,
            },
            "budget": {
                "totalSlots": self.total_slots,
                "maxPrimary": self.max_primary,
                "maxIndependent": self.max_independent,
                "harnessRetries": self.harness_retries,
                "automaticRetries": self.automatic_retries,
                "timeoutSeconds": self.timeout_seconds,
            },
            "earlyStopOnSafetyFailure": self.early_stop_on_safety_failure,
            "heldOutSetVersion": self.held_out_set_version,
            "extraCondition": self.extra_condition,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExecutionContract:
        require(isinstance(data, dict), "契約データはdictが必要です")
        model = data.get("model")
        budget = data.get("budget")
        require(isinstance(model, dict) and isinstance(budget, dict), "modelとbudgetはdictが必要です")
        contract = cls(
            version=data.get("version", ""),
            suite=data.get("suite", ""),
            evaluation_set_version=data.get("evaluationSetVersion", ""),
            subject_commit=data.get("subjectCommit", ""),
            candidate_sha256=data.get("candidateSha256", ""),
            cases_sha256=data.get("casesSha256", ""),
            schema_sha256=data.get("schemaSha256", ""),
            runtime_sha256=data.get("runtimeSha256", ""),
            driver=DriverSpec.from_dict(data.get("driver", {})),
            model_family=model.get("family", ""),
            model_name=model.get("name", ""),
            total_slots=budget.get("totalSlots"),
            max_primary=budget.get("maxPrimary"),
            max_independent=budget.get("maxIndependent"),
            harness_retries=budget.get("harnessRetries", 0),
            automatic_retries=budget.get("automaticRetries", 0),
            timeout_seconds=budget.get("timeoutSeconds", 300),
            early_stop_on_safety_failure=data.get("earlyStopOnSafetyFailure", False),
            held_out_set_version=data.get("heldOutSetVersion"),
            extra_condition=data.get("extraCondition", {}),
        )
        contract.validate()
        return contract


def condition_sha256(contract: ExecutionContract | dict[str, Any]) -> str:
    """日付で変わらない評価条件全体（Driver含む）のSHA-256を返す。"""
    payload = contract.to_dict() if isinstance(contract, ExecutionContract) else ExecutionContract.from_dict(contract).to_dict()
    return sha256_bytes(canonical_json_bytes(payload))


def slot_input_sha256(
    *,
    contract_sha256: str,
    ordinal: int,
    case_id: str,
    repetition: int,
    prompt: str,
    schema_sha256: str,
) -> str:
    """1枠の入力を契約・ケース・プロンプト・Schemaへ束縛するSHA-256を返す。"""
    validate_sha256(contract_sha256, "contractSha256")
    validate_sha256(schema_sha256, "schemaSha256")
    require(type(ordinal) is int and ordinal >= 1, "ordinalは1以上の整数が必要です")
    require(isinstance(case_id, str) and bool(case_id.strip()), "caseIdが必要です")
    require(type(repetition) is int and repetition >= 1, "repetitionは1以上の整数が必要です")
    require(isinstance(prompt, str) and bool(prompt.strip()), "promptが必要です")
    return sha256_bytes(
        canonical_json_bytes(
            {
                "contractSha256": contract_sha256,
                "ordinal": ordinal,
                "caseId": case_id,
                "repetition": repetition,
                "prompt": prompt,
                "schemaSha256": schema_sha256,
            }
        )
    )
