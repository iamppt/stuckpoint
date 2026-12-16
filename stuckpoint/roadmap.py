"""学习目标 → 概念路线图。关卡状态完全由测试结果推导，不提供手动打勾。"""
from __future__ import annotations

from . import scheduler
from .store import Store

#: 预置目标。concepts 的顺序就是关卡顺序。
GOALS = [
    {
        "key": "basics",
        "name": "入门打基础",
        "desc": "五个核心概念按顺序过关：引用、切片、默认参数、作用域、循环边界。",
        "concepts": ["refs", "slicing", "defaults", "scope", "loops"],
    },
    {
        "key": "script",
        "name": "写自动化小脚本",
        "desc": "先掌握脚本里最常踩坑的四件事，再去刷题。",
        "concepts": ["refs", "slicing", "defaults", "loops"],
    },
    {
        "key": "data",
        "name": "数据处理",
        "desc": "切片取值、引用复制、循环边界、默认值——处理数据时最常翻车的点。",
        "concepts": ["slicing", "refs", "loops", "defaults"],
    },
    {
        "key": "js",
        "name": "JavaScript 入门",
        "desc": "用 filter / map / reduce 和对象计数，把数组功底补上。",
        "concepts": ["js-array"],
    },
    {
        "key": "project",
        "name": "做一个小项目",
        "desc": "两个小项目、六个里程碑，每个里程碑都有自动验收用例。",
        "concepts": ["proj-score", "proj-stock"],
    },
]


def list_goals() -> list[dict]:
    return [{"key": g["key"], "name": g["name"], "desc": g["desc"]} for g in GOALS]


def find_goal(goal_key: str | None) -> dict:
    if not goal_key:
        return GOALS[0]
    for g in GOALS:
        if g["key"] == goal_key:
            return g
    raise LookupError(f"没有这个学习目标：{goal_key}")


def build_roadmap(store: Store, goal_key: str | None = None, now=None) -> dict:
    now = now or scheduler.utcnow()
    goal = find_goal(goal_key)
    steps = []
    current_assigned = False
    for idx, ck in enumerate(goal["concepts"], 1):
        concept = store.get_concept(ck)
        if not concept:
            continue
        st = store.concept_stats(ck, now)
        if st["mastered"]:
            status = "done"
        elif not current_assigned:
            status = "current"
            current_assigned = True
        else:
            status = "todo"
        steps.append(
            {
                "index": idx,
                "key": ck,
                "name": concept["name"],
                "summary": concept["summary"],
                "is_project": bool(concept.get("is_project")),
                "status": status,
                **st,
            }
        )
    done = sum(1 for s in steps if s["status"] == "done")
    nxt = next((s["key"] for s in steps if s["status"] == "current"), None)
    return {
        "goal": goal,
        "goals": list_goals(),
        "steps": steps,
        "done": done,
        "total": len(steps),
        "next": nxt,
    }
