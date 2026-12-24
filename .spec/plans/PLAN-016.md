---
id: PLAN-016
title: "リポジトリ自身の決定記録 ADR 111 件を .spec/decisions/ へ正本移管し用語集 ADR-108 の definedBy を昇格する（提案43 第4段・第4計画）"
status: active
relations:
  serves:
    - MS-001
  related:
    - REQ-009
    - REQ-010
    - REQ-015
    - REQ-018
    - REQ-019
    - REQ-024
    - TECH-001
phases:
  - id: P1
    title: "要件と計画"
    exit:
      - spec: {id: REQ-024, status: approved}
      - check: clean
      - lint: clean
      - manual: 利用者が全 111 件への要約タグ追記（案 1B）・形式調整と superseded 切れリンク解消（案 2A）・読者向け統一リンクと既存 .spec/ 側 95 リンクの構成 5 送り（案 3A-1）・1 章 decisions とタグ集計の後続切り出し（案 4-1）・用語集 ADR-108 昇格と既知警告記録および ADR 分割の後続切り出し（案 5A）・2 段階と実差分後の accepted 承認（案 6A）を決定し、REQ-024 を承認して approved とした
      - manual: 独立の検分で REQ-024・PLAN-016・TASK-054 に重大な指摘が残っていないことを確かめた
    passed:
      commit: "f74693266b7e541bd905d437e1153d65f43989d0"
      at: "2026-12-23"
      by: "HIDE"
      manual:
        - condition: "利用者が全 111 件への要約タグ追記（案 1B）・形式調整と superseded 切れリンク解消（案 2A）・読者向け統一リンクと既存 .spec/ 側 95 リンクの構成 5 送り（案 3A-1）・1 章 decisions とタグ集計の後続切り出し（案 4-1）・用語集 ADR-108 昇格と既知警告記録および ADR 分割の後続切り出し（案 5A）・2 段階と実差分後の accepted 承認（案 6A）を決定し、REQ-024 を承認して approved とした"
          result: "利用者（HIDE）が全 6 論点（案 1B・2A・3A-1・4-1・5A・6A）を決定し REQ-024 を承認して approved とし PR #569 で main へ統合した"
        - condition: "独立の検分で REQ-024・PLAN-016・TASK-054 に重大な指摘が残っていないことを確かめた"
          result: "独立 reviewer の再検分で REQ-024・PLAN-016・TASK-054 の PASS（Major 0・Minor 0）を確認した"
  - id: P2
    title: "111 ベースライン ADR の正本移管・承認・ADR-108 definedBy 昇格と検証"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: 利用者が移管した 111 件の原文突合・要約タグ・リンク 0 切れ・意味不変を確認して accepted 対象 100 件の proposed から accepted への遷移を承認し、TASK-054 完了後の独立コミットで bitz-sdd doc build を実行して decisions 章・specs 100 件・archive 11 件・ADR-108 双方向リンク付き docs/glossary.md の生成と --check 通過、および共存対象手書き資産 6 項目（旧 docs/02.設計書/10_決定記録/ 含む）の非破壊を確かめた
      - manual: PR の CI ログで自己適用 3 検査（check / lint / doc build --check）と適合 fixture 監査が成功し、111 件移管後の既知許容警告（GLOSSARY-FORBID-TERM 23 件および ADR-SIZE 12 件）の棚卸し結果を確認したことを確かめた
    passed:
      commit: "06b89fc352376ab9536f81c3a8a7ff029fa6cb5b"
      at: "2026-12-24"
      by: "HIDE"
      manual:
        - condition: "利用者が移管した 111 件の原文突合・要約タグ・リンク 0 切れ・意味不変を確認して accepted 対象 100 件の proposed から accepted への遷移を承認し、TASK-054 完了後の独立コミットで bitz-sdd doc build を実行して decisions 章・specs 100 件・archive 11 件・ADR-108 双方向リンク付き docs/glossary.md の生成と --check 通過、および共存対象手書き資産 6 項目（旧 docs/02.設計書/10_決定記録/ 含む）の非破壊を確かめた"
          result: "示された結果を確認済みとし、P2 の通過の記録を承認した"
        - condition: "PR の CI ログで自己適用 3 検査（check / lint / doc build --check）と適合 fixture 監査が成功し、111 件移管後の既知許容警告（GLOSSARY-FORBID-TERM 23 件および ADR-SIZE 12 件）の棚卸し結果を確認したことを確かめた"
          result: "示された結果を確認済みとし、P2 の通過の記録を承認した"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/extensions/bitz-doc.yaml、.spec/requirements/REQ-022.md、ほか 25 件）: 示された結果を確認済みとし、P2 の通過の記録を承認した"
---

# PLAN-016 リポジトリ自身の決定記録 ADR 111 件を .spec/decisions/ へ正本移管し用語集 ADR-108 の definedBy を昇格する（提案43 第4段・第4計画）

## 目的

[提案43](../../docs/04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md) 第4段の 4 番目の実行計画（`MS-001` 構成 4）として、
手書きの `docs/02.設計書/10_決定記録/ADR-001_*.md`〜`ADR-111_*.md`（計 111 件：`accepted` 100 件・`superseded` 11 件）を ID 不変で `.spec/decisions/` へ正本移管し、
`.spec/extensions/bitz-doc.yaml` への `decisions` 章追加と `.spec/glossary/10-flow.yaml` 5 語の `definedBy: ["ADR-108"]` 昇格を行う。

## 非目標

- 契約 JSON Schema 4 ファイルの `schemas/core/` 移設・Core 適合監査（`fixtures/core/validate_conformance.py` 等）の `.spec/` 切替・既存 `.spec/` 側（`.spec/technical/` 88・`.spec/requirements/` 6・`.spec/plans/` 1）に残る旧 `10_決定記録/` 参照 95 リンクの一括切替・旧 `docs/02.設計書/` と旧 `docs/03.詳細設計/` および旧 `docs/用語集.md` の物理削除・Gate A 再認定（`MS-001` 構成 5）
- `bitz-sdd` への `x-tags` によるタグ管理・タグ別集計機能追加および `superseded` ADR の `ADR-SIZE` 除外改善（独立した検討テーマ・後続 PLAN へ切り出し）
- 大きな `accepted` ADR 11 件の後継 ADR 群（`supersedes`）による 1 論点＝1 ADR への分割、ならびに ADR 内の禁止語 23 件の整理（上記タグ集計と込みで `MS-002` 側の後続 PLAN へ切り出し）
- `bitz-core`・`bitz-sdd` 本体の機能追加・仕様変更

## 決めたこと（2026-12-23、利用者）

| # | 論点 | 決定 | 理由 |
|---|---|---|---|
| 1 | `ADR-ACCEPT-TAGS`（`bitz-sdd lint` `error`）への対応 | 案 1B: `accepted` 100 件および `superseded` 11 件の全 111 件の `## Decision` 配下に、既存本文を変えずに `- [DECISION]` / `- [RATIONALE]` の 2 行要約タグを追記する | `bitz-sdd` の仕様を変えずに `ADR-ACCEPT-TAGS` を満たし、全 111 件の ADR 書式を統一するため |
| 2 | EARS-AI 誤爆 6 行・`ADR-107` H1 不一致・`superseded` 既存切れリンク 55 件 | 案 2A: 誤爆 6 行は文言を変えず `- ` → `* ` へ変更、`ADR-107` は H1 を `frontmatter.title` へ揃え、`superseded` 9 件の既存切れリンク 55 件はリンク構文を解除して旧文書名をテキスト保持する | 原文の意味を保ったまま `bitz check --full` を通過させ、全 111 件でリンク切れ 0 件を達成するため |
| 3 | ADR 内の相対リンク書式と既存 `.spec/` 側 95 リンクの切替時期 | 案 3A-1: ADR 内は同状態 ADR 間を `ADR-XXX.md`、クロスディレクトリ参照を `../../docs/specs/`・`../../docs/archive/`・`../../docs/glossary.md`・`../../docs/README.md`・`../../docs/book/...` 等の読者向け統一（`04_適合fixture仕様.md` 全 15 件は `TECH-010.md`）とする。既存 `.spec/` 側 95 リンクは構成 5 で一括切替する | `.spec/decisions/`・`docs/specs/`・`docs/archive/` の 3 階層すべてでリンク切れ 0 件と一貫した閲覧体験を両立し、承認済み `TECH`/`REQ` の無用な差分を避けるため |
| 4 | `.spec/extensions/bitz-doc.yaml` への章立て配置 | 案 4-1: まず 1 章 `decisions`（「設計判断記録（ADR）」）を追加して `accepted` 100 件を ID 昇順収録し、`x-tags` によるタグ管理＋`doc build` タグ別集計は後続へ切り出す | 構成 4 の正本移管を止めずに進め、タグ仕様を十分に設計してから横断集計を導入するため |
| 5 | 用語集 `ADR-108` 5 語昇格と既知警告・ADR 分割の扱い | 案 5A: `.spec/glossary/10-flow.yaml` 5 語を `definedBy: ["ADR-108"]` へ昇格（`test_self_tech_baseline_spec.py` 整合更新）。`GLOSSARY-FORBID-TERM` 23 件・`ADR-SIZE` 12 件は既知許容警告として記録し、大きな ADR 11 件の分割は案 4-1 と込みで後続 PLAN へ切り出す | `.spec/` 対応用語 198 語の昇格を完結しつつ、裁定済み ADR 本文を改変しない原則を守り、後継分割をタグ集計と一体で行うため |
| 6 | 段階構成と `proposed` → `accepted` 承認タイミング | 案 6A: 2 段階構成とし、P2 ではまず 100 件を `proposed`（11 件は `superseded`）で移管・検証し、利用者の明示承認を得てから `accepted` へ変更する | `AGENTS.md` の承認原則を厳格に満たし、追記した要約タグとリンク変換の実差分を確認してから `accepted` 確定するため |

## 進め方

- **P1（要件と計画）**: 草案（`REQ-024`、`PLAN-016`、`TASK-054`）を独立 `reviewer` が検分し、利用者の承認により `REQ-024` を `approved`、`PLAN-016` を `active` にする。P1 PR でも `ADR-109` に従い独立コミットで `bitz-sdd doc build` を実行し、軽量経路（`spec-check`）の通過を確認してから `main` へ統合する。なお、P1 時点では `bitz-doc.yaml` 未更新のため一時的に `docs/book/unclassified.md` が生成され `DOC-CONFIG-UNCLASSIFIED: REQ-024`（`info`）が出るが、P2 の `doc build` で解消・自動削除される。
- **P2（111 ベースライン `ADR` の正本移管・承認・`ADR-108` `definedBy` 昇格と検証）**:
  1. `TASK-054`（Q2）で 111 文書（`.spec/decisions/ADR-001.md`〜`ADR-111.md`）をまず `accepted` 対象 100 件=`proposed`・`superseded` 11 件=`superseded` として作業ツリーへステージング配置し、全 111 件への要約タグ追記・形式調整・リンク変換・`bitz-doc.yaml` の `decisions` 章追加・`10-flow.yaml` 5 語 `definedBy` 昇格・新規試験 `tests/tools/test_self_adr_baseline_spec.py` の実装と `tests/tools/test_self_tech_baseline_spec.py` の整合更新を行う。
  2. `proposed` 作業ツリー単体では `TECH-020` §4 により `ADR` 間 `requires` 52 本が `CTX-RELATION-TYPE-001` となるため、司令塔が原文突合・要約タグ確認とあわせ、隔離コピー（`.venv/probe-...`）上で 100 件を `accepted` に切り替えたプローブで `bitz check --full`・`bitz-sdd lint`・`doc build`・3 階層リンク 0 切れ・既知警告棚卸し・試験通過・旧 `10_決定記録/` 無変更を検証したうえで、利用者に 100 件の `proposed` → `accepted` 遷移の明示承認を得る。
  3. 利用者承認後に作業ツリーの 100 件を `accepted` へ更新して `TASK-054` 実装を確定コミットし、独立コミットで `bitz-sdd doc build` を実行したうえで、`record verify TASK-054`・P2 PR の全 CI 通過確認・独立品質レビュー（Q2）を実施する。
  4. 利用者の最終承認後に `TASK-054` `done`・`plan pass PLAN-016 P2 --by 'HIDE'`・`PLAN-016` `done`・最終独立コミットでの `bitz-sdd doc build` を反映し、全 CI 通過後にマージコミットで統合する。
- **提案資料の進捗更新**: `PLAN-016` 完了後の別 PR で提案43 と一覧の進捗欄を更新する（提案40 発見13）。
