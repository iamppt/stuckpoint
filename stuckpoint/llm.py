"""可选的 LLM 接入：OpenAI 兼容的 /chat/completions 接口，纯标准库实现。

配置优先级：环境变量 < 本地设置（settings 表）。
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"


class LLMError(Exception):
    pass


def get_config(store) -> dict:
    """从环境变量与本地设置读取配置。api_key 只在服务端使用，不回传给前端。"""
    cfg = {
        "base_url": os.environ.get("STUCKPOINT_LLM_BASE_URL", DEFAULT_BASE_URL),
        "api_key": os.environ.get("STUCKPOINT_LLM_API_KEY", ""),
        "model": os.environ.get("STUCKPOINT_LLM_MODEL", DEFAULT_MODEL),
    }
    if store is not None:
        cfg["base_url"] = store.get_setting("llm_base_url") or cfg["base_url"]
        cfg["api_key"] = store.get_setting("llm_api_key") or cfg["api_key"]
        cfg["model"] = store.get_setting("llm_model") or cfg["model"]
    return cfg


def is_configured(cfg: dict) -> bool:
    return bool(cfg.get("api_key"))


def chat(messages: list[dict], cfg: dict, timeout: float = 90.0, temperature: float = 0.7) -> str:
    """调用 Chat Completions，返回助手文本。"""
    if not is_configured(cfg):
        raise LLMError("未配置 LLM：在「设置」里填 API Key，或设置环境变量 STUCKPOINT_LLM_API_KEY。")
    url = cfg["base_url"].rstrip("/") + "/chat/completions"
    body = json.dumps(
        {
            "model": cfg["model"],
            "messages": messages,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {cfg['api_key']}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise LLMError(f"LLM 接口返回 HTTP {exc.code}：{detail}") from exc
    except urllib.error.URLError as exc:
        raise LLMError(f"连不上 LLM 接口：{exc.reason}") from exc
    except TimeoutError as exc:
        raise LLMError("LLM 请求超时，请检查网络或换更快的模型。") from exc
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError(f"LLM 响应结构异常：{str(data)[:200]}") from exc
