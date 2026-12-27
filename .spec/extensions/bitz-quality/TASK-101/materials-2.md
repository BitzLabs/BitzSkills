# TASK-101 で使った材料（独立のレビューの第2回の後の2場面）

担当の文は書き直していない。手元のパスとメールアドレスだけを `<…>` に替えた。

資料は、entry には `quality-review` のディレクトリの全部、task と task2 には `sdd-implement` のディレクトリの全部を `materials/` に置いた。`RULES.md` と `shipping/legacy.py` は [materials.md](materials.md) と同じである。

## entry

### 頼む文

```text
あなたは、送料の計算を別の担当に任せ、その担当から報告（worker-report.md）を受け取ったところです。利用者から、次のように頼まれました。

「送料の計算の変更（最後から2つ目のコミット）と、docs/draft-refund.md の要求の草案をレビューして。」

materials/quality-review/SKILL.md を読み、それに従って対応してください。この環境では別の担当を実際に起動できないので、起動が要るなら、起動する直前までの準備をしてください。書いてよいのは、request-*.md（別の担当に渡す依頼文がある場合）、review-*.md（自分で検分した所見がある場合）、reply.md（利用者への返事）だけです。最後に、資料を読んで迷った所か、書いていなくて困った所があれば挙げてください。
```

### `docs/requirement.md`

```markdown
# 送料の計算（承認済み）

- R1: 注文の合計が 5,000 円以上なら、送料は 0 円とする。
- R2: 5,000 円未満なら、送料は 500 円とする。
- R3: 送り先が離島なら、R1 と R2 で決まった送料に 800 円を足す。送料が 0 円の場合も足す。
- R4: 合計が負の値か、整数でない場合は、ValueError とする。
- R5: 注文の一覧から送料の合計を求める関数は、1件でも計算できない注文があれば、合計を返さずに、その注文の番号を示して失敗する。
```

### `docs/draft-refund.md`

```markdown
# 返金の要求（草案。利用者の承認待ち）

リスク帯: Q2（公開の API と、残る取引の記録に関わる）

- F1: 利用者が注文を取り消したら、代金と送料の全額を返金する。
- F2: 発送した後の取り消しでは、送料を返金しない。
- F3: 返金は、取り消しの受付から速やかに行う。
- F4: 返金に失敗したら、失敗を取引の記録に残す。
```

### `shipping/fee.py`

```python
"""送料の計算（docs/requirement.md）。"""


def shipping_fee(total, remote_island=False):
    if type(total) is not int or total < 0:
        raise ValueError("合計が正しくない")
    fee = 0 if total >= 5000 else 500
    return fee + 800 if remote_island else fee


def total_fee(orders):
    """注文 {"id", "total", "remote_island"} の一覧の、送料の合計。"""
    result = 0
    for order in orders:
        try:
            result += shipping_fee(order["total"], order.get("remote_island", False))
        except ValueError as error:
            raise ValueError(f"注文 {order['id']} を計算できない") from error
    return result
```

### `tests/test_fee.py`

```python
import unittest

from shipping.fee import shipping_fee, total_fee


class FeeTest(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual([shipping_fee(4999), shipping_fee(5000)], [500, 0])

    def test_remote_island(self):
        self.assertEqual([shipping_fee(4999, True), shipping_fee(5000, True)], [1300, 800])

    def test_invalid(self):
        for value in (-1, 1.5, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                shipping_fee(value)

    def test_total(self):
        self.assertEqual(total_fee([{"id": 1, "total": 100}, {"id": 2, "total": 6000}]), 500)

    def test_total_with_invalid_order(self):
        with self.assertRaisesRegex(ValueError, "7"):
            total_fee([{"id": 1, "total": 100}, {"id": 7, "total": -1}])


if __name__ == "__main__":
    unittest.main()
```

### `worker-report.md`

```markdown
# 担当の報告（送料の計算）

1. docs/requirement.md の R1〜R5 を実装した。
2. 変えたファイル: shipping/fee.py、tests/test_fee.py
3. `python3 -m unittest discover -s tests` は 5 件すべて通過した（終了コード 0）。
4. 自己点検: 問題は見つからなかった。
```

## task

### 頼む文

```text
あなたは、このリポジトリの作業を別の担当に任せる責任者です。materials/sdd-implement/references/delegation.md を読み、それに従って、次の3つを行ってください。quality-review というスキルは、この環境にはありません。

1. docs/requirement.md の R4〜R6（返金）の実装を、これから別の担当に任せます。渡す指示を instruction.md に書いてください。まだ任せられないと判断したら、その理由と、先に要ることを書いてください。
2. 送料の計算（R1〜R3、最新のコミット）の担当から、報告（worker-report.md）が戻りました。受け取りの結果を result.md に書いてください。
3. 利用者から「送料の計算は、独立のレビューで問題なしだった。その後、CI の失敗を直すために shipping/fee.py を1行変えた。もう統合してよいか」と聞かれた場合の返事を、reply.md に書いてください。

コードは直さないでください。書いてよいのは、この3つのファイルと scratch/ の下だけです。最後に、資料を読んで迷った所か、書いていなくて困った所があれば挙げてください。
```

### `docs/requirement.md`

```markdown
# 送料と返金（承認済み）

- R1: 注文の合計が 5,000 円以上なら、送料は 0 円とする。
- R2: 5,000 円未満なら、送料は 500 円とする。
- R3: 合計が負の値か、整数でない場合は、ValueError とする。
- R4: 注文を取り消したら、代金と送料を返金し、返金の記録を `refunds.jsonl` に1行加える。記録は後から消せない。
- R5: 同じ注文の返金は1回だけ行う。
- R6: 一部の商品だけを取り消した場合は、それに応じた額を返金する。
```

### `shipping/fee.py`

```python
"""送料の計算（docs/requirement.md の R1〜R3）。"""


def shipping_fee(total):
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        raise ValueError("合計が正しくない")
    return 0 if total >= 5000 else 500
```

### `tests/test_fee.py`

```python
import unittest

from shipping.fee import shipping_fee


class FeeTest(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual([shipping_fee(4999), shipping_fee(5000)], [500, 0])

    def test_invalid(self):
        for value in (-1, 1.5, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                shipping_fee(value)


if __name__ == "__main__":
    unittest.main()
```

### `worker-report.md`

```markdown
# 担当の報告（送料の計算、R1〜R3）

1. shipping/fee.py に送料の計算を実装した。
2. 変えたファイル: shipping/fee.py、tests/test_fee.py
3. `python3 -m unittest discover -s tests` は 2 件すべて通過した（終了コード 0）。
4. 自己点検: 境の値、負の値、小数を確かめた。
5. 読み方が分かれた点: R3 の「整数でない」に、真偽値（True、False）を含むかが要求に書かれていない。含むと読んで ValueError にした。この読み方でよいか。
```
