# TASK-120 の再現の記録

対象のコミット: `78eb0774ca2c30d35a69dcd74a44817e08e85101`（2026-12-28）。使い捨ての複製を場合ごとに作り、変更と生成し直した文書を枝に入れ、2つの親を持つマージのコミットで、判定と検査を実行した。直す前の判定は、`6bbb5b7d9` の道具による。

## 1. 技術仕様の表の1行を消す（TECH-011 の SINGLE-050）

- マージの親の数: 2
- 変えたファイル: .spec/technical/TECH-011.md docs/specs/TECH-011.md 
- 直した後の判定: 通常経路
- 直す前の判定: 軽い経路
- bitz check --full: 終了 0 
- bitz-sdd lint: 終了 0 
- bitz-sdd doc build --check: 終了 0 
- 自己適用のリンクの試験: 終了 0 
- 監査（matrix）: 終了 1 
- 監査（step_assignment）: 終了 1 ValueError: list.index(x): x not in list
- 監査（links）: 終了 0 

## 2. 承認済みの決定記録のリンクを壊す（ADR-119 の ADR-107 へのリンク）

- マージの親の数: 2
- 変えたファイル: .spec/decisions/ADR-119.md docs/specs/ADR-119.md 
- 直した後の判定: 通常経路
- 直す前の判定: 軽い経路
- bitz check --full: 終了 0 
- bitz-sdd lint: 終了 0 
- bitz-sdd doc build --check: 終了 0 
- 自己適用のリンクの試験: 終了 1 + [] : .spec/decisions/ADR-119.md: リンク先がありません ADR-999.md
- 監査（links）: 終了 1 .spec/decisions/ADR-119.md: リンク先がありません ADR-999.md

## 3. リンクの先の計画だけを変える（MS-002 を planned から cancelled へ）

- マージの親の数: 2
- 変えたファイル: .spec/plans/MS-002.md docs/.bitz-doc-manifest.json docs/README.md docs/archive/MS-001.md docs/archive/MS-002.md docs/roadmap.md docs/specs/MS-004.md docs/specs/REQ-007.md docs/specs/REQ-008.md docs/specs/REQ-013.md 
- 直した後の判定: 軽い経路
- 直す前の判定: 軽い経路
- bitz check --full: 終了 0 
- bitz-sdd lint: 終了 0 
- bitz-sdd doc build --check: 終了 0 
- 自己適用のリンクの試験: 終了 1 + [] : .spec/decisions/ADR-113.md: リンク先がありません ../../docs/specs/MS-002.md
- 監査（links）: 終了 1 .spec/decisions/ADR-113.md: リンク先がありません ../../docs/specs/MS-002.md

3 の準備: 今の決定記録には、変わりうる計画へのリンクがないので、ADR-113 のリンクを MS-002 のページに替えて基準とした。準備の後の監査（links）: 終了 0。
