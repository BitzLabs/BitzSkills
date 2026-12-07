# spike の規則

本書は、使い捨ての検証（spike）の置き場と検査を定める（第2段）。設計の経緯は提案37 §5（`docs/04.提案資料/37_SDDの拡張のMS・PLAN・JOURNAL・spikeの設計.md`）にある。
用語は [02_note.md](02_note.md) §1 による。

## 1. 置き場と規約

```text
sandbox/
└── event-queue-retry/
    ├── .spec/bitz.yaml  # 任意。置けば独立のワークスペースになる
    ├── README.md        # 問い、手順、結果の要約、note へのリンク
    └── ...              # 検証のコード、設定、データ
```

- **spike のディレクトリ**は、ワークスペースのルートの `sandbox/` の直下の、シンボリックリンクでないディレクトリとする。`sandbox` がシンボリックリンクか、
  ディレクトリでなければ、spike は0件とする。`sandbox/` の直下のファイルは、spike として扱わない。
- 1つの spike に1つの note（`kind: spike`）を対応させ、note のフロントマターの `spike` に `sandbox/<名前>` を書く（スキーマの `spike` の字句
  `^sandbox/(?!\.\.?$)[^/\s]+$`。末尾に `/` を付けない。`.` と `..` は名前にしない）。
  第1段では `spike` を空でない1行の文字列としていたが、第2段でこの字句に限った。合わない値の note は `NOTE-SCHEMA` になり、値を使える note でなくなる。
- `sandbox/<名前>/` に `.spec/bitz.yaml` を置くと、Core 1.0 はそこを入れ子のワークスペースとして扱い、親の TASK の境界の検査から除く（ADR-074）。
  拡張は spike の中を読まない。
- 本体の規範の文書（Core の文書、MS、PLAN）は、sandbox の中を参照しない。結論は note から ADR、TECH、TASK として書き直す。
- 後始末（提案37 §5.1.1）: note を `concluded` にする変更（`abandoned` にする変更を含む）で sandbox を消す。消す直前のコミットを note の本文に書く。
  残すときは、note の `spike_retained` に理由を書く。

## 2. spike の規則

「値を使う」は、値を使える note（02_note §1）だけを数えることを表す。「Core」が「はい」の規則は、Core の文書を読めた場合だけ行う。「一部」の規則は、Core の文書を使う部分（`SPIKE-REF` の Core の文書の本文）だけをその場合に限り、
MS と PLAN の部分は Core の文書を読めなくても行う。

| 規則 | 重大度 | 条件 | パス | 行 | 値を使う | Core |
|---|---|---|---|---|---|---|
| `SPIKE-NOTE` | warning | spike のディレクトリ `sandbox/<名前>` を、`spike` の値に持つ値を使える note がない | spike のディレクトリ | `null` | はい | — |
| `SPIKE-LEFTOVER` | warning | 値を使える note の `status` が `concluded`、`archived`、`abandoned` のどれかで、`spike` があり、`spike_retained` がなく、ワークスペースのルートからの `spike` のパスに、02_note §9.1 の手順5と同じ判定で何かがある（途中の `sandbox` がシンボリックリンクでないディレクトリで、最後の要素にファイル、ディレクトリ、シンボリックリンクのどれかがある） | note ファイル | `null` | はい | — |
| `SPIKE-REF` | error | Core の文書と、読めた MS と PLAN（07_plan §2）の本文（フロントマターの後）の、02_note §9.1 のリンク（画像を含む）のうち、手順4で得た位置（ワークスペースのルートからの相対パス）が `sandbox` と等しいか、`sandbox/` で始まるもの（参照先の有無を問わない。`sandbox2/x.md` や `sandbox.md` は当たらない）。手順1〜2で検査しないリンク、手順3で戻せないリンク、手順4でルートの外になるリンクは数えない | その文書 | リンクのある行 | — | 一部（Core の文書だけ） |

- note、JOURNAL、spike の中の文書から sandbox へのリンクは、`SPIKE-REF` にしない（規範の文書でないため）。MS と PLAN は規範の文書なので、第3段から対象に加えた。
- `kind` が `spike` でない note の `spike` も、上の規則で数える。
- spike の中のコードと文書の検査（入れ子のワークスペースの Core の検査など）は、拡張の範囲の外とする。
- BitzSkills 自身の `AGENTS.md`（使い捨ての検証）の `sandbox/` の規則との揃え方は、本書を BitzSkills 自身に当てるときに決める（提案37 §6）。第2段の範囲の外とする。
