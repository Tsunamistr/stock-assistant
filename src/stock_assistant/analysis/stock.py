"""个股多因子评分 - 在热门板块中选出值得关注的个股"""

import json
import pandas as pd
from stock_assistant.config import REPORTS_DIR


# 风险过滤阈值
MAX_TURNOVER_RATE = 25  # 换手率 > 25% 标记异常活跃
CONSECUTIVE_LIMIT_UP = 3  # 连板数 >= 3 标记高位风险
ST_SUFFIX = "ST"  # ST 股票剔除


# MVP 评分权重
WEIGHTS = {
    "pct_chg": 0.30,    # 涨跌幅
    "vol_score": 0.30,  # 换手/成交量得分
    "amount": 0.20,     # 成交额
    "price_volume": 0.20,  # 量价配合
}


def score_stocks(daily_df: pd.DataFrame, top_sectors: list[dict],
                 trade_date: str, stocks_per_sector: int = 3) -> list[dict]:
    """对热门板块内的个股进行多因子评分

    Args:
        daily_df: 日行情 DataFrame
        top_sectors: 热门板块列表（从 sector.analyze_sectors 获取）
        trade_date: YYYYMMDD
        stocks_per_sector: 每个板块选几只

    Returns:
        list[dict]: 评分后的个股推荐列表
    """
    if daily_df.empty:
        return []

    # 获取热门板块名称集合
    hot_industries = {s["industry"] for s in top_sectors[:5]}

    # 过滤：只保留热门板块的股票，剔除 ST
    df = daily_df[
        daily_df["industry"].isin(hot_industries) &
        ~daily_df.get("name", daily_df["ts_code"]).str.contains("ST", na=False)
    ].copy()

    if df.empty:
        print("⚠️ 热门板块中无可评分的个股")
        return []

    # 计算各维度得分
    df["_pct_score"] = _normalize_score(df["pct_chg"], higher_better=True)
    df["_vol_score"] = _calc_volume_score(df)
    df["_amount_score"] = _normalize_score(
        df["amount"] / 1e8, higher_better=True
    )
    df["_pv_score"] = _calc_price_volume_score(df)

    # 综合评分
    df["total_score"] = (
        WEIGHTS["pct_chg"] * df["_pct_score"] +
        WEIGHTS["vol_score"] * df["_vol_score"] +
        WEIGHTS["amount"] * df["_amount_score"] +
        WEIGHTS["price_volume"] * df["_pv_score"]
    )

    # 风险标签
    df["risk_level"] = df.apply(_assign_risk, axis=1)

    # 按行业分组，每个行业取 Top N
    all_picks = []
    for industry in hot_industries:
        sector_df = df[df["industry"] == industry]
        if sector_df.empty:
            continue
        top_n = sector_df.nlargest(stocks_per_sector, "total_score")
        for _, row in top_n.iterrows():
            all_picks.append({
                "ts_code": row["ts_code"],
                "name": row.get("name", ""),
                "industry": industry,
                "score": round(row["total_score"], 1),
                "pct_chg": round(row["pct_chg"], 2),
                "amount": round(row["amount"] / 1e8, 2),
                "risk_level": row["risk_level"],
                "tags": _generate_tags(row),
            })

    # 按分数排序
    all_picks.sort(key=lambda x: x["score"], reverse=True)

    # 保存
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = REPORTS_DIR / f"stock_picks_{trade_date}.json"
    out_path.write_text(
        json.dumps({"trade_date": trade_date, "total_picks": len(all_picks),
                     "picks": all_picks},
                    ensure_ascii=False, indent=2, default=str),
        encoding="utf-8"
    )
    print(f"📊 个股推荐已保存: {out_path}")

    return all_picks


def _normalize_score(series: pd.Series, higher_better: bool = True) -> pd.Series:
    """Z-score 归一化为 0-100 分数"""
    if series.std() == 0:
        return pd.Series([50] * len(series), index=series.index)

    z = (series - series.mean()) / series.std()
    if not higher_better:
        z = -z

    # 映射到 0-100
    score = (z * 15 + 50).clip(0, 100)
    return score


def _calc_volume_score(df: pd.DataFrame) -> pd.Series:
    """计算成交量/换手率得分"""
    if "turnover_rate" in df.columns:
        return _normalize_score(df["turnover_rate"], higher_better=True)

    # 用 vol 代替，但剔除极端值
    vol = df["vol"].clip(upper=df["vol"].quantile(0.95))
    return _normalize_score(vol, higher_better=True)


def _calc_price_volume_score(df: pd.DataFrame) -> pd.Series:
    """计算量价配合得分（上涨放量 = 好）"""
    if "vol" not in df.columns or "pct_chg" not in df.columns:
        return pd.Series([50] * len(df), index=df.index)

    # 简化：涨幅和成交量的协同
    pct_norm = _normalize_score(df["pct_chg"])
    vol_norm = _normalize_score(df["vol"])

    # 上涨 + 放量 -> 高分；上涨 + 缩量 -> 中分；下跌 + 放量 -> 低分
    return (pct_norm + vol_norm) / 2


def _assign_risk(row) -> str:
    """分配风险等级"""
    pct = abs(row["pct_chg"])

    if pct >= 9.8:
        return "高位风险"  # 涨停/跌停
    if pct >= 7:
        return "波动较大"
    if row.get("vol", 0) > 3e8:
        return "成交异常"
    return "正常"


def _generate_tags(row) -> list[str]:
    """生成个股标签"""
    tags = []
    pct = row["pct_chg"]

    if pct >= 7:
        tags.append("大涨")
    elif pct <= -7:
        tags.append("大跌")
    elif pct >= 4:
        tags.append("强势")

    if row.get("vol", 0) > row.get("vol", 0).mean() if hasattr(row.get("vol", 0), "__iter__") else row.get("vol", 0) > 2e8:
        vol_col = row.get("vol", 0)
        if isinstance(vol_col, (int, float)) and vol_col > 2e8:
            tags.append("放量")

    return tags


def print_stock_picks(picks: list[dict]):
    """终端打印个股推荐"""
    if not picks:
        print("❌ 无个股推荐")
        return

    print(f"\n{'='*50}")
    print(f"⭐ 个股观察清单")
    print(f"{'='*50}")

    current_industry = None
    for i, p in enumerate(picks, 1):
        if p["industry"] != current_industry:
            current_industry = p["industry"]
            print(f"\n--- {current_industry} ---")

        risk_emoji = {"正常": "✅", "波动较大": "⚠️", "高位风险": "🔴",
                      "成交异常": "⚠️"}.get(p["risk_level"], "❓")
        up_down = "🟢" if p["pct_chg"] >= 0 else "🔴"
        tags_str = " ".join(p["tags"]) if p["tags"] else ""

        print(f"  {up_down} {p['name']}({p['ts_code'][:6]}) "
              f"评分:{p['score']} | 涨幅:{p['pct_chg']:+.2f}% | "
              f"成交:{p['amount']:.1f}亿")
        if tags_str:
            print(f"      标签: {tags_str}")
        if p["risk_level"] != "正常":
            print(f"      {risk_emoji} {p['risk_level']}")
