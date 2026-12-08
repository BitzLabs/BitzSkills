"""評価実行契約、正規化JSON、構造化条件の比較（ADR-092、ADR-093）。"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
from typing import Any

CONTRACT_VERSION = "eval-contract-2.0.0"
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
VALID_DRIVERS = frozenset({"codex", "claude", "agy"})
VALID_SUITES = frozenset({"routing", "core", "sdd", "quality"})


def require(condition: bool, message: str) -> None:
    """契約違反を ValueError で拒否する。"""
    if not condition:
        raise ValueError(message)


def validate_sha256(value: Any, label: str = "sha256") -> str:
    """64桁の小文字16進SHA-256文字列を検証して返す（非公開保持ケース用）。"""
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
    """バイト列のSHA-256を返す（ワークスペース改変検知の内部実装用）。"""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """ファイルのバイト列のSHA-256を返す（非公開保持ケース・改変検知用）。"""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def diff_conditions(expected: dict[str, Any], actual: dict[str, Any], prefix: str = "") -> list[str]:
    """2つの構造化条件辞書の差分キーパス一覧を返す。"""
    diffs: list[str] = []
    for key in sorted(set(expected) | set(actual)):
        path = f"{prefix}.{key}" if prefix else key
        if key not in expected or key not in actual:
            diffs.append(path)
            continue
        left, right = expected[key], actual[key]
        if isinstance(left, dict) and isinstance(right, dict):
            diffs.extend(diff_conditions(left, right, path))
        elif type(left) is not type(right) or left != right:
            diffs.append(path)
    return diffs


def require_matching_condition(actual: Any, expected: dict[str, Any], label: str = "condition") -> None:
    """構造化条件が完全一致することを検証し、不一致時は差分キーを明示して拒否する。"""
    require(isinstance(actual, dict), f"{label}はdictが必要です")
    diffs = diff_conditions(expected, actual)
    require(not diffs, f"{label}が一致しません（差分: {', '.join(diffs)}）")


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
    """スイート非依存の評価実行契約（ADR-092、ADR-093）。日付で変わる値を含めない。"""

    suite: str
    evaluation_set_version: str
    subject_commit: str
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
    held_out_set_sha256: str | None = None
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
        if self.held_out_set_version is not None or self.held_out_set_sha256 is not None:
            require(
                isinstance(self.held_out_set_version, str) and bool(self.held_out_set_version.strip()),
                "heldOutSetVersionが必要です",
            )
            validate_sha256(self.held_out_set_sha256, "heldOutSetSha256")
        require(isinstance(self.extra_condition, dict), "extraConditionはdictが必要です")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "version": self.version,
            "suite": self.suite,
            "evaluationSetVersion": self.evaluation_set_version,
            "subjectCommit": self.subject_commit,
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
            "heldOutSetSha256": self.held_out_set_sha256,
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
            held_out_set_sha256=data.get("heldOutSetSha256"),
            extra_condition=data.get("extraCondition", {}),
        )
        contract.validate()
        return contract
