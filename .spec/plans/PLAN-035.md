---
id: PLAN-035
title: "GitHub の保護設定を取得できないときの統合判定を改善する"
status: active
relations:
  related: [REQ-016, REQ-017, REQ-021, REQ-023, ADR-110, ADR-111]
phases:
  - id: P1
    title: "取得経路と権限の調査"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - manual: "PR #660〜662 の事象を照合し、実測と未確認、補完できる条件を独立に検分した"
    passed:
      commit: "7420b795c566e31b8accf06924d17a0a2ff82c08"
      at: "2027-01-01"
      by: "Hide"
      manual:
        - condition: "PR #660〜662 の事象を照合し、実測と未確認、補完できる条件を独立に検分した"
          result: "PR #660〜662 の記録、実測と未確認の区別、補完の限界を NOTE-023 で確認。独立再検分後に利用者が P1 通過を承認した。"
  - id: P2
    title: "取得と判定の契約"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - manual: "利用者が補完の採否、ADR、必要な要求の変更と判定表を承認した"
    passed:
      commit: "e236af28dce4284a2b9470ba4c03dbd274765d56"
      at: "2027-01-01"
      by: "Hide"
      manual:
        - condition: "利用者が補完の採否、ADR、必要な要求の変更と判定表を承認した"
          result: "sdd-converge で確認。利用者が ADR-122 と NOTE-024 の判定表、GET 限定維持、GraphQL 補完見送り、要求変更なしを承認した"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 承認した ADR-122 を閲覧用文書の章に加えた差分だけで、検査条件に変更なし"
  - id: P3
    title: "取得処理と共通化"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - manual: "既存の成功結果を保ち、部分失敗と非変更を試験し、依存方向と分岐カバレッジを確認した"
    passed:
      commit: "655e404e1f7e55459664808c527cf1234f3f0860"
      at: "2027-01-01"
      by: "Hide"
      manual:
        - condition: "既存の成功結果を保ち、部分失敗と非変更を試験し、依存方向と分岐カバレッジを確認した"
          result: "利用者が成功結果維持、部分失敗と非変更の試験、依存違反0件、分岐28/28を確認し承認した"
      notes:
        - "検査の変更（tests/bitz-github/test_check_command.py、tests/bitz-github/test_merge_command.py、tests/unit/bitz-github/test_merge_check.py、ほか 1 件）: 設定検査と統合検査の単体・結合試験4ファイルの変更を含めて利用者が承認した"
  - id: P4
    title: "統合条件と未対応の規則"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - manual: "判定表の全例で未確認の条件を満たしたとした例が0件で、未対応の規則を明示した"
    passed:
      commit: "0b38a3d30a71b3a5921dc32da044783771502a45"
      at: "2027-01-01"
      by: "Hide"
      manual:
        - condition: "判定表の全例で未確認の条件を満たしたとした例が0件で、未対応の規則を明示した"
          result: "未確認を充足とした例が0件で、未対応の追加承認規則を明示した結果を利用者が承認した"
      notes:
        - "検査の変更（tests/bitz-github/test_merge_command.py、tests/unit/bitz-github/test_merge_check.py）: 統合検査の単体と結合試験2ファイルの変更を含めて利用者が承認した"
  - id: P5
    title: "スキルと実地評価"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - manual: "実地と合成の結果、呼出し回数と時間、残る制約を示し、重大な指摘がなく利用者が受け入れた"
    passed:
      commit: "b340c66b0765f46d36709e135c2b3528a925dab0"
      at: "2027-01-01"
      by: "Hide"
      manual:
        - condition: "実地と合成の結果、呼出し回数と時間、残る制約を示し、重大な指摘がなく利用者が受け入れた"
          result: "利用者が実地と合成の結果、GET の回数と時間、権限の制約、独立検分の結果を受け入れた"
      notes:
        - "検査の変更（tests/bitz-github/test_pr_skill.py）: 利用者が統合手順の試験 test_pr_skill.py の変更を含めて承認した"
---

# PLAN-035 GitHub の保護設定を取得できないときの統合判定を改善する

## 目的

BitzLabs/BitzSkills の PR #660 では従来の保護の読取りが HTTP 403 になり、統合方法を決められなかった。必要な事実を別の経路で確かめられる場合に限り判断を進め、残る不足と出所を説明する。PLAN-031 から独立して進める。

## 作業と判断

整理番号 T01〜T12 は作業の内訳。P1 は同じ版と権限で比較するため TASK-145 にまとめる。P2 の TASK は調査結果を確認後、実装の TASK は契約の承認後に起票する。

| 段階 | 作業 | 成果と判断 |
|---|---|---|
| P1 | T01 呼出しと条件の対応、T02 権限別の応答、T03 不足の影響 | NOTE-023 に残す。不存在を証明できない場合の補完は見送る |
| P2 | T04 設計判断、T05 要求と規範の差分、T06 期待結果 | ADR は proposed で起票。GET 限定の REQ-017、021 の AC-01 と共通規範を照合し、POST を伴う読取りの可否を決める。変更する場合は明示承認と ADR-072 の手順を先に満たす |
| P3 | T07 取得、T08 正規化、T09 設定検査と統合検査への接続 | REST 成功時は追加通信なし。採用する場合のみ固定の GraphQL query を許し、mutation、外部入力によるクエリ組立て、秘密情報の出力を禁じる。見送り時は既存の取得失敗の原因を分ける |
| P4 | T10 方法別の根拠と不足、T11 未対応の規則 | 許可された方法と候補を区別する。帰属を確認できない変更の追加承認条件も扱う。未対応なら人に示す |
| P5 | T12 github-pr の手順、回帰試験、導入文書、実地比較 | 同一条件の現行版と比較し、確認できた条件数と残る理由を記録する。実地で試せない権限は合成と明示する |

## 検証方針

取得の外殻では代役の gh で要求先、方式、回数、時間制限、ページ欠落、部分エラー、取得中の先頭変更を検査する。純粋核では値、確認済みの不存在、未確認、矛盾を項目ごとに区別する。従来の保護とルールセットは併用できる。片方だけで他方の欠落を埋めない。

判定表には両方有効、片方のみ、両方なし、権限不足、レート制限、応答の矛盾、CI の失敗と省略、古い承認、線形履歴、マージコミットを含める。未解決の必須条件が残れば ready にしない。既存 JSON、終了コード、既定ブランチから読む方針、人の承認を回帰検査する。実装は暫定 Q2 とし、各 TASK で再評価する。

## 非目標

保護設定や権限の変更、承認の省略、実際の統合、API の全面移行、Core と SDD の変更は含めない。
