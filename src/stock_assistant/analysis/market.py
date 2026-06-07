"""市场情绪分析 - 将原始行情压缩为市场温度指标"""

import json
from pathlib import Path

import pandas as pd

from stock_assistant.config import REPORTS_DIR


def analyze_market(daily_df: pd.DataFrame, index_df: pd.DataFrame,
                   summary_df: pd.DataFrame, trade_date: str) -> dict:
    """分析市场情绪，生成结构化市场简报

    Args:
        daily_df: 全市场日行情 DataFrame
        index_df: 指数行情 DataFrame
        summary_df: 市场汇总 DataFrame
        trade_date: YYYYMMDD

    Returns:
        dict: market_brief 结构化数据
    """
    brief = {
        "trade_date": trade_date,
        "overall": _analyze_overall(daily_df, summary_df),
        "distribution": _analyze_distribution(daily_df),
        "indexes": _analyze_indexes(index_df),
        "sentiment": _determine_sentiment(daily_df, summary_df),
    }

    # 保存 JSON
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = REPORTS_DIR / f"market_brief_{trade_date}.json"
    out_path.write_text(json.dumps(brief, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"📊 市场简报已保存: {out_path}")

    return brief


def print_market_summary(brief: dict):
    """在终端打印市场速览"""
    ov = brief["overall"]
    idx = brief["indexes"]
    s = brief["sentiment"]

    print(f"\n{'='*50}")
    print(f"📈 市场速览 {brief['trade_date']}")
    print(f"{'='*50}")
    print(f"  股票总数: {ov['total_stocks']}")
    print(f"  上涨: {ov['up_count']} | 下跌: {ov['down_count']} | 平盘: {ov['flat_count']}")
    print(f"  上涨比例: {ov['up_ratio']:.1%}")
    print(f"  涨停估算: {ov['limit_up']} | 跌停估算: {ov['limit_down']}")
    print(f"  总成交额: {ov['total_amount_bn']} 亿元")
    print(f"  平均涨跌幅: {ov['avg_pct_chg']:+.2f}%")
    print(f"  ─────────────────")
    print(f"  市场情绪: {s['label']} ({s['score']}/100)")
    print(f"  风格判断: {idx['style']}")
    print(f"  主要指数: {idx['summary']}")
    print(f"{'='*50}\n")


def _analyze_overall(daily: pd.DataFrame, summary: pd.DataFrame) -> dict:
    """分析整体市场指标"""
    result = {}

    if summary is not None and not summary.empty:
        row = summary.iloc[0]
        result["total_stocks"] = int(row.get("stocks", len(daily)))
        result["up_count"] = int(row.get("up", 0))
        result["down_count"] = int(row.get("down", 0))
        result["flat_count"] = int(row.get("flat", 0))
        result["total_amount_bn"] = float(row.get("total_amount", 0))
        result["limit_up"] = int(row.get("limit_up_est", 0))
        result["limit_down"] = int(row.get("limit_down_est", 0))
    else:
        result["total_stocks"] = len(daily)
        result["up_count"] = int((daily["pct_chg"] > 0).sum())
        result["down_count"] = int((daily["pct_chg"] < 0).sum())
        result["flat_count"] = int((daily["pct_chg"] == 0).sum())
        result["total_amount_bn"] = round(daily["amount"].sum() / 1e8, 2) if "amount" in daily.columns else 0
        result["limit_up"] = int((daily["pct_chg"] >= 9.8).sum())
        result["limit_down"] = int((daily["pct_chg"] <= -9.8).sum())

    result["up_ratio"] = result["up_count"] / max(result["total_stocks"], 1)
    result["avg_pct_chg"] = round(daily["pct_chg"].mean(), 2) if not daily.empty else 0

    return result


def _analyze_distribution(daily: pd.DataFrame) -> dict:
    """分析涨跌幅分布"""
    if daily.empty:
        return {"categories": {}}

    bins = [-100, -7, -4, -2, 0, 2, 4, 7, 100]
    labels = ["大跌(<-7%)", "中跌(-7~-4%)", "小跌(-4~-2%)", "微跌(-2~0%)",
              "微涨(0~2%)", "小涨(2~4%)", "中涨(4~7%)", "大涨(>7%)"]

    daily["_range"] = pd.cut(daily["pct_chg"], bins=bins, labels=labels)
    dist = daily["_range"].value_counts().to_dict()

    return {
        "categories": {str(k): int(v) for k, v in dist.items()},
        "top_pct_chg": round(daily["pct_chg"].max(), 2),
        "bottom_pct_chg": round(daily["pct_chg"].min(), 2),
        "median_pct_chg": round(daily["pct_chg"].median(), 2),
    }


def _analyze_indexes(index_df: pd.DataFrame) -> dict:
    """分析主要指数表现"""
    if index_df.empty:
        return {"summary": "无指数数据", "style": "未知", "details": {}}

    details = {}
    for _, row in index_df.iterrows():
        name = row.get("name", row.get("ts_code", ""))
        details[name] = {
            "pct_chg": round(float(row["pct_chg"]), 2),
            "close": float(row["close"]),
        }

    # 风格判断
    avg_idx = sum(v["pct_chg"] for v in details.values()) / max(len(details), 1)
    if avg_idx > 1.0:
        style = "大盘强势 🟢"
    elif avg_idx < -1.0:
        style = "大盘弱势 🔴"
    elif avg_idx > 0.3:
        style = "大盘偏强 🟡"
    elif avg_idx < -0.3:
        style = "大盘偏弱 🟡"
    else:
        style = "大盘震荡 ⚪"

    summary_parts = []
    for name, v in details.items():
        emoji = "🟢" if v["pct_chg"] >= 0 else "🔴"
        summary_parts.append(f"{emoji}{name}: {v['pct_chg']:+.2f}%")

    return {
        "summary": " | ".join(summary_parts),
        "style": style,
        "details": details,
    }


def _determine_sentiment(daily: pd.DataFrame, summary: pd.DataFrame) -> dict:
    """判断市场情绪（规则打分）"""
    if daily.empty:
        return {"score": 50, "label": "中性", "detail": "数据不足"}

    ov = _analyze_overall(daily, summary)

    # 多维度打分 (0-100)
    score = 50

    # 1. 上涨比例 (权重30)
    score += (ov["up_ratio"] - 0.5) * 60  # 50% -> ±0

    # 2. 平均涨跌幅 (权重30)
    score += ov["avg_pct_chg"] * 5  # ±2% -> ±10

    # 3. 涨停/跌停差 (权重20)
    ld = ov.get("limit_down", 0)
    lu = ov.get("limit_up", 0)
    diff = lu - ld
    score += max(-10, min(10, diff / max(ov["total_stocks"], 1) * 100))

    # 4. 成交额 (权重20)
    amount_bn = ov.get("total_amount_bn", 0)
    if amount_bn > 10000:
        score += 8
    elif amount_bn > 8000:
        score += 4
    elif amount_bn > 5000:
        score += 0
    elif amount_bn > 3000:
        score -= 4
    else:
        score -= 8

    score = max(0, min(100, round(score)))

    if score >= 65:
        label = "偏强 🔥"
    elif score >= 55:
        label = "温和偏强 ☀️"
    elif score >= 45:
        label = "中性 ⚪"
    elif score >= 35:
        label = "温和偏弱 🌧️"
    else:
        label = "偏弱 ⛈️"

    return {
        "score": score,
        "label": label,
        "detail": f"上涨比例 {ov['up_ratio']:.1%}，平均涨跌 {ov['avg_pct_chg']:+.2f}%，涨停{ov['limit_up']}/跌停{ov['limit_down']}"
    }
