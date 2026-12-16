"""判题器：运行学习者代码，把结果归成四类错误，隐藏用例只报条数不泄露细节。"""
from __future__ import annotations

from . import runner
from .store import ERROR_LABELS

EMPTY_MESSAGE = "代码和初始模板一样，先动笔写点什么再运行。"


def _base(question: dict) -> dict:
    total = len(question["tests"])
    hidden_total = sum(1 for t in question["tests"] if t.get("hidden"))
    return {
        "status": "failed",
        "error_kind": None,
        "message": None,
        "error_line": None,
        "cases": [],
        "stdout": "",
        "duration_ms": 0,
        "passed_cases": 0,
        "total_cases": total,
        "hidden_total": hidden_total,
        "hidden_passed": 0,
        "public_total": total - hidden_total,
        "public_passed": 0,
    }


def grade(question: dict, code: str, hint_level: int = 0) -> dict:
    """对一次提交判题。question 为 store.get_question() 的完整结构。"""
    out = _base(question)
    if not code or not code.strip():
        out["error_kind"] = "empty"
        out["message"] = EMPTY_MESSAGE
        return out
    if code.strip() == question["starter_code"].strip():
        out["error_kind"] = "empty"
        out["message"] = EMPTY_MESSAGE
        return out

    report = runner.run_code(code, question["tests"], lang=question.get("lang", "python"))
    cases = report["cases"]
    public = [c for c in cases if not c.get("hidden")]
    hidden = [c for c in cases if c.get("hidden")]

    out["status"] = report["status"]
    out["error_kind"] = report["error_kind"]
    out["message"] = report["message"]
    out["error_line"] = report["error_line"]
    out["stdout"] = report["stdout"]
    out["duration_ms"] = report["duration_ms"]
    out["passed_cases"] = sum(1 for c in cases if c["passed"])
    out["hidden_total"] = len(hidden)
    out["hidden_passed"] = sum(1 for c in hidden if c["passed"])
    out["public_total"] = len(public)
    out["public_passed"] = sum(1 for c in public if c["passed"])

    # 隐藏用例的细节不下发到前端
    out["cases"] = [
        {
            "name": c["name"],
            "passed": c["passed"],
            "hidden": False,
            "call": next((t["call"] for t in question["tests"] if t["name"] == c["name"] and not t.get("hidden")), None),
            "expected": None if c.get("hidden") else c.get("expected"),
            "got": None if c.get("hidden") else c.get("got"),
            "error": None if c.get("hidden") else c.get("error"),
        }
        for c in public
    ]

    if out["status"] != "passed":
        kind = out["error_kind"] or "wrong_value"
        out["error_kind"] = kind
        label = ERROR_LABELS.get(kind, kind)
        if kind == "wrong_value" and out["public_passed"] == out["public_total"] and out["hidden_total"]:
            out["message"] = (
                f"公开用例全过，但隐藏用例 {out['hidden_passed']}/{out['hidden_total']} 通过"
                "——隐藏用例考的是边界和通用性，不是只让题面上的例子过。"
            )
        elif not out["message"]:
            out["message"] = f"{label}：用例 {out['passed_cases']}/{out['total_cases']} 通过。"
        if out["error_line"]:
            out["message"] = f"{out['message']}（第 {out['error_line']} 行）"
    else:
        out["message"] = f"全部 {out['total_cases']} 条用例通过（含隐藏 {out['hidden_passed']} 条）。"
    return out
