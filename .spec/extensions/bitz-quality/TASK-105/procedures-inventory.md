# TASK-105 保守者向けの手順と導入の手順の行き先

移す前は、コミット `448e3ed8ff722c66bc66cc4e74716e2b470f6d56` の3つの README と `AGENTS.md` である。行の番号は、そのコミットのもの。

| 移す前 | 内容 | 行き先 |
|---|---|---|
| `plugins/bitz-core/README.md` 9〜10行 | 試験の置き場と unit の層のコマンド | `agents/verification.md` の「Core の単体試験」「Core の unit の層の単体試験」（前からある） |
| 同 13〜23行 | CLI の導入の2つのコマンドと、PyPI の注意 | ルートの `README.md`。注意は両方に置く |
| 同 70〜90行 | Core の公開の手順1〜6 | `agents/release.md` の「Core の CLI」。1 から `plugin.json` の版の一致だけを外した（ADR-116 の `Decision` 5）。ほかの文は、相対リンクと、値の置き場（`plugins/bitz-core/` を補った）のほかは変えていない |
| `plugins/bitz-quality/README.md` 58〜62行 | 記録の形式の試験のコマンド | `agents/verification.md` の「スキルの単体試験」（前からある。全件に含まれる） |
| 同 64〜65行 | その試験が確かめること | `agents/verification.md` の、`tests/skills/` の説明 |
| 同 74行からの5つのコマンド | `quality_doc.py` の使い方 | 同じ README に残し、導入先で動く形に替えた（リポジトリの `plugins/bitz-core` を使わない） |
| `plugins/bitz-sdd/README.md` 105行 | 版のタグ `bitz-sdd-v<版>` | 廃止（ADR-116 の `Decision` 3）。`agents/release.md` の組合せのタグ |
| 同 106〜108行 | 単体試験、unit の層、受入れの fixture のコマンド | `agents/verification.md`（前からある） |
| 同 109〜110行 | 測定条件の版と、測り直す時の扱い | `agents/skills.md` の「評価の作業場所」 |
| 同 114行 | 手元のディレクトリからの CLI の導入 | 廃止。ルートの `README.md` に、公開した時に手順を書く |
| 同 262〜278行 | 配布例の検査のコマンドと、確かめること | `agents/verification.md` の「スキルの単体試験」と、`tests/skills/` の説明 |
| `plugins/bitz-core/README.md` 92行 | 詳細な規範の場所 | 同じ README。開ける URL に替えた |
| `plugins/bitz-quality/README.md` 48行、56行 | 引渡しの形式の場所、規範の場所 | 同じ README。スキルの名前と、開ける URL に替えた |
| `AGENTS.md` 17行、69〜70行 | 公開の手順の場所、版のタグの規則 | 同じ所。場所を `agents/release.md` に、規則を提案52 §7.3 の案に替えた |
