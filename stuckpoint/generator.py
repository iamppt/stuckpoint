"""LLM 出题 + 执行自检：生成变式题，参考答案必须真实跑通全部用例才允许入库。"""
from __future__ import annotations

import json
import re
import uuid

from . import llm, seed

VALID_KINDS = ("predict", "implement", "debug")

_KIND_SPEC = {
    "predict": (
        "predict 题型：prompt 里放一段短小的 Python 代码（用 ```python 围栏），要求学习者预测输出；"
        "starter_code 必须是 `prediction = None  # 把答案填在这里` 这样的一行，"
        "tests 的第一条是 {\"name\":\"预测输出\",\"call\":\"prediction\",\"expect\":<真实输出值>}。"
        "answer_code 是 `prediction = <真实输出值>`。"
    ),
    "implement": (
        "implement 题型：prompt 描述要实现什么；starter_code 是函数签名 + pass；"
        "tests 的每条是 {\"name\":..,\"call\":\"<一个 Python 表达式>\",\"expect\":<期望值>}，"
        "可选 \"hidden\": true 标记隐藏用例。"
    ),
    "debug": (
        "debug 题型：starter_code 是一段有且只有一个明确 bug 的代码；prompt 说明它应该做什么、现象是什么但不要直接点破；"
        "tests 结构同 implement，必须包含至少一条能暴露该 bug 的公开用例。"
    ),
}

SYSTEM_PROMPT = (
    "你是一位严谨的 Python 编程出题老师。你只输出 JSON 对象，不要输出任何额外文字。"
    "题目要短小、聚焦单一概念、可自动判题，所有测试用例在一个进程中 eval 执行。"
)


def _build_messages(concept: dict, kind: str, existing: list[dict]) -> list[dict]:
    titles = "\n".join(f"- {q['title']}" for q in existing[-12:]) or "（暂无）"
    schema = {
        "title": "简短标题，12 字以内",
        "prompt": "题面 Markdown",
        "starter_code": "学习者拿到的初始代码",
        "tests": [{"name": "用例名", "call": "表达式", "expect": "JSON 可表示的值", "hidden": False}],
        "hints": ["提示1：重述现象", "提示2：定位", "提示3：概念", "提示4：思路（不要直接给答案）"],
        "answer_code": "完整参考答案代码",
    }
    user = f"""请为概念「{concept['name']}」（{concept['summary']}）出一道「{kind}」题型的新题。
{_KIND_SPEC[kind]}

要求：
1. 不要重复以下已有题目的考点和场景：
{titles}
2. 至少 2 条公开用例 + 1 条隐藏用例（hidden=true），隐藏用例考边界或通用性。
3. tests 里的 call 是一个 Python 表达式字符串，可以引用答案代码里定义的函数；不要在 call 里 import。
4. answer_code 必须能通过全部用例；starter_code 不能直接通过。
5. 只输出 JSON，字段如下：
{json.dumps(schema, ensure_ascii=False)}
"""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def parse_json_object(text: str) -> dict:
    """从 LLM 返回文本中抽出第一个 JSON 对象（容忍 ```json 围栏）。"""
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if m:
        text = m.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise llm.LLMError("LLM 没有返回 JSON 对象")
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise llm.LLMError(f"LLM 返回的 JSON 无法解析：{exc}") from exc
    if not isinstance(data, dict):
        raise llm.LLMError("LLM 返回的不是 JSON 对象")
    return data


def _normalize_question(data: dict, concept_key: str, kind: str) -> dict:
    for field in ("title", "prompt", "starter_code", "tests", "hints", "answer_code"):
        if field not in data:
            raise llm.LLMError(f"LLM 题目缺少字段：{field}")
    tests = data["tests"]
    if not isinstance(tests, list) or not tests:
        raise llm.LLMError("tests 必须是非空数组")
    for t in tests:
        if not isinstance(t, dict) or "name" not in t or "call" not in t or "expect" not in t:
            raise llm.LLMError("tests 条目必须包含 name / call / expect")
        t.setdefault("hidden", False)
    hints = data["hints"]
    if not isinstance(hints, list) or len(hints) < 2:
        raise llm.LLMError("hints 至少需要 2 条")
    return {
        "id": f"{concept_key}-llm-{uuid.uuid4().hex[:8]}",
        "concept_key": concept_key,
        "kind": kind,
        "title": str(data["title"])[:60],
        "prompt": str(data["prompt"]),
        "starter_code": str(data["starter_code"]),
        "tests": tests,
        "hints": [str(h) for h in hints[:4]],
        "answer_code": str(data["answer_code"]),
        "source": "llm",
        "lang": "python",
    }


def generate_variant(store, concept_key: str, kind: str = "implement", max_attempts: int = 3) -> dict:
    """生成一道变式题并通过执行自检后入库。失败抛 LLMError。"""
    concept = store.get_concept(concept_key)
    if not concept:
        raise llm.LLMError(f"概念不存在：{concept_key}")
    if kind not in VALID_KINDS:
        raise llm.LLMError(f"不支持的题型：{kind}")
    cfg = llm.get_config(store)
    existing = store.list_questions(concept_key)
    last_error = ""
    for _ in range(max_attempts):
        text = llm.chat(_build_messages(concept, kind, existing), cfg)
        try:
            data = parse_json_object(text)
            q = _normalize_question(data, concept_key, kind)
            ok, msg = seed.validate_question(q)
            if ok:
                store.upsert_question(q)
                return q
            last_error = msg
        except llm.LLMError as exc:
            last_error = str(exc)
    raise llm.LLMError(f"连续 {max_attempts} 次生成的题都没通过执行自检：{last_error[:300]}")


ANALYZE_SYSTEM = "你是严谨的 Python 排错老师。你只输出 JSON 对象，不要输出任何额外文字。"


def analyze_error(store, text: str) -> dict:
    """把一段报错/代码归类到已有概念，并提炼最小复现片段。需要 LLM。"""
    if not text or not text.strip():
        raise llm.LLMError("先把报错或代码粘进来。")
    cfg = llm.get_config(store)
    if not llm.is_configured(cfg):
        raise llm.LLMError("需要先在「设置」里配置 LLM，才能使用粘贴报错出题。")
    concepts = [c for c in store.list_concepts() if not c.get("is_project")]
    listing = "\n".join(f"- {c['key']}: {c['name']}（{c['summary']}）" for c in concepts)
    user = (
        "把下面的 Python 报错或代码片段归到最相关的一个概念，并提炼一个最小可复现片段。\n"
        f"概念列表：\n{listing}\n\n"
        '只输出 JSON：{"concept_key": "...", "min_repro": "最小可复现代码", "explanation": "一句话说清根因"}\n\n'
        "内容：\n" + text[:4000]
    )
    messages = [
        {"role": "system", "content": ANALYZE_SYSTEM},
        {"role": "user", "content": user},
    ]
    data = parse_json_object(llm.chat(messages, cfg))
    valid_keys = {c["key"] for c in concepts}
    key = str(data.get("concept_key", "")).strip()
    if key not in valid_keys:
        raise llm.LLMError("描述里的问题和内置概念都对不上，换个说法或直接贴报错全文再试。")
    return {
        "concept_key": key,
        "concept_name": next(c["name"] for c in concepts if c["key"] == key),
        "min_repro": str(data.get("min_repro", ""))[:3000],
        "explanation": str(data.get("explanation", ""))[:800],
    }


def analyze_and_generate(store, text: str, kind: str = "debug") -> dict:
    """粘贴报错 → 归类概念 → 提炼最小复现 → 生成一道同概念变式题（带执行自检）。"""
    info = analyze_error(store, text)
    q = generate_variant(store, info["concept_key"], kind)
    return {**info, "question": q}
