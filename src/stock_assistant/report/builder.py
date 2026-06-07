"""报告生成器 - 将分析数据组装为 Markdown 日报"""

from datetime import datetime

from stock_assistant.config import REPORTS_DIR


def build_daily_report(trade_date: str, brief: dict | None, sectors: list,
                       picks: list, market_narrative: str | None = None,
                       sector_narrative: str | None = None) -> str:
    """生成完整日报 Markdown

    Args:
        trade_date: YYYYMMDD
        brief: 市场简报 dict
        sectors: 板块列表
        picks: 个股推荐列表
        market_narrative: LLM 生成的市场分析文本（可选）
        sector_narrative: LLM 生成的板块分析文本（可选）

    Returns:
        Markdown 报告全文
    """
    from stock_assistant.config import is_mock_mode
    _mock = is_mock_mode()
    # 如果有 Token 但权限不足降级到模拟，也检测
    from stock_assistant.config import get_tushare_token
    if get_tushare_token() and not _mock:
        data_source = "📡 Tushare 真实数据"
    elif get_tushare_token() and _mock:
        data_source = "🎲 模拟数据（Tushare Token 无接口权限，已自动降级）"
    else:
        data_source = "🎲 模拟数据（未配置 Tushare Token）"

    date_display = f"{trade_date[:4]}-{trade_date[4:6]}-{trade_date[6:]}"

    lines = []
    lines.append(f"# 📊 股票投资小助手 — 市场日报")
    lines.append(f"")
    lines.append(f"**日期**: {date_display} | **数据来源**: {data_source}")
    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")

    # =========================================================
    # 第一部分：市场概览
    # =========================================================
    lines.append(f"## 一、市场概览")
    lines.append(f"")

    if brief:
        ov = brief["overall"]
        sent = brief["sentiment"]
        idx = brief["indexes"]

        lines.append(f"| 指标 | 数值 |")
        lines.append(f"|------|------|")
        lines.append(f"| 上涨家数 | {ov['up_count']} / {ov['total_stocks']} ({ov['up_ratio']:.1%}) |")
        lines.append(f"| 下跌家数 | {ov['down_count']} |")
        lines.append(f"| 涨停估算 | {ov['limit_up']} |")
        lines.append(f"| 跌停估算 | {ov['limit_down']} |")
        lines.append(f"| 总成交额 | {ov['total_amount_bn']} 亿元 |")
        lines.append(f"| 平均涨跌幅 | {ov['avg_pct_chg']:+.2f}% |")
        lines.append(f"| 市场情绪 | {sent['label']} ({sent['score']}/100) |")
        lines.append(f"| 大盘风格 | {idx['style']} |")
        lines.append(f"")

        lines.append(f"### 指数表现")
        lines.append(f"")
        for name, v in idx.get("details", {}).items():
            emoji = "🟢" if v["pct_chg"] >= 0 else "🔴"
            lines.append(f"- {emoji} **{name}**: {v['close']}（{v['pct_chg']:+.2f}%）")
        lines.append(f"")

        lines.append(f"### 涨跌幅分布")
        lines.append(f"")
        dist = brief.get("distribution", {}).get("categories", {})
        if dist:
            for cat, count in dist.items():
                bar = "█" * max(1, count // 2)
                lines.append(f"- {cat}: {bar} {count}只")
        lines.append(f"")
    else:
        lines.append(f"⚠️ 无市场数据")
        lines.append(f"")

    # =========================================================
    # 第二部分：AI 市场解读
    # =========================================================
    lines.append(f"---")
    lines.append(f"## 二、AI 市场解读")
    lines.append(f"")

    if market_narrative:
        lines.append(market_narrative)
    else:
        lines.append(f"> 💡 LLM 未启动或不可用，以下为规则版简要分析。")
        lines.append(f"> 配置 Ollama 后可生成 AI 版市场解读。")
        if brief:
            s = brief["sentiment"]
            ov = brief["overall"]
            lines.append(f"> ")
            lines.append(f"> 今日市场 **{s['label']}**，评分 {s['score']}/100。")
            lines.append(f"> 上涨 {ov['up_count']} 家，下跌 {ov['down_count']} 家，")
            lines.append(f"> 总成交 {ov['total_amount_bn']} 亿元。")
    lines.append(f"")

    # =========================================================
    # 第三部分：热门板块
    # =========================================================
    lines.append(f"---")
    lines.append(f"## 三、热门板块 TOP {min(5, len(sectors) if sectors else 0)}")
    lines.append(f"")

    if sectors:
        for i, s in enumerate(sectors[:5], 1):
            heat_bar = "🔥" * min(5, max(1, int(s["heat"] / 20)))
            up_down = "🟢" if s["avg_pct_chg"] >= 0 else "🔴"
            lines.append(f"### {i}. {heat_bar} {s['industry']}（热度: {s['heat']}）")
            lines.append(f"")
            lines.append(f"| 指标 | 数值 |")
            lines.append(f"|------|------|")
            lines.append(f"| 平均涨幅 | {up_down} {s['avg_pct_chg']:+.2f}% |")
            lines.append(f"| 上涨占比 | {s['up_ratio']:.0%} |")
            lines.append(f"| 总成交额 | {s['total_amount_bn']:.1f} 亿元 |")
            lines.append(f"| 成分股 | {s['stock_count']} 只 |")
            lines.append(f"")
            if s.get("top_stocks"):
                lines.append(f"**领涨个股**:")
                for st in s["top_stocks"]:
                    emoji = "🟢" if st["pct_chg"] >= 0 else "🔴"
                    lines.append(f"- {emoji} {st.get('name', '')}({st.get('ts_code', '')[:6]}): {st['pct_chg']:+.2f}%")
                lines.append(f"")
    else:
        lines.append(f"⚠️ 无板块数据")
        lines.append(f"")

    # =========================================================
    # 第四部分：个股观察清单
    # =========================================================
    lines.append(f"---")
    lines.append(f"## 四、个股观察清单")
    lines.append(f"")

    if picks:
        lines.append(f"| 排名 | 名称 | 行业 | 评分 | 涨幅 | 成交额 | 风险 |")
        lines.append(f"|------|------|------|------|------|--------|------|")
        for i, p in enumerate(picks[:15], 1):
            up_down = "🟢" if p["pct_chg"] >= 0 else "🔴"
            risk_emoji = {"正常": "✅", "波动较大": "⚠️", "高位风险": "🔴",
                          "成交异常": "⚠️"}.get(p["risk_level"], "❓")
            lines.append(f"| {i} | {up_down} {p['name']} | {p['industry']} | "
                        f"{p['score']} | {p['pct_chg']:+.2f}% | "
                        f"{p['amount']:.1f}亿 | {risk_emoji}{p['risk_level']} |")
        lines.append(f"")
    else:
        lines.append(f"⚠️ 无个股数据")
        lines.append(f"")

    # =========================================================
    # 第五部分：AI 板块分析
    # =========================================================
    lines.append(f"---")
    lines.append(f"## 五、AI 板块轮动分析")
    lines.append(f"")

    if sector_narrative:
        lines.append(sector_narrative)
    else:
        lines.append(f"> 💡 配置 Ollama 后可生成 AI 版板块轮动分析。")
    lines.append(f"")

    # =========================================================
    # 底部：免责声明
    # =========================================================
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*")
    lines.append(f"")
    lines.append(f"> ⚠️ **免责声明**：本工具仅供学习与研究，不构成任何投资建议。")
    lines.append(f"> 股市有风险，投资需谨慎。历史表现不代表未来收益。")
    lines.append(f"")

    report_text = "\n".join(lines)

    # 保存
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = REPORTS_DIR / f"daily_report_{trade_date}.md"
    out_path.write_text(report_text, encoding="utf-8")
    print(f"📝 日报已保存: {out_path}")

    return report_text


def print_report_preview(report_text: str):
    """在终端打印报告预览（开头部分）"""
    lines = report_text.split("\n")
    preview_lines = [l for l in lines if l.strip()][:30]  # 前30非空行
    print("\n" + "=" * 50)
    print("📄 日报预览（完整报告请查看 data/reports/ 目录）")
    print("=" * 50)
    print("\n".join(preview_lines))
    print("\n...（完整内容见文件）")
    print("=" * 50 + "\n")
