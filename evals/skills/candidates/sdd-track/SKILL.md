---
name: sdd-track
description: Bitz の既存 PLAN の進捗・着手可能な TASK・段階を進めない理由・再開前の履歴の照会、JOURNAL への追記、試験を実行して検証記録を作る単独の依頼を扱う。既存結果の転記では再実行しない。実装の再開、完了判断、段階通過の下見と記録は各担当に渡す。
metadata:
  version: 0.1.0
  updated: 2026-12-15
---

# 進捗を調べ、指定された記録を残す

対象のワークスペース、PLAN・TASK の ID、照会か記録かを確認する。
[拡張の CLI](../../../../plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md) の「使うかどうか」と「単独の照会と記録」に従い、該当する操作だけを行う。
照会は現在の状態と不足を返して終える。記録は実行した操作と記録先、未実施の事項を示す。
「試験結果を記録して」だけでは転記か再実行か決まらない場合、確認が取れるまで実行も書込みもしない。

実装の再開は sdd-implement、完了判断と段階通過の下見・記録は sdd-converge、
既存の Core 結果の説明だけなら bitz-core に渡す。
