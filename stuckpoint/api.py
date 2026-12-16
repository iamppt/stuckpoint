"""HTTP API 与静态文件服务（标准库 http.server，无第三方依赖）。"""
from __future__ import annotations

import json
import mimetypes
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import generator, grader, llm, roadmap, scheduler, seed
from .export import cards_csv, cards_markdown
from .store import ERROR_LABELS, Store

APP_NAME = "StuckPoint"


def _json_bytes(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def handle_attempt(store: Store, body: dict) -> dict:
    """核心动作：判题 → 写尝试记录 → 更新卡点 / 间隔重复 → 返回结果。"""
    qid = body.get("question_id", "")
    code = body.get("code", "") or ""
    hint_level = int(body.get("hint_level", 0) or 0)
    q = store.get_question(qid)
    if not q:
        raise KeyError(f"题目不存在：{qid}")

    res = grader.grade(q, code, hint_level)
    store.insert_attempt(
        question_id=qid,
        concept_key=q["concept_key"],
        code=code,
        status=res["status"],
        error_kind=res["error_kind"],
        message=res["message"],
        hint_level=hint_level,
        passed_cases=res["passed_cases"],
        total_cases=res["total_cases"],
        duration_ms=res["duration_ms"],
    )
    if res["status"] == "passed":
        store.note_success(q["concept_key"])
    elif res["error_kind"] != "empty":
        store.note_failure(q["concept_key"], res["error_kind"], qid, res["message"] or "")

    return {
        "result": res,
        "error_label": ERROR_LABELS.get(res["error_kind"], res["error_kind"]),
        "concept_key": q["concept_key"],
        "concept_stats": store.concept_stats(q["concept_key"]),
        "hint_level": hint_level,
    }


def make_handler(store: Store, web_dir: Path):
    class Handler(BaseHTTPRequestHandler):
        server_version = f"{APP_NAME}/0.2"

        # ---------- 工具 ----------
        def log_message(self, fmt, *args):  # 安静一点
            if os.environ.get("STUCKPOINT_VERBOSE"):
                super().log_message(fmt, *args)

        def _send(self, status: int, payload, content_type="application/json; charset=utf-8", headers=None):
            if isinstance(payload, (dict, list)):
                data = _json_bytes(payload)
            elif isinstance(payload, str):
                data = payload.encode("utf-8")
            else:
                data = payload
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _read_json(self) -> dict:
            n = int(self.headers.get("Content-Length", 0) or 0)
            if n <= 0:
                return {}
            raw = self.rfile.read(n)
            try:
                data = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError as exc:
                raise ValueError("请求体不是合法 JSON") from exc
            if not isinstance(data, dict):
                raise ValueError("请求体必须是 JSON 对象")
            return data

        def _serve_static(self, rel: str):
            rel = urllib.parse.unquote(rel)
            if rel in ("", "/"):
                rel = "index.html"
            target = (web_dir / rel).resolve()
            try:
                target.relative_to(web_dir.resolve())
            except ValueError:
                return self._send(403, {"error": "forbidden"})
            if not target.is_file():
                return self._send(404, {"error": "not found"})
            ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript",):
                ctype += "; charset=utf-8"
            self._send(200, target.read_bytes(), ctype)

        # ---------- GET ----------
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)
            try:
                if path == "/api/health":
                    return self._send(200, {"ok": True, "app": APP_NAME})
                if path == "/api/overview":
                    return self._send(200, store.overview())
                if path == "/api/next":
                    concept = (qs.get("concept") or [None])[0]
                    return self._send(200, store.next_question(concept_key=concept))
                if path == "/api/roadmap":
                    goal = (qs.get("goal") or [None])[0]
                    return self._send(200, roadmap.build_roadmap(store, goal))
                if path == "/api/export":
                    fmt = (qs.get("format") or ["md"])[0].lower()
                    stamp = scheduler.utcnow().strftime("%Y%m%d-%H%M")
                    if fmt == "csv":
                        return self._send(
                            200,
                            cards_csv(store),
                            "text/csv; charset=utf-8",
                            {"Content-Disposition": f'attachment; filename="stuckpoint-cards-{stamp}.csv"'},
                        )
                    return self._send(
                        200,
                        cards_markdown(store),
                        "text/markdown; charset=utf-8",
                        {"Content-Disposition": f'attachment; filename="stuckpoint-cards-{stamp}.md"'},
                    )
                if path == "/api/question":
                    qid = (qs.get("id") or [""])[0]
                    q = store.get_question(qid)
                    if not q:
                        return self._send(404, {"error": "题目不存在"})
                    return self._send(200, store.public_question(q))
                if path == "/api/hint":
                    qid = (qs.get("question_id") or [""])[0]
                    try:
                        level = int((qs.get("level") or ["1"])[0])
                    except ValueError:
                        level = 1
                    q = store.get_question(qid)
                    if not q:
                        return self._send(404, {"error": "题目不存在"})
                    total = len(q["hints"]) + 1
                    level = max(1, min(level, total))
                    if level == total and store.get_setting("strict_mode") == "1":
                        return self._send(
                            403,
                            {
                                "error": "只读模式已开启：答案不可直接查看，把用例跑通才算过。",
                                "strict_mode": True,
                                "level": total - 1,
                                "total_levels": total,
                            },
                        )
                    is_answer = level == total
                    text = q["answer_code"] if is_answer else q["hints"][level - 1]
                    return self._send(
                        200,
                        {
                            "level": level,
                            "total_levels": total,
                            "is_answer": is_answer,
                            "text": text,
                            "labels": ["重述现象", "定位", "概念", "思路", "对照答案"][:level],
                        },
                    )
                if path == "/api/cards":
                    return self._send(
                        200,
                        {
                            "heatmap": store.heatmap(),
                            "cards": store.list_cards(),
                            "recent_attempts": store.recent_attempts(30),
                            "error_labels": ERROR_LABELS,
                            "intervals": list(scheduler.INTERVALS),
                        },
                    )
                if path == "/api/settings":
                    cfg = llm.get_config(store)
                    return self._send(
                        200,
                        {
                            "llm_configured": llm.is_configured(cfg),
                            "llm_base_url": cfg["base_url"],
                            "llm_model": cfg["model"],
                            "has_saved_key": bool(store.get_setting("llm_api_key")),
                            "strict_mode": store.get_setting("strict_mode") == "1",
                        },
                    )
                if path.startswith("/api/"):
                    return self._send(404, {"error": "unknown api"})
                return self._serve_static(path.lstrip("/"))
            except Exception as exc:  # noqa: BLE001
                return self._send(500, {"error": str(exc)})

        # ---------- POST ----------
        def do_POST(self):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            try:
                body = self._read_json()
                if path == "/api/attempt":
                    return self._send(200, handle_attempt(store, body))
                if path == "/api/settings":
                    for key, setting in (
                        ("llm_base_url", "llm_base_url"),
                        ("llm_model", "llm_model"),
                        ("llm_api_key", "llm_api_key"),
                    ):
                        if key in body and body[key] is not None:
                            store.set_setting(setting, str(body[key]).strip())
                    if "strict_mode" in body:
                        raw = body["strict_mode"]
                        on = raw in (True, 1, "1", "true", "on", "True")
                        store.set_setting("strict_mode", "1" if on else "0")
                    cfg = llm.get_config(store)
                    return self._send(
                        200,
                        {
                            "ok": True,
                            "llm_configured": llm.is_configured(cfg),
                            "llm_base_url": cfg["base_url"],
                            "llm_model": cfg["model"],
                            "strict_mode": store.get_setting("strict_mode") == "1",
                        },
                    )
                if path == "/api/repro":
                    text = str(body.get("text", ""))
                    kind = body.get("kind") if body.get("kind") in generator.VALID_KINDS else "debug"
                    try:
                        res = generator.analyze_and_generate(store, text, kind)
                    except llm.LLMError as exc:
                        return self._send(400, {"error": str(exc)})
                    return self._send(
                        200,
                        {
                            "concept_key": res["concept_key"],
                            "concept_name": res["concept_name"],
                            "min_repro": res["min_repro"],
                            "explanation": res["explanation"],
                            "question": store.public_question(res["question"]),
                        },
                    )
                if path == "/api/generate":
                    concept_key = body.get("concept_key", "")
                    kind = body.get("kind", "implement")
                    try:
                        q = generator.generate_variant(store, concept_key, kind)
                    except llm.LLMError as exc:
                        return self._send(400, {"error": str(exc)})
                    return self._send(200, {"question": store.public_question(q), "source": "llm"})
                return self._send(404, {"error": "unknown api"})
            except LookupError as exc:
                return self._send(404, {"error": str(exc)})
            except ValueError as exc:
                return self._send(400, {"error": str(exc)})
            except Exception as exc:  # noqa: BLE001
                return self._send(500, {"error": str(exc)})

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8765, db_path: str | Path = "data/stuckpoint.db", web_dir: str | Path | None = None):
    """启动本地服务（阻塞）。首次运行会自动建库并写入内置题库。"""
    web = Path(web_dir) if web_dir else Path(__file__).resolve().parent.parent / "web"
    store = Store(db_path)
    seeded = seed.seed(store)
    if seeded["failed"]:
        raise RuntimeError(f"内置题库自检失败：{seeded['failed']}")
    httpd = ThreadingHTTPServer((host, port), make_handler(store, web))
    print(f"[{APP_NAME}] http://{host}:{port}  (题库 {store.question_count()} 题，数据 {db_path})", flush=True)
    print("Ctrl+C 停止。", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        httpd.server_close()
        store.close()
