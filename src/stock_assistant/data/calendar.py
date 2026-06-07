"""交易日工具 - 判断交易日、日期回退"""

from datetime import datetime, timedelta
from pathlib import Path

from stock_assistant.config import A_SHARE_OUT

LATEST_DATE_FILE = A_SHARE_OUT / "_latest_trade_date.txt"

# A 股交易日历（简化版：周一到周五，排除法定节假日）
# 实际项目中应使用 Tushare trade_cal 接口
# 这里提供一个简化的判断函数


def is_weekday(d: datetime) -> bool:
    """判断是否工作日（周一到周五）"""
    return d.weekday() < 5


def prev_trade_date(d: datetime) -> datetime:
    """获取上一个交易日（简单回退，跳过周末）"""
    d = d - timedelta(days=1)
    while not is_weekday(d):
        d = d - timedelta(days=1)
    return d


def format_date(d: datetime) -> str:
    """格式化为 YYYYMMDD"""
    return d.strftime("%Y%m%d")


def parse_date(s: str) -> datetime:
    """从 YYYYMMDD 解析为 datetime"""
    return datetime.strptime(s, "%Y%m%d")


def resolve_trade_date(target_date: str | None = None) -> datetime:
    """解析目标交易日

    优先级：
    1. CLI 传入的 --date
    2. _latest_trade_date.txt 中记录的日期
    3. 今天（如果是交易日），否则回退到最近交易日

    Returns:
        交易日 datetime
    """
    if target_date:
        d = parse_date(target_date)
        if not is_weekday(d):
            d = prev_trade_date(d)
        return d

    # 尝试读取最近交易日文件
    if LATEST_DATE_FILE.exists():
        content = LATEST_DATE_FILE.read_text(encoding="utf-8").strip()
        if content:
            d = parse_date(content)
            if is_weekday(d):
                return d

    # 默认用今天，非交易日则回退
    today = datetime.now()
    if is_weekday(today):
        return today
    return prev_trade_date(today)


def save_latest_trade_date(date_str: str):
    """保存最近交易日到文件"""
    A_SHARE_OUT.mkdir(parents=True, exist_ok=True)
    LATEST_DATE_FILE.write_text(date_str.strip(), encoding="utf-8")


def is_market_holiday(date_str: str) -> bool:
    """粗略判断是否假期（周六日 + 元旦/春节/清明/劳动/端午/中秋/国庆）

    注意：完整版请使用 Tushare trade_cal 接口
    """
    d = parse_date(date_str)
    if not is_weekday(d):
        return True

    # 常见法定节假日（粗略判断，不含调休）
    # 格式 MMDD
    holidays = {
        "0101",  # 元旦
        "0102",
        "0103",
        # 春节（农历，每年不同，略）
        "0501", "0502", "0503", "0504", "0505",  # 劳动节
        "1001", "1002", "1003", "1004", "1005", "1006", "1007",  # 国庆
    }
    return d.strftime("%m%d") in holidays
