"""命令行入口：python app.py / python -m stuckpoint。"""
from __future__ import annotations

import argparse
import os
import threading
import webbrowser
from pathlib import Path

from .api import serve

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="StuckPoint — 以运行结果为唯一裁判的本地 Python 编程陪练")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址（默认只监听本机）")
    parser.add_argument("--port", type=int, default=8765, help="端口，默认 8765")
    parser.add_argument(
        "--db",
        default=os.environ.get("STUCKPOINT_DB", str(ROOT / "data" / "stuckpoint.db")),
        help="SQLite 数据文件路径",
    )
    parser.add_argument("--no-browser", action="store_true", help="启动后不要自动打开浏览器")
    args = parser.parse_args(argv)

    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(f"http://{args.host}:{args.port}")).start()

    serve(host=args.host, port=args.port, db_path=args.db, web_dir=ROOT / "web")
