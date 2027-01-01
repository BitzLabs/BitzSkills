---
id: NOTE-023
title: "GitHub の統合条件と保護設定の取得経路"
status: open
kind: investigation
question: "従来の保護を読めないとき、どの条件を別の経路から確認できるか"
relations:
  analyzes: [REQ-017, REQ-021]
  related: [REQ-016, REQ-023, TASK-145, ADR-110, ADR-111]
---

# NOTE-023 GitHub の統合条件と保護設定の取得経路

## 問いと背景

PLAN-035 P1。BitzLabs/BitzSkills の main が 1111da972304c805adcedea17f7b66992de88784 の時点で調査した。保護設定は Git の履歴に固定されない。ここでの数値は取得時の値である。

## 検討の内容

### T01 何を読んで何を決めるか

パスは REST のリポジトリ配下。根拠は 04_merge_check §2〜8、02_check §2〜3、mergestate.py の MergeReader.state。

| 取得元 | 判断に使う情報 | 不足するときに確定できないこと |
|---|---|---|
| 既定ブランチの参照とその版の方針、PR の始めと終わり | 対象、先頭、競合、下書き、出所、閉じる Issue 候補 | 同じ版の検査か。先頭変更時は古い判定を採用しない |
| compare、PR の commits と files | 遅れ、親の数、メッセージ、移動前後の名前 | 最新性、統合方法、検証手順への影響。件数不足は空としない |
| PR の reviews、collaborators の permission | 承認者、権限、対象コミット、変更要求 | 必要数を満たす有効な承認 |
| 先頭の check-runs と status | 名前、アプリ、件数、終了結果 | 同じ名前の別アプリや古い成功を除いた必須検査の合否 |
| リポジトリ設定、rules/branches/main、branches/main/protection | 許可された方法の共通部分、線形履歴、キュー、PR、必須検査、承認 | 一方の保護に追加制約がある可能性。方法、検査、承認、保護の確定に影響 |

### T02 過去の事象と現在の観測

- PR #660 の当時の merge-check は従来の保護が 403 で、CHECKS、METHOD、PROTECTION、REVIEWS の各 UNRESOLVED を報告した。当時の GraphQL では defaultBranchRef.branchProtectionRule が null で、PR は CLEAN、MERGEABLE だった。#661、#662 も利用者が許可した代替確認で統合した。両件で同じ4診断が出たという記録はない。
- 今回、同じリポジトリで gh api の GET により pulls/660〜662 の merged がすべて真、統合先のコミットが順に 40d5e9f19、cba503cd3、1111da972 と確認した。統合前の判定は再現できない。
- 今回の連携権限で branches/main/protection は 403（Resource not accessible by integration）。branches/main は protected が真、protection.enabled が偽、同じ応答の検査一覧は空。rules/branches/main は削除と強制更新の制限、PR、必須検査6件、最新化必須を返した。PR の通常の必要承認数は0でも require_extra_approval_for_unattributed_changes は真。リポジトリとルールの双方で rebase と merge を許していた。これだけで従来の保護の不存在は証明できない。
- gh api --method GET graphql に repository の defaultBranchRef と branchProtectionRule.requiresLinearHistory を求める query を渡した。data のキーは __schema だけで repository はなかった。通信成功だけでは値を取得できたと扱えない。今回 POST は試していない。

### T03 判定への影響と未検証の組合せ

以下は規範からの分析と試験案で、権限や設定を変更しての実測ではない。

| 条件 | P2 で決める期待結果 |
|---|---|
| 従来のみ、ルールセットのみ、両方、両方なし | 各経路で存在と不存在を別に確かめる。両方なら制約を重ねる。両方なしでも方針と AC-20 の承認条件を残す |
| 403、権限による非表示、null、項目欠落 | 明示的な保護なしの応答と区別。必要な値が不明なら AC-25 に従い unresolved |
| レート制限、通信失敗、部分エラー、一覧の途中切断 | 要求回数を制限し、得られた値と欠けた範囲を分ける。別 API への無条件の再試行はしない |
| 同じ対象、同じ項目で矛盾 | 対象と時点を再確認し、解消しなければ未確認。保護の種類の違いは矛盾に数えない |

設定検査では、読めない値によらず一致か不一致が決まる場合、その結果を使う（REQ-017 AC-16）。統合検査では、迂回できる者だけを読めない場合を除き、保護の読取り失敗は PROTECTION-UNRESOLVED の理由になる（04_merge_check §8）。上表の未確認は理由を指す。最終結果は blocked の理由があればそちらが優先する（REQ-021 AC-27）。

線形履歴の要否が読めなければ merge を許可できない。rebase は線形履歴と両立するが、親が複数のコミットを含む PR では REQ-021 AC-13 が merge だけを許す。今回の #661、#662 のように main を取り込んだ場合、rebase への切替えでは解決しない。

## 推奨と未解決の点

まず GET のまま取得元と不足理由を分けて表示する。GraphQL の本採用は保留する。REQ-017 と REQ-021 の AC-01 は GET 限定である。POST の例外を検討する場合は、固定した読取り専用の query に限る条件と、権限別に同じ情報を確認できる証拠をそろえ、利用者の承認を得る。今回の代替確認を一般の自動承認に広げない。

管理権限のある場合との比較、設定が既知の4構成、部分失敗とレート制限の合成試験は未実施。P2 の判定表に残し、同等性が確かめられない項目は補完しない。

## 出典

- plugins/bitz-github/spec/01_policy.md §3.2、02_check.md §2〜3、04_merge_check.md §2〜8
- plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergestate.py、mergerules.py、protection.py
- BitzLabs/BitzSkills PR #660〜662 の統合時の確認記録と上記の読取り結果
