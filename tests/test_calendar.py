"""交易日工具测试"""

import sys
sys.path.insert(0, "src")

from datetime import datetime
from stock_assistant.data.calendar import (
    is_weekday, prev_trade_date, format_date, parse_date
)


def test_is_weekday():
    """测试交易日判断"""
    # 2026-06-07 是周日
    assert is_weekday(datetime(2026, 6, 7)) == False, "周日不应是工作日"
    # 2026-06-08 是周一
    assert is_weekday(datetime(2026, 6, 8)) == True, "周一是工作日"
    # 2026-06-06 是周六
    assert is_weekday(datetime(2026, 6, 6)) == False, "周六不应是工作日"


def test_prev_trade_date():
    """测试交易日回退"""
    # 周一的上一交易日是周五
    mon = datetime(2026, 6, 8)
    prev = prev_trade_date(mon)
    assert prev.strftime("%A") == "Friday" or prev.weekday() == 4, \
        f"周一({mon})的上一个交易日应是周五，实际: {prev}({prev.strftime('%A')})"

    # 周二的上一交易日是周一
    tue = datetime(2026, 6, 9)
    prev = prev_trade_date(tue)
    assert prev.weekday() == 0, f"周二的上一个交易日应是周一"


def test_format_parse():
    """测试日期格式化与解析"""
    d = datetime(2026, 6, 7)
    formatted = format_date(d)
    assert formatted == "20260607", f"格式化错误: {formatted}"

    parsed = parse_date("20260607")
    assert parsed.year == 2026 and parsed.month == 6 and parsed.day == 7


def test_weekend_skip():
    """周六输入应回退到周五"""
    sat = datetime(2026, 6, 6)  # 周六
    prev = prev_trade_date(sat)
    assert prev.weekday() == 4, f"周六回退应是周五，实际: {prev.weekday()}"

    sun = datetime(2026, 6, 7)  # 周日
    prev = prev_trade_date(sun)
    assert prev.weekday() == 4, f"周日回退应是周五，实际: {prev.weekday()}"


if __name__ == "__main__":
    test_is_weekday()
    print("OK test_is_weekday")
    test_prev_trade_date()
    print("OK test_prev_trade_date")
    test_format_parse()
    print("OK test_format_parse")
    test_weekend_skip()
    print("OK test_weekend_skip")
    print("\nAll tests passed!")
