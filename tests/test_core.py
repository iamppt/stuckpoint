"""核心逻辑单测：python3 -m unittest discover -s tests -v"""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.request
from datetime import timedelta
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import shutil  # noqa: E402
import urllib.error  # noqa: E402
import sqlite3  # noqa: E402

from stuckpoint import export, generator, grader, llm, roadmap, runner, scheduler, seed  # noqa: E402
from stuckpoint.api import handle_attempt, make_handler  # noqa: E402
from stuckpoint.store import Store  # noqa: E402


class RunnerTests(unittest.TestCase):
    def test_pass_and_capture_stdout(self):
        rep = runner.run_code(
            "def add(a, b):\n    print('hi')\n    return a + b\n",
            [{"name": "t1", "call": "add(1, 2)", "expect": 3}],
        )
        self.assertEqual(rep["status"], "passed")
        self.assertIn("hi", rep["stdout"])

    def test_wrong_value(self):
        rep = runner.run_code("def add(a, b):\n    return a - b\n", [{"name": "t1", "call": "add(1, 2)", "expect": 3}])
        self.assertEqual(rep["status"], "failed")
        self.assertEqual(rep["error_kind"], "wrong_value")
        self.assertFalse(rep["cases"][0]["passed"])

    def test_syntax_error(self):
        rep = runner.run_code("def f(:\n    pass\n", [{"name": "t1", "call": "1", "expect": 1}])
        self.assertEqual(rep["error_kind"], "syntax")
        self.assertEqual(rep["error_line"], 1)

    def test_runtime_error_line(self):
        rep = runner.run_code(
            "def f(x):\n    return 1 / x\n",
            [{"name": "t1", "call": "f(0)", "expect": 1}],
        )
        self.assertEqual(rep["error_kind"], "runtime")
        self.assertIn("ZeroDivisionError", rep["message"])

    def test_name_error(self):
        rep = runner.run_code("def f():\n    return nope\n", [{"name": "t1", "call": "f()", "expect": 1}])
        self.assertEqual(rep["error_kind"], "runtime")
        self.assertIn("NameError", rep["message"])

    def test_timeout(self):
        rep = runner.run_code("while True:\n    pass\n", [{"name": "t1", "call": "1", "expect": 1}], timeout=1.0)
        self.assertEqual(rep["error_kind"], "timeout")


class GraderTests(unittest.TestCase):
    def _q(self, **kw):
        q = {
            "id": "q1",
            "concept_key": "refs",
            "kind": "implement",
            "title": "t",
            "prompt": "p",
            "starter_code": "def f(x):\n    pass\n",
            "tests": [
                {"name": "pub", "call": "f(1)", "expect": 1},
                {"name": "hid", "call": "f(2)", "expect": 2, "hidden": True},
            ],
            "hints": ["a", "b"],
            "answer_code": "def f(x):\n    return x\n",
        }
        q.update(kw)
        return q

    def test_empty(self):
        r = grader.grade(self._q(), "def f(x):\n    pass\n")
        self.assertEqual(r["error_kind"], "empty")

    def test_answer_passes(self):
        r = grader.grade(self._q(), "def f(x):\n    return x\n")
        self.assertEqual(r["status"], "passed")
        self.assertEqual(r["hidden_passed"], 1)
        self.assertEqual(r["passed_cases"], 2)

    def test_hidden_masked_when_public_pass(self):
        # 公开用例过、隐藏用例没过：不泄露隐藏用例细节
        r = grader.grade(self._q(), "def f(x):\n    return 1\n")
        self.assertEqual(r["status"], "failed")
        self.assertEqual(r["error_kind"], "wrong_value")
        self.assertEqual(len(r["cases"]), 1)
        self.assertIn("隐藏用例", r["message"])

    def test_hidden_details_not_in_response(self):
        r = grader.grade(self._q(), "def f(x):\n    return 1\n")
        for c in r["cases"]:
            self.assertFalse(c["hidden"])


class SchedulerTests(unittest.TestCase):
    def test_intervals(self):
        now = scheduler.utcnow()
        card = {"interval_idx": 0, "streak": 0}
        step = scheduler.on_success(card, now)
        self.assertEqual(step["resolved"], 0)
        self.assertEqual(scheduler.parse(step["next_due_at"]), now + timedelta(days=3))
        card = step
        card2 = scheduler.on_success(card, now)
        self.assertEqual(scheduler.parse(card2["next_due_at"]), now + timedelta(days=7))
        card3 = scheduler.on_success(card2, now)
        self.assertEqual(scheduler.parse(card3["next_due_at"]), now + timedelta(days=21))
        card4 = scheduler.on_success(card3, now)
        self.assertEqual(card4["resolved"], 1)
        self.assertIsNone(card4["next_due_at"])

    def test_failure_resets(self):
        now = scheduler.utcnow()
        upd = scheduler.on_failure(now)
        self.assertEqual(upd["interval_idx"], 0)
        self.assertEqual(scheduler.parse(upd["next_due_at"]), now + timedelta(days=1))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "t.db")
        res = seed.seed(self.store)
        self.assertEqual(res["failed"], [])

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_seed_counts(self):
        self.assertEqual(len(self.store.list_concepts()), 8)
        self.assertEqual(self.store.question_count(), 24)
        projects = [c for c in self.store.list_concepts() if c.get("is_project")]
        self.assertEqual({c["key"] for c in projects}, {"proj-score", "proj-stock"})
        js = self.store.get_question("js-2")
        self.assertEqual(js["lang"], "javascript")

    def test_overview(self):
        ov = self.store.overview()
        self.assertEqual(ov["concept_count"], 8)
        self.assertEqual(ov["mastered_count"], 0)

    def test_next_question_first_is_new(self):
        nxt = self.store.next_question()
        self.assertEqual(nxt["reason"], "new")
        self.assertEqual(nxt["question"]["concept_key"], "refs")

    def test_fail_creates_card_and_due(self):
        now = scheduler.utcnow()
        out = handle_attempt(
            self.store,
            {
                "question_id": "refs-2",
                "code": "def append_twice(items, item):\n    items.append(item)\n    items.append(item)\n    return items\n",
            },
        )
        self.assertEqual(out["result"]["status"], "failed")
        cards = self.store.list_cards()
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["error_kind"], "wrong_value")
        self.assertEqual(cards[0]["resolved"], 0)
        # 1 天后到期
        self.assertEqual(self.store.due_cards(now), [])
        later = now + timedelta(days=1, seconds=5)
        self.assertEqual(len(self.store.due_cards(later)), 1)
        # 到期后优先出这个概念的复习题
        nxt = self.store.next_question(later)
        self.assertEqual(nxt["reason"], "review")
        self.assertEqual(nxt["question"]["concept_key"], "refs")

    def test_pass_advances_card(self):
        now = scheduler.utcnow()
        self.store.note_failure("refs", "wrong_value", "refs-2", "bad", now)
        self.store.note_success("refs", now)
        cards = self.store.list_cards()
        self.assertEqual(cards[0]["streak"], 1)
        self.assertIsNotNone(cards[0]["next_due_at"])

    def test_pass_three_variants_mastery(self):
        for qid in ("refs-1", "refs-2", "refs-3"):
            q = self.store.get_question(qid)
            out = handle_attempt(self.store, {"question_id": qid, "code": q["answer_code"]})
            self.assertEqual(out["result"]["status"], "passed", qid)
        stats = self.store.concept_stats("refs")
        self.assertTrue(stats["mastered"])
        # 下一个未掌握概念
        nxt = self.store.next_question()
        self.assertEqual(nxt["question"]["concept_key"], "slicing")

    def test_mastery_needs_no_open_cards(self):
        for qid in ("refs-1", "refs-2", "refs-3"):
            q = self.store.get_question(qid)
            handle_attempt(self.store, {"question_id": qid, "code": q["answer_code"]})
        self.store.note_failure("refs", "runtime", "refs-2", "x")
        self.assertFalse(self.store.concept_stats("refs")["mastered"])

    def test_public_question_hides_expect(self):
        q = self.store.public_question(self.store.get_question("refs-1"))
        hidden = [t for t in q["tests"] if t["hidden"]]
        self.assertEqual(len(hidden), 1)
        self.assertIsNone(hidden[0]["expect"])
        self.assertEqual(q["hidden_count"], 1)
        self.assertNotIn("answer_code", q)


class LlmGenerationTests(unittest.TestCase):
    def test_parse_json_object(self):
        text = '```json\n{"a": 1}\n```'
        self.assertEqual(generator.parse_json_object(text), {"a": 1})
        self.assertEqual(generator.parse_json_object('前文 {"a": 2} 后文'), {"a": 2})

    def test_validator_rejects_broken_answer(self):
        q = {
            "id": "x",
            "concept_key": "refs",
            "kind": "implement",
            "title": "t",
            "prompt": "p",
            "starter_code": "def f():\n    pass\n",
            "tests": [{"name": "t", "call": "f()", "expect": 1}],
            "hints": ["a", "b"],
            "answer_code": "def f():\n    return 2\n",
        }
        ok, msg = seed.validate_question(q)
        self.assertFalse(ok)
        self.assertIn("参考答案未通过", msg)

    def test_chat_without_key_raises(self):
        with self.assertRaises(llm.LLMError):
            llm.chat([{"role": "user", "content": "hi"}], {"base_url": "http://x", "api_key": "", "model": "m"})


class ApiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.store = Store(Path(cls.tmp.name) / "api.db")
        seed.seed(cls.store)
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.store, ROOT / "web"))
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.store.close()
        cls.tmp.cleanup()

    def _get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5) as r:
            return r.status, r.read().decode("utf-8")

    def _post(self, path, body):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode("utf-8"))

    def test_health_and_static(self):
        status, body = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])
        status, html = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("StuckPoint", html)
        status, js = self._get("/app.js")
        self.assertEqual(status, 200)

    def test_next_and_attempt_flow(self):
        status, body = self._get("/api/next")
        data = json.loads(body)
        q = data["question"]
        self.assertEqual(status, 200)

        # 先交模板 → empty
        status, res = self._post("/api/attempt", {"question_id": q["id"], "code": q["starter_code"]})
        self.assertEqual(res["result"]["error_kind"], "empty")

        # 再交正确答案 → passed
        answer = self.store.get_question(q["id"])["answer_code"]
        status, res = self._post("/api/attempt", {"question_id": q["id"], "code": answer})
        self.assertEqual(res["result"]["status"], "passed")

        # 提示阶梯
        status, hint = self._get(f"/api/hint?question_id={q['id']}&level=1")
        self.assertFalse(json.loads(hint)["is_answer"])
        total = json.loads(hint)["total_levels"]
        status, hint_last = self._get(f"/api/hint?question_id={q['id']}&level={total}")
        self.assertTrue(json.loads(hint_last)["is_answer"])

        # 档案
        status, cards = self._get("/api/cards")
        self.assertIn("heatmap", json.loads(cards))

    def test_settings_no_key_echo(self):
        status, data = self._post("/api/settings", {"llm_api_key": "", "llm_model": "m1"})
        self.assertEqual(status, 200)
        self.assertEqual(data["llm_model"], "m1")
        self.assertNotIn("llm_api_key", data)


class JsRunnerTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "未安装 Node.js")
    def test_js_runner(self):
        rep = runner.run_code(
            "function sum(a) { return a.reduce((x, y) => x + y, 0); }\nconsole.log('hi');",
            [{"name": "t1", "call": "sum([1, 2, 3])", "expect": 6}],
            lang="javascript",
        )
        self.assertEqual(rep["status"], "passed")
        self.assertIn("hi", rep["stdout"])

    @unittest.skipUnless(shutil.which("node"), "未安装 Node.js")
    def test_js_wrong_and_syntax(self):
        rep = runner.run_code("function f(){ return 0; }", [{"name": "t1", "call": "f()", "expect": 1}], lang="javascript")
        self.assertEqual(rep["status"], "failed")
        self.assertEqual(rep["error_kind"], "wrong_value")
        syn = runner.run_code("function f( { }", [{"name": "t1", "call": "f()", "expect": 1}], lang="javascript")
        self.assertEqual(syn["error_kind"], "syntax")
        rt = runner.run_code("function f(){ return x.y; }", [{"name": "t1", "call": "f()", "expect": 1}], lang="javascript")
        self.assertEqual(rt["error_kind"], "runtime")

    @unittest.skipUnless(shutil.which("node"), "未安装 Node.js")
    def test_js_questions_validate(self):
        for q in seed.QUESTIONS:
            if q.get("lang") == "javascript":
                ok, msg = seed.validate_question(q)
                self.assertTrue(ok, q["id"] + ": " + msg)


class RoadmapAndExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "t.db")
        seed.seed(self.store)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_roadmap_basics(self):
        rm = roadmap.build_roadmap(self.store, "basics")
        self.assertEqual(len(rm["steps"]), 5)
        self.assertEqual(rm["steps"][0]["status"], "current")
        self.assertEqual(rm["steps"][1]["status"], "todo")
        self.assertEqual(rm["next"], "refs")
        self.assertEqual(len(rm["goals"]), 5)

    def test_roadmap_advances_only_by_tests(self):
        for qid in ("refs-1", "refs-2", "refs-3"):
            q = self.store.get_question(qid)
            handle_attempt(self.store, {"question_id": qid, "code": q["answer_code"]})
        rm = roadmap.build_roadmap(self.store, "basics")
        self.assertEqual(rm["steps"][0]["status"], "done")
        self.assertEqual(rm["steps"][1]["status"], "current")
        self.assertEqual(rm["next"], "slicing")

    def test_roadmap_project_goal(self):
        rm = roadmap.build_roadmap(self.store, "project")
        self.assertEqual([s["key"] for s in rm["steps"]], ["proj-score", "proj-stock"])

    def test_roadmap_unknown_goal(self):
        with self.assertRaises(LookupError):
            roadmap.build_roadmap(self.store, "nope")

    def test_export_markdown_and_csv(self):
        self.store.note_failure("refs", "wrong_value", "refs-2", "返回 1 期望 2")
        md = export.cards_markdown(self.store)
        self.assertIn("# StuckPoint 卡点档案", md)
        self.assertIn("变量与对象引用", md)
        self.assertIn("返回 1 期望 2", md)
        csv_text = export.cards_csv(self.store)
        self.assertIn("变量与对象引用", csv_text)
        import csv as _csv
        rows = list(_csv.reader(csv_text.splitlines(True)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]), 2)

    def test_select_question_by_concept(self):
        nxt = self.store.next_question(concept_key="js-array")
        self.assertEqual(nxt["question"]["concept_key"], "js-array")
        self.assertEqual(nxt["question"]["lang"], "javascript")
        with self.assertRaises(LookupError):
            self.store.next_question(concept_key="nope")


class MigrationTests(unittest.TestCase):
    def test_old_db_gets_new_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "old.db"
            conn = sqlite3.connect(str(path))
            conn.executescript(
                """
                CREATE TABLE concepts (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT UNIQUE NOT NULL, name TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '', stage INTEGER NOT NULL DEFAULT 1);
                CREATE TABLE questions (id TEXT PRIMARY KEY, concept_key TEXT NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, prompt TEXT NOT NULL, starter_code TEXT NOT NULL, tests TEXT NOT NULL, hints TEXT NOT NULL, answer_code TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'seed', created_at TEXT NOT NULL);
                """
            )
            conn.commit()
            conn.close()
            st = Store(path)
            qcols = {r["name"] for r in st._q("PRAGMA table_info(questions)")}
            ccols = {r["name"] for r in st._q("PRAGMA table_info(concepts)")}
            st.close()
            self.assertIn("lang", qcols)
            self.assertIn("is_project", ccols)


class ApiV02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.store = Store(Path(cls.tmp.name) / "api2.db")
        seed.seed(cls.store)
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.store, ROOT / "web"))
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.store.close()
        cls.tmp.cleanup()

    def _get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5) as r:
            return r.status, r.read().decode("utf-8")

    def _post(self, path, body):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode("utf-8"))

    def test_roadmap_endpoint(self):
        status, body = self._get("/api/roadmap?goal=project")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual([s["key"] for s in data["steps"]], ["proj-score", "proj-stock"])

    def test_next_by_concept(self):
        status, body = self._get("/api/next?concept=js-array")
        data = json.loads(body)
        self.assertEqual(data["question"]["concept_key"], "js-array")

    def test_export_endpoint(self):
        status, md = self._get("/api/export?format=md")
        self.assertEqual(status, 200)
        self.assertIn("StuckPoint 卡点档案", md)
        status, csv_text = self._get("/api/export?format=csv")
        self.assertEqual(status, 200)

    def test_strict_mode_blocks_answer_hint(self):
        _, body = self._post("/api/settings", {"strict_mode": True})
        self.assertTrue(body["strict_mode"])
        q = self.store.get_question("refs-1")
        total = len(q["hints"]) + 1
        # 第 4 级仍然可以看
        status, body = self._get(f"/api/hint?question_id=refs-1&level={total - 1}")
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(body)["is_answer"])
        # 第 5 级被拒（403）
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._get(f"/api/hint?question_id=refs-1&level={total}")
        self.assertEqual(ctx.exception.code, 403)
        self._post("/api/settings", {"strict_mode": False})

    def test_repro_requires_llm(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._post("/api/repro", {"text": "AttributeError: 'tuple' object has no attribute 'append'"})
        self.assertEqual(ctx.exception.code, 400)
        payload = json.loads(ctx.exception.read().decode("utf-8"))
        self.assertIn("LLM", payload["error"])


if __name__ == "__main__":
    unittest.main()
