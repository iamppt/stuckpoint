"""在隔离子进程中执行学习者代码，返回结构化判题报告。

支持 Python（默认）与 JavaScript（需要本机安装 Node.js）。
只用标准库，一个临时目录、一个子进程，跑完即毁；
超时由父进程控制（默认 5 秒），内存/CPU 由子进程内限制；
这不是生产级安全沙箱：仅在本地学习场景使用。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

DEFAULT_TIMEOUT = 5.0
MAX_OUTPUT = 4000
SUPPORTED_LANGS = ("python", "javascript")

_PY_RUNNER_SRC = r'''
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

_JS_RUNNER_SRC = r'''
const fs = require('fs');
const vm = require('vm');

const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const report = { error_kind: null, error_message: null, error_line: null, cases: [], stdout: '' };

let out = '';
const fmt = (args) =>
  args
    .map((a) => {
      if (typeof a === 'string') return a;
      try { return JSON.stringify(a); } catch (e) { return String(a); }
    })
    .join(' ');

const sandbox = {
  console: {
    log: (...args) => { out += fmt(args) + '\n'; },
  },
};

function deepEq(a, b) {
  if (a === b) return true;
  if (typeof a !== typeof b) return false;
  if (a === null || b === null) return false;
  if (typeof a !== 'object') return false;
  if (Array.isArray(a) !== Array.isArray(b)) return false;
  if (Array.isArray(a)) {
    if (a.length !== b.length) return false;
    for (let i = 0; i < a.length; i++) if (!deepEq(a[i], b[i])) return false;
    return true;
  }
  const ka = Object.keys(a).sort();
  const kb = Object.keys(b).sort();
  if (ka.length !== kb.length) return false;
  for (let i = 0; i < ka.length; i++) {
    if (ka[i] !== kb[i] || !deepEq(a[ka[i]], b[kb[i]])) return false;
  }
  return true;
}

const ctx = vm.createContext(sandbox);
const run = (src, filename) => vm.runInContext(src, ctx, { filename });

try {
  run(payload.code, '<learner>');
} catch (e) {
  report.error_kind = e && e.name === 'SyntaxError' ? 'syntax' : 'runtime';
  report.error_message = (e && e.name ? e.name : 'Error') + ': ' + (e && e.message ? e.message : String(e));
} 
if (report.error_kind === null) {
  let allPassed = true;
  for (const t of payload.tests) {
    const c = { name: t.name, passed: false, got: null, expected: t.expect, hidden: !!t.hidden, error: null };
    try {
      const val = run(t.call, '<test>');
      c.got = val === undefined ? null : JSON.parse(JSON.stringify(val));
      c.passed = deepEq(c.got, t.expect);
    } catch (e) {
      c.error = (e && e.name ? e.name : 'Error') + ': ' + (e && e.message ? e.message : String(e));
    }
    if (!c.passed) allPassed = false;
    report.cases.push(c);
  }
  if (!allPassed && report.error_kind === null) {
    const errs = report.cases.filter((c) => c.error);
    if (errs.length) {
      report.error_kind = 'runtime';
      report.error_message = errs[0].error;
    } else {
      report.error_kind = 'wrong_value';
    }
  }
}
report.stdout = out.slice(-4000);
process.stdout.write(JSON.stringify(report));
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


def _runner_command(lang: str, tmp: str) -> tuple[list[str], str] | None:
    """返回 (命令行, 脚本文件名)。没有对应运行时返回 None。"""
    if lang == "python":
        return [sys.executable, "-I", os.path.join(tmp, "_runner.py"), os.path.join(tmp, "payload.json")], "_runner.py"
    if lang == "javascript":
        node = shutil.which("node")
        if not node:
            return None
        return [node, os.path.join(tmp, "_runner.js"), os.path.join(tmp, "payload.json")], "_runner.js"
    return None


def run_code(code: str, tests: list[dict], timeout: float = DEFAULT_TIMEOUT, lang: str = "python") -> dict:
    """执行学习者代码并跑测试用例，返回统一格式的判题报告。"""
    started = time.monotonic()
    if lang not in SUPPORTED_LANGS:
        return {
            "status": "failed",
            "error_kind": "runtime",
            "message": f"不支持的语言：{lang}",
            "error_line": None,
            "cases": [],
            "stdout": "",
            "duration_ms": 0,
        }
    with tempfile.TemporaryDirectory(prefix="stuckpoint-") as tmp:
        payload_path = os.path.join(tmp, "payload.json")
        with open(payload_path, "w", encoding="utf-8") as fh:
            json.dump({"code": code, "tests": tests}, fh, ensure_ascii=False)

        cmd_info = _runner_command(lang, tmp)
        if cmd_info is None:
            return {
                "status": "failed",
                "error_kind": "runtime",
                "message": "未找到 Node.js，无法运行 JavaScript 题目（安装 Node.js 后重试）。",
                "error_line": None,
                "cases": [],
                "stdout": "",
                "duration_ms": int((time.monotonic() - started) * 1000),
            }
        cmd, script_name = cmd_info
        src = _PY_RUNNER_SRC if lang == "python" else _JS_RUNNER_SRC
        with open(os.path.join(tmp, script_name), "w", encoding="utf-8") as fh:
            fh.write(src)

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
