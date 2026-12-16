#!/usr/bin/env python3
"""StuckPoint 启动入口。

用法：
    python app.py                 # 默认 http://127.0.0.1:8765
    python app.py --port 9000     # 换端口
    python app.py --no-browser    # 不自动打开浏览器
    python -m stuckpoint          # 等价入口
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from stuckpoint.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
