# TASK-081 レビュー依頼 第5回

種類: 差分の再レビュー（TASK-082 で古くなった品質の証拠の確かめ直し）
回: 5。担当: 前の回の続き
作業場所: .worktrees/prop50-w7-id-check、ブランチ feat/prop50-w7-id-check、PR なし
対象のコミット: bf01c2017f9764c662c8b66c6265c64236e37e21。前の回の対象: 78f4d020b965a8fe4c974dbaac2e9f579282d9fa
変えたもの（TASK-081 の範囲）: plugins/bitz-sdd/spec/17_ids.md（§2 の --literal-pathspecs、§3.3 の core.warnAmbiguousRefs、§7 の制限5項目）。REQ-034 の tests の登録と Verification の書き方。fixture とスキーマは変わっていない。この差分は、TASK-082 の担当（a77eac0ccc51f31fe）も見ている
証拠: .spec/extensions/bitz-quality/TASK-081/evidence/ の4件を bf01c2017f9764c662c8b66c6265c64236e37e21 で採り直した。schema-check は、スキーマが変わっていないので対象の行だけを改めた。verify の記録は .spec/extensions/bitz-sdd/TASK-081/observations/verify-bf01c2017f9764c662c8b66c6265c64236e37e21.json
特に疑ってほしい所: 規範の変更が前の回の結論を変えないか、証拠と記録の誤り、段階の条件（plan status PLAN-028）の quality が TASK-081 で passed になるか
成果物: .venv/probe-review-task081b/ の diff-review.md（書き足す）と review.json（改める）
