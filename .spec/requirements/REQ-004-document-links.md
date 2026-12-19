---
id: REQ-004
title: 仕様文書と拡張の文書のつながりを調べる
status: approved
tests:
  - path: tests/bitz-sdd/test_links.py
    command: bitz-sdd
    covers: [REQ-004:AC-01, REQ-004:AC-02, REQ-004:AC-03, REQ-004:AC-04, REQ-004:AC-05]
---
# REQ-004 仕様文書と拡張の文書のつながりを調べる

## Intent

文書を直す人とエージェントが、その文書を変えると影響する文書と、文書の根拠になった文書を、ファイルを1つずつ開かずに分かるようにする。
切れたリンクを見つけたときに、直す先が分かるようにする。動作の詳細は`plugins/bitz-sdd/spec/`の規範を正本とし、本REQは利用者から見える結果だけを句にする。
設計の経緯は[提案36 §10.1](../../docs/04.提案資料/36_SDDの拡張のnoteの設計.md)にある。

## Acceptance Criteria

- [REQ-004:AC-01] [ACTOR:BitzSdd] [WHEN] 文書のIDを指定して`links`を実行した場合 [MUST] [THEN] その文書から出るつながりと、その文書へ入るつながりを、型のある関係、本文のリンク、本文での言及に分けて返す。
- [REQ-004:AC-02] [ACTOR:BitzSdd] [WHEN] 文書のIDと深さを指定して`graph`を実行した場合 [MUST] [THEN] 指定した深さまでの型のある関係を、Mermaidの図として返す。
- [REQ-004:AC-03] [ACTOR:BitzSdd] [WHEN] 切れたリンクの参照先のファイル名にあるIDの文書が、別のパスにちょうど1つある場合 [MUST] [THEN] `lint`の診断に、その文書への正しい相対パスを示す。
- [REQ-004:AC-04] [ACTOR:BitzSdd] [IF_ERROR] 指定したIDの文書がない場合 [MUST] [THEN] つながりを返さず、文書がないことを示す診断と、0でない終了コードを返す。
- [REQ-004:AC-05] [ACTOR:BitzSdd] [ALWAYS] [MUST] [CONSTRAINT] `links`と`graph`はファイルを書き換えず、同じ内容のワークスペースに同じ結果を返す。

## Verification

`tests/bitz-sdd/`の単体試験と受入れのfixtureで確かめる。単体試験は`tests/bitz-sdd/test_links.py`で、AC-01〜05のすべてを`tests`へ登録した。受入れのfixtureは`fixtures/bitz-sdd/cases/`にある。
