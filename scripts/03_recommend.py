"""步骤 03：板块与个股分析（便捷脚本）"""

import sys
sys.path.insert(0, ".")

from stock_assistant.data.fetcher import DataFetcher
from stock_assistant.analysis.market import analyze_market
from stock_assistant.analysis.sector import analyze_sectors, print_sector_summary
from stock_assistant.analysis.stock import score_stocks, print_stock_picks
from stock_assistant.report.builder import build_daily_report, print_report_preview
from stock_assistant.config import ensure_dirs

if __name__ == "__main__":
    ensure_dirs()
    fetcher = DataFetcher()
    data = fetcher.load_cached()
    if data is None:
        print("⚠️ 未找到缓存数据，先获取数据...")
        data = fetcher.fetch()

    brief = analyze_market(data["daily_df"], data["index_df"], data["summary_df"], data["trade_date"])
    sectors = analyze_sectors(data["daily_df"], data["trade_date"])
    picks = score_stocks(data["daily_df"], sectors, data["trade_date"])

    print_sector_summary(sectors)
    print_stock_picks(picks)

    # 尝试 LLM
    market_narrative = None
    sector_narrative = None
    try:
        from stock_assistant.llm.client import LLMClient
        from stock_assistant.llm.prompts import (
            MARKET_ANALYSIS_SYSTEM, SECTOR_ANALYSIS_SYSTEM,
            build_market_user_prompt, build_sector_user_prompt
        )
        llm = LLMClient()
        if llm.health_check():
            print("🤖 正在生成 LLM 分析...")
            market_narrative = llm.generate_report(MARKET_ANALYSIS_SYSTEM, build_market_user_prompt(brief))
            sector_narrative = llm.generate_report(SECTOR_ANALYSIS_SYSTEM,
                                                    build_sector_user_prompt(sectors, picks, data["trade_date"]))
    except Exception:
        pass

    report = build_daily_report(data["trade_date"], brief, sectors, picks, market_narrative, sector_narrative)
    print_report_preview(report)
