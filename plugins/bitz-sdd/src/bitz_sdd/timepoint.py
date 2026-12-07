"""日時の形と時点（spec/04_journal.md §4.3）。

`datetime.fromisoformat` には任せない（Python の版によって `T24:00` や `+09:60` の扱いが異なるため）。時点は、グレゴリオ暦を前へ延ばした暦の
UTC の整数の秒として求める。UTC に直した結果が年の範囲の外になってもよいので、`datetime` を使わずに数える。
"""

from __future__ import annotations

from datetime import UTC, datetime

from bitz_sdd.schemas import Schemas

SECONDS_PER_DAY = 86_400
MONTHS = 12


def is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year: int, month: int) -> int:
    if month == 2:
        return 29 if is_leap_year(year) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def days_from_civil(year: int, month: int, day: int) -> int:
    """グレゴリオ暦を前へ延ばした暦で、1970-01-01 からの日数（負もある）。"""
    year -= 1 if month <= 2 else 0
    era = year // 400
    year_of_era = year - era * 400
    shifted_month = month + (9 if month <= 2 else -3)
    day_of_year = (153 * shifted_month + 2) // 5 + day - 1
    day_of_era = year_of_era * 365 + year_of_era // 4 - year_of_era // 100 + day_of_year
    return era * 146_097 + day_of_era - 719_468


def _within(schemas: Schemas, name: str, value: int) -> bool:
    low, high = schemas.journal_timestamp_ranges[name]
    return low <= value <= high


def parse(schemas: Schemas, text: str) -> int | None:
    """日時の形（timestampPattern と timestampRanges）に合えば時点（UTC の整数の秒）を、合わなければ None を返す。"""
    match = schemas.journal_timestamp_re.fullmatch(text)
    if match is None:
        return None
    # timestampPattern の形: YYYY-MM-DDTHH:MM[:SS](Z|±HH:MM)
    year, month, day = int(text[0:4]), int(text[5:7]), int(text[8:10])
    hour, minute = int(text[11:13]), int(text[14:16])
    second = int(match.group(1)[1:]) if match.group(1) else 0
    zone = match.group(2)
    if zone == "Z":
        sign, offset_hour, offset_minute = 1, 0, 0
    else:
        sign = 1 if zone[0] == "+" else -1
        offset_hour, offset_minute = int(zone[1:3]), int(zone[4:6])
    if not (
        _within(schemas, "year", year)
        and 1 <= month <= MONTHS
        and 1 <= day <= days_in_month(year, month)
        and _within(schemas, "hour", hour)
        and _within(schemas, "minute", minute)
        and _within(schemas, "second", second)
        and _within(schemas, "offsetHour", offset_hour)
        and _within(schemas, "offsetMinute", offset_minute)
    ):
        return None
    local = days_from_civil(year, month, day) * SECONDS_PER_DAY + hour * 3600 + minute * 60 + second
    return local - sign * (offset_hour * 3600 + offset_minute * 60)


def from_datetime(moment: datetime) -> int:
    """時差のある datetime の時点（UTC の整数の秒。秒未満は切り捨てる）。"""
    utc = moment.astimezone(UTC)
    return days_from_civil(utc.year, utc.month, utc.day) * SECONDS_PER_DAY + utc.hour * 3600 + utc.minute * 60 + utc.second


def elapsed_days(reference: int, changed: int) -> int:
    """基準の時点から変更の時点を引いた秒数を 86,400 で割り、小数を切り捨てた日数（02_note §11 の6）。"""
    return (reference - changed) // SECONDS_PER_DAY
