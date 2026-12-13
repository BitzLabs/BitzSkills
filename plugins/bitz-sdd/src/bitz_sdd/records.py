"""verify の記録と品質の記録の読み方（spec/08_plan_status.md §3）。書くのは record_verify.py である。"""

from __future__ import annotations

import hashlib
import json
import os
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, BinaryIO

from bitz_sdd import links
from bitz_sdd.listing import is_real_directory, list_directory, lstat_or_none
from bitz_sdd.schemas import Schemas

UTF8_BOM = b"\xef\xbb\xbf"
HASH_CHUNK = 1 << 16


class RecordMissing(Exception):
    """記録のファイルがない。"""


class RecordInvalid(Exception):
    """記録のファイルはあるが、妥当な記録でない。"""


def open_regular(root: Path, parts: tuple[str, ...]) -> BinaryIO:
    """途中の要素がシンボリックリンクでないディレクトリで、最後の要素が通常のファイルなら開く。シンボリックリンクはたどらない。

    ファイルがなければ RecordMissing、ほかの理由で開けなければ RecordInvalid。NUL や符号化できない文字を含む名前も例外を外へ出さない。
    """
    current = root
    try:
        for component in parts[:-1]:
            current = current / component
            if not stat.S_ISDIR(os.lstat(current).st_mode):
                raise RecordInvalid("途中の要素がシンボリックリンクでないディレクトリでない")
        if not parts:
            raise RecordInvalid("ファイルでない")
        # 確かめた後に置き換えられても、リンクをたどらず、FIFO で止まらないように開いてから確かめる
        descriptor = os.open(current / parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except (FileNotFoundError, NotADirectoryError) as error:
        raise RecordMissing(str(error)) from error
    except (OSError, ValueError) as error:
        raise RecordInvalid(f"通常のファイルとして開けない: {error}") from error
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        raise RecordInvalid("通常のファイルでない")
    return os.fdopen(descriptor, "rb")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"キーが重複している: {key}")
        result[key] = value
    return result


def _reject_constant(name: str) -> Any:
    raise ValueError(f"JSON にない値: {name}")


def parse_json_object(data: bytes) -> dict[str, Any]:
    """UTF-8 の JSON のオブジェクト（キーの重複がない）として読む。読めなければ RecordInvalid。"""
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except (ValueError, RecursionError) as error:
        raise RecordInvalid(f"JSON として読めない: {error}") from error
    if not isinstance(value, dict):
        raise RecordInvalid("JSON のオブジェクトでない")
    return value


def parse_json_record(data: bytes, limit: int) -> dict[str, Any]:
    """記録の内容を §3 の2の条件で読む。"""
    if len(data) > limit:
        raise RecordInvalid(f"大きさが上限の {limit} バイトを超えている")
    if data.startswith(UTF8_BOM):
        raise RecordInvalid("先頭に BOM がある")
    return parse_json_object(data)


def read_json_record(root: Path, parts: tuple[str, ...], limit: int) -> dict[str, Any]:
    """記録のファイルを §3 の1と2の条件で読む。"""
    with open_regular(root, parts) as stream:
        try:
            data = stream.read(limit + 1)
        except OSError as error:
            raise RecordInvalid(f"読めない: {error}") from error
    return parse_json_record(data, limit)


def validate(validator: Any, value: dict[str, Any]) -> None:
    try:
        error = next(iter(validator.iter_errors(value)), None)
    except RecursionError as failure:
        raise RecordInvalid("入れ子が深すぎる") from failure
    if error is not None:
        where = "/".join(str(part) for part in error.absolute_path) or "(トップレベル)"
        raise RecordInvalid(f"スキーマに合わない: {where}")


@dataclass(frozen=True)
class VerifyRecord:
    path: str
    commit: str
    accepted: bool  # 作業ツリーが dirty の記録は受け付けない
    passed: bool


@dataclass
class VerifyRecords:
    records: list[VerifyRecord] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)  # 妥当でない記録のパスと理由。1件でもあれば、TASK の verify を通さない（§5.1）


@dataclass(frozen=True)
class QualityRecord:
    """`plan.json` か `review.json`。value が None なら妥当な記録がなく、problem がその理由である。"""

    value: dict[str, Any] | None
    problem: str


class RecordReader:
    """記録を読み、1回の実行の中で使い回す。"""

    def __init__(self, root: Path, schemas: Schemas):
        self.root = root
        self.schemas = schemas
        self._verify: dict[str, VerifyRecords] = {}
        self._quality: dict[tuple[str, str], QualityRecord] = {}
        self._digests: dict[tuple[str, ...], str | None] = {}

    # 08 §3.1

    def verify_records(self, task_id: str) -> VerifyRecords:
        if task_id not in self._verify:
            self._verify[task_id] = self._read_verify(task_id)
        return self._verify[task_id]

    def _read_verify(self, task_id: str) -> VerifyRecords:
        result = VerifyRecords()
        if not self.schemas.task_id_re.fullmatch(task_id):
            return result
        directory = self.schemas.verify_record_directory(task_id)
        current = self.root
        for index, component in enumerate(directory):
            current = current / component
            if lstat_or_none(current) is None:
                return result
            if not is_real_directory(current):
                result.problems.append(f"{'/'.join(directory[: index + 1])}: シンボリックリンクでないディレクトリでない")
                return result
        for name in [entry.name for entry in list_directory(current)]:
            match = self.schemas.verify_record_re.fullmatch(name)
            if match is None:
                continue  # 名前が形に合わないファイルは黙って無視する
            path = "/".join((*directory, name))
            try:
                value = read_json_record(self.root, (*directory, name), self.schemas.record_max_bytes)
                record = self.verify_record(value, path, match.group(1), task_id)
                if value["role"] == self.schemas.verify_role:
                    result.records.append(record)  # ほかの role の記録は、妥当でも使わない（理由にも書かない）
            except RecordMissing:
                continue
            except RecordInvalid as error:
                result.problems.append(f"{path}: 妥当な記録でない: {error}")
        return result

    def verify_record(self, value: dict[str, Any], path: str, commit: str, task_id: str) -> VerifyRecord:
        """記録に、§3 の3（スキーマ）と §3.1 の条件を当てる。合わなければ RecordInvalid。"""
        validate(self.schemas.observation_validator, value)
        operation = self.schemas.verify_operation
        if value["operation"] != operation:
            raise RecordInvalid(f"operation が {operation} でない")
        passed = value["status"] in self.schemas.record_passing_statuses
        if passed and value["exitCode"] != 0:
            raise RecordInvalid(f"通過の記録なのに exitCode が {value['exitCode']} である")
        if value["subjectCommit"] != commit:
            raise RecordInvalid("subjectCommit がファイル名のコミットと異なる")
        if task_id not in value["argv"]:
            raise RecordInvalid(f"argv に {task_id} がない")
        raw = value["rawResult"]
        if not isinstance(raw, dict) or raw.get("operation") != operation:
            raise RecordInvalid(f"rawResult の operation が {operation} でない")
        if "status" not in raw or raw["status"] != value["status"]:
            raise RecordInvalid("rawResult の status が、記録の status と異なる")
        revision = raw.get("revision")
        if not isinstance(revision, dict) or set(revision) != {"commit", "dirty"} or not isinstance(revision["dirty"], bool):
            raise RecordInvalid("rawResult の revision が、commit と dirty だけを持つオブジェクトでない")
        # ファイル名のコミットは形を確かめてあるので、等しければ revision.commit の形も合う
        if revision["commit"] != commit:
            raise RecordInvalid("rawResult の revision.commit がファイル名のコミットと異なる")
        return VerifyRecord(
            path=path,
            commit=commit,
            accepted=not revision["dirty"],
            passed=passed,
        )

    # 08 §3.2

    def quality_plan(self, task_id: str) -> QualityRecord:
        return self._quality_record(task_id, self.schemas.quality_plan_file, self.schemas.quality_plan_validator)

    def quality_review(self, task_id: str) -> QualityRecord:
        return self._quality_record(task_id, self.schemas.quality_review_file, self.schemas.quality_review_validator)

    def _quality_record(self, task_id: str, name: str, validator: Any) -> QualityRecord:
        key = (task_id, name)
        if key not in self._quality:
            parts = (*self.schemas.quality_record_parts, task_id, name)
            path = "/".join(parts)
            try:
                value = read_json_record(self.root, parts, self.schemas.record_max_bytes)
                validate(validator, value)
                record = QualityRecord(value, "")
            except RecordMissing:
                record = QualityRecord(None, f"{path}: 記録がない")
            except RecordInvalid as error:
                record = QualityRecord(None, f"{path}: 妥当な記録でない: {error}")
            self._quality[key] = record
        return self._quality[key]

    def evidence_file_matches(self, source: str, sha256: str) -> bool:
        """証拠の `source` が指す通常のファイルの SHA-256 が合うか（§3.2 の1〜4）。"""
        if self.schemas.link_skip_scheme_re.match(source) or source.startswith("/") or "\0" in source:
            return False
        parts = links.collapse((), source)
        if not parts:
            return False  # ワークスペースの外か、ルート自身
        if parts not in self._digests:
            self._digests[parts] = self._digest(parts)
        return self._digests[parts] == sha256

    def _digest(self, parts: tuple[str, ...]) -> str | None:
        digest = hashlib.sha256()
        try:
            with open_regular(self.root, parts) as stream:
                while chunk := stream.read(HASH_CHUNK):
                    digest.update(chunk)
        except (RecordMissing, RecordInvalid, OSError):
            return None
        return digest.hexdigest()
