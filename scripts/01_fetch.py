"""步骤 01：数据获取（便捷脚本）"""

import sys
sys.path.insert(0, ".")

from stock_assistant.data.fetcher import DataFetcher

if __name__ == "__main__":
    fetcher = DataFetcher()
    result = fetcher.fetch()
    print(f"\n✅ 数据获取完成: {result['trade_date']}")
