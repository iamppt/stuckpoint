"""在隔离子进程中执行学习者代码，返回结构化判题报告。

设计要点：
- 只用标准库，一个临时目录、一个子进程，跑完即毁；
- 用户代码在子进程中 exec，测试用例用 eval 逐条执行；
- 超时由父进程控制（默认 5 秒），内存/CPU 由子进程内 resource 限制；
- 这不是生产级安全沙箱：公开文档里要明确说明仅限本地学习使用。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time

DEFAULT_TIMEOUT = 5.0
MAX_OUTPUT = 4000

_RUNNER_SRC = r'''
import contextlib, io, json, sys

try:
    import resource
    _MEM = 512 * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (_MEM, _MEM))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
except Exception:
    pass


def norm(v):
    try:
        return json.loads(json.dumps(v))
    except Exception:
        return repr(v)


with open(sys.argv[1], "r", encoding="utf-8") as fh:
    payload = json.load(fh)

code = payload["code"]
tests = payload["tests"]
report = {
    "error_kind": None,
    "error_message": None,
    "error_line": None,
    "cases": [],
    "stdout": "",
}

buf = io.StringIO()
ns = {"__name__": "__learner__"}

try:
    compiled = compile(code, "<learner>", "exec")
    with contextlib.redirect_stdout(buf):
        exec(compiled, ns)
except SyntaxError as exc:
    report["error_kind"] = "syntax"
    report["error_line"] = exc.lineno
    report["error_message"] = "%s: %s" % (type(exc).__name__, exc.msg)
except BaseException as exc:  # noqa: BLE001 - 用户代码什么都能抛
    report["error_kind"] = "runtime"
    report["error_message"] = "%s: %s" % (type(exc).__name__, exc)
    tb = exc.__traceback__
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == "<learner>":
            report["error_line"] = tb.tb_lineno
        tb = tb.tb_next
else:
    all_passed = True
    for t in tests:
        case = {
            "name": t["name"],
            "passed": False,
            "got": None,
            "expected": t.get("expect"),
            "hidden": bool(t.get("hidden")),
            "error": None,
        }
        try:
            with contextlib.redirect_stdout(buf):
                val = eval(compile(t["call"], "<test>", "eval"), ns)
            case["got"] = norm(val)
            case["passed"] = case["got"] == norm(t["expect"])
        except BaseException as exc:  # noqa: BLE001
            case["error"] = "%s: %s" % (type(exc).__name__, exc)
        if not case["passed"]:
            all_passed = False
        report["cases"].append(case)

    if not all_passed and report["error_kind"] is None:
        errs = [c for c in report["cases"] if c["error"]]
        if errs:
            report["error_kind"] = "runtime"
            report["error_message"] = errs[0]["error"]
        else:
            report["error_kind"] = "wrong_value"

report["stdout"] = buf.getvalue()[-4000:]
sys.stdout.write(json.dumps(report, ensure_ascii=False))
'''


def _timeout_report(ms: int) -> dict:
    return {
        "status": "failed",
        "error_kind": "timeout",
        "message": f"运行超过 {DEFAULT_TIMEOUT:.0f} 秒被终止，检查是否有死循环或过大的计算量。",
        "error_line": None,
        "cases": [],
        "stdout": "",
        "duration_ms": ms,
    }


def run_code(code: str, tests: list[dict], timeout: float = DEFAULT_TIMEOUT) -> dict:
    """执行学习者代码并跑测试用例，返回统一格式的判题报告。"""
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="stuckpoint-") as tmp:
        runner_path = os.path.join(tmp, "_runner.py")
        payload_path = os.path.join(tmp, "payload.json")
        with open(runner_path, "w", encoding="utf-8") as fh:
            fh.write(_RUNNER_SRC)
        with open(payload_path, "w", encoding="utf-8") as fh:
            json.dump({"code": code, "tests": tests}, fh, ensure_ascii=False)

        cmd = [sys.executable, "-I", runner_path, payload_path]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                cwd=tmp,
                env={"PATH": os.environ.get("PATH", ""), "LANG": "C.UTF-8"},
                start_new_session=True,
            )
        except subprocess.TimeoutExpired:
            return _timeout_report(int((time.monotonic() - started) * 1000))

    duration_ms = int((time.monotonic() - started) * 1000)
    raw = (proc.stdout or "").strip()
    if not raw:
        return {
            "status": "failed",
            "error_kind": "runtime",
            "message": "子进程没有返回结果：" + (proc.stderr or "未知错误")[:500],
            "error_line": None,
            "cases": [],
            "stdout": "",
            "duration_ms": duration_ms,
        }
    try:
        report = json.loads(raw)
    except json.JSONDecodeError:
        return {
            "status": "failed",
            "error_kind": "runtime",
            "message": "子进程输出无法解析：" + raw[:300],
            "error_line": None,
            "cases": [],
            "stdout": "",
            "duration_ms": duration_ms,
        }

    cases = report.get("cases", [])
    all_passed = bool(cases) and all(c["passed"] for c in cases)
    return {
        "status": "passed" if all_passed else "failed",
        "error_kind": None if all_passed else (report.get("error_kind") or "wrong_value"),
        "message": report.get("error_message"),
        "error_line": report.get("error_line"),
        "cases": cases,
        "stdout": (report.get("stdout") or "")[:MAX_OUTPUT],
        "duration_ms": duration_ms,
    }
