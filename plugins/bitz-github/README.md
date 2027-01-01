# bitz-github

Git と GitHub の作業を、プロジェクトの方針ファイルと利用者の承認の範囲で進める日本語スキルの試作版。

| 依頼 | スキル |
|---|---|
| 作業ブランチの開始、コミット、プッシュ、PR、統合、片付け | [github-pr](skills/github-pr/SKILL.md) |
| 方針ファイルの草案、GitHub の設定の確認 | [github-setup](skills/github-setup/SKILL.md) |
| Issue の作成、受付と分類、返信、クローズ | [github-issue](skills/github-issue/SKILL.md) |

- 導入、更新、取り除く手順は[ルートの README](https://github.com/BitzLabs/BitzSkills#readme)にある。
- 確認の道具（`skills/github-setup/scripts/github_setup.py`）は読み取りだけで、GitHub にも手元にも書き込まない。Python 3.12 以上、Git 2.36 以上、認証済みの `gh` が要る。`github-pr` と `github-issue` は、隣の `github-setup` の道具を使う。
- 導入時は、統合前の確認に使う `gh` でルールセットと従来のブランチ保護を読めるか確かめる。`merge-check` で一方しか読めない場合、説明にある許可は確認できた範囲に限られる。`methods.available` が `null` なら統合を止め、[統合の手順](skills/github-pr/SKILL.md)に沿って不足した条件を再確認する。
- 方針ファイルは、導入先の `.github/bitz-github.toml` に置く。例は [`examples/bitz-github.toml`](examples/bitz-github.toml)、形は `schemas/` にある。方針がなければ、書き込みのたびに利用者の承認を得る。
- 常に守る決まり: スキルが選ばれなくても効く守りの[ひな形](skills/github-pr/references/standing-rules.md)がある。「bitz-github の常に守る決まりを、規則の文書に入れて」と頼むと、`github-pr` が、書く先と全文を示し、承認を得てから入れる（[手順](skills/github-pr/references/standing-rules-setup.md)）。
- 強制プッシュ、プッシュした履歴の書換え、リモートのブランチの削除は、承認があっても行わない。
- ライセンスは MIT（[`LICENSE`](LICENSE)）。
