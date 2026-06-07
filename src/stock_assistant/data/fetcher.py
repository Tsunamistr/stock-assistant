"""数据获取器 - Tushare Pro 封装 + 模拟数据降级"""

import pandas as pd
from pathlib import Path

from stock_assistant.config import (
    get_tushare_token, A_SHARE_OUT, MOCK_DIR, is_mock_mode, set_mock_fallback
)
from stock_assistant.data.calendar import (
    format_date, parse_date, save_latest_trade_date, prev_trade_date
)
from stock_assistant.data.mock_data import save_mock_data


class DataFetcher:
    """数据获取器

    支持两种模式：
    - 真实模式：使用 Tushare Pro API
    - 模拟模式：使用本地生成模拟数据（无 Token 时自动启用）
    """

    def __init__(self):
        self.token = get_tushare_token()
        self.mock = is_mock_mode()
        self._pro = None

    @property
    def pro(self):
        """延迟加载 Tushare Pro 连接"""
        if self._pro is None and not self.mock:
            try:
                import tushare as ts
                ts.set_token(self.token)
                self._pro = ts.pro_api()
            except ImportError:
                print("⚠️ 未安装 tushare 库，自动切换到模拟数据模式")
                self.mock = True
            except Exception as e:
                print(f"⚠️ Tushare 连接失败: {e}，切换到模拟数据模式")
                self.mock = True
        return self._pro

    def fetch(self, target_date: str | None = None) -> dict:
        """主入口：获取指定交易日数据

        Args:
            target_date: YYYYMMDD，默认自动解析最近交易日

        Returns:
            dict: 包含 daily_df, index_df, summary_df, trade_date
        """
        from stock_assistant.data.calendar import resolve_trade_date

        date_obj = resolve_trade_date(target_date)
        trade_date = format_date(date_obj)
        print(f"📅 目标交易日: {trade_date}")

        if self.mock:
            return self._fetch_mock(trade_date)
        return self._fetch_real(trade_date)

    def _fetch_real(self, trade_date: str, retry_count: int = 0, max_retries: int = 3):
        """通过 Tushare 拉取真实数据"""
        if retry_count >= max_retries:
            print(f"⚠️ Tushare 多次重试失败（超过 {max_retries} 次），降级到模拟数据")
            print(f"  💡 提示: 新注册 Tushare 账号需在 https://tushare.pro 完善资料获得积分后")
            print(f"    才能调用 daily/指数等接口。当前使用模拟数据继续运行。")
            set_mock_fallback(True)
            return self._fetch_mock(trade_date)

        print("📡 从 Tushare 获取数据...")

        # 1. 日行情
        df_daily = self._safe_call(
            lambda: self.pro.daily(trade_date=trade_date),
            f"daily_{trade_date}.csv"
        )

        if df_daily is None or df_daily.empty:
            # 检查是否是权限问题（错误信息特征）
            if df_daily is None and retry_count == 0:
                print("  ⚠️ 可能缺少接口权限，尝试降级...")

            # 数据为空，尝试回退（最多 max_retries 次）
            fallback_date = prev_trade_date(parse_date(trade_date))
            fallback_str = format_date(fallback_date)
            print(f"⚠️ {trade_date} 无数据，回退到 {fallback_str}")
            return self._fetch_real(fallback_str, retry_count + 1, max_retries)

        # 2. 指数行情
        df_index = self._safe_call(
            lambda: self.pro.index_daily(trade_date=trade_date),
            f"index_{trade_date}.csv"
        ) or pd.DataFrame()

        # 3. 基础信息（股票名称、行业）
        df_basic = self._safe_call(
            lambda: self.pro.stock_basic(),
            "stock_basic.csv"
        ) or pd.DataFrame()

        # 合并名称和行业信息
        if not df_basic.empty and not df_daily.empty:
            name_map = df_basic.set_index("ts_code")[["name", "industry"]].to_dict("index")
            df_daily["name"] = df_daily["ts_code"].map(lambda x: name_map.get(x, {}).get("name", ""))
            df_daily["industry"] = df_daily["ts_code"].map(lambda x: name_map.get(x, {}).get("industry", ""))

        # 4. 汇总
        summary = self._compute_summary(df_daily, trade_date)

        # 保存
        self._save(trade_date, df_daily, df_index, summary)

        return {"daily_df": df_daily, "index_df": df_index, "summary_df": summary, "trade_date": trade_date}

    def _fetch_mock(self, trade_date: str) -> dict:
        """生成并保存模拟数据"""
        print("🎲 使用模拟数据（未配置 Tushare Token）")
        daily, index_df, summary = save_mock_data(trade_date)

        # 也拷贝到 a_share_out
        A_SHARE_OUT.mkdir(parents=True, exist_ok=True)
        daily.to_csv(A_SHARE_OUT / f"daily_{trade_date}.csv", index=False, encoding="utf-8-sig")
        index_df.to_csv(A_SHARE_OUT / f"index_{trade_date}.csv", index=False, encoding="utf-8-sig")
        summary.to_csv(A_SHARE_OUT / f"summary_{trade_date}.csv", index=False, encoding="utf-8-sig")

        save_latest_trade_date(trade_date)

        print(f"✅ 数据已保存到 {A_SHARE_OUT}")
        return {"daily_df": daily, "index_df": index_df, "summary_df": summary, "trade_date": trade_date}

    def _safe_call(self, func, filename: str) -> pd.DataFrame | None:
        """安全调用 Tushare API"""
        try:
            df = func()
            if df is not None and not df.empty:
                return df
        except Exception as e:
            print(f"  ⚠️ {filename} 获取失败: {e}")
        return None

    def _compute_summary(self, df_daily: pd.DataFrame, trade_date: str) -> pd.DataFrame:
        """计算市场情绪汇总"""
        if df_daily.empty:
            return pd.DataFrame([{
                "trade_date": trade_date, "stocks": 0, "up": 0, "down": 0,
                "flat": 0, "total_amount": 0, "limit_up_est": 0, "limit_down_est": 0
            }])

        up = int((df_daily["pct_chg"] > 0).sum())
        down = int((df_daily["pct_chg"] < 0).sum())
        flat = int((df_daily["pct_chg"] == 0).sum())
        total_amount = round(df_daily["amount"].sum() / 1e8, 2) if "amount" in df_daily.columns else 0

        limit_up_est = int((df_daily["pct_chg"] >= 9.8).sum())
        limit_down_est = int((df_daily["pct_chg"] <= -9.8).sum())

        return pd.DataFrame([{
            "trade_date": trade_date,
            "stocks": len(df_daily),
            "up": up,
            "down": down,
            "flat": flat,
            "total_amount": total_amount,
            "limit_up_est": limit_up_est,
            "limit_down_est": limit_down_est,
        }])

    def _save(self, trade_date: str, daily: pd.DataFrame, index_df: pd.DataFrame, summary: pd.DataFrame):
        """保存数据到 CSV"""
        A_SHARE_OUT.mkdir(parents=True, exist_ok=True)

        if daily is not None and not daily.empty:
            daily.to_csv(A_SHARE_OUT / f"daily_{trade_date}.csv", index=False, encoding="utf-8-sig")
        if index_df is not None and not index_df.empty:
            index_df.to_csv(A_SHARE_OUT / f"index_{trade_date}.csv", index=False, encoding="utf-8-sig")
        if summary is not None and not summary.empty:
            summary.to_csv(A_SHARE_OUT / f"summary_{trade_date}.csv", index=False, encoding="utf-8-sig")

        save_latest_trade_date(trade_date)
        print(f"💾 数据已保存到 {A_SHARE_OUT}")

    def load_cached(self, trade_date: str | None = None) -> dict | None:
        """从缓存加载已有数据"""
        from stock_assistant.data.calendar import resolve_trade_date, format_date

        if trade_date is None:
            trade_date = format_date(resolve_trade_date())

        daily_path = A_SHARE_OUT / f"daily_{trade_date}.csv"
        index_path = A_SHARE_OUT / f"index_{trade_date}.csv"
        summary_path = A_SHARE_OUT / f"summary_{trade_date}.csv"

        if not daily_path.exists():
            return None

        daily = pd.read_csv(daily_path)
        index_df = pd.read_csv(index_path) if index_path.exists() else pd.DataFrame()
        summary = pd.read_csv(summary_path) if summary_path.exists() else pd.DataFrame()

        return {"daily_df": daily, "index_df": index_df, "summary_df": summary, "trade_date": trade_date}

