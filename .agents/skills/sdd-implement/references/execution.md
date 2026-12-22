# 実行と状態の条件

正本はBitzSkills 2系の `docs/02.設計書/03_SDDフロー.md`、公開操作仕様、SPECモデルである。
この参照は利用手順であり、規範の状態遷移や結果Schemaを上書きしない。

## 結果とcontextの照合

同じリポジトリ・ワークスペースで公開設定から所有者を確認する。
単一ワークスペースではローカルID、複合では所有者が確認できた `workspaceId::localId` と公開の範囲指定を使う。
異なる所有者の起点を一つのリクエストへ詰めない。

要求したoperationと対象・範囲を照合する。context、check、通常のverifyのJSONはschemaVersion 1.0。
Core 1.1の補助操作は形式1.1。事前表示（verify-plan）はplanned、絞り込み実行（verify-selected）はselected_passedで終了5。
それぞれ未実行と選択範囲だけの成功を示す。失敗・遮断・障害には実際の状態と次の終了コードを使う。
終了コードはpassed／passed_with_warningsが0、failedが1、blockedが2、errorが3。
引数不正は4で結果JSONがない場合がある。組合せが矛盾する結果を成功と解釈しない。
警告はそのまま説明する。

implement contextは完全解決とdigestが必要で、提示された文書だけから完全性を推定しない。
digest再照合には、元の起点、purpose、範囲、解決・提示オプションを保ち、--expect-digestを加える。
CTX-STALE-001なら再取得・変更理由の確認・必要なレビュー・実装前checkへ戻る。
digestはSPEC本文、関係、テスト対応等を含む。参照する登録コマンドのargvテンプレート・cwdと
verify.timeoutSecondsを含むのは目的verifyだけで、implement／interpretでは含まない。
コードとテストのファイル内容、Git履歴、安全設定も含まない。
implement digestが一致しても登録コマンド・並行変更の差分と実行条件を別に確認する。

## リスク帯の判断

Q0は可観測な動作を変えない文言・コメント、Q1は局所的で可逆な既存契約内の変更。
Q2は公開契約・永続データ・複数モジュール・性能、Q3はセキュリティ・不可逆・法令・大きな影響を目安にする。
重大な観点が1つでもあれば上位へ上げ、総合点で消さない。降格には理由と人間の承認を残す。
Q0／Q1でも完全フローの条件があれば完全フローを選ぶ。
Q2／Q3は品質計画と独立した品質レビュー、Q3は専門観点・人手承認・復旧や攻撃の証拠も必要。
判断できない観点や不足証拠を消さず、開始前に準備できなければ停止する。

## 完全フローと要求変更

interpret contextで目的・意味・受入条件・互換性をレビューし、人間の承認を記録する。
新規・編集REQ／TECHはレビュー後にapprovedへ変更し、対象checkを通してからimplement contextへ進む。
既存approvedの意味変更は差分と影響を先に示す。事前承認が必要なリポジトリでは承認を待ち、
許可後は同じ変更作業で先にdraftまたはoutdatedへ戻す。変更後も再レビューと承認を省略しない。
設計レビューはimplement contextの後、書込み前に行い、依存・境界・異常系・検証方法を確認する。
Coreのstatusで状態を保存しても、人が承認・レビューした証拠にはならない。記録は許可されたGit／PR等へ残す。

TASKはopenが起点で、addressesの規範文、requiresの先行TASKがすべてdoneであること、changesの境界を確認する。
1系のimplements／depends_on／boundaryというTASK項目を持ち込まない。
要求のimplementsやtestsは2系SPECモデルに従って扱う。

## 完了と並行・複合作業

[完了条件](../../sdd-converge/references/completion.md)に照らして引き渡す証拠を揃える。状態変更だけで過去の証拠を現在の証拠へ置き換えない。

複合ワークスペースでは共通要求のinterpretレビューを先に行い、各メンバーにTASKを分け、
各所有者でimplement context、前check、実装、後check、verifyを実行する。
横断到達先と所有境界を人間が確認した後、統合前に同じGitリポジトリのルート／ルートワークスペースを
発見できる場所から `bitz check --all-workspaces --base <統合先先端>` と `bitz verify --all-workspaces` を実行する。
全メンバーの実行安全性を確認する。集約通過は各メンバーの人手レビューの代わりにならない。

並行ブランチを統合先へマージ／リベースした後は `bitz check --full --base <統合先先端>` を実行する。
同一ワークスペースのID重複は人間が未使用IDへ改番し、ファイル名・関係・covers・addressesも更新する。
別ワークスペースの同名ローカルIDを改番しない。再check通過後に通常のレビューと、許可された統合操作を行う。
