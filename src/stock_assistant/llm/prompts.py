"""提示词模板 - LLM 用提示词"""


MARKET_ANALYSIS_SYSTEM = """你是一位专业的 A 股市场分析师。你的任务是根据提供的结构化市场数据，生成一份通俗易懂的市场日报。

## 原则
1. 只分析提供的数据，不要编造任何数字
2. 使用通俗的中文，避免过多的专业术语堆砌
3. 保持客观，分析涨跌原因时使用"可能"等措辞
4. 在末尾必须包含风险提示
5. 控制篇幅在 300-500 字

## 输出格式（Markdown）

### 📊 市场综述
[整体描述：市场情绪、涨跌概况]

### 📈 指数表现
[三大指数涨跌及风格判断]

### 🔍 情绪特征
[涨跌分布、涨停跌停、成交额分析、板块特征]

### ⚠️ 风险提示
本报告基于公开数据生成，仅供参考，不构成投资建议。股市有风险，投资需谨慎。
"""

MARKET_ANALYSIS_USER_TEMPLATE = """请分析以下 {trade_date} 的市场数据：

## 整体概况
- 股票总数: {total_stocks}
- 上涨: {up_count} | 下跌: {down_count} | 平盘: {flat_count}
- 上涨比例: {up_ratio:.1%}
- 平均涨跌幅: {avg_pct_chg:+.2f}%
- 涨停估算: {limit_up} | 跌停估算: {limit_down}
- 总成交额: {total_amount_bn} 亿元

## 指数表现
{index_summary}

## 市场情绪
- 情绪评分: {sentiment_score}/100
- 情绪标签: {sentiment_label}

## 涨跌幅分布
{distribution}

请以分析师视角做简明的市场解读。"""


SECTOR_ANALYSIS_SYSTEM = """你是一位 A 股板块轮动分析师。你的任务是根据提供的板块热度和个股数据，分析当日板块轮动特征。

## 原则
1. 基于数据说话，不编造
2. 指出资金流向特征
3. 给出次日关注方向的建议
4. 免责声明

## 输出格式

### 🔥 板块轮动分析
[整体板块特征描述]

### 💰 资金流向
[成交额与涨跌幅反映的资金偏好]

### 🎯 次日关注
[建议关注的板块及理由]

### ⚠️ 风险提示
本报告基于公开数据生成，仅供参考，不构成投资建议。
"""

SECTOR_ANALYSIS_USER_TEMPLATE = """请分析 {trade_date} 的板块数据：

## 热门板块 Top {top_n}
{sector_details}

## 个股观察
{pick_details}

请分析今日板块轮动特征和明日关注方向。"""


def build_market_user_prompt(brief: dict) -> str:
    """构建市场分析的 user prompt"""
    ov = brief["overall"]
    dist = brief["distribution"]
    idx = brief["indexes"]
    sent = brief["sentiment"]

    dist_str = "\n".join([
        f"- {k}: {v}只"
        for k, v in dist.get("categories", {}).items()
    ]) or "无分布数据"

    return MARKET_ANALYSIS_USER_TEMPLATE.format(
        trade_date=brief["trade_date"],
        total_stocks=ov["total_stocks"],
        up_count=ov["up_count"],
        down_count=ov["down_count"],
        flat_count=ov["flat_count"],
        up_ratio=ov["up_ratio"],
        avg_pct_chg=ov["avg_pct_chg"],
        limit_up=ov["limit_up"],
        limit_down=ov["limit_down"],
        total_amount_bn=ov["total_amount_bn"],
        index_summary=idx["summary"],
        sentiment_score=sent["score"],
        sentiment_label=sent["label"],
        distribution=dist_str,
    )


def build_sector_user_prompt(sectors: list[dict], picks: list[dict], trade_date: str) -> str:
    """构建板块分析的 user prompt"""
    # 格式化板块信息
    sector_lines = []
    for s in sectors[:5]:
        top_stocks = ", ".join([
            f"{st['name']}({st['pct_chg']:+.2f}%)"
            for st in s.get("top_stocks", [])
        ])
        sector_lines.append(
            f"- {s['industry']}: 热度{s['heat']}，平均涨幅{s['avg_pct_chg']:+.2f}%，"
            f"上涨占比{s['up_ratio']:.0%}，成交{s['total_amount_bn']:.1f}亿\n"
            f"  领涨: {top_stocks}"
        )

    # 格式化个股信息
    pick_lines = []
    for p in picks[:10]:
        tags = " ".join(p.get("tags", []))
        pick_lines.append(
            f"- {p['name']}({p['ts_code'][:6]}): {p['industry']}，"
            f"评分{p['score']}，涨幅{p['pct_chg']:+.2f}%，风险:{p['risk_level']}"
            + (f" [{tags}]" if tags else "")
        )

    return SECTOR_ANALYSIS_USER_TEMPLATE.format(
        trade_date=trade_date,
        top_n=min(5, len(sectors)),
        sector_details="\n".join(sector_lines),
        pick_details="\n".join(pick_lines),
    )
