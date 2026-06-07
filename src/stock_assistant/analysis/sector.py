"""板块热度分析 - 行业聚合 + 热度排序"""

import json
import pandas as pd
from stock_assistant.config import REPORTS_DIR


# 可调参数
TOP_SECTORS = 5  # 输出热门板块数量


def analyze_sectors(daily_df: pd.DataFrame, trade_date: str) -> list[dict]:
    """按行业聚合分析，计算板块热度

    Args:
        daily_df: 日行情 DataFrame（需含 industry, pct_chg, amount, vol 等字段）
        trade_date: YYYYMMDD

    Returns:
        list[dict]: 按热度排序的板块列表，每个板块含指标
    """
    if daily_df.empty or "industry" not in daily_df.columns:
        print("⚠️ 缺少行业信息，无法分析板块")
        return []

    # 过滤掉无行业的股票
    df = daily_df[daily_df["industry"].notna() & (daily_df["industry"] != "")].copy()

    # 按行业聚合
    sector_group = df.groupby("industry")

    sectors = []
    for name, group in sector_group:
        avg_pct = group["pct_chg"].mean()
        up_ratio = (group["pct_chg"] > 0).sum() / max(len(group), 1)
        total_amount = group["amount"].sum() / 1e8  # 亿元
        avg_vol = group["vol"].mean() if "vol" in group.columns else 0
        avg_turnover = group.get("turnover_rate", pd.Series([0] * len(group))).mean()
        stock_count = len(group)

        # 热度公式: heat = 0.4×avg_pct + 0.3×avg_turnover + 0.2×up_ratio + 0.1×amount_share
        # 由于模拟数据无 turnover，改用 avg_vol 标准化
        vol_score = min(avg_vol / 5e7, 10) if avg_vol else 0
        amount_share = total_amount / max(stock_count, 1)
        amount_score = min(amount_share / 10, 5)

        heat = (
            0.40 * (avg_pct + 5) / 10 * 100  +   # 涨跌幅得分
            0.20 * up_ratio * 100 +               # 上涨比例得分
            0.25 * vol_score * 10 +               # 活跃度得分
            0.15 * amount_score * 10              # 资金得分
        )

        sectors.append({
            "industry": name,
            "stock_count": stock_count,
            "avg_pct_chg": round(avg_pct, 2),
            "up_ratio": round(up_ratio, 4),
            "total_amount_bn": round(total_amount, 2),
            "top_stocks": _get_top_stocks(group),
            "heat": round(heat, 1),
        })

    # 按热度排序
    sectors.sort(key=lambda x: x["heat"], reverse=True)

    # 保存
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = REPORTS_DIR / f"sectors_{trade_date}.json"
    out_path.write_text(
        json.dumps({"trade_date": trade_date, "top_sectors": sectors[:TOP_SECTORS],
                     "all_sectors_count": len(sectors)},
                    ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    print(f"📊 板块数据已保存: {out_path}")

    return sectors


def _get_top_stocks(group_df: pd.DataFrame, n: int = 3) -> list[dict]:
    """获取板块内涨幅前N的个股"""
    top = group_df.nlargest(n, "pct_chg")
    return [
        {
            "ts_code": row["ts_code"],
            "name": row.get("name", ""),
            "pct_chg": round(float(row["pct_chg"]), 2),
            "amount": round(float(row["amount"]) / 1e8, 2),
        }
        for _, row in top.iterrows()
    ]


def print_sector_summary(sectors: list[dict]):
    """终端打印板块热度排行"""
    if not sectors:
        print("❌ 无板块数据")
        return

    print(f"\n{'='*50}")
    print(f"🔥 热门板块 Top {min(TOP_SECTORS, len(sectors))}")
    print(f"{'='*50}")

    for i, s in enumerate(sectors[:TOP_SECTORS], 1):
        heat_emoji = "🔥" if s["heat"] >= 70 else "⭐" if s["heat"] >= 55 else "📌"
        up_down = "🟢" if s["avg_pct_chg"] >= 0 else "🔴"
        print(f"\n{i}. {heat_emoji} {s['industry']} (热度: {s['heat']})")
        print(f"   平均涨幅: {up_down} {s['avg_pct_chg']:+.2f}% | "
              f"上涨比: {s['up_ratio']:.0%} | "
              f"成交: {s['total_amount_bn']:.1f}亿 | "
              f"成分: {s['stock_count']}只")
        for stock in s["top_stocks"]:
            emoji = "🟢" if stock["pct_chg"] >= 0 else "🔴"
            print(f"   {emoji} {stock['name']}({stock['ts_code'][:6]}) "
                  f"{stock['pct_chg']:+.2f}%")

    print()
