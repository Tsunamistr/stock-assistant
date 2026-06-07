"""步骤 02：市场分析（便捷脚本）"""

import sys
sys.path.insert(0, ".")

from stock_assistant.data.fetcher import DataFetcher
from stock_assistant.analysis.market import analyze_market, print_market_summary
from stock_assistant.config import ensure_dirs

if __name__ == "__main__":
    ensure_dirs()
    fetcher = DataFetcher()
    data = fetcher.load_cached()
    if data is None:
        print("⚠️ 未找到缓存数据，先获取数据...")
        data = fetcher.fetch()

    brief = analyze_market(data["daily_df"], data["index_df"], data["summary_df"], data["trade_date"])
    print_market_summary(brief)

    # 尝试 LLM 解读
    try:
        from stock_assistant.llm.client import LLMClient
        from stock_assistant.llm.prompts import MARKET_ANALYSIS_SYSTEM, build_market_user_prompt
        llm = LLMClient()
        if llm.health_check():
            result = llm.generate_report(MARKET_ANALYSIS_SYSTEM, build_market_user_prompt(brief))
            if result:
                print("\n" + "=" * 50)
                print("🤖 LLM 市场解读")
                print("=" * 50)
                print(result)
        else:
            print("\n⏭️ Ollama 未启动，跳过 LLM 解读")
    except Exception as e:
        print(f"\n⏭️ LLM 不可用: {e}")
