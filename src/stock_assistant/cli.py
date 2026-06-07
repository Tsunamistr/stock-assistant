"""命令行入口 - 参数解析与步骤编排"""

import argparse
import sys

from stock_assistant.config import ensure_dirs, is_mock_mode
from stock_assistant.data.fetcher import DataFetcher

# LLM 相关
_market_narrative = None
_sector_narrative = None


def main():
    parser = argparse.ArgumentParser(
        description="📊 股票投资小助手 - A 股市场日报生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 一键全流程（抓数 + 分析 + 生成日报）
  python -m stock_assistant --steps 01,02,03

  # 仅抓取数据
  python -m stock_assistant --steps 01

  # 指定日期
  python -m stock_assistant --steps 01,02,03 --date 20260605

  # 不调用 LLM（纯规则版）
  python -m stock_assistant --steps 01,02,03 --no-llm

更多信息: https://github.com/your/stock-assistant
        """,
    )

    parser.add_argument(
        "--steps", "-s",
        default="01,02,03",
        help="要执行的步骤，逗号分隔。可选: 01(抓数), 02(市场分析), 03(板块个股)",
    )
    parser.add_argument(
        "--date", "-d",
        default=None,
        help="目标交易日 YYYYMMDD（默认自动识别最近交易日）",
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="不使用 LLM，仅输出规则版报告",
    )
    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"股票投资小助手 v1.0.0",
    )

    args = parser.parse_args()

    steps = [s.strip() for s in args.steps.split(",")]
    ensure_dirs()

    print(f"\n{'='*55}")
    print(f"  📊 股票投资小助手 v1.0.0")
    print(f"  目标日期: {args.date or '自动识别'}")
    if is_mock_mode():
        print(f"  🎲 模式: 模拟数据（未配置 Tushare Token）")
    else:
        print(f"  📡 模式: Tushare 实时数据")
    if args.no_llm:
        print(f"  🤖 LLM: 已禁用")
    print(f"{'='*55}\n")

    # 共享数据
    data = None

    # ---- 步骤 01：数据获取 ----
    if "01" in steps:
        print("▶️ 步骤 01：交易日识别与数据获取")
        fetcher = DataFetcher()
        data = fetcher.fetch(args.date)
        print(f"✅ 步骤 01 完成\n")

    # ---- 步骤 02：市场分析 ----
    if "02" in steps:
        print("▶️ 步骤 02：市场情绪分析 + 大盘解读")

        if data is None:
            fetcher = DataFetcher()
            data = fetcher.load_cached(args.date)
            if data is None:
                print("❌ 未找到缓存数据，请先运行 --steps 01")
                sys.exit(1)

        # 市场情绪分析
        from stock_assistant.analysis.market import analyze_market, print_market_summary
        brief = analyze_market(
            data["daily_df"], data["index_df"],
            data["summary_df"], data["trade_date"]
        )
        print_market_summary(brief)

        # LLM 市场解读（非 --no-llm 时）
        global _market_narrative
        if not args.no_llm:
            _market_narrative = _try_llm_market_analysis(brief)
        else:
            print("  ⏭️ LLM 已跳过（--no-llm）")

        print(f"✅ 步骤 02 完成\n")

    # ---- 步骤 03：板块与个股分析 ----
    if "03" in steps:
        print("▶️ 步骤 03：热门板块 + 个股评分")

        if data is None:
            fetcher = DataFetcher()
            data = fetcher.load_cached(args.date)
            if data is None:
                print("❌ 未找到缓存数据，请先运行 --steps 01")
                sys.exit(1)

        # 板块分析
        from stock_assistant.analysis.sector import analyze_sectors, print_sector_summary
        sectors = analyze_sectors(data["daily_df"], data["trade_date"])
        print_sector_summary(sectors)

        # 个股评分
        from stock_assistant.analysis.stock import score_stocks, print_stock_picks
        picks = score_stocks(data["daily_df"], sectors, data["trade_date"])
        print_stock_picks(picks)

        # LLM 板块分析
        global _sector_narrative
        if not args.no_llm:
            _sector_narrative = _try_llm_sector_analysis(sectors, picks, data["trade_date"])

        # 生成完整日报
        from stock_assistant.report.builder import build_daily_report, print_report_preview
        report = build_daily_report(
            data["trade_date"],
            brief if "02" in steps else None,
            sectors, picks,
            _market_narrative, _sector_narrative,
        )
        print_report_preview(report)

        print(f"✅ 步骤 03 完成\n")

    print(f"🎉 全部步骤完成！报告位于: data/reports/daily_report_*.md")


def _try_llm_market_analysis(brief: dict) -> str | None:
    """尝试用 LLM 生成市场分析"""
    try:
        from stock_assistant.llm.client import LLMClient
        from stock_assistant.llm.prompts import (
            MARKET_ANALYSIS_SYSTEM, build_market_user_prompt
        )

        llm = LLMClient()
        if not llm.health_check():
            print("  ⚠️ Ollama 未就绪，市场分析降级为规则版")
            print(f"    请确认: ollama serve 已运行且模型已下载")
            return None

        user_prompt = build_market_user_prompt(brief)
        result = llm.generate_report(MARKET_ANALYSIS_SYSTEM, user_prompt)
        if result:
            print("  ✅ LLM 市场解读生成成功")
            return result
        else:
            print("  ⚠️ LLM 返回为空，使用规则版")
            return None
    except ImportError as e:
        print(f"  ⚠️ LLM 模块导入失败: {e}")
        return None
    except Exception as e:
        print(f"  ⚠️ LLM 调用异常: {e}")
        return None


def _try_llm_sector_analysis(sectors: list, picks: list, trade_date: str) -> str | None:
    """尝试用 LLM 生成板块分析"""
    try:
        from stock_assistant.llm.client import LLMClient
        from stock_assistant.llm.prompts import (
            SECTOR_ANALYSIS_SYSTEM, build_sector_user_prompt
        )

        llm = LLMClient()
        if not llm.health_check():
            print("  ⚠️ Ollama 未就绪，板块分析降级为规则版")
            return None

        user_prompt = build_sector_user_prompt(sectors, picks, trade_date)
        result = llm.generate_report(SECTOR_ANALYSIS_SYSTEM, user_prompt)
        if result:
            print("  ✅ LLM 板块轮动分析生成成功")
            return result
        return None
    except Exception as e:
        print(f"  ⚠️ LLM 板块分析异常: {e}")
        return None


if __name__ == "__main__":
    main()
