---
id: PLAN-013
title: "リポジトリ自身の用語集を .spec/glossary/*.yaml と TECH-001 へ完全移行する（提案43 第4段・第2計画）"
status: done
relations:
  serves:
    - MS-001
  related:
    - REQ-009
    - REQ-010
    - REQ-015
    - REQ-018
    - TECH-001
phases:
  - id: P1
    title: "要件と計画"
    exit:
      - spec: {id: REQ-018, status: approved}
      - spec: {id: TECH-001, status: approved}
      - check: clean
      - lint: clean
      - manual: 利用者が禁止語（forbid）と文脈依存注意（notes）の振り分け方針・TECH-001 既知警告の許容・bitz-doc.yaml への独立章 glossary-conventions 追加を決定し、REQ-018 と TECH-001 を承認して approved とした
      - manual: 独立の検分で REQ-018・TECH-001・PLAN-013・TASK-048 に重大な指摘が残っていないことを確かめた
    passed:
      commit: "ae08481878bc6994e9ebe8d310f6da736f2a99ab"
      at: "2026-12-23"
      by: "HIDE"
      manual:
        - condition: "利用者が禁止語（forbid）と文脈依存注意（notes）の振り分け方針・TECH-001 既知警告の許容・bitz-doc.yaml への独立章 glossary-conventions 追加を決定し、REQ-018 と TECH-001 を承認して approved とした"
          result: "2026-12-23 に利用者が禁止語と文脈依存注意の振り分け方針（案A・案2A）、TECH-001 既知警告の許容（案1A）、bitz-doc.yaml への独立章 glossary-conventions 追加を決定し、PR #554（ae0848187）で REQ-018 と TECH-001 を approved、PLAN-013 を active とした"
        - condition: "独立の検分で REQ-018・TECH-001・PLAN-013・TASK-048 に重大な指摘が残っていないことを確かめた"
          result: "独立 reviewer の再検分で PASS（重大 0 件・軽微 0 件）を確認し、PR #554 の軽量整合検査（spec-check）通過と main 統合を確認した"
  - id: P2
    title: "用語集の正本移管と検証"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: TASK-048 完了後の独立コミットで bitz-sdd doc build を実行し、docs/glossary.md・docs/specs/TECH-001.md・docs/book/glossary-conventions.md の生成と --check 通過、および共存対象の手書き資産 6 項目が管理マニフェストに含まれず非破壊であることを確かめた
      - manual: PR の CI ログで自己適用 3 検査（check / lint / doc build --check）と適合 fixture 監査が成功し、GLOSSARY-FORBID-TERM 警告の棚卸し結果を確認したことを確かめた
    passed:
      commit: "a6fe326e0c9b6ece1a45c4bb370eaec9063c26f7"
      at: "2026-12-23"
      by: "HIDE"
      manual:
        - condition: "TASK-048 完了後の独立コミットで bitz-sdd doc build を実行し、docs/glossary.md・docs/specs/TECH-001.md・docs/book/glossary-conventions.md の生成と --check 通過、および共存対象の手書き資産 6 項目が管理マニフェストに含まれず非破壊であることを確かめた"
          result: "独立コミット（ffe15b421）で bitz-sdd doc build を実行し、docs/glossary.md・docs/specs/TECH-001.md・docs/book/glossary-conventions.md の生成、book/unclassified.md の削除、--check 通過（93 files unchanged）、および共存手書き資産 6 項目の非破壊・管理マニフェスト非収録を確認済み。PLAN-013 done 後も最終独立コミットで再実行して --check 通過を確認する"
        - condition: "PR の CI ログで自己適用 3 検査（check / lint / doc build --check）と適合 fixture 監査が成功し、GLOSSARY-FORBID-TERM 警告の棚卸し結果を確認したことを確かめた"
          result: "PR #556 の CI（Run 51175222817）で自己適用 3 検査と適合 fixture 監査を含む全 17 ジョブの成功、および既知許容 4 ファイル計 19 件の GLOSSARY-FORBID-TERM 警告棚卸し（想定外誤爆 0 件）を確認済み。origin/main（a8d0b94de）取り込み後の最終 push でも全必須チェック通過を確認してからマージする"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/bitz.yaml、.spec/extensions/bitz-doc.yaml、ほか 12 件）: TASK-048 による検査系変更は .spec/extensions/bitz-doc.yaml・REQ-018.md（tests 登録）・tests/tools/test_self_glossary_spec.py（新規追加）のみで既存試験の弱体化はない。他パスは origin/main（PR #555 PLAN-012）取り込みによる正当な追加であり、tests/tools/test_*.py 全 243 件通過を確認済み"
---

# PLAN-013 リポジトリ自身の用語集を .spec/glossary/*.yaml と TECH-001 へ完全移行する（提案43 第4段・第2計画）

## 目的

[提案43](../../docs/04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md) 第4段の 2 番目の実行計画（`MS-001` 構成 2）として、
手書きの [docs/用語集.md](../../docs/glossary.md) の正本を `.spec/glossary/01-product.yaml`〜`10-flow.yaml`（全 206 語）、`TECH-001`（補助小表・多義語・訳語決定・改訂履歴・識別子改名表）、および [表記規則](../../docs/表記規則.md) §11（用語集の使い方）へ完全移管し、`bitz-sdd doc build` による `docs/glossary.md` 自動生成と `bitz-sdd lint` による用語集検査を CI で常時稼働させる。

## 非目標

- 既存の承認済み `REQ`（`REQ-001` の `規範行`・`REQ-003` の `明示report` 等）の文言修正（`MS-002` で扱う）および完了済み `TASK-001`（`明示report`）の書き換え
- `bitz-sdd lint` における文書単位の禁止語検査除外機構の追加（将来の別計画で検討する）
- 特殊表記 11 語の `ja` 正規化（1 対 1 移管を優先し、将来の別計画で検討する）
- `docs/02.設計書/`・`docs/03.詳細設計/`・`docs/02.設計書/10_決定記録/`（ADR）の `.spec/` 正本移管と、未移管定義元の `definedBy` 昇格（`MS-001` 構成 3〜4）
- 旧 `docs/用語集.md` の物理削除・契約 JSON Schema の `schemas/core/` 移設・Core 適合監査切替・Gate A 再認定（`MS-001` 構成 5）
- `bitz-core` および `bitz-sdd` の機能追加

## 決めたこと（2026-12-23、利用者）

| # | 論点 | 決定 | 理由 |
|---|---|---|---|
| 1 | 禁止語（`forbid`）と文脈依存注意（`notes`）の振り分け | 案 A・案 2A: 部分文字列一致で正当表記（`表記規則.md` §4.2・§6）・他用語 `en`/`ja`・一般語へ誤爆しない明確な禁止語 85 語のみ `forbid` へ入れ、文脈依存・誤爆する 12 語（`句`、`IR`、`無視`、`ignore`、`ゲート`、`陳腐化`、`部分検証`、`コア`、`連合`、`取り止め`、`バインディング`、`Digest`）は `notes` に保持する。誤爆のない `統合検証` は `forbid` 維持。承認済み `REQ-001`・`REQ-003` の修正は `MS-002` へ送る | `12_glossary.md` §2.1・§6.3 の仕様に適合させ、誤爆警告を避けつつ真の禁止語混入を可視化するため |
| 2 | `TECH-001` の `bitz-doc.yaml` 上の配置先 | 独立章 `glossary-conventions`（用語と表記の運用・経緯）を新設して `TECH-001` を収録する（`REQ-018` は `sdd-extension` 章） | 用語集の運用・多義語・訳語決定の経緯を独立した入口から辿れるようにするため |
| 3 | `TECH-001` 自身および完了済み `TASK-001` の `GLOSSARY-FORBID-TERM` 警告の扱い | 案 1A: `TECH-001` は `.spec/technical/` に維持し、訳語決定・多義語見出しの歴史記録として発生する `TECH-001` の警告（約 15 行）および完了済み `TASK-001`（1 行）・既存承認済み `REQ-001`（2 行）・`REQ-003`（1 行）を既知の許容警告（`warning`、終了コード 0、`lint: clean` 通過）として明記する | `MS-001` の `.spec/` 正本化方針と独立章収録を維持しつつ、歴史記録の原文を歪めないため |

## 進め方

- **ID 選定の経緯**: PR #552（提案49 S1・S2）が `ADR-110`・`REQ-016`・`REQ-017`・`PLAN-012`・`TASK-046`・`TASK-047` を使用して `main` へ統合されたため、衝突を避けて `REQ-018`・`TECH-001`・`PLAN-013`・`TASK-048` を採番した。

- **P1（要件と計画）**: 草案（`REQ-018`、`TECH-001`、`PLAN-013`、`TASK-048`）を独立 `reviewer` が検分し、利用者の承認により `REQ-018` と `TECH-001` を `approved`、`PLAN-013` を `active` にする。P1 PR でも `ADR-109` に従い独立コミットで `bitz-sdd doc build` を実行し、軽量経路（`spec-check`）の通過を確認してから `main` へ統合する。なお、P1 時点では `.spec/extensions/bitz-doc.yaml` が未更新のため、P1 PR の `doc build` では一時的に `docs/book/unclassified.md` が生成され `bitz-sdd lint` に `DOC-CONFIG-UNCLASSIFIED`（`info`: `REQ-018, TECH-001`）が 1 件出るが、P2（`TASK-048`）で `bitz-doc.yaml` を更新した後の `doc build` で解消・自動削除される。
- **P2（用語集の正本移管と検証）**: `TASK-048`（Q2）で 10 ドメインファイル（`.spec/glossary/01-product.yaml`〜`10-flow.yaml`）、`docs/表記規則.md`（冒頭・§2 の 3・5・6、§3.3 の参照切替および §11 追加）、`.spec/extensions/bitz-doc.yaml`、`AGENTS.md`、移行案内化した旧 `docs/用語集.md`、および新規試験 `tests/tools/test_self_glossary_spec.py` と `REQ-018` の `tests` 登録を実装する。`record verify`・独立品質レビュー・利用者承認を経て `done` とし、独立コミットで `bitz-sdd doc build` を実行して `docs/glossary.md` 等を生成する。
- **`plan pass`・`PLAN-013` 完了後の鮮度維持**: `TASK-048` `done`・`plan pass PLAN-013 P2`・`PLAN-013` `done` の後に最終の独立コミットで `bitz-sdd doc build` を再実行し、全 CI チェック通過後にマージコミットで統合する。
- **提案資料の進捗更新**: `PLAN-013` 完了後の別 PR で提案43 と一覧の進捗欄を更新する（提案40 発見13）。
