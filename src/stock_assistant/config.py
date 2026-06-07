"""配置管理 - 读取 .env 文件"""

import os
from pathlib import Path
from dotenv import load_dotenv

# 项目根目录（src/stock_assistant 的上级的上级）
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
A_SHARE_OUT = DATA_DIR / "a_share_out"
REPORTS_DIR = DATA_DIR / "reports"
MOCK_DIR = DATA_DIR / "mock"

# 加载 .env（从项目根目录）
load_dotenv(PROJECT_ROOT / ".env")


def get_tushare_token() -> str:
    """获取 Tushare Token，空字符串表示使用模拟数据"""
    return os.getenv("TUSHARE_TOKEN", "").strip()


def get_ollama_config():
    """获取 Ollama 配置"""
    return {
        "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
        "model": os.getenv("OLLAMA_MODEL", "qwen3:4b"),
    }


# 运行时标记：即使是 Tushare 模式但因权限不足降级的
_MOCK_FALLBACK = False


def is_mock_mode() -> bool:
    """是否使用模拟数据（无 Token 或运行时降级）"""
    return not bool(get_tushare_token()) or _MOCK_FALLBACK


def set_mock_fallback(val: bool = True):
    """标记降级到模拟数据模式"""
    global _MOCK_FALLBACK
    _MOCK_FALLBACK = val


def ensure_dirs():
    """确保数据目录存在"""
    for d in [DATA_DIR, A_SHARE_OUT, REPORTS_DIR, MOCK_DIR]:
        d.mkdir(parents=True, exist_ok=True)
