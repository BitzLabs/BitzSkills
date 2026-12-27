# Codex 専用の補足

共通ルールはリポジトリルートの `AGENTS.md` を正とする。本ファイルは、そこから明示的に読ませる補足である。

## サブエージェントの設定

- 共通の委譲方針と役割一覧は `AGENTS.md` の「サブエージェントへの委譲」に従う
- カスタムエージェントは `.codex/agents/*.toml` に定義する。各定義の `name` で役割を指定する
- 共通の4役（`fixture-author`、`implementer`、`worker`、`reviewer`）は、各定義の
  `developer_instructions` から `agents/<役割>.md` を読む。パスはリポジトリルートを基準とする
- 司令塔のモデルはユーザー設定やセッションでの選択に従う。`.codex/config.toml` ではモデルを固定せず、推論強度を指定する
- `fixture-author` と `reviewer` は親のモデルを継承する。各 TOML の `model` は省略し、
  起動時や `[agents]` の既定値でもモデルを指定しない
- `implementer`、`explorer`、`worker` のモデルは各 TOML で固定する。モデル更新時はこの3役の指定を見直す
- 各役割の推論強度は各 TOML で指定する。モデル名は Markdown に重複して記載しない
- 同時起動数は `.codex/config.toml` の `agents.max_concurrent_threads_per_session` で設定する。
  利用環境の上限がこれより低い場合は、その上限に従う
- コードベースの広範な探索には `.codex/agents/explorer.toml` の `explorer` を使う。
  同名の組み込みエージェントより、この専用定義が優先される。探索役の行動原則はこの TOML に記載する

## スキル

- `.codex/skills`は`.agents/skills`へのシンボリックリンクである。使う範囲と優先順位は AGENTS.md の「スキルの利用」に従う
- PLAN-003 の P2 では、WSL 上の Codex CLI 0.177.4 の `skills/list` に、7つのスキルがそれぞれ1件、`.agents/skills/` のパスで現れた。
- `fixture-author`と`implementer`への委譲の指示には、スキルを使わないことを書く。`agents/`が示す固定した複製の資料を読むことは、これに当たらない

## 委譲と検収

- 担当範囲と役割定義のパスを渡して起動し、必要な結果を回収してから司令塔が統合・検収する
- 実装が難航して別モデルでの調査が必要な場合は、司令塔がモデルを指定した別の調査を行う。
  カスタムエージェントの固定モデルを、起動時の指定で上書きする運用にはしない
- 独立レビューには作業者と別のエージェントを使い、対象の commit と検証方法を渡す
- `reviewer` と、事情を知らない担当（`agents/review-process.md`の「担当と見方の違い」）を新しく起動する時は、`spawn_agent` に `fork_turns="none"` を必ず指定する。
  既定は `all`（道具の説明による）で、親の会話を継ぐ。2026-12-27 に Codex 0.177.4 で、親の依頼文だけに書いた言葉が担当の記録に入ることを1回確かめた（提案51 §7.1）
- `fixture-author` も `fork_turns="none"` で起動する。司令塔が読んだ Core のソースが、会話から伝わるのを防ぐ
- サブエージェントは親セッションの権限を継承する。TOML に独自の権限設定を置かない
- `reviewer` の編集禁止や `fixture-author` の Core ソース参照禁止は、共通役割定義の行動原則である。
  役割の定義だけで、ファイル操作を機械的に制限できるとは扱わない
