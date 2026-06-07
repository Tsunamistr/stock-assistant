"""模拟数据生成器 - 无 Tushare Token 时使用"""

import json
import random
from datetime import datetime
from pathlib import Path

import pandas as pd

from stock_assistant.config import MOCK_DIR

# 模拟股票池（代码, 名称, 行业）
MOCK_STOCKS = [
    # 金融
    ("600036.SH", "招商银行", "银行"),
    ("601398.SH", "工商银行", "银行"),
    ("601166.SH", "兴业银行", "银行"),
    ("000001.SZ", "平安银行", "银行"),
    ("601318.SH", "中国平安", "保险"),
    ("600030.SH", "中信证券", "证券"),
    # 科技
    ("000725.SZ", "京东方A", "元器件"),
    ("002415.SZ", "海康威视", "IT设备"),
    ("600703.SH", "三安光电", "半导体"),
    ("002049.SZ", "紫光国微", "半导体"),
    ("603986.SH", "兆易创新", "半导体"),
    ("300782.SZ", "卓胜微", "半导体"),
    ("688981.SH", "中芯国际", "半导体"),
    # 新能源
    ("300750.SZ", "宁德时代", "电气设备"),
    ("002594.SZ", "比亚迪", "汽车"),
    ("601012.SH", "隆基绿能", "电气设备"),
    ("300274.SZ", "阳光电源", "电气设备"),
    ("002129.SZ", "中环股份", "电气设备"),
    # 消费
    ("600519.SH", "贵州茅台", "白酒"),
    ("000858.SZ", "五粮液", "白酒"),
    ("600887.SH", "伊利股份", "乳制品"),
    ("002714.SZ", "牧原股份", "农业"),
    ("300498.SZ", "温氏股份", "农业"),
    # 医药
    ("600276.SH", "恒瑞医药", "化学制药"),
    ("300760.SZ", "迈瑞医疗", "医疗保健"),
    ("000538.SZ", "云南白药", "中成药"),
    ("002007.SZ", "华兰生物", "生物制药"),
    # 地产基建
    ("000002.SZ", "万科A", "全国地产"),
    ("001979.SZ", "招商蛇口", "全国地产"),
    ("600585.SH", "海螺水泥", "水泥"),
    ("601668.SH", "中国建筑", "建筑工程"),
    # 资源
    ("601857.SH", "中国石油", "石油"),
    ("600028.SH", "中国石化", "石油"),
    ("600547.SH", "山东黄金", "黄金"),
    # 通信
    ("600941.SH", "中国移动", "电信运营"),
    ("601728.SH", "中国电信", "电信运营"),
    # 军工
    ("600760.SH", "中航沈飞", "航空"),
    ("600893.SH", "航发动力", "航空"),
    # 其他
    ("600690.SH", "海尔智家", "家用电器"),
    ("000651.SZ", "格力电器", "家用电器"),
    ("002352.SZ", "顺丰控股", "仓储物流"),
    ("601111.SH", "中国国航", "空运"),
]

# 行业分类映射
MOCK_INDUSTRIES = sorted(set(s[2] for s in MOCK_STOCKS))

# 指数
MOCK_INDEXES = [
    ("000001.SH", "上证指数"),
    ("399001.SZ", "深证成指"),
    ("399006.SZ", "创业板指"),
]


def _random_price(base: float, max_pct: float = 0.05) -> float:
    """基于基价生成随机价格"""
    return round(base * (1 + random.uniform(-max_pct, max_pct)), 2)


def generate_daily_data(trade_date: str) -> pd.DataFrame:
    """生成模拟的全市场日行情数据

    Args:
        trade_date: 交易日 YYYYMMDD

    Returns:
        DataFrame 含字段: ts_code, name, industry, open, high, low, close,
        pre_close, pct_chg, vol, amount
    """
    random.seed(int(trade_date) % 100000)
    rows = []

    for code, name, industry in MOCK_STOCKS:
        base = random.uniform(5, 200)
        pct_chg = round(random.gauss(0, 2.5), 2)  # 均值0，标准差2.5的正态分布
        pre_close = round(base, 2)
        close = round(pre_close * (1 + pct_chg / 100), 2)
        open_p = _random_price(close)
        high = round(max(open_p, close) * (1 + random.uniform(0, 0.03)), 2)
        low = round(min(open_p, close) * (1 - random.uniform(0, 0.03)), 2)

        vol = int(random.uniform(1e6, 5e8))
        amount = round(vol * close * random.uniform(0.5, 2), 2)

        rows.append({
            "ts_code": code,
            "name": name,
            "industry": industry,
            "open": open_p,
            "high": high,
            "low": low,
            "close": close,
            "pre_close": pre_close,
            "pct_chg": pct_chg,
            "vol": vol,
            "amount": amount,
        })

    df = pd.DataFrame(rows)

    # 让某些板块整体偏强/偏弱，模拟板块效应
    strong_sectors = random.sample(MOCK_INDUSTRIES, k=random.randint(1, 3))
    weak_sectors = random.sample([s for s in MOCK_INDUSTRIES if s not in strong_sectors],
                                  k=random.randint(1, 2))

    for sector in strong_sectors:
        mask = df["industry"] == sector
        df.loc[mask, "pct_chg"] += random.uniform(1.5, 3.5)
        df.loc[mask, "close"] = df.loc[mask, "pre_close"] * (1 + df.loc[mask, "pct_chg"] / 100)

    for sector in weak_sectors:
        mask = df["industry"] == sector
        df.loc[mask, "pct_chg"] -= random.uniform(1.5, 3.0)
        df.loc[mask, "close"] = df.loc[mask, "pre_close"] * (1 + df.loc[mask, "pct_chg"] / 100)

    # 重新计算 high/low
    df["high"] = df[["open", "close"]].max(axis=1) * (1 + random.uniform(0.005, 0.025))
    df["low"] = df[["open", "close"]].min(axis=1) * (1 - random.uniform(0.005, 0.025))

    return df


def generate_index_data(trade_date: str) -> pd.DataFrame:
    """生成模拟指数行情"""
    random.seed(int(trade_date) % 100000 + 9999)
    rows = []

    for code, name in MOCK_INDEXES:
        base = {"000001.SH": 3100, "399001.SZ": 10500, "399006.SZ": 2200}[code]
        pct_chg = round(random.gauss(0, 0.8), 2)
        pre_close = round(base, 2)
        close = round(pre_close * (1 + pct_chg / 100), 2)
        open_p = _random_price(close, 0.01)
        high = round(max(open_p, close) * 1.01, 2)
        low = round(min(open_p, close) * 0.99, 2)

        rows.append({
            "ts_code": code,
            "name": name,
            "open": open_p,
            "high": high,
            "low": low,
            "close": close,
            "pre_close": pre_close,
            "pct_chg": pct_chg,
            "amount": random.randint(2000, 8000),
        })

    return pd.DataFrame(rows)


def generate_summary(daily: pd.DataFrame, index_df: pd.DataFrame, trade_date: str) -> pd.DataFrame:
    """生成模拟的市场情绪汇总"""
    up = int((daily["pct_chg"] > 0).sum())
    down = int((daily["pct_chg"] < 0).sum())
    flat = int((daily["pct_chg"] == 0).sum())

    limit_up_est = int((daily["pct_chg"] >= 9.8).sum())
    limit_down_est = int((daily["pct_chg"] <= -9.8).sum())

    return pd.DataFrame([{
        "trade_date": trade_date,
        "stocks": len(daily),
        "up": up,
        "down": down,
        "flat": flat,
        "total_amount": round(daily["amount"].sum() / 1e8, 2),  # 亿元
        "limit_up_est": limit_up_est,
        "limit_down_est": limit_down_est,
    }])


def save_mock_data(trade_date: str):
    """生成并保存全套模拟数据"""
    daily = generate_daily_data(trade_date)
    index_df = generate_index_data(trade_date)
    summary = generate_summary(daily, index_df, trade_date)

    MOCK_DIR.mkdir(parents=True, exist_ok=True)

    daily.to_csv(MOCK_DIR / f"daily_{trade_date}.csv", index=False, encoding="utf-8-sig")
    index_df.to_csv(MOCK_DIR / f"index_{trade_date}.csv", index=False, encoding="utf-8-sig")
    summary.to_csv(MOCK_DIR / f"summary_{trade_date}.csv", index=False, encoding="utf-8-sig")

    return daily, index_df, summary
