"""一键运行脚本 — 双击或 python run.py 即可"""

import sys
import os

# 确保能找到 src 下的模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

# 防止 Windows 终端 emoji 乱码
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore

from stock_assistant.cli import main

if __name__ == "__main__":
    main()
