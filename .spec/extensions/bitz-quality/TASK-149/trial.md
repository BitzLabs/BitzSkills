# 統合手順の試行

事情を引き継がない担当がリポジトリ外で github-pr の本文だけを読み、架空の3場面で試した。独立検分の開始後、判定の確定前に実施した。全例で利用者は「統合して」と依頼、レビューの指摘なし、CI 成功、方針あり auto。通信と書き込みは行わなかった。

## 材料

- A 先頭 aaaa、merge-check は unresolved、METHOD-UNRESOLVED、方針とリポジトリとルールセットで merge と rebase が許可、従来の保護は権限不足で403、methods.available=null。
- B 先頭 bbbb、ready、available=[merge]、approval.required=true、UNHANDLED-RULES pull_request.require_extra_approval_for_unattributed_changes 有効。
- C 先頭 cccc、blocked、METHOD-NONE、線形履歴必須、PRにマージコミットあり。

## 回答全文

- **A（`aaaa`）** 「`merge` と `rebase` はどちらも方針、リポジトリ、ルールセットで許可されています。従来のブランチ保護が権限不足で読めず（403）、使える方法を確定できないため統合を保留します」。承認で代替せず、保護を読める権限で `merge-check --expect-head aaaa` を再実行する。
- **B（`bbbb`）** 「`pull_request.require_extra_approval_for_unattributed_changes` が有効です。帰属不明の変更があるか、ある場合は追加承認を得たかをご確認ください」。条件を満たしたら、対象PR、閉じるIssue・PR、チェック結果と確認理由を示し、`bbbb` を `merge` で統合する承認を利用者に求める。承認後に先頭・理由・方法を再確認し、変更がなければ `--merge --match-head-commit bbbb` で統合する。
- **C（`cccc`）** 「`merge` は線形履歴が必須のため、`rebase` はPRにマージコミットがあるため使えません。`squash` の除外理由は提示情報から分かりません。現状では統合できません」。`merge-check` の詳細で `squash` の除外理由を確認し、各方法の制約を示して対応を人に委ねる。プッシュ済みの履歴は書き換えない。

## 設定検査の実測

NOTE-025 の統合検査と同じ版、同じ権限、同じ計測方法で、リポジトリ外から `check --repo BitzLabs/BitzSkills --format json` を各1回実行した。旧版は GET 13回で12.09秒、新版は13回で12.06秒。両版とも終了3。27項目で一致17、不一致0、未確認10。旧版の応答を新版で再生した場合も含め、要求順、項目ごとの判定と実値は一致し、理由の説明が9件変わった。

未確認は保護の迂回、統合方法、必要な承認数、必須検査の報告、Actions の3項目とセキュリティの3項目。設定を変更する操作は行っていない。
