"""Gitの基準版との比較（`03_操作仕様/02_check.md` §5〜§9）。

状態遷移・管理済み文書の削除（§9文書・フロントマター・状態仕様 §6・§9）、承認済み要求の保護（同 §8）、変更範囲の検査の対象選択
（check.md §6）、影響候補（check.md §8）をここへ集約する。いずれもGitの基準版を解決できた場合
（``revision``が``None``でない）だけ、呼び出し側（`check.py`）から呼ばれる。
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING

from . import gitutil
from . import limits as limits_mod
from . import messages
from . import pathown
from .config import Diagnostic
from .document import DocEntry, build_base_catalog

if TYPE_CHECKING:
    from . import approvedhistory

#: 文書・フロントマター・状態仕様 §6。
_REQ_TECH_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"draft", "approved", "rejected"},
    "approved": {"approved", "draft", "outdated"},
    "outdated": {"outdated", "draft", "approved"},
    "rejected": {"rejected"},
}
_ADR_TRANSITIONS: dict[str, set[str]] = {
    "proposed": {"proposed", "accepted", "rejected"},
    "accepted": {"accepted", "superseded"},
    "rejected": {"rejected"},
    "superseded": {"superseded"},
}
_TASK_TRANSITIONS: dict[str, set[str]] = {
    "open": {"open", "done", "cancelled"},
    "done": {"done"},
    "cancelled": {"cancelled"},
}

#: 関係・トレースモデル §3「強さ」。`related`は弱い関係のため含めない。
STRONG_RELATIONS = ("requires", "refines", "addresses", "supersedes")


def ref_document_id(ref: str) -> str:
    """関係の参照先（文書ID・規範文ID、修飾の有無を問わない）から、文書IDの部分を返す。

    ``DOC:AC-01``は``DOC``、``ws::DOC``は``ws::DOC``、``ws::DOC:AC-01``は``ws::DOC``を返す。修飾子の``::``は
    規範文の接尾辞の``:``とは別に扱う（``ref.split(":", 1)[0]``は``ws::DOC``を``ws``へ誤って縮めるため）。
    """

    if "::" in ref:
        workspace, _, local = ref.partition("::")
        return f"{workspace}::{local.split(':', 1)[0]}"
    return ref.split(":", 1)[0]


def _transition_table(kind: str) -> dict[str, set[str]] | None:
    if kind in ("REQ", "TECH"):
        return _REQ_TECH_TRANSITIONS
    if kind == "ADR":
        return _ADR_TRANSITIONS
    if kind == "TASK":
        return _TASK_TRANSITIONS
    return None


def _mk(code, severity, status, summary, path, workspace_id, *, key=None) -> Diagnostic:
    src: dict = {"kind": "file", "workspaceId": workspace_id, "path": path}
    if key is not None:
        src["key"] = key
    return Diagnostic(code=code, severity=severity, resultStatus=status, summary=summary, source=src)


def load_base_catalog(
    git: gitutil.GitInfo,
    cwd: str,
    env: dict[str, str],
    base_commit: str | None,
    workspace_root: str,
    workspace_id: str,
    limits: limits_mod.Limits = limits_mod.ABSOLUTE,
) -> dict[str, DocEntry]:
    """Gitの基準版の文書の一覧を``doc_id -> DocEntry``で返す。解決できなければ空の``dict``。

    ``limits``は現在版の設定から決めた上限で、基準版の文書にも適用する（安全な入出力・互換性 §4.1）。
    """

    if not git.available or git.executable is None or base_commit is None:
        return {}
    return build_base_catalog(git.executable, cwd, env, base_commit, workspace_root, workspace_id, limits)


def unreadable_id_paths(entries: list[DocEntry]) -> set[str]:
    """現在版で文書IDを読めない（フロントマターの不正などで``doc_id``を持たない）ファイルのパスの集合。

    読み込みの不正、フロントマターの構文・スキーマの不正、サイズの上限などでIDを読めないファイルは索引に入らない。
    ファイル名とIDの不一致、EARS-AI構文の不正、IDの重複は、IDを読めているので含まない（``current_ids_present``が扱う）。
    """

    return {pathown.nfc(e.path) for e in entries if e.doc_id is None}


def exclude_unreadable_paths(
    base_by_id: dict[str, DocEntry], unreadable_paths: set[str], current_ids_present: set[str]
) -> dict[str, DocEntry]:
    """基準版の文書のうち、現在版にIDが（どこにも）なく、同じパスに現在版でIDを読めないファイルが存在するものを除いた``doc_id -> DocEntry``を返す。

    その文書は削除ではなく（`SPEC-STATE-TRANSITION-001`にしない）、状態遷移・承認済み要求の保護・影響候補のいずれも比べない
    （比べる現在版がない。`check` §5、文書・フロントマター・状態仕様 §9。確認事項C105）。そのファイル自身の診断は、この比較とは別に、
    呼び出し側が変更されたパスの診断として返す。基準版のIDが現在版の別のパスにあれば、通常どおりIDで対応付けて比べるので除かない
    （文書を移して元のパスに壊れたファイルを置いても、承認済み要求の保護と影響候補を失わない）。IDでもパスでも現在版と対応しない文書
    （パスの変更とIDを読めない破損が同時に起きた場合を含む）も除かないので、従来どおり削除になる。
    """

    if not unreadable_paths:
        return base_by_id
    return {
        doc_id: entry
        for doc_id, entry in base_by_id.items()
        if doc_id in current_ids_present or pathown.nfc(entry.path) not in unreadable_paths
    }


def state_transition_diagnostics(
    base_by_id: dict[str, DocEntry],
    current_by_id: dict[str, DocEntry],
    workspace_id: str,
    *,
    current_ids_present: set[str] | None = None,
    source_ids: set[str] | None = None,
) -> list[Diagnostic]:
    """禁止された状態遷移と、管理済み文書の削除を検査する（文書・フロントマター・状態仕様 §6・§9）。

    基準版と現在版は``documentId``で対応付ける。パスの差だけの変更は
    （``current_by_id``が現在版のIDだけで索引化されているため）同一文書として扱われ、
    リネームとして扱われる。``current_ids_present``（省略時は``current_by_id``のキーと同じ）は、
    IDの重複やフロントマターの破損で`check`の索引（``current_by_id``）から除かれた文書も含む、
    現在版に実在する文書ID全体である。これを使わずに``current_by_id``にあるかどうかだけで
    削除を判定すると、重複したIDで両方が`skip-document`になった文書を「削除された」と誤検出する
    （IDの重複はそれ自体`SPEC-ID-DUPLICATE-001`が既に報告するため、二重に診断を作らない）。

    ``source_ids``を渡すと（`scope: selected`の`full_check_ids`）、対象を``doc_id``がその集合に
    含まれる文書だけへ絞る（`check.md §5`「同じ基準版を対象選択、状態遷移、削除の検出、承認済み要求の保護、
    TASK境界へ使用」）。削除された文書のIDは現在版の索引（`source_ids`の元）に存在し得ないため、
    この絞り込みだけで自然に「明示対象の`check`では削除の診断を生成しない」を満たす。
    """

    if current_ids_present is None:
        current_ids_present = set(current_by_id)

    diags: list[Diagnostic] = []
    for doc_id in sorted(base_by_id):
        if source_ids is not None and doc_id not in source_ids:
            continue
        base_entry = base_by_id[doc_id]
        current_entry = current_by_id.get(doc_id)
        if current_entry is None:
            if doc_id in current_ids_present:
                # IDの重複などで索引から除かれただけで、実際には削除されていない。
                continue
            diags.append(
                _mk(
                    "SPEC-STATE-TRANSITION-001",
                    "error",
                    "failed",
                    messages.DOCUMENT_DELETED,
                    base_entry.path,
                    workspace_id,
                )
            )
            continue
        table = _transition_table(current_entry.kind)
        if table is None:
            continue
        allowed = table.get(base_entry.status)
        if allowed is None or current_entry.status in allowed:
            continue
        diags.append(
            _mk(
                "SPEC-STATE-TRANSITION-001",
                "error",
                "failed",
                messages.state_transition_forbidden(current_entry.kind, base_entry.status, current_entry.status),
                current_entry.path,
                workspace_id,
                key="status",
            )
        )
    return diags


def _statement_semantics(entry: DocEntry) -> dict[str, tuple]:
    """規範文IDごとの意味フィールド（`source`・`raw`を除く）を返す（承認済み要求の保護の比較対象）。"""

    out: dict[str, tuple] = {}
    for stmt in entry.statements:
        out[stmt["id"]] = (
            stmt.get("actor"),
            stmt.get("activation"),
            stmt.get("modality"),
            stmt.get("reason"),
            stmt.get("operation"),
            stmt.get("extensions"),
        )
    return out


def _meaning_change_key(base_entry: DocEntry, current_entry: DocEntry) -> str | None:
    """`title`、EARS-AI規範文の意味フィールド、強い関係のいずれかが変わっていれば、そのキーを返す。

    `implements`、`tests`、`verify`、`related`、`x-`の拡張フィールド、説明文だけの変更は対象外
    （文書・フロントマター・状態仕様 §8）。
    """

    if base_entry.title != current_entry.title:
        return "title"
    base_relations = (base_entry.frontmatter or {}).get("relations") or {}
    current_relations = (current_entry.frontmatter or {}).get("relations") or {}
    for relation in STRONG_RELATIONS:
        if (base_relations.get(relation) or []) != (current_relations.get(relation) or []):
            return f"relations.{relation}"
    if _statement_semantics(base_entry) != _statement_semantics(current_entry):
        return "statements"
    return None


def protection_enabled(config: dict | None) -> bool:
    """承認済み要求の保護が有効か（`safety.protectApprovedRequirements`。既定は有効。ワークスペース・設定仕様 §5）。"""

    if not isinstance(config, dict):
        return True
    safety = config.get("safety")
    if not isinstance(safety, dict):
        return True
    return safety.get("protectApprovedRequirements", True) is not False


#: 違反の候補の文書IDの集合から、途中のコミットの判定（:class:`bitz.approvedhistory.Verdict`）を返す関数。
HistoryJudge = Callable[[set[str]], "approvedhistory.Verdict"]


def approved_protection_diagnostics(
    base_by_id: dict[str, DocEntry],
    current_by_id: dict[str, DocEntry],
    workspace_id: str,
    *,
    source_ids: set[str] | None = None,
    history: HistoryJudge | None = None,
) -> list[Diagnostic]:
    """`approved`のREQとTECHの意味が変わったときに、状態を戻していない場合を検査する（文書・フロントマター・状態仕様 §8、§8.1、§8.2）。

    まず基準版と現在版の端点だけを比べ、違反の候補を求める。違反の候補がある場合だけ``history``を呼び、途中のコミットに
    状態を`draft`または`outdated`へ変えた版がある文書を除く（§8.1）。途中のコミットを完全には読めない場合は、すべての候補を
    違反のままとし、`CHECK-APPROVED-MEANING-HISTORY`の文言にする。``history``が``None``なら、端点の比較だけで判定する。
    診断は1文書に1件で、`source.key`は変わった項目のうち最初のもの、`evidence`は持たない（§8.2）。

    ``source_ids``（`scope: selected`の`full_check_ids`）を渡すと、対象をその集合内の文書だけへ
    絞る（`check.md §5`）。
    """

    candidates: list[tuple[str, DocEntry, str]] = []
    for doc_id in sorted(base_by_id):
        if source_ids is not None and doc_id not in source_ids:
            continue
        base_entry = base_by_id[doc_id]
        if base_entry.kind not in ("REQ", "TECH") or base_entry.status != "approved":
            continue
        current_entry = current_by_id.get(doc_id)
        if current_entry is None or current_entry.status != "approved":
            # 削除は`STATE-TRANSITION`が扱う。状態を戻していれば保護は働かない。
            continue
        key = _meaning_change_key(base_entry, current_entry)
        if key is not None:
            candidates.append((doc_id, current_entry, key))
    if not candidates:
        # 違反の候補がなければ、途中のコミットを読まない（`check` §5）。
        return []

    incomplete = False
    recognized: frozenset[str] = frozenset()
    if history is not None:
        verdict = history({doc_id for doc_id, _entry, _key in candidates})
        incomplete = verdict.incomplete
        recognized = verdict.recognized

    diags: list[Diagnostic] = []
    for doc_id, current_entry, key in candidates:
        if not incomplete and doc_id in recognized:
            continue
        diags.append(
            _mk(
                "SPEC-SAFETY-APPROVED-001",
                "error",
                "failed",
                messages.approved_meaning_changed(current_entry.kind, history_incomplete=incomplete),
                current_entry.path,
                workspace_id,
                key=key,
            )
        )
    return diags


def by_path(entries: Iterable[DocEntry]) -> dict[str, DocEntry]:
    """文書のパス（NFC）→文書。Gitのパスとの照合に使う（安全な入出力・互換性 §6.1）。

    NFCで同じになるパスが複数あれば、先に現れた文書を残す（入力の並びが決定的なので、結果も決定的である）。
    """

    index: dict[str, DocEntry] = {}
    for entry in entries:
        index.setdefault(pathown.nfc(entry.path), entry)
    return index


def _owning_doc_id(path: str, current_by_path: dict[str, DocEntry], base_by_path: dict[str, DocEntry]) -> str | None:
    key = pathown.nfc(path)
    entry = current_by_path.get(key)
    if entry is None:
        entry = base_by_path.get(key)
    return entry.doc_id if entry is not None else None


def build_reverse_index(current_by_id: dict[str, DocEntry], field: str) -> dict[str, set[str]]:
    """``implements``または``tests[].path``のパスの逆索引を返す（`check.md §6`）。

    `rejected`のREQとTECHは所有の逆索引へ含めない。
    """

    index: dict[str, set[str]] = {}
    for doc_id, entry in current_by_id.items():
        if entry.kind not in ("REQ", "TECH") or entry.status == "rejected":
            continue
        if field == "implements":
            paths = entry.frontmatter.get("implements") or []
        else:
            paths = [
                t.get("path")
                for t in (entry.frontmatter.get("tests") or [])
                if isinstance(t, dict) and t.get("path")
            ]
        for p in paths:
            index.setdefault(pathown.nfc(p), set()).add(doc_id)
    return index


def changed_selection(
    changed_paths: list,
    current_by_path: dict[str, DocEntry],
    base_by_path: dict[str, DocEntry],
    implements_index: dict[str, set[str]],
    tests_index: dict[str, set[str]],
) -> tuple[set[str], int, int]:
    """引数なしの`check`の対象文書の選択（`check.md §6`）。

    戻り値は``(owning_doc_ids, changedPathCount, excludedCodeTestPathCount)``。仕様文書のパスは
    フロントマターのIDへ（現在版になければ削除の検出用に基準版へ）正規化し、コードとテストのパスは
    `implements`／`tests[].path`の逆索引で正規化する。どの逆索引にも該当しないコードとテストのパスは
    件数だけを残す（診断を出さない）。

    件数はパスごとに数える（`check` §9、ADR-083の決定2）。`changedPathCount`は変更集合のパスの数、`excludedCodeTestPathCount`は
    どの逆索引にも該当しないコードまたはテストのパスの数とする。同じパスが複数の項目（基準版からインデックスの追加と、インデックスから
    作業ツリーの変更など）に現れても1つと数え、名前の変更は移動元と移動先の2つのパスとして数える（``old_path``を持つ項目も、2つのパスとする）。
    """

    owning: set[str] = set()
    paths: list[str] = []
    seen: set[str] = set()
    invalid: set[bytes] = set()
    for c in changed_paths:
        if getattr(c, "raw", None) is not None:
            # 名前をUTF-8として読めないパスも、どの逆索引にも該当しないパスとして数える（安全な入出力・互換性 §6、ADR-084の決定1）。
            invalid.add(c.raw)
            continue
        for p in (c.old_path, c.path):
            if p and p not in seen:
                seen.add(p)
                paths.append(p)
    excluded = len(invalid)
    for p in paths:
        if p.startswith(".spec/"):
            doc_id = _owning_doc_id(p, current_by_path, base_by_path)
            if doc_id is not None:
                owning.add(doc_id)
            continue
        key = pathown.nfc(p)
        ids = implements_index.get(key, set()) | tests_index.get(key, set())
        if ids:
            owning.update(ids)
        else:
            excluded += 1
    return owning, len(paths) + len(invalid), excluded


def changed_spec_document_ids(
    changed_paths: list,
    current_by_path: dict[str, DocEntry],
    base_by_path: dict[str, DocEntry],
    kinds: tuple[str, ...] = ("REQ", "TECH"),
) -> set[str]:
    """仕様文書のパスが直接変更された、``kinds``の文書のIDの集合を返す（影響候補 `check.md §8`の出発点）。

    `related`、コード、テストの変更を出発点にしない（§8）ため、仕様文書のパスの直接の変更だけを見る。
    """

    result: set[str] = set()
    for c in changed_paths:
        if getattr(c, "raw", None) is not None:
            continue
        for p in (c.path, c.old_path):
            if p is None or not p.startswith(".spec/"):
                continue
            key = pathown.nfc(p)
            entry = current_by_path.get(key) or base_by_path.get(key)
            if entry is not None and entry.doc_id is not None and entry.kind in kinds:
                result.add(entry.doc_id)
    return result


def impact_candidate_diagnostics(
    changed_doc_ids: set[str],
    current_by_id: dict[str, DocEntry],
    workspace_id: str,
    *,
    source_ids: set[str] | None = None,
    normalize: Callable[[str], str] | None = None,
    qualify_summary_ids: bool = False,
) -> list[Diagnostic]:
    """変更されたREQまたはTECHへ強く依存する`approved`の文書を警告する（`check.md §8`）。

    ``source_ids``（`scope: selected`の`full_check_ids`）を渡すと、警告を出す側（依存元）の文書を
    その集合内だけへ絞る（`check.md §5`）。

    ``normalize``（複合ワークスペース内の単独操作）は、参照先の文書ID（修飾IDを含む）を``changed_doc_ids``と
    同じ表現へそろえる。作業ワークスペース自身を修飾した参照（``ws::DOC``）を修飾のないIDへ戻すのに使う。

    ``qualify_summary_ids``（複合ワークスペース内）は、`summary`に差し込む依存元と変更された文書のIDを、作業ワークスペースの
    IDで修飾する（複合ワークスペース仕様 §4、確認事項C69）。
    """

    def _display(identifier: str) -> str:
        return identifier if not qualify_summary_ids or "::" in identifier else f"{workspace_id}::{identifier}"

    diags: list[Diagnostic] = []
    for doc_id in sorted(current_by_id):
        if source_ids is not None and doc_id not in source_ids:
            continue
        entry = current_by_id[doc_id]
        if entry.status != "approved":
            continue
        relations = (entry.frontmatter or {}).get("relations") or {}
        for relation in STRONG_RELATIONS:
            hit_id: str | None = None
            for ref in relations.get(relation) or []:
                target_id = ref_document_id(ref)
                if normalize is not None:
                    target_id = normalize(target_id)
                if target_id in changed_doc_ids:
                    hit_id = target_id
                    break
            if hit_id is not None:
                diags.append(
                    _mk(
                        "SPEC-IMPACT-OUTDATED-001",
                        "warning",
                        "passed_with_warnings",
                        messages.impact_outdated(_display(doc_id), _display(hit_id)),
                        entry.path,
                        workspace_id,
                        key=f"relations.{relation}",
                    )
                )
    return diags


def strong_dependency_closure(
    start_ids: set[str],
    current_by_id: dict[str, DocEntry],
    *,
    normalize: Callable[[str], str] | None = None,
) -> set[str]:
    """``start_ids``から強い関係（`STRONG_RELATIONS`）を前方へ辿った推移閉包を返す（`check.md §3`）。

    複合ワークスペースの統合索引（``current_by_id``が``ws::ID``のキーを含む）では、修飾した参照
    （``ws::DOC``・``ws::DOC:AC-01``）の文書IDを修飾のまま索引から引き、ワークスペースをまたいで辿る。
    ``normalize``は、辿る前に文書IDを``start_ids``と同じ表現へそろえる（作業ワークスペース自身を指す
    ``ws::DOC``を修飾のない``DOC``へ戻す）。
    """

    seen: set[str] = set()
    frontier = list(start_ids)
    while frontier:
        cur = frontier.pop()
        entry = current_by_id.get(cur)
        if entry is None:
            continue
        relations = (entry.frontmatter or {}).get("relations") or {}
        for relation in STRONG_RELATIONS:
            for ref in relations.get(relation) or []:
                target_id = ref_document_id(ref)
                if normalize is not None:
                    target_id = normalize(target_id)
                if target_id in current_by_id and target_id not in seen and target_id not in start_ids:
                    seen.add(target_id)
                    frontier.append(target_id)
    return seen
